"""Entry blocks that run the Entry ISA (isa.md): the VM part of the entry-c project. See vm.md."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import entryfloat  # noqa: E402
import opcodes  # noqa: E402
import risa  # noqa: E402
from entgen import *  # noqa: E402,F401,F403

MEM_SIZE = 5000
TWO31, TWO32 = 2 ** 31, 2 ** 32
ASCII = risa.ASCII  # characters for codes 32..126

# slots of the state list `vm`
PC, BP, HP, T1, T2, T3, ARGP, RUNNING, EXIT_CODE, DATA_END, TRAP = range(1, 12)
VM_SLOTS = 11
TRAP_KINDS = ["memory", "stack", "call", "division"]  # vm[TRAP] holds index + 1, 0 without a trap
CHUNK = 16                # steps per chunk() call
STEPS_PER_FRAME = 4096    # power of two, a multiple of CHUNK
# slots of the I/O list `io`
LINE, INBUF, CH, CH_INDEX, EOF, TYPED = 1, 2, 3, 4, 5, 6
# vm[RUNNING]: 0 stopped, 1 running, 2 waiting for input



# ---------------------------------------------------------------------------
# State access


def vm(slot):
    return item("vm", slot)


def set_vm(slot, value):
    return setitem("vm", slot, value)


def io(slot):
    return item("io", slot)


def set_io(slot, value):
    return setitem("io", slot, value)


hp = vm(HP)


class Regs:
    """Value blocks for the current instruction: pc and bp, its fields, and its registers;
    mem_size is the length of `mem`."""

    def __init__(self, pc, bp, mem_size):
        self.pc, self.bp, self.mem_size = pc, bp, mem_size
        self.fa, self.fb, self.fc = item("fa", pc), item("fb", pc), item("fc", pc)
        self.next = set_vm(PC, add(pc, 1))

    def reg(self, k):
        """Register rK = mem[bp + K]."""
        return item("mem", add(self.bp, k))

    def set_reg(self, k, value):
        return setitem("mem", add(self.bp, k), value)


# ---------------------------------------------------------------------------
# Value expressions


def to_signed(x):
    """Reinterpret a 32-bit pattern as a two's complement signed value."""
    return sub(mod(add(x, TWO31), TWO32), TWO31)


def to_unsigned(x):
    return mod(x, TWO32)


def as_number(cond):
    """Condition -> 1/0 ('TRUE' has 4 letters, 'FALSE' has 5)."""
    return sub(5, strlen(boolval(cond)))


def pow2(k):
    """2^(k mod 32)."""
    return item("pow2", add(mod(k, 32), 1))


def and_bits(x, y, chunks=6):
    """x, y in [0, 64^chunks): look up the 6-bit chunks in and_table and sum them."""
    total = None
    for i in range(chunks):
        p = 64 ** i
        cx = mod(x if p == 1 else quot(x, p), 64)
        cy = mod(y if p == 1 else quot(y, p), 64)
        term = item("and_table", add(add(mul(cx, 64), cy), 1))
        if p != 1:
            term = mul(term, p)
        total = term if total is None else add(total, term)
    return total


COMPARE = {"EQ": "=", "NE": "!=", "LT": "<", "LE": "<=", "GT": ">", "GE": ">="}


def alu(op, a, b):
    """(setup statements, result expression) for an ALU op; a, b are operand expressions."""
    if op == "ADD": return [], add(a, b)
    if op == "SUB": return [], sub(a, b)
    if op == "MUL": return [], mul(a, b)
    if op == "ADDU": return [], to_unsigned(add(a, b))
    if op == "SUBU": return [], to_unsigned(sub(a, b))
    if op == "SLL": return [], to_signed(mul(a, pow2(b)))
    if op == "SLLU": return [], to_unsigned(mul(a, pow2(b)))
    if op == "SR": return [], quot(a, pow2(b))
    if op[0] == "S" and op[1:] in COMPARE:
        return [], as_number(cmp(a, COMPARE[op[1:]], b))
    setup = [set_vm(T1, a), set_vm(T2, b)]
    x, y = vm(T1), vm(T2)
    if op in ("DIV", "REM"):
        fix = as_number(and_(cmp(mod(x, y), "!=", 0), cmp(mul(x, y), "<", 0)))
        if op == "DIV": return setup, add(quot(x, y), fix)
        return setup, sub(mod(x, y), mul(y, fix))
    if op == "MULU":
        # x*y = lo*y + ((hi*y) mod 65536) * 65536  (mod 2^32), where x = lo + hi*65536
        setup += [set_vm(T1, to_unsigned(x)), set_vm(T2, to_unsigned(y))]
        lo, hi = mod(x, 65536), quot(x, 65536)
        return setup, to_unsigned(add(mul(lo, y), mul(mod(mul(hi, y), 65536), 65536)))
    base, unsigned = (op[:-1], True) if op.endswith("U") else (op, False)
    if base in ("AND", "OR", "XOR"):
        # x & y needs only as many 6-bit chunks as the smaller operand has
        setup += [set_vm(T1, to_unsigned(x)), set_vm(T2, to_unsigned(y)),
                  if_else(or_(cmp(x, "<", 64), cmp(y, "<", 64)), [set_vm(T3, and_bits(x, y, 1))], [
                      if_else(or_(cmp(x, "<", 4096), cmp(y, "<", 4096)), [set_vm(T3, and_bits(x, y, 2))],
                              [set_vm(T3, and_bits(x, y))])])]
        both = vm(T3)
        bits = {"AND": both,
                "OR": sub(add(x, y), both),
                "XOR": sub(add(x, y), mul(2, both))}[base]
        return setup, (bits if unsigned else to_signed(bits))
    raise KeyError(op)


