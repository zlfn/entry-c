"""Build the entry-c project: the IDE (ide/editor.py), the C compiler (compiler/cc.py) and the Entry VM.

    python3 tools/build_entryc.py -o build/entry-c.ent                        # example source
    python3 tools/build_entryc.py tests/c/basics.c -o build/basics.json --run  # compiles and runs on start
"""
import argparse
import functools
import importlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "compiler"))
sys.path.insert(0, os.path.join(ROOT, "ide"))
import build_vm  # noqa: E402
import dsl  # noqa: E402
import entgen as E  # noqa: E402
import cc  # noqa: E402
import runtime  # noqa: E402
import ccref  # noqa: E402
import editor  # noqa: E402

EXAMPLE = [
    "#include <stdio.h>",
    "",
    "int main(void) {",
    "    printf(\"Hello, World!\\n\");",
    "    return 0;",
    "}",
]

# phases
P_EDIT, P_COMPILE, P_RUN, P_DONE, P_ERROR = 0, 1, 2, 3, 4

FONT = "'Nanum Gothic Coding'"  # quoted: Entry places unquoted Nanum Gothic Coding text differently after a stop
LABEL_FONT = "Nanum Gothic"
COLORS = {
    editor.L_PLAIN: "#d4d4d4", editor.L_KEYWORD: "#c586c0", editor.L_TYPE: "#569cd6",
    editor.L_NUMBER: "#b5cea8", editor.L_STRING: "#ce9178", editor.L_COMMENT: "#6a9955",
}
BAR_TOP, EDITOR_TOP, OUTPUT_TOP = 135, 117, -45
OUTPUT_ROWS, OUTPUT_FONT = 6, 10
OUTPUT_BAR = 14
BAR_WIDTH = 6
OUTPUT_X, OUTPUT_Y = -234, OUTPUT_TOP - OUTPUT_BAR - 2
STAGE_BOTTOM = -135
# output pane modes: normal, folded to its bar, or over the editor
OUT_NORMAL, OUT_FOLDED, OUT_BIG = 0, 1, 2
FOLD_DY = STAGE_BOTTOM + OUTPUT_BAR - OUTPUT_TOP
BIG_DY = EDITOR_TOP - OUTPUT_TOP
OUT_BIG_X, OUT_FOLD_X, OUT_BUTTON = 204, 222, 16   # buttons on the output bar
BIG_ROWS = (EDITOR_TOP - OUTPUT_BAR - 2 - STAGE_BOTTOM) // (OUTPUT_FONT + 2)
assert (editor.CODE_Y - OUTPUT_TOP - FOLD_DY) // editor.LINE_HEIGHT == editor.TALL_ROWS
WIDE = 2000   # width of the code and output text boxes
TEXT_DROP = 5  # distance from the top of a multi-line text box to its text
NBSP = "\u00a0"

# keys typed as characters: key code -> (character, character with shift)
CHAR_KEYS = {32: " ", **{48 + d: str(d) for d in range(10)}, **{65 + i: chr(97 + i) for i in range(26)},
             186: ";", 187: "=", 188: ",", 189: "-", 190: ".", 191: "/", 192: "`",
             219: "[", 220: "\\", 221: "]", 222: "'"}
SHIFTED = {"0": ")", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&", "8": "*",
           "9": "(", ";": ":", "=": "+", ",": "<", "-": "_", ".": ">", "/": "?", "`": "~",
           "[": "{", "\\": "|", "]": "}", "'": "\"", " ": " "}
EDIT_KEYS = [8, 9, 13, 46]
MOVE_KEYS = [33, 34, 35, 36, 37, 38, 39, 40]
CTRL_KEYS = {65: editor.K_SELECT_ALL, 67: editor.K_COPY, 88: editor.K_CUT, 86: editor.K_PASTE,
             38: editor.K_SCROLL_UP, 40: editor.K_SCROLL_DOWN}
K_EOF = 3100      # Ctrl+D while the program runs
CURSOR = "\u258f"


