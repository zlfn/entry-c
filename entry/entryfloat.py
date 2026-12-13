"""Floating point arithmetic as the Entry VM computes it (see isa.md), in Python and as Entry blocks.

Entry's arithmetic block reads each operand as a number (NaN reads as 0), computes the exact decimal result
of their shortest decimal spellings, and rounds it to a double; division keeps 20 decimal places.
FDIV scales its operands by a power of ten first so that the quotient keeps its precision.
"""
import math
from decimal import Decimal, Context, ROUND_HALF_UP, InvalidOperation

import entgen as E

P10_LOW, P10_HIGH = -300, 300          # the list pow10 holds 10^P10_LOW .. 10^P10_HIGH
P10 = [float(f"1e{k}") for k in range(P10_LOW, P10_HIGH + 1)]
SCALE_LIMIT = 300
TARGET = 3                             # FDIV scales so that the quotient has about TARGET + 1 integer digits

_CTX = Context(prec=1200, rounding=ROUND_HALF_UP, traps=[])
_PLACES = Decimal("1e-20")


def _num(x):
    """parseFloat(x) || 0"""
    if isinstance(x, float) and (math.isnan(x) or x == 0):
        return 0
    return x


def _dec(x):
    if isinstance(x, int):
        return Decimal(x)
    if math.isinf(x):
        return Decimal("Infinity") if x > 0 else Decimal("-Infinity")
    return Decimal(repr(x))


def _float(d):
    if d.is_nan():
        return math.nan
    f = float(d)
    if f.is_integer() and abs(f) < 2 ** 53:
        return int(f)
    return f


def fadd(a, b):
    return _float(_CTX.add(_dec(_num(a)), _dec(_num(b))))


def fsub(a, b):
    return _float(_CTX.subtract(_dec(_num(a)), _dec(_num(b))))


def fmul(a, b):
    return _float(_CTX.multiply(_dec(_num(a)), _dec(_num(b))))


def _divide(a, b):
    """Entry's division: 20 decimal places, rounded half up."""
    a, b = _num(a), _num(b)
    if b == 0:
        if a == 0:
            return math.nan
        return math.inf if a > 0 else -math.inf
    q = _CTX.divide(_dec(a), _dec(b))
    if q.is_finite():
        q = q.quantize(_PLACES, context=_CTX)
    return _float(q)


def _floor(x):
    return x if math.isinf(x) or math.isnan(x) else math.floor(x)


def _log10(x):
    """Math.log(x) / Math.LN10"""
    if x == 0:
        return -math.inf
    if math.isinf(x):
        return math.inf
    return math.log(x) / math.log(10)


def fdiv(a, b):
    a, b = _num(a), _num(b)
    e = _floor(_log10(abs(a) + (a == 0))) - _floor(_log10(abs(b) + (b == 0)))
    k = TARGET - e
    if k > 0:
        if k > SCALE_LIMIT:
            k = SCALE_LIMIT
        if abs(b) > 1:
            b = fmul(b, P10[-k - P10_LOW])
        else:
            a = fmul(a, P10[k - P10_LOW])
        return fmul(_divide(a, b), P10[-k - P10_LOW])
    return _divide(a, b)


def ftoi(a):
    """Rounds toward zero."""
    a = _num(a)
    if math.isinf(a) or abs(a) >= 2 ** 53:
        return a
    return math.trunc(a)


def parse(text):
    """A floating constant (decimal digits, '.', exponent) as the nearest double."""
    return _float(Decimal(text))


# ---------------------------------------------------------------------------
# Entry blocks


def _calc_op(x, op):
    return {"type": "calc_operation", "params": [None, E.lit(x), None, op]}


def absolute(x):
    return _calc_op(x, "abs")


def _as_number(cond):
    return E.sub(5, E.strlen(E.boolval(cond)))


def ftoi_block(x):
    """x rounded toward zero; x is evaluated twice."""
    return E.mul(E.quot(absolute(x), 1), E.sub(1, E.mul(2, _as_number(E.cmp(x, "<", 0)))))


def fdiv_blocks(a, b, ta, tb, tk, store):
    """Statements computing a / b; ta, tb, tk are (read, write) pairs of scratch slots, store(value) the result."""
    (ra, wa), (rb, wb), (rk, wk) = ta, tb, tk

    def exponent(v):
        return _calc_op(_calc_op(E.add(absolute(v), _as_number(E.cmp(v, "=", 0))), "log"), "floor")

    def pow10(k):
        return E.item("pow10", E.add(k, 1 - P10_LOW))

    return [
        wa(a),
        wb(b),
        wk(E.sub(TARGET, E.sub(exponent(ra), exponent(rb)))),
        E.if_else(E.cmp(rk, ">", 0), [
            E.if_(E.cmp(rk, ">", SCALE_LIMIT), [wk(SCALE_LIMIT)]),
            E.if_else(E.cmp(absolute(rb), ">", 1),
                      [wb(E.mul(rb, pow10(E.sub(0, rk))))],
                      [wa(E.mul(ra, pow10(rk)))]),
            store(E.mul(E.div(ra, rb), pow10(E.sub(0, rk)))),
        ], [store(E.div(ra, rb))]),
    ]