# ---------------------------------------------------------------------------
# Instruction bodies


def in_memory(a, mem_size):
    return and_(cmp(a, ">", 0), cmp(a, "<=", mem_size))


def trap(funcs, kind, value=""):
    return funcs["trap"].call(TRAP_KINDS.index(kind) + 1, value)


def call(funcs, target, r):
    """CALL to target: a stack overflow trap when the callee's frame would reach the heap."""
    return [if_else(cmp(add(add(add(r.bp, r.fa), 2), item("frame", target)), ">", hp), [trap(funcs, "stack")], [
        setitem("mem", add(r.bp, r.fa), add(r.pc, 1)),
        setitem("mem", add(add(r.bp, r.fa), 1), r.bp),
        set_vm(BP, add(add(r.bp, r.fa), 2)),
        set_vm(PC, target),
    ])]


def body(mnem, funcs, r):
    f = risa.FORMAT[mnem]
    if mnem == "MV": return [r.set_reg(r.fa, r.reg(r.fb)), r.next]
    if mnem == "FADD": return [r.set_reg(r.fa, add(r.reg(r.fb), r.reg(r.fc))), r.next]
    if mnem == "FSUB": return [r.set_reg(r.fa, sub(r.reg(r.fb), r.reg(r.fc))), r.next]
    if mnem == "FMUL": return [r.set_reg(r.fa, mul(r.reg(r.fb), r.reg(r.fc))), r.next]
    if mnem == "FDIV":
        temps = [(vm(T), lambda v, T=T: set_vm(T, v)) for T in (T1, T2, T3)]
        return entryfloat.fdiv_blocks(r.reg(r.fb), r.reg(r.fc), *temps, lambda v: r.set_reg(r.fa, v)) + [r.next]
    if mnem == "FTOI": return [set_vm(T1, r.reg(r.fb)), r.set_reg(r.fa, entryfloat.ftoi_block(vm(T1))), r.next]
    if f in ("R", "I"):
        op = mnem[:-1] if f == "I" else mnem
        setup, value = alu(op, r.reg(r.fb), r.reg(r.fc) if f == "R" else r.fc)
        if op in ("DIV", "REM"):
            return setup + [if_else(cmp(vm(T2), "=", 0), [trap(funcs, "division")], [r.set_reg(r.fa, value), r.next])]
        return setup + [r.set_reg(r.fa, value), r.next]
    if mnem == "SEXT": return [r.set_reg(r.fa, to_signed(r.reg(r.fb))), r.next]
    if mnem == "LI": return [r.set_reg(r.fa, r.fc), r.next]
    if mnem == "LEA": return [r.set_reg(r.fa, add(r.bp, r.fc)), r.next]
    if mnem in ("LW", "SW"):
        a = vm(T1)
        access = [r.set_reg(r.fa, item("mem", a))] if mnem == "LW" else [setitem("mem", a, r.reg(r.fa))]
        return [set_vm(T1, add(r.reg(r.fb), r.fc)), if_else(in_memory(a, r.mem_size), access + [r.next], [trap(funcs, "memory", a)])]
    if mnem == "LWG": return [r.set_reg(r.fa, item("mem", r.fc)), r.next]
    if mnem == "SWG": return [setitem("mem", r.fc, r.reg(r.fa)), r.next]
    if mnem == "J": return [set_vm(PC, r.fc)]
    if f in ("BR", "BI"):
        cond = mnem[1:3]
        rhs = r.reg(r.fb) if f == "BR" else r.fb
        return [if_else(cmp(r.reg(r.fa), COMPARE[cond], rhs), [set_vm(PC, r.fc)], [r.next])]
    if mnem == "CALL":
        return call(funcs, r.fc, r)
    if mnem == "CALLR":
        target = vm(T1)
        in_code = and_(cmp(target, ">", 0), cmp(target, "<", add(list_len("op"), 1)))
        return [set_vm(T1, r.reg(r.fb)), if_else(in_code, call(funcs, target, r), [trap(funcs, "call", target)])]
    if mnem == "RET":
        return [
            setitem("mem", r.bp, r.reg(r.fa)),
            set_vm(PC, item("mem", sub(r.bp, 2))),
            set_vm(BP, item("mem", sub(r.bp, 1))),
        ]
    if mnem == "SYS":
        # address of the argument / result slot = bp + k + 2
        return [set_vm(ARGP, add(add(r.bp, r.fa), 2))] + dispatch_by_field(
            r.fc, risa.SYSCALLS, lambda name: syscall(name, funcs, r))
    raise KeyError(mnem)