def view_box(p, slot, text, x, y, width, height, font_size, color, align=1, font=FONT, bg="transparent",
             scale_x=1, apply=E.write_text):
    """A text box that applies view[slot] (by default as its text) whenever view_dirty[slot] is set."""
    box = p.add_text_box(f"view{slot}", text or NBSP, x, y, width, height, font_size, color, font=font,
                         align=align, bg=bg, scale_x=scale_x)
    box.add_thread([
        E.when_run(),
        E.forever([
            E.if_(E.cmp(E.item("view_dirty", slot), "=", 1), [
                E.setitem("view_dirty", slot, 0),
                apply(E.item("view", slot)),
            ]),
        ]),
    ])
    return box


def panel(p, name, x, y, width, height, bg, text=NBSP, color="#cccccc", font_size=10, align=1):
    return p.add_text_box(name, text, x, y, width, height, font_size, color, bg=bg, font=LABEL_FONT, align=align)


def follow_output(box):
    """Keep box at its place in the output pane as the pane moves."""
    base = box.y - box.height / 2
    box.add_thread([E.when_run(), E.forever([E.set_y(E.add(base, E.v("out_dy")))])])


def output_button(p, name, x, text, target):
    """A button on the output bar (clicks are handled by the mouse script); hidden in `target`."""
    box = panel(p, name, x, OUTPUT_TOP, OUT_BUTTON, OUTPUT_BAR, "#252526", text, "#bbbbbb", 9, align=0)
    follow_output(box)
    box.add_thread([
        E.when_run(),
        E.forever([E.if_else(E.cmp(E.v("out_mode"), "=", target), [E.hide()], [E.show()])]),
    ])


def add_ide(p, initial_view):
    """Text boxes, front to back."""
    button = view_box(p, editor.V_BUTTON, initial_view[editor.V_BUTTON - 1], 168, BAR_TOP - 2, 68, 15,
                      10, "#ffffff", align=0, font=LABEL_FONT)
    button.bg = "#0e639c"
    button.add_thread([
        E.when_clicked(),
        E.if_else(E.cmp(E.v("phase"), "=", P_EDIT), [E.setv("run_request", 1)], [E.setv("stop_request", 1)]),
    ])
    view_box(p, editor.V_POSITION, initial_view[editor.V_POSITION - 1], 60, BAR_TOP - 2, 100, 14, 10,
             "#bbbbbb", align=2, font=LABEL_FONT)
    view_box(p, editor.V_STATUS, initial_view[editor.V_STATUS - 1], -160, BAR_TOP - 2, 200, 14, 10, "#9cdcfe",
             font=LABEL_FONT)
    panel(p, "title", -234, BAR_TOP - 2, 70, 14, "transparent", "entry-c", "#ffffff", 11)

    output_button(p, "output_big", OUT_BIG_X, "\u25b2", OUT_BIG)
    output_button(p, "output_fold", OUT_FOLD_X, "\u25bc", OUT_FOLDED)
    follow_output(view_box(p, editor.V_OUTPUT, "", OUTPUT_X, OUTPUT_Y + TEXT_DROP, WIDE,
                           BIG_ROWS * (OUTPUT_FONT + 2), OUTPUT_FONT, "#cccccc"))
    follow_output(panel(p, "output_title", -234, OUTPUT_TOP, 100, OUTPUT_BAR, "transparent", "출력", "#bbbbbb", 9))
    follow_output(panel(p, "output_bar", -240, OUTPUT_TOP, 480, OUTPUT_BAR, "#252526"))
    follow_output(panel(p, "output_panel", -240, OUTPUT_TOP, 480, EDITOR_TOP - STAGE_BOTTOM, "#181818"))

    rows_height = editor.TALL_ROWS * editor.LINE_HEIGHT
    code_y = editor.CODE_Y + TEXT_DROP
    cursor = view_box(p, editor.V_CURSOR, initial_view[editor.V_CURSOR - 1], editor.CODE_X, code_y,
                      WIDE, rows_height, editor.FONT_SIZE, "#aeafad")
    cursor.add_thread([
        E.when_run(),
        E.forever([E.wait(0.5), E.hide(), E.wait(0.5), E.show()]),
    ])
    for layer in range(editor.NL, 0, -1):
        view_box(p, layer, initial_view[layer - 1], editor.CODE_X, code_y, WIDE, rows_height,
                 editor.FONT_SIZE, COLORS[layer])
    view_box(p, editor.V_GUTTER, initial_view[editor.V_GUTTER - 1], -238, code_y, 28, rows_height,
             editor.FONT_SIZE, "#858585", align=2)
    for slot, dx in [(editor.V_SELECTION, 0), (editor.V_SELECTION2, 1)]:
        view_box(p, slot, "", editor.CODE_X + dx, code_y, WIDE, rows_height, editor.FONT_SIZE, "#264f78",
                 scale_x=0.5)
    thumb_y = initial_view[editor.V_THUMB - 1] + editor.THUMB_HEIGHT / 2
    view_box(p, editor.V_THUMB, "", editor.BAR_X, thumb_y, BAR_WIDTH, editor.THUMB_HEIGHT, 10, "#5a5a5a",
             bg="#5a5a5a", apply=E.set_y)
    panel(p, "scroll_track", editor.BAR_X, editor.CODE_Y, BAR_WIDTH, rows_height, "#2a2a2a")

    panel(p, "bar", -240, BAR_TOP, 480, BAR_TOP - EDITOR_TOP, "#323233")
    panel(p, "editor_panel", -240, EDITOR_TOP, 480, EDITOR_TOP - STAGE_BOTTOM, "#1e1e1e")


