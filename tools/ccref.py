"""Run the DSL C compiler (compiler/cc.py) in Python: the reference compiler.

    python3 tools/ccref.py prog.c            # compile, run on the reference VM, print output
    python3 tools/ccref.py prog.c --asm      # also print the generated code
"""
import argparse
import functools
import glob
import importlib
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "compiler"))
import opcodes  # noqa: E402
import risa  # noqa: E402
import runtime  # noqa: E402
import cc  # noqa: E402


LIB_DIR = os.path.join(ROOT, "lib")


def _lines(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _result():
    code = [(opcodes.MNEMONIC[o], a, b, c) for o, a, b, c in zip(cc.op.data, cc.fa.data, cc.fb.data, cc.fc.data)]
    data_end = runtime.program_data_end or 0
    return {"code": code, "data": cc.mem.data[:data_end], "frames": list(cc.frame.data)}


TARGET_FORMATS = ("J", "BR", "BI", "CALL")


@functools.lru_cache(maxsize=None)
def library():
    """Compile lib/*.c into the library image: {"code", "data", "frames", "names", "values", "rel", "owner",
    "fstart", "flen", "dfirst", "dcount", "deps"}. Functions are numbered from 1 in code order."""
    lines = []
    for path in sorted(glob.glob(os.path.join(LIB_DIR, "*.c"))):
        with open(path, encoding="utf-8") as f:
            lines += _lines(f.read())
    importlib.reload(runtime)
    importlib.reload(cc)
    cc.lib_info.data = [0, 0, 1, 0]
    cc.source.data = lines
    try:
        cc.compile()
    except runtime.CompileError as e:
        raise RuntimeError(f"library: {e}") from None
    image = _result()
    code = image["code"]
    funcs = sorted((cc.global_value[s], cc.global_name(s)) for s in range(1, cc.nglobal + 1)
                   if cc.global_kind[s] == cc.G_FUNC and cc.global_value[s] != 0)
    starts = [a for a, _ in funcs]
    number = {name: i + 1 for i, (_, name) in enumerate(funcs)}
    owner = [0] * len(code)
    flen = []
    for i, a in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(code) + 1
        flen.append(end - a)
        for k in range(a, end):
            owner[k - 1] = i + 1
    rel = [0] * len(code)
    for k in range(1, cc.nfaddr + 1):
        rel[cc.faddr_at[k] - 1] = 1
    refs = {f: set() for f in range(1, len(funcs) + 1)}
    for k, (m, a, b, c) in enumerate(code):
        f = owner[k]
        if f and (cc.FORMAT[m] in TARGET_FORMATS or rel[k]) and owner[c - 1] != f:
            refs[f].add(owner[c - 1])
    dfirst, dcount, deps = [], [], []
    for f in range(1, len(funcs) + 1):
        seen, todo = {f}, [f]
        while todo:
            for g in refs[todo.pop()]:
                if g not in seen:
                    seen.add(g)
                    todo.append(g)
        dfirst.append(len(deps) + 1)
        dcount.append(len(seen))
        deps.extend(sorted(seen))
    names, values = "", []
    for s in range(1, cc.nglobal + 1):
        if cc.global_value[s] == 0:
            continue
        name = cc.global_name(s).rstrip()
        if cc.global_kind[s] == cc.G_FUNC:
            names += cc.name_key(name)
            values.append(-number[name])
        elif cc.global_kind[s] == cc.G_VAR:
            names += cc.name_key(name)
            values.append(cc.global_value[s])
    for m, a, b, c in code:
        if isinstance(c, float) and not math.isfinite(c):
            raise RuntimeError(f"library: {m} with an infinite immediate")
    image.update(names=names, values=values, rel=rel, owner=owner, fstart=starts, flen=flen, dfirst=dfirst,
                 dcount=dcount, deps=deps)
    return image


def install_library(image):
    """Load the library image into the compiler's lists, as the Entry project starts with them."""
    code = image["code"]
    cc.op.data = [opcodes.OPCODE[m] for m, *_ in code[:cc.STUB_LEN]]
    cc.fa.data = [a for _, a, _, _ in code[:cc.STUB_LEN]]
    cc.fb.data = [b for _, _, b, _ in code[:cc.STUB_LEN]]
    cc.fc.data = [c for _, _, _, c in code[:cc.STUB_LEN]]
    cc.frame.data = list(image["frames"][:cc.STUB_LEN])
    for name, value in lib_lists(image).items():
        getattr(cc, name).data = list(value)


def _chunks(name, values):
    n = cc.LIB_CHUNK
    if len(values) > 2 * n:
        raise RuntimeError(f"library code is longer than {2 * n} instructions")
    return {name: values[:n], name + "2": values[n:]}


def lib_lists(image):
    """The library lists of the compiler, by name."""
    code = image["code"]
    return {
        "lib_info": [len(code), len(image["data"]), 0, len(image["fstart"])],
        "lib_data": image["data"],
        "lib_names": [image["names"]],
        "lib_values": image["values"],
        **_chunks("lib_op", [opcodes.OPCODE[m] for m, *_ in code]),
        **_chunks("lib_fa", [a for _, a, _, _ in code]),
        **_chunks("lib_fb", [b for _, _, b, _ in code]),
        **_chunks("lib_fc", [c for _, _, _, c in code]),
        **_chunks("lib_frame", image["frames"]),
        **_chunks("lib_rel", image["rel"]),
        **_chunks("lib_owner", image["owner"]),
        "lib_fstart": image["fstart"],
        "lib_flen": image["flen"],
        "lib_dfirst": image["dfirst"],
        "lib_dcount": image["dcount"],
        "lib_deps": image["deps"],
    }


def compile_c(text):
    """Returns {"code": [(mnemonic, A, B, C)], "data": [...], "frames": [...], "error": message or None}."""
    image = library()
    importlib.reload(runtime)
    importlib.reload(cc)
    install_library(image)
    cc.source.data = _lines(text)
    error = None
    try:
        cc.compile()
    except runtime.CompileError as e:
        error = str(e)
    return dict(_result(), error=error)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--asm", action="store_true")
    ap.add_argument("--input", action="append", default=[])
    args = ap.parse_args()
    with open(args.source, encoding="utf-8") as f:
        result = compile_c(f.read())
    if result["error"]:
        print(result["error"])
        sys.exit(1)
    if args.asm:
        for i, (m, a, b, c) in enumerate(result["code"], 1):
            print(f"{i:4}  {m:6} {a}, {b}, {c}", file=sys.stderr)
    r = risa.run(result, inputs=args.input, strict=True)
    for line in r["out"]:
        print(line)
    print(f"--- exit {r['exit']}, {r['steps']} steps, {len(result['code'])} code words", file=sys.stderr)


if __name__ == "__main__":
    main()
