"""Generator helpers for Entry project.json.

Blocks are plain dicts in Entry's own serialization format:
    {"type": <block type>, "params": [...], "statements": [[...], ...]}
Positions in `params` follow each block schema's params order
(Text / Indicator / LineBreak slots are None).
"""

import json

# ---------------------------------------------------------------------------
# Name -> id registry

_ids = {}


def _id(kind, name):
    key = (kind, name)
    if key not in _ids:
        _ids[key] = f"{kind}{len(_ids):03d}"
    return _ids[key]


def var_id(name):
    return _id("v", name)


def list_id(name):
    return _id("l", name)


def msg_id(name):
    return _id("m", name)


# ---------------------------------------------------------------------------
# Reporter (value) blocks


def lit(x):
    """Wrap a Python value as a value block. Dicts are already blocks."""
    if isinstance(x, dict):
        return x
    if isinstance(x, bool):
        raise TypeError("use True_() for boolean blocks")
    if isinstance(x, (int, float)):
        return {"type": "number", "params": [str(x)]}
    if isinstance(x, str):
        return {"type": "text", "params": [x]}
    raise TypeError(f"cannot convert to a block: {x!r}")


def v(name):
    return {"type": "get_variable", "params": [var_id(name), None]}


def _calc(a, op, b):
    return {"type": "calc_basic", "params": [lit(a), op, lit(b)]}


def add(a, b):
    return _calc(a, "PLUS", b)


def sub(a, b):
    return _calc(a, "MINUS", b)


def mul(a, b):
    return _calc(a, "MULTI", b)


def div(a, b):
    return _calc(a, "DIVIDE", b)


def quot(a, b):
    """Quotient block: Math.floor(a / b)."""
    return {"type": "quotient_and_mod", "params": [None, lit(a), None, lit(b), None, "QUOTIENT"]}


def mod(a, b):
    """Remainder block with floor semantics: a - b * floor(a / b)."""
    return {"type": "quotient_and_mod", "params": [None, lit(a), None, lit(b), None, "MOD"]}


_CMP = {
    "=": "EQUAL",
    "!=": "NOT_EQUAL",
    ">": "GREATER",
    "<": "LESS",
    ">=": "GREATER_OR_EQUAL",
    "<=": "LESS_OR_EQUAL",
}


def cmp(a, op, b):
    return {"type": "boolean_basic_operator", "params": [lit(a), _CMP[op], lit(b)]}


def and_(a, b):
    return {"type": "boolean_and_or", "params": [a, "AND", b]}


def or_(a, b):
    return {"type": "boolean_and_or", "params": [a, "OR", b]}


def not_(a):
    return {"type": "boolean_not", "params": [None, a, None]}


def True_():
    return {"type": "True", "params": [None]}


def boolval(c):
    """'(condition) 의 값' block: 'TRUE' or 'FALSE' as a string."""
    return {"type": "get_boolean_value", "params": [c]}


def strlen(s):
    return {"type": "length_of_string", "params": [None, lit(s), None]}


def char_at(s, i):
    return {"type": "char_at", "params": [None, lit(s), None, lit(i), None]}


def index_of(s, t):
    return {"type": "index_of_string", "params": [None, lit(s), None, lit(t), None]}


def substr(s, start, end):
    return {"type": "substring", "params": [None, lit(s), None, lit(start), None, lit(end), None]}


def concat(a, b):
    return {"type": "combine_something", "params": [None, lit(a), None, lit(b), None]}


def item(lst, idx):
    return {"type": "value_of_index_from_list", "params": [None, list_id(lst), None, lit(idx), None]}


def list_len(lst):
    return {"type": "length_of_list", "params": [None, list_id(lst), None]}


def mouse(axis):
    """axis: "x" or "y" (stage coordinates)"""
    return {"type": "coordinate_mouse", "params": [None, axis, None]}


def mouse_down():
    return {"type": "is_clicked", "params": [None]}


def key_down(code):
    return {"type": "is_press_some_key", "params": [str(code), None]}


def answer():
    return {"type": "get_canvas_input_value", "params": [None]}