def key_threads():
    """One thread per key that queues it in `keys` while editing and in `in_keys` while a program runs,
    and one for the mouse."""
    threads = []
    editing = E.and_(E.cmp(E.v("phase"), "=", P_EDIT), E.cmp(E.v("out_mode"), "!=", OUT_BIG))
    running = E.cmp(E.v("phase"), "=", P_RUN)
    shift, ctrl = E.key_down(16), E.key_down(17)

    def unless_ctrl(plain):
        return E.if_(E.not_(ctrl), plain)

    def queue(push):
        return E.if_else(editing, [push("keys")], [E.if_(running, [push("in_keys")])])

    for code, ch in CHAR_KEYS.items():
        lower, upper = ord(ch), ord(SHIFTED.get(ch, ch.upper()))

        def push(lst, lower=lower, upper=upper):
            return E.append(lst, lower) if lower == upper else \
                E.if_else(shift, [E.append(lst, upper)], [E.append(lst, lower)])
        threads.append([E.when_key(code), unless_ctrl([queue(push)])])
    for code in MOVE_KEYS:
        push = E.if_else(shift, [E.append("keys", 1000 + code + editor.K_SHIFT)], [E.append("keys", 1000 + code)])
        threads.append([E.when_key(code), E.if_(editing, [unless_ctrl([push])])])
    for code in EDIT_KEYS:
        threads.append([E.when_key(code), queue(lambda lst, code=code: E.append(lst, 1000 + code))])

    def push_mouse(kind):
        return [E.append("keys", kind), E.append("keys", E.mouse("x")), E.append("keys", E.mouse("y"))]

    in_code = E.and_(E.cmp(E.mouse("y"), "<", EDITOR_TOP), E.cmp(E.mouse("y"), ">", E.v("edit_bottom")))
    bar_top = E.add(OUTPUT_TOP, E.v("out_dy"))
    on_bar = E.and_(E.cmp(E.mouse("y"), "<=", bar_top), E.cmp(E.mouse("y"), ">", E.sub(bar_top, OUTPUT_BAR)))

    def on_button(x, target):
        inside = E.and_(E.cmp(E.mouse("x"), ">=", x), E.cmp(E.mouse("x"), "<", x + OUT_BUTTON))
        return E.and_(E.and_(on_bar, inside), E.cmp(E.v("out_mode"), "!=", target))

    def press_button(target):
        return [E.if_else(E.cmp(E.v("out_mode"), "=", OUT_NORMAL), [E.setv("out_next", target)],
                          [E.setv("out_next", OUT_NORMAL)]),
                E.setv("out_request", 1)]

    threads.append([
        E.when_stage_click(),
        E.if_(on_button(OUT_BIG_X, OUT_BIG), press_button(OUT_BIG)),
        E.if_(on_button(OUT_FOLD_X, OUT_FOLDED), press_button(OUT_FOLDED)),
        E.if_(E.and_(editing, in_code), [
            E.if_else(E.cmp(E.mouse("x"), ">=", editor.BAR_X - 2),
                      [E.setv("drag_key", editor.K_BAR), *push_mouse(editor.K_BAR)],
                      [E.setv("drag_key", editor.K_DRAG), *push_mouse(editor.K_PRESS)]),
            E.repeat_until(E.not_(E.mouse_down()), [
                E.append("keys", E.v("drag_key")), E.append("keys", E.mouse("x")), E.append("keys", E.mouse("y")),
            ]),
        ]),
    ])
    held = []
    for i, (code, k) in enumerate(CTRL_KEYS.items(), 1):
        held.append(E.if_else(E.key_down(code), [
            E.if_(E.cmp(E.item("ctrl_held", i), "=", 0), [E.append("keys", k)]),
            E.setitem("ctrl_held", i, 1),
        ], [E.setitem("ctrl_held", i, 0)]))
    eof = len(CTRL_KEYS) + 1
    threads.append([
        E.when_run(),
        E.forever([
            E.if_else(E.and_(editing, ctrl), held,
                      [E.setitem("ctrl_held", i, 0) for i in range(1, len(CTRL_KEYS) + 1)]),
            E.if_else(E.and_(running, E.and_(ctrl, E.key_down(68))), [
                E.if_(E.cmp(E.item("ctrl_held", eof), "=", 0), [E.append("in_keys", K_EOF)]),
                E.setitem("ctrl_held", eof, 1),
            ], [E.setitem("ctrl_held", eof, 0)]),
        ]),
    ])
    return threads


