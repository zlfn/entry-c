"""Python-side implementations of the compiler's Entry builtins, and their Entry blocks."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import entgen as E  # noqa: E402
import entryfloat  # noqa: E402
from dsl import Array  # noqa: E402

fres = Array("fres", 4, 0)   # 1: result of fdiv_to, 2..4: its scratch slots


class CompileError(Exception):
    pass


program_data_end = None


def fail(msg):
    raise CompileError(msg)


def start_program(data_end):
    global program_data_end
    program_data_end = data_end


def fadd(a, b):
    return entryfloat.fadd(a, b)


def fsub(a, b):
    return entryfloat.fsub(a, b)


def fmul(a, b):
    return entryfloat.fmul(a, b)


def ftoi(a):
    return entryfloat.ftoi(a)


def parse_float(text):
    return entryfloat.parse(text)


def fdiv_to(a, b):
    """fres[1] = a / b"""
    fres.data[0] = entryfloat.fdiv(a, b)


def _now():
    import datetime
    return datetime.datetime.now()


def date_year():
    return _now().year


def date_month():
    return _now().month


def date_day():
    return _now().day


def date_hour():
    return _now().hour


def date_minute():
    return _now().minute


def date_second():
    return _now().second


def _date(part):
    return lambda: {"type": "get_date", "params": [None, part, None]}


def _slot(k):
    return E.item("fres", k), (lambda v: E.setitem("fres", k, v))


ENTRY_EXPRS = {
    "fadd": E.add,
    "fsub": E.sub,
    "fmul": E.mul,
    "ftoi": entryfloat.ftoi_block,
    "parse_float": lambda text: E.mul(text, 1),
    "date_year": _date("YEAR"),
    "date_month": _date("MONTH"),
    "date_day": _date("DAY"),
    "date_hour": _date("HOUR"),
    "date_minute": _date("MINUTE"),
    "date_second": _date("SECOND"),
}
ENTRY_STATEMENTS = {
    "fdiv_to": (lambda a, b: entryfloat.fdiv_blocks(a, b, _slot(2), _slot(3), _slot(4),
                                                    lambda v: E.setitem("fres", 1, v)), False),
}