def syscall(name, funcs, r):
    arg = item("mem", vm(ARGP))
    if name == "EXIT": return [set_vm(EXIT_CODE, arg), set_vm(RUNNING, 0)]
    if name == "PUTC": return [funcs["put_char"].call(arg), r.next]
    if name == "GETC":
        return [if_else(and_(cmp(strlen(io(INBUF)), "=", 0), cmp(io(EOF), "=", 0)), [set_vm(RUNNING, 2)],
                        [funcs["get_char"].call(vm(ARGP)), r.next])]
    if name == "PUTI": return [funcs["put_int"].call(arg), r.next]
    if name == "MALLOC": return [funcs["malloc"].call(vm(ARGP)), r.next]
    if name == "FREE": return [r.next]
    raise KeyError(name)


# ---------------------------------------------------------------------------
# Dispatch


def first_code(t, numbering):
    while t[0] != "leaf":
        t = t[1]
    return numbering[t[1]]


def dispatch_tree(tree, numbering, funcs, op, r):
    """Huffman tree -> nested 'if op < k / else' blocks (opcodes are in-order leaf numbers)."""
    if tree[0] == "leaf":
        return body(tree[1], funcs, r)
    return [if_else(cmp(op, "<", first_code(tree[2], numbering)),
                    dispatch_tree(tree[1], numbering, funcs, op, r),
                    dispatch_tree(tree[2], numbering, funcs, op, r))]


def dispatch_by_field(field, names, body_fn, lo=0, hi=None):
    """Balanced binary dispatch on field values 0..len-1."""
    hi = len(names) if hi is None else hi
    if hi - lo == 1:
        return body_fn(names[lo])
    mid = (lo + hi) // 2
    return [if_else(cmp(field, "<", mid),
                    dispatch_by_field(field, names, body_fn, lo, mid),
                    dispatch_by_field(field, names, body_fn, mid, hi))]


# ---------------------------------------------------------------------------
# Entry functions (cold paths)


def define_functions(p):
    funcs = {}

    f = funcs["reset_vm"] = p.define_function("reset_vm")
    f.body = [
        set_vm(PC, 1),
        set_vm(BP, add(vm(DATA_END), 1)),
        set_vm(HP, add(list_len("mem"), 1)),
        set_vm(RUNNING, 1),
        set_vm(EXIT_CODE, 0),
        set_vm(TRAP, 0),
        set_io(LINE, ""),
        set_io(INBUF, ""),
        set_io(EOF, 0),
        set_io(TYPED, ""),
    ]

    f = funcs["flush_line"] = p.define_function("flush_line")
    f.body = [if_(cmp(strlen(io(LINE)), ">", 0), [append("output", io(LINE)), set_io(LINE, "")])]

    f = funcs["put_char"] = p.define_function("put_char", ["c"])
    c = f.arg("c")
    f.body = [if_else(cmp(c, "=", 10),
                      [append("output", io(LINE)), set_io(LINE, "")],
                      [if_(and_(cmp(c, ">=", 32), cmp(c, "<=", 126)),
                           [set_io(LINE, concat(io(LINE), char_at(ASCII, sub(c, 31))))])])]

    # trap(kind, value): end the program with an error message (kind: index in TRAP_KINDS + 1)
    f = funcs["trap"] = p.define_function("trap", ["kind", "value"])
    kind, value = f.arg("kind"), f.arg("value")
    f.body = [if_(cmp(vm(RUNNING), "=", 1), [
        funcs["flush_line"].call(),
        append("output", concat(item("trap_text", kind), value)),
        set_vm(TRAP, kind),
        set_vm(EXIT_CODE, -1),
        set_vm(RUNNING, 0),
    ])]

    f = funcs["put_int"] = p.define_function("put_int", ["x"])
    f.body = [set_io(LINE, concat(io(LINE), f.arg("x")))]

    # get_char(addr): mem[addr] = next input character, or -1 when the input has ended.
    f = funcs["get_char"] = p.define_function("get_char", ["addr"])
    addr = f.arg("addr")
    buf = io(INBUF)
    f.body = [
        if_else(cmp(strlen(buf), "=", 0),
                [setitem("mem", addr, -1)],
                [set_io(CH, char_at(buf, 1)),
                 # ASCII -> its code, newline -> 10, anything else -> '?' (63)
                 set_io(CH_INDEX, index_of(ASCII, io(CH))),
                 setitem("mem", addr, add(add(io(CH_INDEX), 31),
                                          mul(as_number(cmp(io(CH_INDEX), "=", 0)),
                                              sub(32, mul(53, index_of("\n", io(CH))))))),
                 if_else(cmp(strlen(buf), "=", 1),
                         [set_io(INBUF, "")],
                         [set_io(INBUF, substr(buf, 2, strlen(buf)))])]),
    ]

    # malloc(addr): carve n = mem[addr] words off the heap top and store the address in mem[addr].
    f = funcs["malloc"] = p.define_function("malloc", ["addr"])
    addr = f.arg("addr")
    n = item("mem", addr)
    f.body = [if_else(or_(cmp(n, "<", 0), cmp(sub(hp, n), "<=", addr)),
                      [setitem("mem", addr, 0)],
                      [set_vm(HP, sub(hp, n)), setitem("mem", addr, hp)])]
    return funcs