def set_view(slot, text):
    return [E.setitem("view", slot, text), E.setitem("view_dirty", slot, 1)]


def output_function(p):
    """show_output: the last lines of `output`, the unfinished line and the line being typed, when they changed."""
    f = p.define_function("show_output")
    n = E.list_len("output")
    tail = E.concat(E.item("io", build_vm.LINE), E.item("io", build_vm.TYPED))
    waiting = E.cmp(E.item("vm", build_vm.RUNNING), "=", 2)
    text = [E.setv("out_first", E.add(E.sub(n, E.v("out_rows")), 2))]
    for k in range(BIG_ROWS - 1):
        idx = E.add(E.v("out_first"), k)
        text.append(E.if_(E.and_(E.cmp(idx, ">", 0), E.cmp(idx, "<=", n)),
                          [E.setv("out_text", E.concat(E.concat(E.v("out_text"), E.item("output", idx)), "\n"))]))
    f.body = [
        E.if_(E.or_(E.or_(E.cmp(n, "!=", E.v("out_lines")), E.cmp(E.strlen(tail), "!=", E.v("out_chars"))),
                    E.cmp(E.item("vm", build_vm.RUNNING), "!=", E.v("out_wait"))), [
            E.setv("out_lines", n),
            E.setv("out_chars", E.strlen(tail)),
            E.setv("out_wait", E.item("vm", build_vm.RUNNING)),
            E.setv("out_text", ""),
            *text,
            E.if_else(waiting, set_view(editor.V_OUTPUT, E.concat(E.concat(E.v("out_text"), tail), CURSOR)),
                      set_view(editor.V_OUTPUT, E.concat(E.concat(E.v("out_text"), tail), NBSP))),
        ]),
    ]
    return f


