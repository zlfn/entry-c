"""Code editor of the IDE, written in the DSL of entry/dsl.py. See ide.md."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "entry"))
from dsl import Array, push, pop, insert, remove, strlen, char_at, substr, concat, index_of, code_of, char_of, length  # noqa: E402,F401

# ---------------------------------------------------------------------------
# Constants

ROWS, TALL_ROWS = 12, 17   # visible lines, and with the output pane folded
COLS = 78             # visible columns
FONT_SIZE = 11
LINE_HEIGHT = 13      # font size + 2
CODE_X = -205         # stage x of the first column
CODE_Y = 111          # stage y of the top of the first line
BAR_X = 231           # stage x of the scroll bar's left edge
THUMB_HEIGHT = 24
HIDDEN_Y = 1000       # y of the scroll bar thumb when every line fits

# layers: one text box per colour
L_PLAIN, L_KEYWORD, L_TYPE, L_NUMBER, L_STRING, L_COMMENT = 1, 2, 3, 4, 5, 6
NL = 6
# slots of the list `view` (1..NL are the layers)
V_GUTTER, V_CURSOR, V_POSITION, V_OUTPUT, V_STATUS, V_BUTTON, V_SELECTION, V_THUMB = 7, 8, 9, 10, 11, 12, 13, 14
V_SELECTION2 = 15     # the selection again, drawn one pixel to the right
NVIEW = 15

# highlight states
S_CODE, S_BLOCK_COMMENT, S_STRING, S_LINE_COMMENT = 0, 1, 2, 3
# character classes in char_kind (indexed by code + 1)
CK_DIGIT, CK_WORD = 1, 2

# key codes in the queue `keys`: printable characters by code, other keys as 1000 + key code
K_BACKSPACE, K_TAB, K_ENTER = 1008, 1009, 1013
K_PAGE_UP, K_PAGE_DOWN, K_END, K_HOME = 1033, 1034, 1035, 1036
K_LEFT, K_UP, K_RIGHT, K_DOWN, K_DELETE = 1037, 1038, 1039, 1040, 1046
K_SHIFT = 500         # added to a cursor key pressed with shift
# mouse events, each followed by the stage x and y of the mouse
K_PRESS, K_DRAG, K_BAR = 2000, 2001, 2002
# keys pressed with ctrl
K_SELECT_ALL, K_COPY, K_CUT, K_PASTE, K_SCROLL_UP, K_SCROLL_DOWN = 3001, 3002, 3003, 3004, 3005, 3006
K_ROWS = 4000         # K_ROWS + n: show n lines

TYPE_WORDS = "|int|char|void|short|long|signed|unsigned|float|double|struct|union|enum|const|volatile" \
             "|static|extern|auto|register|typedef|inline|restrict|_Bool|"
CONTROL_WORDS = "|if|else|while|for|do|return|break|continue|switch|case|default|goto|sizeof|"
PAD = "\u00a0" * 1000
SPACES = " " * 200
CURSOR = "\u258f"
SELECTION_PAD = "\u00a0" * 200   # the selection layer is drawn at half width: two spaces per column
BLOCKS = "\u2588" * 100

# ---------------------------------------------------------------------------
# Data

source = Array("source")
keys = Array("keys")
view = Array("view", NVIEW, "")
view_dirty = Array("view_dirty", NVIEW, 0)
hl = Array("hl")                    # NL layer strings per line
hl_begin = Array("hl_begin")        # highlight state at the start of each line (-1: not highlighted)
hl_end = Array("hl_end")            # highlight state at the end of each line
acc = Array("acc", NL, "")
acc_len = Array("acc_len", NL, 0)
char_kind = Array("char_kind", 128, 0)
clip = Array("clip")                # copied lines

ready = 0
row = 1               # cursor line, 1-based
col = 0               # characters before the cursor
want_col = 0          # column kept while moving up and down
top = 1               # first visible line
rows = ROWS           # visible lines
left = 0              # columns scrolled out on the left
redraw = 0            # 1: layers and gutter must be redrawn
follow = 1            # 1: scroll so that the cursor is visible
sel = 0               # 1: text between the anchor and the cursor is selected
sel_row = 1           # anchor of the selection
sel_col = 0
sel_shown = 0         # 1: the selection layer is not empty
sr1 = 0               # selection in order, set by sel_order()
sc1 = 0
sr2 = 0
sc2 = 0


# ---------------------------------------------------------------------------
# Highlighting


def emit(layer, s, i, j):
    """Put characters i..j-1 of s on a layer."""
    t = acc[layer]
    pad = i - 1 - acc_len[layer]
    if pad > 0:
        t = concat(t, substr(PAD, 1, pad))
    acc[layer] = concat(t, substr(s, i, j - 1))
    acc_len[layer] = j - 1


def highlight(r):
    s = source[r]
    n = strlen(s)
    st = S_CODE
    if r > 1:
        st = hl_end[r - 1]
    hl_begin[r] = st
    k = 1
    while k <= NL:
        acc[k] = ""
        acc_len[k] = 0
        k += 1
    q = 0
    skip = 0
    first = 1
    i = 1
    while i <= n:
        c = code_of(char_at(s, i))
        if c == 32 and skip == 0:
            i += 1
            continue
        j = i + skip
        skip = 0
        layer = L_PLAIN
        if st == S_BLOCK_COMMENT:
            layer = L_COMMENT
            while j <= n:
                d = code_of(char_at(s, j))
                if d == 32:
                    break
                j += 1
                if d == 42 and j <= n:
                    if code_of(char_at(s, j)) == 47:
                        j += 1
                        st = S_CODE
                        break
        elif st == S_STRING:
            layer = L_STRING
            while j <= n:
                d = code_of(char_at(s, j))
                if d == 32:
                    break
                j += 1
                if d == 92:
                    if j <= n:
                        j += 1
                elif d == q:
                    st = S_CODE
                    break
        elif st == S_LINE_COMMENT:
            layer = L_COMMENT
            while j <= n:
                if code_of(char_at(s, j)) == 32:
                    break
                j += 1
        else:
            j = i + 1
            d = 0
            if i < n:
                d = code_of(char_at(s, i + 1))
            if c == 47 and d == 47:
                st = S_LINE_COMMENT
                skip = 2
                continue
            if c == 47 and d == 42:
                st = S_BLOCK_COMMENT
                skip = 2
                continue
            if c == 34 or c == 39:
                st = S_STRING
                q = c
                skip = 1
                continue
            if c == 35 and first == 1:
                layer = L_KEYWORD
                while j <= n:
                    if char_kind[code_of(char_at(s, j)) + 1] == 0:
                        break
                    j += 1
            elif char_kind[c + 1] == CK_DIGIT:
                layer = L_NUMBER
                while j <= n:
                    d = code_of(char_at(s, j))
                    if char_kind[d + 1] == 0 and d != 46:
                        break
                    j += 1
            elif char_kind[c + 1] == CK_WORD:
                while j <= n:
                    if char_kind[code_of(char_at(s, j)) + 1] == 0:
                        break
                    j += 1
                w = concat(concat("|", substr(s, i, j - 1)), "|")
                if index_of(TYPE_WORDS, w) > 0:
                    layer = L_TYPE
                elif index_of(CONTROL_WORDS, w) > 0:
                    layer = L_KEYWORD
        emit(layer, s, i, j)
        first = 0
        i = j
    if st != S_BLOCK_COMMENT:
        st = S_CODE
    hl_end[r] = st
    base = (r - 1) * NL
    k = 1
    while k <= NL:
        hl[base + k] = acc[k]
        k += 1


def rehighlight(r):
    """Highlight line r and the following lines whose start state changed."""
    highlight(r)
    r += 1
    while r <= length(source):
        if hl_begin[r] == hl_end[r - 1]:
            return
        highlight(r)
        r += 1


# ---------------------------------------------------------------------------
# Lines


def insert_line(r, text):
    insert(source, r, text)
    insert(hl_begin, r, -1)
    insert(hl_end, r, S_CODE)
    base = (r - 1) * NL
    k = 1
    while k <= NL:
        insert(hl, base + 1, "")
        k += 1


def remove_line(r):
    remove(source, r)
    remove(hl_begin, r)
    remove(hl_end, r)
    base = (r - 1) * NL
    k = 1
    while k <= NL:
        remove(hl, base + 1)
        k += 1


def head(s, n):
    """The first n characters of s."""
    if n <= 0:
        return ""
    return substr(s, 1, n)


def tail(s, n):
    """The characters of s after the first n."""
    m = strlen(s)
    if n >= m:
        return ""
    return substr(s, n + 1, m)


def indent_of(s):
    n = strlen(s)
    i = 0
    while i < n:
        if code_of(char_at(s, i + 1)) != 32:
            return i
        i += 1
    return n


# ---------------------------------------------------------------------------
# Editing


def type_char(c):
    global col, redraw
    s = source[row]
    a = head(s, col)
    b = tail(s, col)
    if c == 125 and col >= 4:
        ind = indent_of(a)
        if ind == col:
            a = head(a, col - 4)
            col -= 4
    source[row] = concat(concat(a, char_of(c)), b)
    col += 1
    rehighlight(row)
    redraw = 1


def type_tab():
    global col, redraw
    s = source[row]
    n = 4 - col % 4
    a = head(s, col)
    b = tail(s, col)
    source[row] = concat(concat(a, substr(SPACES, 1, n)), b)
    col += n
    rehighlight(row)
    redraw = 1


def type_enter():
    global row, col, redraw
    s = source[row]
    a = head(s, col)
    b = tail(s, col)
    ind = indent_of(a)
    if ind > col:
        ind = col
    n = strlen(a)
    while n > 0:
        if code_of(char_at(a, n)) != 32:
            break
        n -= 1
    if n > 0:
        if code_of(char_at(a, n)) == 123:
            ind += 4
    source[row] = a
    pre = ""
    if ind > 0:
        pre = substr(SPACES, 1, ind)
    insert_line(row + 1, concat(pre, b))
    rehighlight(row)
    row += 1
    col = ind
    redraw = 1


def type_backspace():
    global row, col, redraw
    s = source[row]
    if col > 0:
        a = head(s, col - 1)
        b = tail(s, col)
        source[row] = concat(a, b)
        col -= 1
        rehighlight(row)
        redraw = 1
        return
    if row == 1:
        return
    p = source[row - 1]
    col = strlen(p)
    source[row - 1] = concat(p, s)
    remove_line(row)
    row -= 1
    rehighlight(row)
    redraw = 1


def type_delete():
    global redraw
    s = source[row]
    if col < strlen(s):
        a = head(s, col)
        b = tail(s, col + 1)
        source[row] = concat(a, b)
        rehighlight(row)
        redraw = 1
        return
    if row == length(source):
        return
    source[row] = concat(s, source[row + 1])
    remove_line(row + 1)
    rehighlight(row)
    redraw = 1


def move_to_row(r):
    global row, col
    if r < 1:
        r = 1
    if r > length(source):
        r = length(source)
    row = r
    col = want_col
    n = strlen(source[row])
    if col > n:
        col = n


def move_to_point(x, y, margin):
    """Move the cursor to a stage point, at most `margin` lines or columns outside the view."""
    global want_col
    r = top + (CODE_Y - y) // LINE_HEIGHT
    c = left + ((x - CODE_X) * 4 + 11) // 22
    if r < top - margin:
        r = top - margin
    if r > top + rows - 1 + margin:
        r = top + rows - 1 + margin
    if c > left + COLS + margin:
        c = left + COLS + margin
    if c < left - margin:
        c = left - margin
    if c < 0:
        c = 0
    want_col = c
    move_to_row(r)


def press(x, y):
    global sel, sel_row, sel_col
    move_to_point(x, y, 0)
    sel = 0
    sel_row = row
    sel_col = col


def drag(x, y):
    global sel
    move_to_point(x, y, 1)
    sel = 1
    if row == sel_row and col == sel_col:
        sel = 0


def max_top():
    m = length(source) - rows + 1
    if m < 1:
        return 1
    return m


def scroll_bar(y):
    global top, follow, redraw
    m = max_top()
    t = rows * LINE_HEIGHT - THUMB_HEIGHT
    top = 1 + ((CODE_Y - THUMB_HEIGHT // 2 - y) * (m - 1) * 2 + t) // (t * 2)
    follow = 0
    redraw = 1


# ---------------------------------------------------------------------------
# Selection


def sel_order():
    global sr1, sc1, sr2, sc2
    if sel_row < row or (sel_row == row and sel_col < col):
        sr1 = sel_row
        sc1 = sel_col
        sr2 = row
        sc2 = col
    else:
        sr1 = row
        sc1 = col
        sr2 = sel_row
        sc2 = sel_col


def delete_selection():
    global row, col, sel, redraw
    sel = 0
    sel_order()
    a = head(source[sr1], sc1)
    b = tail(source[sr2], sc2)
    source[sr1] = concat(a, b)
    r = sr2
    while r > sr1:
        remove_line(r)
        r -= 1
    row = sr1
    col = sc1
    rehighlight(row)
    redraw = 1


def copy_selection():
    sel_order()
    while length(clip) > 0:
        pop(clip)
    a = tail(source[sr1], sc1)
    if sr1 == sr2:
        b = head(a, sc2 - sc1)
        push(clip, b)
        return
    push(clip, a)
    r = sr1 + 1
    while r < sr2:
        push(clip, source[r])
        r += 1
    b = head(source[sr2], sc2)
    push(clip, b)


def paste():
    global row, col, redraw
    n = length(clip)
    if n == 0:
        return
    if sel == 1:
        delete_selection()
    s = source[row]
    a = head(s, col)
    b = tail(s, col)
    r = row
    if n == 1:
        source[row] = concat(concat(a, clip[1]), b)
        col += strlen(clip[1])
    else:
        source[row] = concat(a, clip[1])
        i = 2
        while i < n:
            insert_line(r + i - 1, clip[i])
            i += 1
        insert_line(r + n - 1, concat(clip[n], b))
        row = r + n - 1
        col = strlen(clip[n])
    rehighlight(r)
    redraw = 1


def select_all():
    global sel, sel_row, sel_col, row, col
    sel = 1
    sel_row = 1
    sel_col = 0
    row = length(source)
    col = strlen(source[row])


# ---------------------------------------------------------------------------
# Keys


def ctrl_key(k):
    global top, follow, redraw
    if k == K_SELECT_ALL:
        select_all()
    elif k == K_COPY:
        if sel == 1:
            copy_selection()
    elif k == K_CUT:
        if sel == 1:
            copy_selection()
            delete_selection()
    elif k == K_PASTE:
        paste()
    elif k == K_SCROLL_UP:
        top -= 1
        follow = 0
        redraw = 1
    elif k == K_SCROLL_DOWN:
        top += 1
        follow = 0
        redraw = 1


def move_key(k):
    global row, col, want_col, sel, sel_row, sel_col
    extend = 0
    if k > K_SHIFT + 1000:
        extend = 1
        k -= K_SHIFT
        if sel == 0:
            sel = 1
            sel_row = row
            sel_col = col
    else:
        sel = 0
    if k == K_LEFT:
        if col > 0:
            col -= 1
        elif row > 1:
            row -= 1
            col = strlen(source[row])
    elif k == K_RIGHT:
        if col < strlen(source[row]):
            col += 1
        elif row < length(source):
            row += 1
            col = 0
    elif k == K_HOME:
        ind = indent_of(source[row])
        if col == ind:
            col = 0
        else:
            col = ind
    elif k == K_END:
        col = strlen(source[row])
    if k == K_UP:
        move_to_row(row - 1)
    elif k == K_DOWN:
        move_to_row(row + 1)
    elif k == K_PAGE_UP:
        move_to_row(row - rows)
    elif k == K_PAGE_DOWN:
        move_to_row(row + rows)
    else:
        want_col = col
    if extend == 1 and row == sel_row and col == sel_col:
        sel = 0


def handle(k):
    """Apply one key from the queue."""
    global want_col, follow
    follow = 1
    if k > 3000:
        ctrl_key(k)
        return
    if k == K_BACKSPACE or k == K_DELETE:
        if sel == 1:
            delete_selection()
        elif k == K_BACKSPACE:
            type_backspace()
        else:
            type_delete()
        want_col = col
        return
    if k < 1000 or k == K_ENTER or k == K_TAB:
        if sel == 1:
            delete_selection()
        if k < 1000:
            type_char(k)
        elif k == K_ENTER:
            type_enter()
        else:
            type_tab()
        want_col = col
        return
    move_key(k)


# ---------------------------------------------------------------------------
# Drawing


def scroll():
    global top, left, redraw
    if follow == 1:
        if row < top:
            top = row
            redraw = 1
        if row >= top + rows:
            top = row - rows + 1
            redraw = 1
        if col < left:
            left = col
            redraw = 1
        if col > left + COLS - 2:
            left = col - COLS + 2
            redraw = 1
    m = max_top()
    if top > m:
        top = m
        redraw = 1
    if top < 1:
        top = 1
        redraw = 1


def draw_layers():
    k = 1
    while k <= NL:
        t = ""
        i = 0
        while i < rows:
            r = top + i
            if i > 0:
                t = concat(t, "\n")
            if r <= length(source):
                h = hl[(r - 1) * NL + k]
                n = strlen(h)
                if n > left:
                    if n > left + COLS:
                        n = left + COLS
                    t = concat(t, substr(h, left + 1, n))
            i += 1
        view[k] = t
        view_dirty[k] = 1
        k += 1
    t = ""
    i = 0
    while i < rows:
        r = top + i
        if i > 0:
            t = concat(t, "\n")
        if r <= length(source):
            t = concat(t, r)
        i += 1
    view[V_GUTTER] = t
    view_dirty[V_GUTTER] = 1
    y = HIDDEN_Y
    m = max_top()
    if m > 1:
        y = CODE_Y - THUMB_HEIGHT // 2 - (rows * LINE_HEIGHT - THUMB_HEIGHT) * (top - 1) // (m - 1)
    view[V_THUMB] = y
    view_dirty[V_THUMB] = 1


def draw_selection():
    global sel_shown
    sel_order()
    t = ""
    i = 0
    while i < rows:
        r = top + i
        if i > 0:
            t = concat(t, "\n")
        if sel == 1 and r >= sr1 and r <= sr2:
            a = 0
            if r == sr1:
                a = sc1
            b = sc2
            if r < sr2:
                b = strlen(source[r]) + 1
            if a < left:
                a = left
            if b > left + COLS:
                b = left + COLS
            if b > a:
                if a > left:
                    t = concat(t, substr(SELECTION_PAD, 1, (a - left) * 2))
                t = concat(t, substr(BLOCKS, 1, b - a))
        i += 1
    view[V_SELECTION] = t
    view_dirty[V_SELECTION] = 1
    view[V_SELECTION2] = t
    view_dirty[V_SELECTION2] = 1
    sel_shown = sel


def draw_cursor():
    t = ""
    i = top
    shown = 1
    if row < top or row >= top + rows or col < left or col > left + COLS:
        shown = 0
    while i < top + rows - 1:
        if i == row and shown == 1:
            p = head(PAD, col - left)
            t = concat(concat(t, p), CURSOR)
        t = concat(t, "\n")
        i += 1
    if i == row and shown == 1:
        p = head(PAD, col - left)
        t = concat(concat(t, p), CURSOR)
    view[V_CURSOR] = t
    view_dirty[V_CURSOR] = 1
    view[V_POSITION] = concat(concat(concat("줄 ", row), ", 칸 "), col + 1)
    view_dirty[V_POSITION] = 1


# ---------------------------------------------------------------------------
# Entry point


def setup():
    global ready, redraw
    c = 48
    while c <= 57:
        char_kind[c + 1] = CK_DIGIT
        c += 1
    c = 65
    while c <= 90:
        char_kind[c + 1] = CK_WORD
        char_kind[c + 33] = CK_WORD
        c += 1
    char_kind[96] = CK_WORD
    if length(source) == 0:
        push(source, "")
    r = 1
    while r <= length(source):
        push(hl_begin, -1)
        push(hl_end, S_CODE)
        k = 1
        while k <= NL:
            push(hl, "")
            k += 1
        highlight(r)
        r += 1
    ready = 1
    redraw = 1


def update():
    """Apply the queued keys and mouse events, and redraw what changed."""
    global redraw, rows, follow
    if ready == 0:
        setup()
    while length(keys) > 0:
        k = keys[1]
        remove(keys, 1)
        if k >= K_PRESS and k <= K_BAR:
            x = keys[1]
            y = keys[2]
            remove(keys, 1)
            remove(keys, 1)
            if k == K_PRESS:
                press(x, y)
            elif k == K_DRAG:
                drag(x, y)
            else:
                scroll_bar(y)
        elif k > K_ROWS:
            rows = k - K_ROWS
            follow = 0
            redraw = 1
        else:
            handle(k)
    scroll()
    if redraw == 1:
        draw_layers()
    if redraw == 1 or sel == 1 or sel_shown == 1:
        draw_selection()
    redraw = 0
    draw_cursor()
