"""Reference VM for the Entry ISA (isa.md): runs a program image from the compiler or the assembler in Python."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("entry", "vm", "compiler", "ide")]
import entryfloat  # noqa: E402
from isa import ALU, COND, FLOAT_OPS, FORMAT, SYSCALLS, ASCII, TRAPS, trap_message, u, s  # noqa: E402,F401


class VMError(Exception):
    pass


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
            elif name == "SBRK":
                n = R(arg)
                if n < 0 or hp - n <= bp + A + 2:
                    setR(arg, 0)
                else:
                    hp -= n
                    setR(arg, hp)
        else:
            raise VMError(f"unimplemented instruction {mnem}")
        pc = nxt