def seconds(x):
    """x rounded to two decimal places."""
    return E.div({"type": "calc_operation", "params": [None, E.mul(x, 100), None, "round"]}, 100)


@functools.lru_cache(maxsize=None)
def compiler_weights():
    """How often each line of the compiler runs while compiling the library and the example;
    shapes the state dispatch."""
    ccref.library()

    def run():
        ccref.library.__wrapped__()
        ccref.compile_c("\n".join(EXAMPLE))
    return dsl.line_counts(run, cc.__file__)


def build(source_lines=EXAMPLE, run_on_start=False, program=None):
    """program: an assembled program (risa.assemble) to run instead of compiling the source."""
    p = E.Project()
    p.main_visible = False
    start_clock, stop_clock = build_vm.add_status_vars(p)
    for name in ["phase", "run_request", "stop_request", "out_text", "out_lines", "out_chars", "out_wait",
                 "drag_key", "compile_time", "in_key", "wait_shown", "out_mode", "out_next", "out_request", "out_dy", "out_first"]:
        p.add_var(name, 0)
    p.add_var("out_rows", OUTPUT_ROWS)
    p.add_var("edit_bottom", OUTPUT_TOP)
    p.add_list("source", list(source_lines))
    p.add_list("keys", [])
    p.add_list("in_keys", [])
    p.add_list("ctrl_held", [0] * (len(CTRL_KEYS) + 1))

    importlib.reload(editor)
    editor.source.data = list(source_lines)
    editor.update()
    initial_view = list(editor.view.data)
    initial_view[editor.V_STATUS - 1] = ""
    initial_view[editor.V_BUTTON - 1] = "▶ 실행"
    p.add_list("view", initial_view)
    p.add_list("view_dirty", [0] * editor.NVIEW)

    lib = ccref.library()
    if program:
        machine = build_vm.add_vm(p, program["code"], program["data"], program["frames"])
    else:
        machine = build_vm.add_vm(p, lib["code"][:cc.STUB_LEN], frames=lib["frames"][:cc.STUB_LEN])
    for name, value in ccref.lib_lists(lib).items():
        p.add_list(name, value)
    builtins = {
        "fail": (lambda msg: [E.append("output", msg), E.setv("phase", P_ERROR), E.setitem("cv", dsl.STATE, 0)],
                 True),
        "start_program": (lambda n: [E.setitem("vm", build_vm.DATA_END, n), machine.reset(),
                                     E.setv("compile_time", E.timer_value()),
                                     *set_view(editor.V_STATUS, "실행 중…"),
                                     E.setv("phase", P_RUN)], False),
    }
    builtins.update(runtime.ENTRY_STATEMENTS)
    compiler = dsl.Lowering(cc, builtins, prefix="c", extra_exprs=runtime.ENTRY_EXPRS, weights=compiler_weights())
    compile_init, compile_run = compiler.add_to(p, "compile")
    edit = dsl.Lowering(editor, prefix="e")
    edit_init, edit_run = edit.add_to(p, "update", max_steps=2048)
    show_output = output_function(p)
    set_output = p.define_function("set_output")
    set_output.body = [
        E.setv("out_mode", E.v("out_next")),
        E.if_(E.cmp(E.v("out_mode"), "=", OUT_NORMAL), [
            E.setv("out_dy", 0), E.setv("out_rows", OUTPUT_ROWS), E.setv("edit_bottom", OUTPUT_TOP),
            E.append("keys", editor.K_ROWS + editor.ROWS),
        ]),
        E.if_(E.cmp(E.v("out_mode"), "=", OUT_FOLDED), [
            E.setv("out_dy", FOLD_DY), E.setv("out_rows", OUTPUT_ROWS), E.setv("edit_bottom", OUTPUT_TOP + FOLD_DY),
            E.append("keys", editor.K_ROWS + editor.TALL_ROWS),
        ]),
        E.if_(E.cmp(E.v("out_mode"), "=", OUT_BIG), [E.setv("out_dy", BIG_DY), E.setv("out_rows", BIG_ROWS)]),
        E.if_(E.cmp(E.v("phase"), "!=", P_COMPILE), [E.setv("out_lines", -1), show_output.call()]),
    ]
    add_ide(p, initial_view)

    start = p.define_function("start_compile")
    start.body = [
        E.if_(E.cmp(E.v("out_mode"), "=", OUT_FOLDED), [E.setv("out_next", OUT_NORMAL), set_output.call()]),
        E.setv("run_request", 0),
        E.setv("stop_request", 0),
        E.setv("status", 1),
        E.setv("exit_code", 0),
        E.setv("out_lines", -1),
        *set_view(editor.V_OUTPUT, NBSP),
        *set_view(editor.V_STATUS, "컴파일 중…"),
        *set_view(editor.V_BUTTON, "■ 정지"),
        E.setv("wait_shown", 0),
        *([machine.reset(), *set_view(editor.V_STATUS, "실행 중…"), E.setv("phase", P_RUN)] if program else
          [compile_init.call(), E.setv("phase", P_COMPILE)]),
        start_clock.call(),
    ]

    # input_key: one key typed while the program waits for input
    io = lambda slot: E.item("io", slot)  # noqa: E731
    set_io = lambda slot, v: E.setitem("io", slot, v)  # noqa: E731
    typed, key = io(build_vm.TYPED), E.v("in_key")
    resume = [E.setitem("vm", build_vm.RUNNING, 1), E.setv("wait_shown", 0), *set_view(editor.V_STATUS, "실행 중…")]
    input_key = p.define_function("input_key")
    input_key.body = [
        E.setv("in_key", E.item("in_keys", 1)),
        E.remove_at("in_keys", 1),
        E.if_else(E.and_(E.cmp(key, ">=", 32), E.cmp(key, "<=", 126)),
                  [set_io(build_vm.TYPED, E.concat(typed, E.char_at(build_vm.ASCII, E.sub(key, 31))))], [
            E.if_(E.and_(E.cmp(key, "=", 1000 + 8), E.cmp(E.strlen(typed), ">", 0)), [
                E.if_else(E.cmp(E.strlen(typed), "=", 1), [set_io(build_vm.TYPED, "")],
                          [set_io(build_vm.TYPED, E.substr(typed, 1, E.sub(E.strlen(typed), 1)))]),
            ]),
            E.if_(E.cmp(key, "=", 1000 + 13), [
                set_io(build_vm.INBUF, E.concat(io(build_vm.INBUF), E.concat(typed, "\n"))),
                set_io(build_vm.LINE, E.concat(io(build_vm.LINE), typed)),
                machine.funcs["flush_line"].call(),
                set_io(build_vm.TYPED, ""),
                *resume,
            ]),
            E.if_(E.cmp(key, "=", K_EOF), [
                set_io(build_vm.INBUF, E.concat(io(build_vm.INBUF), typed)),
                set_io(build_vm.LINE, E.concat(io(build_vm.LINE), typed)),
                set_io(build_vm.TYPED, ""),
                set_io(build_vm.EOF, 1),
                *resume,
            ]),
        ]),
    ]
    finish = p.define_function("finish_run")
    finish.body = [
        stop_clock.call(),
        *machine.finish(),
        show_output.call(),
        E.if_else(E.cmp(E.item("vm", build_vm.TRAP), "=", 0),
                  set_view(editor.V_STATUS, E.concat(
                      E.concat(E.concat("종료 코드 ", E.v("exit_code")), E.concat(" · 컴파일 ", seconds(E.v("compile_time")))),
                      E.concat(E.concat("초 · 실행 ", seconds(E.sub(E.v("elapsed"), E.v("compile_time")))), "초"))),
                  set_view(editor.V_STATUS, "실행 오류")),
        *set_view(editor.V_BUTTON, "▶ 실행"),
        E.setv("phase", P_EDIT),
        E.setv("status", 2),
    ]
    failed = p.define_function("compile_failed")
    failed.body = [
        stop_clock.call(),
        show_output.call(),
        *set_view(editor.V_STATUS, "컴파일 오류"),
        *set_view(editor.V_BUTTON, "▶ 실행"),
        E.setv("phase", P_EDIT),
        E.setv("status", 2),
    ]
    stop = p.define_function("stop_run")
    stop.body = [
        E.setv("stop_request", 0),
        stop_clock.call(),
        machine.funcs["flush_line"].call(),
        show_output.call(),
        *set_view(editor.V_STATUS, "중지됨"),
        *set_view(editor.V_BUTTON, "▶ 실행"),
        E.setitem("cv", dsl.STATE, 0),
        E.setv("phase", P_EDIT),
        E.setv("status", 2),
    ]

    phase = E.v("phase")
    edit_idle = E.cmp(E.item("ev", dsl.STATE), "=", 0)
    p.add_thread([
        E.when_run(),
        E.setv("status", 0),
        E.setv("phase", P_EDIT),
        E.setv("run_request", 1 if run_on_start else 0),
        E.setv("stop_request", 0),
        E.setv("out_next", OUT_NORMAL),
        E.setv("out_request", 0),
        set_output.call(),
        edit_init.call(),
        E.forever([
            E.if_(E.cmp(E.v("out_request"), "=", 1), [E.setv("out_request", 0), set_output.call()]),
            E.if_(E.cmp(phase, "=", P_EDIT), [
                E.if_else(E.and_(E.cmp(E.v("run_request"), "=", 1), edit_idle), [start.call()], [
                    E.if_(E.and_(edit_idle, E.cmp(E.list_len("keys"), ">", 0)), [edit_init.call()]),
                    E.if_(E.not_(edit_idle), [edit_run.call()]),
                ]),
            ]),
            E.if_(E.cmp(phase, "=", P_COMPILE), [compile_run.call()]),
            E.if_(E.cmp(phase, "=", P_RUN), [
                machine.frame(),
                E.if_(machine.waiting(), [
                    E.if_(E.cmp(E.v("wait_shown"), "=", 0),
                          [E.setv("wait_shown", 1), *set_view(editor.V_STATUS, "입력 기다리는 중…")]),
                    E.if_(E.cmp(E.list_len("in_keys"), ">", 0), [input_key.call()]),
                ]),
                show_output.call(),
                E.if_(E.not_(machine.running()), [E.setv("phase", P_DONE)]),
            ]),
            E.if_(E.and_(E.cmp(phase, "!=", P_RUN), E.cmp(E.list_len("in_keys"), ">", 0)),
                  [E.remove_at("in_keys", 1)]),
            E.if_(E.cmp(phase, "=", P_DONE), [finish.call()]),
            E.if_(E.cmp(phase, "=", P_ERROR), [failed.call()]),
            E.if_(E.and_(E.cmp(E.v("stop_request"), "=", 1), E.cmp(phase, "!=", P_EDIT)), [stop.call()]),
        ]),
    ])
    for t in key_threads():
        p.add_thread(t)
    first = ["vm", "mem", "op", "fa", "fb", "fc"] + compiler.hot_lists()
    order = {}
    for name in first:
        order.setdefault(name, len(order))
    p.variables.sort(key=lambda v: order.get(v["name"], len(first)) if v["variableType"] == "list" else -1)
    return p, compiler, edit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", nargs="?")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--run", action="store_true", help="compile and run when the project starts")
    args = ap.parse_args()
    lines = EXAMPLE
    if args.source:
        with open(args.source, encoding="utf-8") as f:
            lines = f.read().split("\n")
        if lines and lines[-1] == "":
            lines.pop()
    p, compiler, edit = build(lines, args.run)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    if args.out.endswith(".ent"):
        E.write_ent(p, args.out)
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(p.to_json(), f, ensure_ascii=False)
    print(f"{compiler.block_count()} compiler states, {edit.block_count()} editor states, {p.block_count()} blocks")


if __name__ == "__main__":
    main()
