"""Generate ALU, comparison and branch tests for the Entry ISA.

Expected values come from C semantics (ctypes 32-bit integers, Fraction division),
independent of vm/vmref.py. Pairs that overflow (UB) or divide by zero are skipped.

    python3 tests/gen_alu.py [OUT_DIR]          # write alu_N.s and alu_N.expected (default build/alu)
    python3 tests/gen_alu.py [OUT_DIR] --check  # also run them on the reference VM and compare
"""
import ctypes
import os
import sys
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "vm"))
import asm  # noqa: E402
import vmref  # noqa: E402

I32 = lambda x: ctypes.c_int32(x).value   # noqa: E731
U32 = lambda x: ctypes.c_uint32(x).value  # noqa: E731
INT_MIN, INT_MAX = -2 ** 31, 2 ** 31 - 1

SIGNED = [0, 1, -1, 7, -7, 3, -3, INT_MAX, INT_MIN, 123456789, -987654321, 65536, 46341]
UNSIGNED = [0, 1, 7, 3, 2 ** 32 - 1, 2 ** 31, 2 ** 31 - 1, 3000000000, 65536, 123456789]
SHIFTS = [0, 1, 5, 16, 31]
CODE_LIMIT = 4700
PRINT_INT = """; print_int(x): a word (signed or unsigned) in decimal
print_int:
        BGEI r0, 0, pi_go
        LI   r3, 45         ; '-'
        SYS  PUTC, 1
pi_go:  MV   r2, r0
        CALL pi_dig, 0
        RET  r0
; pi_dig(n): the digits of |n|; DIV and REM truncate, so no negation of n is needed
pi_dig: DIVI r1, r0, 10
        REMI r2, r0, 10
        BEQI r1, 0, pd_last
        MV   r5, r1
        CALL pi_dig, 3
pd_last: BGEI r2, 0, pd_put
        MULI r2, r2, -1
pd_put: ADDI r4, r2, 48
        SYS  PUTC, 2
        RET  r0
"""


def in_int(x):
    return INT_MIN <= x <= INT_MAX


def trunc_div(a, b):
    return int(Fraction(a, b))  # int() truncates toward zero


