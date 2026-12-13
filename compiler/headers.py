"""Header files the compiler can #include (lib/include) and the predefined macros, as list data."""
import os
import re

INCLUDE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "include")
HEADER_WIDTH = 17        # "|" + name padded to 16 characters; names have at most 15
PREDEFINED = "__predefined"
PREDEFINED_LINES = [
    "#define __STDC__ 1",
    "#define __STDC_HOSTED__ 0",
    "#define __STDC_VERSION__ 201112L",
    "#define __STDC_UTF_16__ 1",
    "#define __STDC_UTF_32__ 1",
    "#define __STDC_NO_ATOMICS__ 1",
    "#define __STDC_NO_COMPLEX__ 1",
    "#define __STDC_NO_THREADS__ 1",
    "#define __STDC_NO_VLA__ 1",
    "long long __mulll(long long, long long);",
    "long long __divll(long long, long long);",
    "long long __modll(long long, long long);",
    "unsigned long long __udivll(unsigned long long, unsigned long long);",
    "unsigned long long __umodll(unsigned long long, unsigned long long);",
    "long long __shlll(long long, int);",
    "long long __shrll(long long, int);",
    "unsigned long long __shrull(unsigned long long, int);",
    "long long __dtoll(double);",
    "unsigned long long __dtoull(double);",
    "double __lltod(long long);",
    "double __ulltod(unsigned long long);",
]


PROTOTYPE = re.compile(r"^(?!#|typedef\b|extern\b)[^;]*?\b([A-Za-z_]\w*)\s*\(.*\);$")


def _load():
    """Header lines; each run of function prototypes becomes "#pragma __lazy FIRST LAST", an index range into
    PROTO_NAMES and PROTO_TEXTS."""
    files = [(PREDEFINED, PREDEFINED_LINES)]
    for name in sorted(os.listdir(INCLUDE_DIR)):
        with open(os.path.join(INCLUDE_DIR, name), encoding="utf-8") as f:
            files.append((name, f.read().rstrip("\n").split("\n")))
    names, lines, first, last, protos = "", [], [], [], []
    for name, text in files:
        if len(name) > HEADER_WIDTH - 2:
            raise ValueError(f"header name too long: {name}")
        names += "|" + name.ljust(HEADER_WIDTH - 1)
        first.append(len(lines) + 1)
        run, run_first = None, 0
        for line in text:
            m = PROTOTYPE.match(line)
            if not m:
                run = None
                lines.append(line)
                continue
            protos.append((m.group(1), line))
            if run is None:
                run, run_first = len(lines), len(protos)
                lines.append("")
            lines[run] = f"#pragma __lazy {run_first} {len(protos)}"
        last.append(len(lines))
    return names, lines, first, last, [n for n, _ in protos], [t for _, t in protos]


HEADER_NAMES, HEADER_LINES, HEADER_FIRST, HEADER_LAST, PROTO_NAMES, PROTO_TEXTS = _load()
NHEADERS = len(HEADER_FIRST)