# ---------------------------------------------------------------------------
# Project


class VM:
    """The VM parts added to a project: its Entry functions and the per-frame entry point."""

    def __init__(self, funcs, run):
        self.funcs = funcs
        self.run = run

    def reset(self):
        return self.funcs["reset_vm"].call()

    def frame(self):
        return self.run.call()

    def running(self):
        return cmp(vm(RUNNING), "!=", 0)

    def waiting(self):
        return cmp(vm(RUNNING), "=", 2)

    def finish(self):
        return [setv("exit_code", vm(EXIT_CODE)), self.funcs["flush_line"].call()]


def program_lists(code=(), data=(), frames=None, mem_size=MEM_SIZE):
    """The lists that hold a loaded program. code holds (mnemonic, A, B, C) tuples,
    frames the frame size of the function starting at each code address (0 elsewhere)."""
    vm_init = [0] * VM_SLOTS
    vm_init[DATA_END - 1] = len(data)
    return {
        "vm": vm_init,
        "mem": list(data) + [0] * (mem_size - len(data)),
        "op": [opcodes.OPCODE[m] for m, *_ in code],
        "fa": [a for _, a, _, _ in code],
        "fb": [b for _, _, b, _ in code],
        "fc": [c for _, _, _, c in code],
        "frame": list(frames) if frames is not None else [0] * len(code),
    }


def add_vm(p, code=(), data=(), frames=None, mem_size=MEM_SIZE):
    """Add the VM lists and functions to project p, loaded with a program (see program_lists)."""
    numbering, tree = opcodes.OPCODE, opcodes.TREE
    for name, values in program_lists(code, data, frames, mem_size).items():
        p.add_list(name, values)
    p.add_list("trap_text", [risa.TRAPS[k] for k in TRAP_KINDS])
    p.add_list("pow2", [2 ** k for k in range(33)])
    p.add_list("pow10", entryfloat.P10)
    p.add_list("and_table", [x & y for x in range(64) for y in range(64)])
    p.add_list("io", ["", "", "", 0, 0, ""])
    p.add_list("output", [])

    funcs = define_functions(p)
    # step(op): the opcode is read once by the caller instead of at every level of the dispatch
    step = p.define_function("step", ["op"])
    step.body = dispatch_tree(tree, numbering, funcs, step.arg("op"), Regs(vm(PC), vm(BP), mem_size))
    chunk = p.define_function("chunk")
    chunk.body = [if_(cmp(vm(RUNNING), "=", 1), [step.call(item("op", vm(PC)))] * CHUNK)]
    run, size = chunk, CHUNK
    while size < STEPS_PER_FRAME:
        inner, size = run, size * 2
        run = p.define_function(f"run_{size}")
        run.body = [inner.call(), inner.call()]
    return VM(funcs, run)


def add_status_vars(p):
    """Adds the status variables; returns the functions that start and stop the run time measurement."""
    p.add_var("status", 0)  # 0: not started, 1: running, 2: finished
    p.add_var("exit_code", 0)
    p.add_var("elapsed", 0)
    start = p.define_function("start_clock")
    start.body = [show_timer(False), timer("START"), timer("RESET")]
    stop = p.define_function("stop_clock")
    stop.body = [timer("STOP"), setv("elapsed", timer_value())]
    return start, stop