def timer_value():
    return {"type": "get_project_timer_value", "params": [None]}


# ---------------------------------------------------------------------------
# Statement blocks


def setv(name, val):
    return {"type": "set_variable", "params": [var_id(name), lit(val), None]}


def setitem(lst, idx, val):
    return {"type": "change_value_list_index", "params": [list_id(lst), lit(idx), lit(val), None]}


def append(lst, val):
    return {"type": "add_value_to_list", "params": [lit(val), list_id(lst), None]}


def insert_at(lst, idx, val):
    return {"type": "insert_value_to_list", "params": [lit(val), list_id(lst), lit(idx), None]}


def remove_at(lst, idx):
    return {"type": "remove_value_from_list", "params": [lit(idx), list_id(lst), None]}


def _body(stmts, what):
    """Reject empty statement lists (see vm.md)."""
    stmts = list(stmts)
    if not stmts:
        raise ValueError(f"{what}: empty statement list")
    return stmts


def if_(c, then):
    return {"type": "_if", "params": [c, None], "statements": [_body(then, "if")]}


def if_else(c, then, els):
    return {"type": "if_else", "params": [c, None, None],
            "statements": [_body(then, "if"), _body(els, "else")]}


def repeat(n, body):
    return {"type": "repeat_basic", "params": [lit(n), None], "statements": [_body(body, "repeat")]}


def repeat_until(c, body):
    return {"type": "repeat_while_true", "params": [c, "until", None], "statements": [_body(body, "repeat")]}


def forever(body):
    return {"type": "repeat_inf", "params": [None, None], "statements": [_body(body, "forever")]}


def continue_repeat():
    """Jump to the next iteration of the innermost loop."""
    return {"type": "continue_repeat", "params": [None]}


def stop_repeat():
    return {"type": "stop_repeat", "params": [None]}


def ask(prompt):
    return {"type": "ask_and_wait", "params": [lit(prompt), None]}


def timer(action):
    """action: START / STOP / RESET"""
    return {"type": "choose_project_timer_action", "params": [None, action, None, None]}


def show_timer(visible):
    return {"type": "set_visible_project_timer", "params": [None, "SHOW" if visible else "HIDE", None, None]}


def write_text(val):
    return {"type": "text_write", "params": [lit(val), None]}


def set_y(y):
    return {"type": "locate_y", "params": [lit(y), None]}


def show():
    return {"type": "show", "params": [None]}


def hide():
    return {"type": "hide", "params": [None]}


def wait(seconds):
    return {"type": "wait_second", "params": [lit(seconds), None]}


def say(val):
    return {"type": "dialog", "params": [lit(val), "speak", None]}


def broadcast(name):
    return {"type": "message_cast", "params": [msg_id(name), None]}


def when_run():
    return {"type": "when_run_button_click", "params": [None]}


def when_key(code):
    return {"type": "when_some_key_pressed", "params": [None, str(code)]}


def when_stage_click():
    return {"type": "mouse_clicked", "params": [None]}


def when_clicked():
    return {"type": "when_object_click", "params": [None]}


def when_msg(name):
    return {"type": "when_message_cast", "params": [None, msg_id(name)]}


# ---------------------------------------------------------------------------
# Block counting (a size metric, not a runtime cost)


def count_blocks(node):
    if isinstance(node, list):
        return sum(count_blocks(x) for x in node)
    if isinstance(node, dict) and "type" in node:
        n = 1
        for p in node.get("params", []):
            n += count_blocks(p)
        for s in node.get("statements", []):
            n += count_blocks(s)
        return n
    return 0


# ---------------------------------------------------------------------------
# Project


