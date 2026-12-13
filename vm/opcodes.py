"""Opcode numbering of the Entry VM: an in-order numbering of a Huffman tree over instruction weights."""

import heapq
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("entry", "vm", "compiler", "ide")]
import isa  # noqa: E402

DEFAULT_WEIGHTS = {  # percent of the instructions the C tests run (tests/c, average over programs)
    "LI": 15, "MV": 11, "BEQI": 9.8, "J": 8.9, "LW": 8.2, "ADDI": 6.3, "BNEI": 5.9, "ADD": 4.5, "RET": 4.3,
    "CALL": 4.3, "SYS": 2.3, "BGEI": 2.1, "SUBI": 1.8, "SW": 1.6, "BLTI": 1.4, "LEA": 1.4, "LWG": 1.1,
    "BGE": 1, "BLEI": 0.83, "REMI": 0.78, "SLLUI": 0.54, "REM": 0.5, "ORU": 0.46, "DIVI": 0.46, "SUB": 0.46,
    "SRI": 0.45, "FMUL": 0.35, "MUL": 0.34, "SEQI": 0.33, "DIV": 0.33, "BGTI": 0.31, "BLE": 0.26, "SLT": 0.23,
    "FTOI": 0.22, "BGT": 0.21, "MULI": 0.21, "FDIV": 0.2, "SEXT": 0.18, "ANDUI": 0.15, "ADDUI": 0.14,
    "FSUB": 0.13, "SLTI": 0.13, "ADDU": 0.11, "SWG": 0.11, "SEQ": 0.1,
}
RARE_WEIGHT = 0.1


def huffman_tree(weights=None):
    """Returns (mnemonic -> opcode, tree); a tree is ('leaf', mnemonic) or ('node', left, right)."""
    weights = {m: (weights or DEFAULT_WEIGHTS).get(m, RARE_WEIGHT) for m in isa.MNEMONICS}
    heap = [(w, i, ("leaf", m)) for i, (m, w) in enumerate(sorted(weights.items()))]
    heapq.heapify(heap)
    n = len(heap)
    while len(heap) > 1:
        w1, _, t1 = heapq.heappop(heap)
        w2, _, t2 = heapq.heappop(heap)
        heapq.heappush(heap, (w1 + w2, n, ("node", t1, t2)))
        n += 1
    tree = heap[0][2]
    numbering = {}

    def walk(t):
        if t[0] == "leaf":
            numbering[t[1]] = len(numbering)
        else:
            walk(t[1])
            walk(t[2])

    walk(tree)
    return numbering, tree


OPCODE, TREE = huffman_tree()
MNEMONIC = {n: m for m, n in OPCODE.items()}
