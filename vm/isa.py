"""Entry ISA (isa.md): instructions, operand formats, system calls and traps. The assembler, the reference VM,
the VM blocks and the compiler all take the instruction set from here; opcode numbers are chosen by opcodes.py."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("entry", "vm", "compiler", "ide")]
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
SYSCALLS = ["EXIT", "PUTC", "GETC", "SBRK"]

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

ASCII = "".join(chr(c) for c in range(32, 127))

TRAPS = {
    "memory": "runtime error: memory access out of range: ",
    "stack": "runtime error: stack overflow",
    "call": "runtime error: bad function address: ",
    "division": "runtime error: division by zero",
}


def trap_message(kind, value=None):
    return TRAPS[kind] + ("" if value is None else str(value))