class Function:
    """An Entry function (normal type, string/number parameters).

        f = project.define_function("put_char", ["c"])
        f.body = [setv("x", f.arg("c")), ...]
        ... f.call(v("y")) ...         # call block
    """

    def __init__(self, name, params):
        self.name = name
        self.id = _id("fn", name)
        self.params = list(params)
        self.param_types = {p: f"stringParam_{_id('p', name + '.' + p)}" for p in params}
        self.body = []

    def arg(self, param):
        return {"type": self.param_types[param], "params": []}

    def call(self, *args):
        if len(args) != len(self.params):
            raise TypeError(f"{self.name}: expected {len(self.params)} argument(s)")
        return {"type": f"func_{self.id}", "params": [lit(a) for a in args] + [None]}

    def to_json(self):
        field = None
        for p in reversed(self.params):
            field = {"type": "function_field_string",
                     "params": [{"type": self.param_types[p], "params": []}, field]}
        label = {"type": "function_field_label", "params": [self.name, field]}
        create = {"type": "function_create", "params": [label, None],
                  "statements": [list(self.body)], "x": 40, "y": 40,
                  "copyable": False, "deletable": False}
        return {"id": self.id, "type": "normal", "localVariables": [],
                "useLocalVariables": False, "content": json.dumps([[create]], ensure_ascii=False)}


PICTURE_SIZE = 96
PICTURE_FILENAME = "e7c0vmpicture"  # entry-offline stores files under temp/<[0:2]>/<[2:4]>/


