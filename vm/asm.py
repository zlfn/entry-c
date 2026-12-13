"""Assembler for the Entry ISA (isa.md): source text to a program image, the format the compiler produces.

    python3 vm/asm.py prog.s            # assemble and run on the reference VM; print output, steps, profile
    python3 vm/asm.py prog.s --strict   # also trap undefined behavior
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("entry", "vm", "compiler", "ide")]
from isa import FORMAT, SYSCALLS  # noqa: E402
import vmref  # noqa: E402


# Source format:
#
#   .data
#   msg:  .str "Hi\n"        ; one word per character, plus a trailing 0
#   tbl:  .word 1, -2, msg   ; integers or labels
#   buf:  .zero 10
#   .text
#   main: LI r1, msg
#         MV r2, r1
#         CALL f, 3
#         SYS PUTC, 3
#
# Registers are rK; immediates are integers, 'c' or labels.
# Code words 1-2 hold the startup stub.


class AsmError(Exception):
    pass


def _strip_comment(line):
    out, q = [], None
    for c in line:
        if q:
            out.append(c)
            if c == q:
                q = None
            continue
        if c in "\"'":
            q = c
        if c == ";":
            break
        out.append(c)
    return "".join(out).strip()


def _split_operands(rest):
    parts, cur, q = [], [], None
    for c in rest:
        if q:
            cur.append(c)
            if c == q:
                q = None
        elif c in "\"'":
            q = c
            cur.append(c)
        elif c == ",":
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
    if cur or parts:
        parts.append("".join(cur).strip())
    return parts


def _parse_str(tok):
    if not (len(tok) >= 2 and tok[0] == tok[-1] == '"'):
        raise AsmError(f"not a string literal: {tok}")
    body, out, i = tok[1:-1], [], 0
    while i < len(body):
        c = body[i]
        if c == "\\":
            i += 1
            c = {"n": "\n", "t": "\t", "0": "\0", "\\": "\\", '"': '"', "'": "'"}[body[i]]
        out.append(ord(c))
        i += 1
    return out


def assemble(src):
    """Returns {"code": [(mnem, A, B, C), ...], "data": [...], "frames": [...], "labels": {...}}."""
    code = [("CALL", "main", "0"), ("SYS", "EXIT", "0")]
    frame_at = {}
    lines = [None, None]  # source line numbers, for error messages
    data, labels, section = [], {}, "text"
    for lineno, raw in enumerate(src.splitlines(), 1):
        line = _strip_comment(raw)
        while True:
            m = re.match(r"^([A-Za-z_.$][\w.$]*):\s*(.*)$", line)
            if not m:
                break
            name, line = m.group(1), m.group(2)
            if name in labels:
                raise AsmError(f"{lineno}: duplicate label {name}")
            labels[name] = ("code", len(code) + 1) if section == "text" else ("data", len(data) + 1)
        if not line:
            continue
        if line in (".data", ".text"):
            section = line[1:]
            continue
        parts = line.split(None, 1)
        mnem, rest = parts[0], (parts[1] if len(parts) > 1 else "")
        ops = _split_operands(rest)
        if mnem == ".str":
            data.extend(_parse_str(rest.strip()) + [0])
        elif mnem == ".word":
            data.extend(("ref", x, lineno) for x in ops)
        elif mnem == ".zero":
            data.extend([0] * int(rest))
        elif mnem == ".frame":
            frame_at[len(code) + 1] = int(rest)
        else:
            mnem = mnem.upper()
            if mnem not in FORMAT:
                raise AsmError(f"{lineno}: unknown instruction {mnem}")
            code.append((mnem, *ops))
            lines.append(lineno)

    def value(tok, lineno, kind=None):
        tok = tok.strip()
        if re.match(r"^-?\d+$", tok):
            return int(tok)
        if re.match(r"^'(\\.|.)'$", tok):
            return _parse_str('"' + tok[1:-1] + '"')[0]
        if kind == "sys" and tok in SYSCALLS:
            return SYSCALLS.index(tok)
        if tok in labels:
            return labels[tok][1]
        raise AsmError(f"{lineno}: unknown value {tok}")

    def reg(tok, lineno):
        m = re.match(r"^r(\d+)$", tok.strip())
        if not m:
            raise AsmError(f"{lineno}: not a register: {tok}")
        return int(m.group(1))

    out = []
    for (mnem, *ops), lineno in zip(code, lines):
        f = FORMAT[mnem]
        want = {"R": 3, "I": 3, "R2": 2, "LI": 2, "MEM": 3, "ABS": 2, "BR": 3, "BI": 3,
                "J": 1, "CALL": 2, "CALLR": 2, "RET": 1, "SYS": 2}[f]
        if len(ops) != want:
            raise AsmError(f"{lineno}: {mnem} takes {want} operand(s)")
        R = lambda i: reg(ops[i], lineno)  # noqa: E731
        V = lambda i, kind=None: value(ops[i], lineno, kind)  # noqa: E731
        if f == "R": a, b, c = R(0), R(1), R(2)
        elif f == "I": a, b, c = R(0), R(1), V(2)
        elif f == "R2": a, b, c = R(0), R(1), 0
        elif f == "LI": a, b, c = R(0), 0, V(1)
        elif f == "MEM": a, b, c = R(0), R(1), V(2)
        elif f == "ABS": a, b, c = R(0), 0, V(1)
        elif f == "BR": a, b, c = R(0), R(1), V(2)
        elif f == "BI": a, b, c = R(0), V(1), V(2)
        elif f == "J": a, b, c = 0, 0, V(0)
        elif f == "CALL": a, b, c = V(1), 0, V(0)
        elif f == "CALLR": a, b, c = V(1), R(0), 0
        elif f == "RET": a, b, c = R(0), 0, 0
        elif f == "SYS": a, b, c = V(1), 0, V(0, "sys")
        out.append((mnem, a, b, c))
    if "main" not in labels or labels["main"][0] != "code":
        raise AsmError("no main function")
    data = [value(d[1], d[2]) if isinstance(d, tuple) else d for d in data]
    frames = [frame_at.get(i, 0) for i in range(1, len(out) + 1)]
    return {"code": out, "data": data, "frames": frames, "labels": labels}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("asm")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--mem", type=int, default=5000)
    ap.add_argument("--input", action="append", default=[])
    args = ap.parse_args()
    with open(args.asm, encoding="utf-8") as f:
        prog = assemble(f.read())
    r = vmref.run(prog, args.mem, inputs=args.input, strict=args.strict)
    for line in r["out"]:
        print(line)
    print(f"--- exit {r['exit']}, {r['steps']} steps, {len(prog['code'])} code words", file=sys.stderr)
    top = sorted(r["profile"].items(), key=lambda kv: -kv[1])[:12]
    print("--- profile: " + ", ".join(f"{k} {v}" for k, v in top), file=sys.stderr)


if __name__ == "__main__":
    main()
