"""Entry ISA (isa.md): instruction table, assembler and reference VM.

Opcode numbers are not defined here. The assembler produces a mnemonic-level
list of (OP, A, B, C) tuples; numeric opcodes are chosen by the VM build.

    python3 tools/risa.py tests/fib.s          # run; print output, step count, profile
    python3 tools/risa.py tests/fib.s --strict # also trap undefined behavior
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entryfloat  # noqa: E402

# ---------------------------------------------------------------------------
# Instruction table

M32 = 2 ** 32


def u(x):
    return x % M32


def s(x):
    return (x + 2 ** 31) % M32 - 2 ** 31


def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


# name -> (function, whether a result outside the int range is UB)
ALU = {
    "ADD": (lambda a, b: a + b, True),
    "SUB": (lambda a, b: a - b, True),
    "MUL": (lambda a, b: a * b, True),
    "DIV": (_tdiv, False),
    "REM": (lambda a, b: a - b * _tdiv(a, b), False),
    "ADDU": (lambda a, b: u(a + b), False),
    "SUBU": (lambda a, b: u(a - b), False),
    "MULU": (lambda a, b: u(a * b), False),
    "AND": (lambda a, b: s(u(a) & u(b)), False),
    "ANDU": (lambda a, b: u(a) & u(b), False),
    "OR": (lambda a, b: s(u(a) | u(b)), False),
    "ORU": (lambda a, b: u(a) | u(b), False),
    "XOR": (lambda a, b: s(u(a) ^ u(b)), False),
    "XORU": (lambda a, b: u(a) ^ u(b), False),
    "SLL": (lambda a, b: s(u(a) << (b % 32)), False),
    "SLLU": (lambda a, b: u(u(a) << (b % 32)), False),
    "SR": (lambda a, b: a // (2 ** (b % 32)), False),
    "SEQ": (lambda a, b: int(a == b), False),
    "SNE": (lambda a, b: int(a != b), False),
    "SLT": (lambda a, b: int(a < b), False),
    "SLE": (lambda a, b: int(a <= b), False),
    "SGT": (lambda a, b: int(a > b), False),
    "SGE": (lambda a, b: int(a >= b), False),
}
COND = {
    "EQ": lambda a, b: a == b, "NE": lambda a, b: a != b,
    "LT": lambda a, b: a < b, "LE": lambda a, b: a <= b,
    "GT": lambda a, b: a > b, "GE": lambda a, b: a >= b,
}
SYSCALLS = ["EXIT", "PUTC", "GETC", "PUTI", "MALLOC", "FREE"]

# mnemonic -> format
FORMAT = {}
for _n in ALU:
    FORMAT[_n] = "R"
    FORMAT[_n + "I"] = "I"
for _c in COND:
    FORMAT["B" + _c] = "BR"
    FORMAT["B" + _c + "I"] = "BI"
FLOAT_OPS = {"FADD": entryfloat.fadd, "FSUB": entryfloat.fsub, "FMUL": entryfloat.fmul, "FDIV": entryfloat.fdiv}
FORMAT.update({m: "R" for m in FLOAT_OPS})
FORMAT.update({
    "MV": "R2", "FTOI": "R2",
    "SEXT": "R2", "LI": "LI", "LEA": "LI",
    "LW": "MEM", "SW": "MEM", "LWG": "ABS", "SWG": "ABS",
    "J": "J", "CALL": "CALL", "CALLR": "CALLR", "RET": "RET", "SYS": "SYS",
})
MNEMONICS = sorted(FORMAT)

# ---------------------------------------------------------------------------
# Assembler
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


# ---------------------------------------------------------------------------
# Reference VM

ASCII = "".join(chr(c) for c in range(32, 127))


class VMError(Exception):
    pass


TRAPS = {
    "memory": "runtime error: memory access out of range: ",
    "stack": "runtime error: stack overflow",
    "call": "runtime error: bad function address: ",
    "division": "runtime error: division by zero",
}


def trap_message(kind, value=None):
    return TRAPS[kind] + ("" if value is None else str(value))


def run(prog, mem_size=5000, max_steps=10 ** 8, inputs=(), strict=False, echo=False):
    """Returns {"out": [lines], "exit": code, "steps": executed instructions, "profile": {mnemonic: count},
    "trap": None or the kind of trap that ended the program}. A trap ends the program with exit code -1.
    inputs are the input lines; with echo, each line read also goes to the output, as the IDE shows it."""
    code, data = prog["code"], prog["data"]
    frames = prog.get("frames") or [0] * len(code)
    N = mem_size
    M = [None] + [0] * N
    G = len(data)
    if G >= N:
        raise VMError("data does not fit in memory")
    M[1:G + 1] = data
    pc, bp, hp = 1, G + 1, N + 1
    line, out, inbuf, inputs = "", [], "", list(inputs)
    profile, steps = {}, 0

    def addr_ok(i):
        if not (isinstance(i, int) and 1 <= i <= N):
            raise VMError(f"pc={pc}: memory access out of range: {i}")
        return i

    def R(k):
        return M[addr_ok(bp + k)]

    def setR(k, x):
        M[addr_ok(bp + k)] = x

    def trap(kind, value=None):
        return {"out": out + ([line] if line else []) + [trap_message(kind, value)], "exit": -1,
                "steps": steps, "profile": profile, "trap": kind}

    def in_memory(a):
        return isinstance(a, int) and 1 <= a <= N

    def check_int(x, what):
        if strict and not (-2 ** 31 <= x < 2 ** 31):
            raise VMError(f"pc={pc}: {what} result out of int range (UB): {x}")
        return x

    while True:
        steps += 1
        if steps > max_steps:
            raise VMError("step limit exceeded")
        if not 1 <= pc <= len(code):
            raise VMError(f"jump outside code: {pc}")
        mnem, A, B, C = code[pc - 1]
        profile[mnem] = profile.get(mnem, 0) + 1
        f = FORMAT[mnem]
        nxt = pc + 1
        if mnem in FLOAT_OPS:
            setR(A, FLOAT_OPS[mnem](R(B), R(C)))
        elif mnem == "MV":
            setR(A, R(B))
        elif mnem == "FTOI":
            setR(A, entryfloat.ftoi(R(B)))
        elif f in ("R", "I"):
            base = mnem[:-1] if f == "I" else mnem
            fn, signed = ALU[base]
            x, y = R(B), (R(C) if f == "R" else C)
            if base in ("DIV", "REM") and y == 0:
                return trap("division")
            if strict and base in ("DIV", "REM") and x == -2 ** 31 and y == -1:
                raise VMError(f"pc={pc}: INT_MIN / -1 (UB)")
            r = fn(x, y)
            setR(A, check_int(r, mnem) if signed else r)
        elif mnem == "SEXT": setR(A, s(R(B)))
        elif mnem == "LI": setR(A, C)
        elif mnem == "LEA": setR(A, bp + C)
        elif mnem in ("LW", "SW"):
            a = R(B) + C
            if not in_memory(a):
                return trap("memory", a)
            if mnem == "LW":
                setR(A, M[a])
            else:
                M[a] = R(A)
        elif mnem == "LWG": setR(A, M[addr_ok(C)])
        elif mnem == "SWG": M[addr_ok(C)] = R(A)
        elif f == "BR":
            if COND[mnem[1:]](R(A), R(B)): nxt = C
        elif f == "BI":
            if COND[mnem[1:-1]](R(A), B): nxt = C
        elif mnem == "J": nxt = C
        elif mnem in ("CALL", "CALLR"):
            target = C if mnem == "CALL" else R(B)
            if not (isinstance(target, int) and 1 <= target <= len(code)):
                return trap("call", target)
            if bp + A + 2 + frames[target - 1] > hp:
                return trap("stack")
            M[addr_ok(bp + A)] = pc + 1
            M[addr_ok(bp + A + 1)] = bp
            bp = bp + A + 2
            nxt = target
        elif mnem == "RET":
            v, b = R(A), bp
            nxt, bp = M[addr_ok(b - 2)], M[addr_ok(b - 1)]
            M[b] = v
        elif mnem == "SYS":
            name = SYSCALLS[C]
            arg = A + 2  # argument / return value register
            if name == "EXIT":
                if line:
                    out.append(line)
                return {"out": out, "exit": R(arg), "steps": steps, "profile": profile, "trap": None}
            elif name == "PUTC":
                c = R(arg)
                if c == 10:
                    out.append(line)
                    line = ""
                elif 32 <= c <= 126:
                    line += chr(c)
            elif name == "GETC":
                if inbuf == "" and inputs:
                    inbuf = inputs.pop(0) + "\n"
                    if echo:
                        out.append(line + inbuf[:-1])
                        line = ""
                if inbuf == "":
                    setR(arg, -1)
                else:
                    c, inbuf = inbuf[0], inbuf[1:]
                    setR(arg, 10 if c == "\n" else (ASCII.index(c) + 32 if c in ASCII else 63))
            elif name == "PUTI":
                line += str(R(arg))
            elif name == "MALLOC":
                n = R(arg)
                if n < 0 or hp - n <= bp + A + 2:
                    setR(arg, 0)
                else:
                    hp -= n
                    setR(arg, hp)
            elif name == "FREE":
                pass
        else:
            raise VMError(f"unimplemented instruction {mnem}")
        pc = nxt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("asm")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--mem", type=int, default=5000)
    ap.add_argument("--input", action="append", default=[])
    args = ap.parse_args()
    with open(args.asm, encoding="utf-8") as f:
        prog = assemble(f.read())
    r = run(prog, args.mem, inputs=args.input, strict=args.strict)
    for line in r["out"]:
        print(line)
    print(f"--- exit {r['exit']}, {r['steps']} steps, {len(prog['code'])} code words", file=sys.stderr)
    top = sorted(r["profile"].items(), key=lambda kv: -kv[1])[:12]
    print("--- profile: " + ", ".join(f"{k} {v}" for k, v in top), file=sys.stderr)


if __name__ == "__main__":
    main()