def alu_cases():
    """name -> (left operands, right operands, expected(a, b) or None to skip)."""
    t = {}
    t["ADD"] = (SIGNED, SIGNED, lambda a, b: a + b if in_int(a + b) else None)
    t["SUB"] = (SIGNED, SIGNED, lambda a, b: a - b if in_int(a - b) else None)
    t["MUL"] = (SIGNED, SIGNED, lambda a, b: a * b if in_int(a * b) else None)
    t["DIV"] = (SIGNED, SIGNED, lambda a, b: None if b == 0 or not in_int(trunc_div(a, b)) else trunc_div(a, b))
    t["REM"] = (SIGNED, SIGNED, lambda a, b: None if b == 0 or not in_int(trunc_div(a, b)) else a - b * trunc_div(a, b))
    t["ADDU"] = (UNSIGNED, UNSIGNED, lambda a, b: U32(a + b))
    t["SUBU"] = (UNSIGNED, UNSIGNED, lambda a, b: U32(a - b))
    t["MULU"] = (UNSIGNED, UNSIGNED, lambda a, b: U32(a * b))
    t["DIV/u"] = (UNSIGNED, UNSIGNED, lambda a, b: None if b == 0 else a // b)
    t["REM/u"] = (UNSIGNED, UNSIGNED, lambda a, b: None if b == 0 else a % b)
    t["AND"] = (SIGNED, SIGNED, lambda a, b: I32(U32(a) & U32(b)))
    t["OR"] = (SIGNED, SIGNED, lambda a, b: I32(U32(a) | U32(b)))
    t["XOR"] = (SIGNED, SIGNED, lambda a, b: I32(U32(a) ^ U32(b)))
    t["ANDU"] = (UNSIGNED, UNSIGNED, lambda a, b: a & b)
    t["ORU"] = (UNSIGNED, UNSIGNED, lambda a, b: a | b)
    t["XORU"] = (UNSIGNED, UNSIGNED, lambda a, b: a ^ b)
    t["SLL"] = (SIGNED, SHIFTS, lambda a, k: I32(U32(a) << k))
    t["SLLU"] = (UNSIGNED, SHIFTS, lambda a, k: U32(a << k))
    t["SR"] = (SIGNED, SHIFTS, lambda a, k: a >> k)      # int: arithmetic shift
    t["SR/u"] = (UNSIGNED, SHIFTS, lambda a, k: a >> k)  # unsigned: logical shift
    for name, f in [("SEQ", lambda a, b: a == b), ("SNE", lambda a, b: a != b),
                    ("SLT", lambda a, b: a < b), ("SLE", lambda a, b: a <= b),
                    ("SGT", lambda a, b: a > b), ("SGE", lambda a, b: a >= b)]:
        t[name] = (SIGNED, SIGNED, lambda a, b, f=f: int(f(a, b)))
        t[name + "/u"] = (UNSIGNED, UNSIGNED, lambda a, b, f=f: int(f(a, b)))
    return t


BRANCHES = [("EQ", lambda a, b: a == b), ("NE", lambda a, b: a != b), ("LT", lambda a, b: a < b),
            ("LE", lambda a, b: a <= b), ("GT", lambda a, b: a > b), ("GE", lambda a, b: a >= b)]


def units():
    """Yield (assembly lines, expected output line); each unit prints one line."""
    for key, (xs, ys, f) in alu_cases().items():
        op = key.split("/")[0]
        for form in ("R", "I"):
            code, values = [], []
            for a in xs:
                for b in ys:
                    want = f(a, b)
                    if want is None:
                        continue
                    if form == "R":
                        code += [f"LI r1, {a}", f"LI r2, {b}", f"{op} r4, r1, r2"]
                    else:
                        code += [f"LI r1, {a}", f"{op}I r4, r1, {b}"]
                    code += ["CALL print_int, 2", "LI r4, 32", "SYS PUTC, 2"]
                    values.append(str(want))
            code += ["LI r4, 10", "SYS PUTC, 2"]
            yield code, " ".join(values)
    label = 0
    for cond, f in BRANCHES:
        for form in ("R", "I"):
            code, digits = [], []
            for a in SIGNED[:9]:
                for b in SIGNED[:9]:
                    label += 1
                    code.append(f"LI r1, {a}")
                    if form == "R":
                        code += [f"LI r2, {b}", f"B{cond} r1, r2, T{label}"]
                    else:
                        code += [f"B{cond}I r1, {b}, T{label}"]
                    code += ["LI r4, 0", f"J E{label}", f"T{label}: LI r4, 1", f"E{label}: CALL print_int, 2"]
                    digits.append(str(int(f(a, b))))
            code += ["LI r4, 10", "SYS PUTC, 2"]
            yield code, "".join(digits)


def split_programs():
    programs, current, size = [], [], 0
    for code, expected in units():
        n = sum(1 for line in code if not line.endswith(":"))
        if current and size + n > CODE_LIMIT:
            programs.append(current)
            current, size = [], 0
        current.append((code, expected))
        size += n
    programs.append(current)
    return programs


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out_dir = args[0] if args else os.path.join(ROOT, "build", "alu")
    os.makedirs(out_dir, exist_ok=True)
    for old in os.listdir(out_dir):
        if old.startswith("alu_"):
            os.remove(os.path.join(out_dir, old))

    failed = 0
    programs = split_programs()
    for i, program in enumerate(programs, 1):
        source = (".text\nmain:\n" + "\n".join(line for code, _ in program for line in code) + "\nLI r0, 0\nRET r0\n"
                  + PRINT_INT)
        expected = [exp for _, exp in program]
        base = os.path.join(out_dir, f"alu_{i}")
        with open(base + ".s", "w") as f:
            f.write(source)
        with open(base + ".expected", "w") as f:
            f.write("\n".join(expected) + "\n")
        if "--check" in sys.argv:
            got = [line.rstrip() for line in vmref.run(asm.assemble(source), strict=True)["out"]]
            if got != expected:
                failed += 1
                line = next(j for j, (g, w) in enumerate(zip(got + [""] * len(expected), expected)) if g != w)
                print(f"FAIL alu_{i}, line {line}:\n  got  {got[line][:150] if line < len(got) else ''}\n"
                      f"  want {expected[line][:150]}")
    if "--check" in sys.argv:
        print(f"reference VM: {len(programs) - failed}/{len(programs)} ALU programs match")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