def picture_png(size=PICTURE_SIZE):
    """A filled circle as PNG bytes."""
    import struct
    import zlib

    rows = []
    c = (size - 1) / 2
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            inside = (x - c) ** 2 + (y - c) ** 2 <= (size / 2 - 2) ** 2
            row += bytes((38, 166, 154, 255) if inside else (0, 0, 0, 0))
        rows.append(bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def _picture_dir():
    return f"temp/{PICTURE_FILENAME[0:2]}/{PICTURE_FILENAME[2:4]}"


class TextBox:
    """An Entry text box object. x, y is the top-left corner in stage coordinates."""

    def __init__(self, name, text, x, y, width, height, font_size, color, bg="transparent",
                 font="Nanum Gothic Coding", align=1, line_break=True, scale_x=1):
        self.name, self.text = name, text
        self.x, self.y, self.width, self.height = x, y, width, height
        self.font_size, self.color, self.bg, self.font = font_size, color, bg, font
        self.align, self.line_break, self.scale_x = align, line_break, scale_x
        self.threads = []

    def add_thread(self, blocks, x=40, y=40):
        blocks = list(blocks)
        blocks[0] = dict(blocks[0], x=x, y=y)
        self.threads.append(blocks)

    def to_json(self, object_id, scene_id):
        return {
            "id": object_id, "name": self.name, "objectType": "textBox", "text": self.text,
            "script": json.dumps(self.threads, ensure_ascii=False),
            "rotateMethod": "none", "scene": scene_id, "lock": False, "active": True,
            "sprite": {"pictures": [], "sounds": []},
            "entity": {
                "x": self.x + self.width * self.scale_x / 2, "y": self.y - self.height / 2,
                "regX": self.width / 2, "regY": self.height / 2,
                "scaleX": self.scale_x, "scaleY": 1, "rotation": 0, "direction": 90,
                "width": self.width, "height": self.height, "visible": True,
                "font": f"{self.font_size}px {self.font}", "fontSize": self.font_size,
                "colour": self.color, "bgColor": self.bg, "text": self.text,
                "textAlign": self.align, "lineBreak": self.line_break,
                "underLine": False, "strike": False,
            },
        }


class Project:
    def __init__(self):
        self.variables = []
        self.messages = []
        self.threads = []
        self.functions = []
        self.text_boxes = []
        self.main_visible = True

    def add_text_box(self, *args, **kwargs):
        """Text boxes are drawn in front of the main object, the first one frontmost."""
        box = TextBox(*args, **kwargs)
        self.text_boxes.append(box)
        return box

    def define_function(self, name, params=()):
        f = Function(name, params)
        self.functions.append(f)
        return f

    def add_var(self, name, value=0, visible=False, x=0, y=0):
        self.variables.append({
            "name": name, "id": var_id(name), "visible": visible, "value": value,
            "variableType": "variable", "x": x, "y": y, "array": [],
            "object": None, "isCloud": False, "isRealTime": False,
        })

    def has_list(self, name):
        return any(v["variableType"] == "list" and v["name"] == name for v in self.variables)

    def add_list(self, name, values, visible=False, x=0, y=0, width=100, height=120):
        self.variables.append({
            "name": name, "id": list_id(name), "visible": visible, "value": 0,
            "variableType": "list", "x": x, "y": y, "width": width, "height": height,
            "array": [{"data": d} for d in values],
            "object": None, "isCloud": False, "isRealTime": False,
        })

    def add_message(self, name):
        self.messages.append({"name": name, "id": msg_id(name)})

    def add_thread(self, blocks, x=40, y=40):
        blocks = list(blocks)
        blocks[0] = dict(blocks[0], x=x, y=y)
        self.threads.append(blocks)

    def block_count(self):
        return (count_blocks(self.threads) + sum(count_blocks(f.body) for f in self.functions)
                + sum(count_blocks(b.threads) for b in self.text_boxes))

    def to_json(self, embedded_picture=True):
        """embedded_picture: picture inlined as a data URL; otherwise a file under temp/ (.ent)."""
        if embedded_picture:
            import base64
            url = "data:image/png;base64," + base64.b64encode(picture_png()).decode()
            picture = {"fileurl": url, "thumbUrl": url}
        else:
            d = _picture_dir()
            picture = {"filename": PICTURE_FILENAME,
                       "fileurl": f"{d}/image/{PICTURE_FILENAME}.png",
                       "thumbUrl": f"{d}/thumb/{PICTURE_FILENAME}.png"}
        half = PICTURE_SIZE // 2
        scene_id = "scn1"
        return {
            "scenes": [{"name": "장면 1", "id": scene_id}],
            "variables": [
                {"name": "초시계", "id": "vtimer", "visible": False, "value": 0, "variableType": "timer",
                 "x": 150, "y": -70, "array": [], "object": None, "isCloud": False, "isRealTime": False},
                {"name": "대답", "id": "vanswer", "visible": False, "value": 0, "variableType": "answer",
                 "x": 150, "y": -100, "array": [], "object": None, "isCloud": False, "isRealTime": False},
            ] + self.variables,
            "messages": self.messages,
            "functions": [f.to_json() for f in self.functions],
            "tables": [],
            "objects": [b.to_json(f"txt{i}", scene_id) for i, b in enumerate(self.text_boxes)] + [{
                "id": "obj1",
                "name": "VM",
                "script": json.dumps(self.threads, ensure_ascii=False),
                "selectedPictureId": "pic1",
                "objectType": "sprite",
                "rotateMethod": "free",
                "scene": scene_id,
                "sprite": {
                    "sounds": [],
                    "pictures": [dict(picture, id="pic1", name="vm", imageType="png",
                                      dimension={"width": PICTURE_SIZE, "height": PICTURE_SIZE})],
                },
                "entity": {
                    "x": -200, "y": -100, "regX": half, "regY": half,
                    "scaleX": 0.5, "scaleY": 0.5, "rotation": 0, "direction": 90,
                    "width": PICTURE_SIZE, "height": PICTURE_SIZE, "visible": self.main_visible,
                },
                "lock": False, "active": True,
            }],
            "expansionBlocks": [],
            "aiUtilizeBlocks": [],
            "hardwareLiteBlocks": [],
            "speed": 60,
        }


# ---------------------------------------------------------------------------
# .ent files: the entry-offline format, a tar.gz of temp/project.json plus asset files


def write_ent(project, path):
    import io
    import tarfile
    import time

    now = int(time.time())
    files = {
        "temp/project.json": json.dumps(project.to_json(embedded_picture=False), ensure_ascii=False).encode(),
        f"{_picture_dir()}/image/{PICTURE_FILENAME}.png": picture_png(),
        f"{_picture_dir()}/thumb/{PICTURE_FILENAME}.png": picture_png(),
    }
    dirs = sorted({"/".join(name.split("/")[:i]) for name in files for i in range(1, name.count("/") + 1)})
    with tarfile.open(path, "w:gz", format=tarfile.USTAR_FORMAT) as tar:
        for d in dirs:
            info = tarfile.TarInfo(d)
            info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, now
            tar.addfile(info)
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o644, now
            tar.addfile(info, io.BytesIO(data))
