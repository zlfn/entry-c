"""A Python-embedded language for code that must run inside Entry.

A DSL module is ordinary Python that uses only the constructs below. It runs
directly in Python with the runtime helpers in this file, and `lower()` turns
the same source into an Entry state machine (see compiler.md).

Module level:
    NAME = <int or str>          constant, or a global variable if a function declares it `global`
    NAME = Array("list", n, v)   an Entry list (1-based), n items initialised to v
    NAME = Array("list", values=[...])   an Entry list with the given items

Inside functions:
    statements   x = e, x += e, a[i] = e, if/elif/else, while, break, continue,
                 return [e], pass, global, calls
    expressions  int and str literals, names, a[i], + - * // %, unary -,
                 comparisons (one operator), and/or/not (conditions only),
                 TABLE["key"] for a module-level dict (evaluated when lowering),
                 builtin calls; calls to DSL functions only as a whole statement:
                 f(...), x = f(...), a[i] = f(...), return f(...)
    statements   push(a, v), pop(a), insert(a, i, v), remove(a, i), halt(),
                 reset_globals() (every global variable back to its initial value)
    strings      only through the string builtins; compare character codes, not characters
"""

import ast
import heapq
import inspect

import entgen as E

# Characters by code, 1-based: tab, newline, carriage return and 32..126. Other codes hold DEL.
CODE_TABLE = "".join(chr(c) if c in (9, 10, 13) or 32 <= c <= 126 else "\x7f" for c in range(1, 127))


# ---------------------------------------------------------------------------
# Python runtime


class DSLError(Exception):
    pass


class Array:
    def __init__(self, name, size=0, init=0, values=None):
        self.name = name
        self.initial = list(values) if values is not None else [init] * size
        self.data = list(self.initial)

    def reset(self):
        self.data = list(self.initial)

    def _check(self, i):
        if not (isinstance(i, int) and 1 <= i <= len(self.data)):
            raise DSLError(f"{self.name}[{i}] out of range (length {len(self.data)})")

    def __getitem__(self, i):
        self._check(i)
        return self.data[i - 1]

    def __setitem__(self, i, v):
        self._check(i)
        self.data[i - 1] = v


def _s(x):
    return x if isinstance(x, str) else str(x)


def length(a):
    return len(a.data)


def push(a, v):
    a.data.append(v)


def pop(a):
    a.data.pop()


def insert(a, i, v):
    if not (isinstance(i, int) and 1 <= i <= len(a.data) + 1):
        raise DSLError(f"insert({a.name}, {i}) out of range (length {len(a.data)})")
    a.data.insert(i - 1, v)


def remove(a, i):
    a._check(i)
    del a.data[i - 1]


def strlen(s):  # noqa: F811
    return len(_s(s))


def char_at(s, i):  # noqa: F811
    s = _s(s)
    if not 1 <= i <= len(s):
        raise DSLError(f"char_at({s!r}, {i}) out of range")
    return s[i - 1]


def index_of(s, t):  # noqa: F811
    return _s(s).find(_s(t)) + 1


def substr(s, a, b):  # noqa: F811
    s = _s(s)
    lo, hi = min(a, b) - 1, max(a, b) - 1
    if lo < 0 or hi > len(s) - 1:
        raise DSLError(f"substr({s!r}, {a}, {b}) out of range")
    return s[lo:hi + 1]


def concat(a, b):  # noqa: F811
    return _s(a) + _s(b)


def code_of(ch):
    return CODE_TABLE.find(_s(ch)) + 1 if ch != "" else 0


def char_of(code):
    return char_at(CODE_TABLE, code)


def _initial_globals(module_globals):
    tree = ast.parse(open(module_globals["__file__"], encoding="utf-8").read())
    declared = {name for n in ast.walk(tree) if isinstance(n, ast.Global) for name in n.names}
    values = {name: 0 for name in declared}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            name = n.targets[0].id
            if name in declared:
                try:
                    values[name] = ast.literal_eval(n.value)
                except ValueError:
                    pass
    return values


def reset_globals():
    """Set every global variable of the calling module back to its initial value."""
    g = inspect.currentframe().f_back.f_globals
    g.update(_initial_globals(g))


class Halt(Exception):
    pass


def halt():
    """Stop the state machine."""
    raise Halt()


# ---------------------------------------------------------------------------
# Lowering to an Entry state machine

STATE, DEPTH, RET = 1, 2, 3   # slots of the list `cv`
CV_SLOTS = 3
FRAME_DEPTH = 500
INLINE_SIZE, INLINE_TOTAL = 100, 1500   # AST nodes of a function inlined at every call, and of all its copies
THREAD_SIZE = 40   # blocks of a state copied into each state that ends by going to it

ARITH = {ast.Add: E.add, ast.Sub: E.sub, ast.Mult: E.mul, ast.FloorDiv: E.quot, ast.Mod: E.mod}
COMPARE = {ast.Eq: "=", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}
FAULTING = {"char_at", "substr"}


class Func:
    def __init__(self, node, global_names):
        self.node = node
        self.name = node.name
        self.params = [a.arg for a in node.args.args]
        declared = set()
        names = list(self.params)
        for n in ast.walk(node):
            if isinstance(n, ast.Global):
                declared.update(n.names)
        for n in ast.walk(node):
            targets = []
            if isinstance(n, ast.Assign):
                targets = n.targets
            elif isinstance(n, ast.AugAssign):
                targets = [n.target]
            for t in targets:
                if isinstance(t, ast.Name) and t.id not in declared and t.id not in names:
                    names.append(t.id)
        self.globals = declared
        self.slots = {n: i for i, n in enumerate(names)}
        self.entry = None

    def flag(self):
        name = f"__flag{len(self.slots)}"
        self.slots[name] = len(self.slots)
        return name


class _If:
    """An if block whose branches are still being filled; made into Entry blocks by _materialize."""

    def __init__(self, c):
        self.c, self.then, self.els = c, [], []


def _materialize(stmts):
    out = []
    for s in stmts:
        if not isinstance(s, _If):
            out.append(s)
            continue
        t, f = _materialize(s.then), _materialize(s.els)
        if t and f:
            out.append(E.if_else(s.c, t, f))
        elif t:
            out.append(E.if_(s.c, t))
        elif f:
            out.append(E.if_(E.not_(s.c), f))
    return out


def _retree(node, new):
    """The Huffman tree as (left, right, first state of right) with leaves in state order."""
    if isinstance(node, int):
        return new[node]
    a, b = _retree(node[0], new), _retree(node[1], new)
    if _first(a) > _first(b):
        a, b = b, a
    return (a, b, _first(b))


def _prune(t, live):
    if isinstance(t, int):
        return t if t in live else None
    a, b = _prune(t[0], live), _prune(t[1], live)
    if a is None or b is None:
        return b if a is None else a
    return (a, b, _first(b))


def _first(t):
    return t if isinstance(t, int) else _first(t[0])


def _find_cycle(graph):
    """Some cycle of graph {node: [successors]} as a list of nodes, or None."""
    color = {}
    for root in sorted(graph):
        if root in color:
            continue
        stack = [(root, iter(graph[root]))]
        path = [root]
        color[root] = 1
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                stack.pop()
                path.pop()
                color[node] = 2
            elif color.get(nxt) == 1:
                return path[path.index(nxt):]
            elif nxt not in color:
                color[nxt] = 1
                path.append(nxt)
                stack.append((nxt, iter(graph[nxt])))
    return None


def line_counts(run, filename):
    """{(function name, line): times run} for the functions of the file that run() executes in Python."""
    import sys
    counts = {}

    def local(frame, event, arg):
        if event == "line":
            key = (frame.f_code.co_name, frame.f_lineno)
            counts[key] = counts.get(key, 0) + 1
        return local

    def trace(frame, event, arg):
        if frame.f_code.co_filename != filename:
            return None
        key = (frame.f_code.co_name, frame.f_code.co_firstlineno)
        counts[key] = counts.get(key, 0) + 1
        return local
    sys.settrace(trace)
    try:
        run()
    finally:
        sys.settrace(None)
    return counts


class Lowering:
    """Lower the functions of a DSL module into Entry blocks for one state machine."""

    def __init__(self, module, extra_builtins=None, prefix="c", extra_exprs=None, weights=None):
        """extra_builtins: name -> (function from argument blocks to statements, whether it ends the block).
        extra_exprs: name -> function from argument blocks to a value block.
        weights: (function name, line) -> how often it runs (see line_counts); shapes the state dispatch.
        prefix names the machine's lists and functions."""
        self.module = module
        self.exprs = dict(extra_exprs or {})
        self.prefix = prefix
        self.V, self.G, self.L, self.R = (f"{prefix}{x}" for x in "vglr")
        tree = ast.parse(inspect.getsource(module))
        self.globals = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Global):
                self.globals.update(n.names)
        self.global_slot = {name: i + 1 for i, name in enumerate(sorted(self.globals))}
        self.initial = {}
        for n in tree.body:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                try:
                    v = ast.literal_eval(n.value)
                except ValueError:
                    continue
                if isinstance(v, (int, str)) and not isinstance(v, bool):
                    self.initial[n.targets[0].id] = v
        self.funcs = {n.name: Func(n, self.globals) for n in tree.body if isinstance(n, ast.FunctionDef)}
        self.arrays = {name: v for name, v in vars(module).items() if isinstance(v, Array)}
        self.builtins = dict(extra_builtins or {})
        self.state_refs = []
        self.blocks = {0: [E.setitem(self.V, STATE, self.state_lit(0))]}
        self.origin = {0: ("", 0)}
        self.framed = self._recursive()
        self.inlined = self._inlined()
        self.flat = self._flat()
        self.static_slots = {}
        self.nframe = 1
        for f in self.funcs.values():
            if f.name not in self.inlined:
                f.entry = self._new_block()
        for f in self.funcs.values():
            if f.name not in self.inlined:
                _FuncLowering(self, f).run()
        self.blocks = {n: _materialize(b) for n, b in self.blocks.items()}
        self._renumber(weights or {})
        self._thread()

    def state_lit(self, n):
        """A number block holding state n; renumbered with the states."""
        b = E.lit(n)
        self.state_refs.append(b)
        return b

    def _renumber(self, weights):
        """Number the states by the leaves of a Huffman tree over their weights, so that the dispatch
        reaches frequent states in fewer comparisons. State 0 stays 0."""
        share = {}
        for o in self.origin.values():
            share[o] = share.get(o, 0) + 1
        w = {i: weights.get(self.origin[i], 0) / share[self.origin[i]] for i in self.blocks}
        floor = sum(w.values()) / len(w) / 4 or 1
        heap = [(w[i] + floor, i, i) for i in self.blocks]
        heapq.heapify(heap)
        tick = len(heap)
        while len(heap) > 1:
            w1, _, a = heapq.heappop(heap)
            w2, _, b = heapq.heappop(heap)
            heapq.heappush(heap, (w1 + w2, tick, (a, b)))
            tick += 1

        def ordered(node):
            if isinstance(node, int):
                return [node]
            a, b = ordered(node[0]), ordered(node[1])
            return b + a if b[0] == 0 else a + b
        order = ordered(heap[0][2])
        new = {old: i for i, old in enumerate(order)}
        for b in self.state_refs:
            b["params"][0] = str(new[int(b["params"][0])])
        self.tree = _retree(heap[0][2], new)
        self.blocks = {new[i]: b for i, b in self.blocks.items()}
        self.origin = {new[i]: o for i, o in self.origin.items()}
        for f in self.funcs.values():
            if f.entry is not None:
                f.entry = new[f.entry]

    def _thread(self):
        """Replace a final `state = n` by the blocks of state n when they are few, saving a dispatch."""
        state = E.setitem(self.V, STATE, 0)["params"][:2]
        size = {i: E.count_blocks(b) for i, b in self.blocks.items()}

        def target(st):
            p = st["params"]
            if st["type"] == "change_value_list_index" and p[:2] == state and p[2]["type"] == "number":
                n = int(p[2]["params"][0])
                if n != 0 and size[n] <= THREAD_SIZE:
                    return n
            return None

        def thread(stmts):
            last = stmts[-1]
            n = target(last)
            if n is not None:
                return stmts[:-1] + orig[n]
            if last["type"] == "if_else":
                return stmts[:-1] + [dict(last, statements=[thread(b) for b in last["statements"]])]
            if last["type"] == "_if":
                return stmts[:-1] + [dict(last, statements=[thread(last["statements"][0])])]
            return stmts
        orig = self.blocks
        self.blocks = {i: thread(b) for i, b in orig.items()}
        refs = {id(b) for b in self.state_refs}
        live = {0} | {f.entry for f in self.funcs.values() if f.entry is not None}

        def walk(x):
            if isinstance(x, dict):
                if id(x) in refs:
                    live.add(int(x["params"][0]))
                for v in x.get("params") or []:
                    walk(v)
                for v in x.get("statements") or []:
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(list(self.blocks.values()))
        self.blocks = {i: b for i, b in self.blocks.items() if i in live}
        self.tree = _prune(self.tree, live)

    def _recursive(self):
        """Names of the functions that can be active more than once (on a cycle of the call graph)."""
        calls = {f.name: {n.func.id for n in ast.walk(f.node) if isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Name) and n.func.id in self.funcs}
                 for f in self.funcs.values()}
        out = set()
        for name in calls:
            seen, todo = set(), list(calls[name])
            while todo:
                g = todo.pop()
                if g not in seen:
                    seen.add(g)
                    todo.extend(calls[g])
            if name in seen:
                out.add(name)
        return out

    def _inlined(self):
        """Names of the functions lowered into each caller instead of called: those called from one place,
        the small ones and the ones with few copies, leaving out enough to break every cycle among them."""
        calls = {name: [n.func.id for n in ast.walk(f.node) if isinstance(n, ast.Call)
                        and isinstance(n.func, ast.Name) and n.func.id in self.funcs]
                 for name, f in self.funcs.items()}
        sites, size = {}, {}
        for name, f in self.funcs.items():
            size[name] = sum(1 for _ in ast.walk(f.node))
            for g in calls[name]:
                sites[g] = sites.get(g, 0) + 1
        def fits(name, n):
            return sites[name] == 1 or n <= INLINE_SIZE or sites[name] * n <= INLINE_TOTAL
        out = {name for name in self.funcs if name in sites and fits(name, size[name])}
        while True:
            cycle = _find_cycle({name: [g for g in calls[name] if g in out] for name in out})
            if not cycle:
                break
            out.discard(max(cycle, key=lambda n: (sites[n] * size[n], n)))
        while True:
            memo = {}

            def expanded(name):
                if name not in memo:
                    memo[name] = size[name] + sum(expanded(g) for g in calls[name] if g in out)
                return memo[name]
            keep = {name for name in out if fits(name, expanded(name))}
            if keep == out:
                return out
            out = keep

    def _flat(self):
        """Inlined functions that never leave the state they are inlined into."""
        flat = set(self.inlined)
        changed = True
        while changed:
            changed = False
            for name in list(flat):
                for n in ast.walk(self.funcs[name].node):
                    if isinstance(n, (ast.While, ast.For)) or isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                            and (n.func.id in self.funcs and n.func.id not in flat or n.func.id == "halt"
                                 or n.func.id in self.builtins and self.builtins[n.func.id][1]):
                        flat.discard(name)
                        changed = True
                        break
        return flat

    def local(self, f, name):
        """(list, index) of the local variable name of f."""
        if f.name in self.framed:
            k = (name if isinstance(name, int) else f.slots[name]) + 1
            self.nframe = max(self.nframe, k)
            return f"{self.prefix}f{k}", E.item(self.V, DEPTH)
        key = (f.name, name)
        if key not in self.static_slots:
            self.static_slots[key] = len(self.static_slots) + 1
        return self.L, E.lit(self.static_slots[key])

    def call_stmts(self, callee, args, cont):
        """Statements that pass args (value blocks) to callee and enter it; it returns to state cont."""
        if callee.name not in self.framed:
            return [E.setitem(*self.local(callee, p), a) for p, a in zip(callee.params, args)] + \
                [E.setitem(*self.local(callee, "__ret"), self.state_lit(cont)),
                 E.setitem(self.V, STATE, self.state_lit(callee.entry))]
        nxt = lambda: E.add(E.item(self.V, DEPTH), 1)  # noqa: E731
        return [E.setitem(self.local(callee, p)[0], nxt(), a) for p, a in zip(callee.params, args)] + \
            [E.setitem(self.R, nxt(), self.state_lit(cont)), E.setitem(self.V, DEPTH, nxt()),
             E.setitem(self.V, STATE, self.state_lit(callee.entry))]

    def hot_lists(self):
        """The machine's lists, most used first."""
        uses = {}

        def walk(x):
            if isinstance(x, dict):
                params = x.get("params") or []
                for v in params:
                    if isinstance(v, str) and v.startswith("l") and v in self._list_names:
                        uses[v] = uses.get(v, 0) + 1
                for v in params:
                    walk(v)
                for st in x.get("statements") or []:
                    walk(st)
            elif isinstance(x, list):
                for y in x:
                    walk(y)
        names = [self.V, self.R] + [f"{self.prefix}f{k}" for k in range(1, self.nframe + 1)] + [self.L, self.G] + \
            [a.name for a in self.arrays.values()]
        self._list_names = {E.list_id(n): n for n in names}
        for b in self.blocks.values():
            walk(b)
        count = {self._list_names[i]: n for i, n in uses.items()}
        return [self.V] + sorted(names[1:], key=lambda n: -count.get(n, 0))

    def _new_block(self):
        n = len(self.blocks)
        self.blocks[n] = None
        return n

    # -- values ------------------------------------------------------------

    def module_value(self, name, line):
        if name in self.initial:
            return E.lit(self.initial[name])
        v = getattr(self.module, name, None)
        if isinstance(v, bool) or not isinstance(v, (int, str)):
            raise SyntaxError(f"line {line}: {name} is not a constant")
        return E.lit(v)

    # -- Entry side ----------------------------------------------------------

    def add_to(self, p, main, max_steps=4096):
        """Add lists and functions to project p; returns (init, run) Entry functions.
        run executes up to max_steps steps (a power of two, at least 16)."""
        p.add_list(self.V, [0] * CV_SLOTS)
        p.add_list(self.R, [0] * FRAME_DEPTH)
        for k in range(1, self.nframe + 1):
            p.add_list(f"{self.prefix}f{k}", [0] * FRAME_DEPTH)
        p.add_list(self.L, [0] * max(1, len(self.static_slots)))
        p.add_list(self.G, [self.initial.get(n, 0) for n in sorted(self.globals)] or [0])
        for a in self.arrays.values():
            if not p.has_list(a.name):
                p.add_list(a.name, list(a.initial))
        step = p.define_function(f"{self.prefix}step", ["state"])
        step.body = self._dispatch(step.arg("state"), self.tree)
        chunk = p.define_function(f"{self.prefix}chunk")
        chunk.body = [E.if_(E.cmp(E.item(self.V, STATE), "!=", 0), [step.call(E.item(self.V, STATE))] * 16)]
        run, size = chunk, 16
        while size < max_steps:
            inner, size = run, size * 2
            run = p.define_function(f"{self.prefix}run_{size}")
            run.body = [inner.call(), inner.call()]
        init = p.define_function(f"{self.prefix}init")
        init.body = [E.setitem(self.V, DEPTH, 0)] + self.call_stmts(self.funcs[main], [], 0)
        return init, run

    def _dispatch(self, state, tree):
        if isinstance(tree, int):
            return self.blocks[tree]
        return [E.if_else(E.cmp(state, "<", tree[2]), self._dispatch(state, tree[0]), self._dispatch(state, tree[1]))]

    def block_count(self):
        return len(self.blocks)


class _FuncLowering:
    def __init__(self, low, func):
        self.low = low
        self.f = self.root = func
        self.base = None
        self.top = len(func.slots) if func.name in low.framed else 0
        self.cur = None
        self.loops = []
        self.line = func.node.lineno
        self.inl = None
        self.starts = self.closes = 0

    def state_is(self, n):
        return E.setitem(self.low.V, STATE, self.low.state_lit(n))

    # -- blocks --------------------------------------------------------------

    def start(self, block_id):
        self.starts += 1
        self.cur = self.low.blocks[block_id] = []
        self.low.origin[block_id] = (self.f.name, self.line)

    def close(self, stmts):
        self.closes += 1
        self.cur.extend(stmts)
        self.cur = None

    def goto(self, target):
        self.close([self.state_is(target)])

    def ensure_open(self):
        if self.cur is None:
            self.start(self.low._new_block())

    def run(self):
        self.start(self.f.entry)
        self.stmts(self.f.node.body)
        if self.cur is not None:
            self.close(self.ret_stmts(E.lit(0)))

    # -- variables -----------------------------------------------------------

    def is_local(self, name):
        return name in self.f.slots and name not in self.f.globals

    def ref(self, name):
        return self.var(self.f, self.base, name)

    def var(self, f, base, name):
        """A recursive function inlined here keeps its variables from slot base of the frame
        of the function being lowered."""
        if base is None:
            return self.low.local(f, name)
        k = base + f.slots[name]
        return self.low.local(self.root, k if self.root.name in self.low.framed else ("#", k))

    def load(self, node):
        name = node.id
        if self.is_local(name):
            return E.item(*self.ref(name))
        if name in self.low.globals:
            return E.item(self.low.G, self.low.global_slot[name])
        return self.low.module_value(name, node.lineno)

    def store(self, target, value):
        if isinstance(target, ast.Name):
            if self.is_local(target.id):
                return E.setitem(*self.ref(target.id), value)
            if target.id in self.low.globals:
                return E.setitem(self.low.G, self.low.global_slot[target.id], value)
            raise SyntaxError(f"line {target.lineno}: cannot assign to {target.id}")
        if isinstance(target, ast.Subscript):
            return E.setitem(self.array(target.value), self.expr(target.slice), value)
        raise SyntaxError(f"line {target.lineno}: unsupported assignment target")

    def array(self, node):
        if not (isinstance(node, ast.Name) and node.id in self.low.arrays):
            raise SyntaxError(f"line {node.lineno}: not an Array")
        return self.low.arrays[node.id].name

    # -- expressions ---------------------------------------------------------

    def expr(self, e):
        if isinstance(e, ast.Constant):
            if isinstance(e.value, bool) or not isinstance(e.value, (int, str)):
                raise SyntaxError(f"line {e.lineno}: unsupported constant")
            return E.lit(e.value)
        if isinstance(e, ast.Name):
            return self.load(e)
        if isinstance(e, ast.BinOp) and type(e.op) in ARITH:
            return ARITH[type(e.op)](self.expr(e.left), self.expr(e.right))
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.USub):
            if isinstance(e.operand, ast.Constant) and isinstance(e.operand.value, int):
                return E.lit(-e.operand.value)
            return E.sub(0, self.expr(e.operand))
        if isinstance(e, ast.Subscript):
            table = getattr(self.low.module, e.value.id, None) if isinstance(e.value, ast.Name) else None
            if isinstance(table, dict) and isinstance(e.slice, ast.Constant):
                return E.lit(table[e.slice.value])
            return E.item(self.array(e.value), self.expr(e.slice))
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Name):
            return self.builtin_expr(e)
        raise SyntaxError(f"line {e.lineno}: unsupported expression {ast.dump(e)[:60]}")

    def builtin_expr(self, e):
        name, args = e.func.id, e.args
        a = [self.expr(x) for x in args] if name != "length" else []
        if name == "strlen": return E.strlen(a[0])
        if name == "char_at": return E.char_at(a[0], a[1])
        if name == "index_of": return E.index_of(a[0], a[1])
        if name == "substr": return E.substr(a[0], a[1], a[2])
        if name == "concat": return E.concat(a[0], a[1])
        if name == "code_of": return E.index_of(CODE_TABLE, a[0])
        if name == "char_of": return E.char_at(CODE_TABLE, a[0])
        if name == "length": return E.list_len(self.array(args[0]))
        if name in self.low.exprs:
            return self.low.exprs[name](*a)
        if name in self.low.funcs:
            raise SyntaxError(f"line {e.lineno}: call {name}() only as a whole statement")
        raise SyntaxError(f"line {e.lineno}: unknown builtin {name}")

    # -- conditions ----------------------------------------------------------

    def safe(self, e):
        for n in ast.walk(e):
            if isinstance(n, ast.Subscript):
                return False
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FAULTING:
                return False
        return True

    def simple_cond(self, e):
        if isinstance(e, ast.Constant) and e.value is True:
            return E.True_()
        if isinstance(e, ast.Compare):
            if len(e.ops) != 1 or type(e.ops[0]) not in COMPARE:
                raise SyntaxError(f"line {e.lineno}: use a single comparison")
            return E.cmp(self.expr(e.left), COMPARE[type(e.ops[0])], self.expr(e.comparators[0]))
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
            return E.not_(self.simple_cond(e.operand))
        if isinstance(e, ast.BoolOp):
            parts = [self.simple_cond(v) for v in e.values]
            join = E.and_ if isinstance(e.op, ast.And) else E.or_
            out = parts[0]
            for p in parts[1:]:
                out = join(out, p)
            return out
        return E.cmp(self.expr(e), "!=", 0)

    def guard(self, e, then):
        """Statements that run `then` only if e holds, evaluating e with short-circuit."""
        if self.safe(e) or not isinstance(e, (ast.BoolOp, ast.UnaryOp)):
            return [E.if_(self.simple_cond(e), then)]
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
            flag = self.f.flag()
            st = lambda v: E.setitem(*self.ref(flag), v)  # noqa: E731
            return [st(1)] + self.guard(e.operand, [st(0)]) + \
                [E.if_(E.cmp(E.item(*self.ref(flag)), "=", 1), then)]
        if isinstance(e.op, ast.And):
            inner = then
            for v in reversed(e.values):
                inner = self.guard(v, inner)
            return inner
        flag = self.f.flag()
        st = lambda v: E.setitem(*self.ref(flag), v)  # noqa: E731
        is_zero = E.cmp(E.item(*self.ref(flag)), "=", 0)
        out = [st(0)] + self.guard(e.values[0], [st(1)])
        for v in e.values[1:]:
            out += [E.if_(is_zero, self.guard(v, [st(1)]))]
        return out + [E.if_(E.cmp(E.item(*self.ref(flag)), "=", 1), then)]

    def cond(self, e):
        """(setup statements, condition block)."""
        if self.safe(e) or not isinstance(e, (ast.BoolOp, ast.UnaryOp)):
            return [], self.simple_cond(e)
        flag = self.f.flag()
        st = lambda v: E.setitem(*self.ref(flag), v)  # noqa: E731
        return [st(0)] + self.guard(e, [st(1)]), E.cmp(E.item(*self.ref(flag)), "=", 1)

    # -- statements ----------------------------------------------------------

    def is_dsl_call(self, e):
        return isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in self.low.funcs

    def stmts(self, body):
        for s in body:
            self.ensure_open()
            self.stmt(s)

    def stmt(self, s):
        self.line = s.lineno
        if isinstance(s, (ast.Global, ast.Pass)):
            return
        if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
            return
        if isinstance(s, ast.Assign):
            if len(s.targets) != 1:
                raise SyntaxError(f"line {s.lineno}: one assignment target only")
            if self.is_dsl_call(s.value):
                return self.call(s.value, s.targets[0])
            self.cur.append(self.store(s.targets[0], self.expr(s.value)))
            return
        if isinstance(s, ast.AugAssign):
            if type(s.op) not in ARITH:
                raise SyntaxError(f"line {s.lineno}: unsupported operator")
            target_value = self.expr(s.target if not isinstance(s.target, ast.Name) else
                                     ast.Name(id=s.target.id, ctx=ast.Load(), lineno=s.lineno))
            self.cur.append(self.store(s.target, ARITH[type(s.op)](target_value, self.expr(s.value))))
            return
        if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call):
            if self.is_dsl_call(s.value):
                return self.call(s.value, None)
            return self.builtin_stmt(s.value)
        if isinstance(s, ast.If):
            return self.if_stmt(s)
        if isinstance(s, ast.While):
            return self.while_stmt(s)
        if isinstance(s, ast.Break):
            if not self.loops:
                raise SyntaxError(f"line {s.lineno}: break outside a loop")
            return self.goto(self.loops[-1][2])
        if isinstance(s, ast.Continue):
            if not self.loops:
                raise SyntaxError(f"line {s.lineno}: continue outside a loop")
            return self.close(self.loop_test(*self.loops[-1]))
        if isinstance(s, ast.Return):
            if self.inl is not None:
                return self.inline_return(s.value)
            if s.value is not None and self.is_dsl_call(s.value):
                self.call(s.value, lambda v: E.setitem(self.low.V, RET, v))
                return self.close(self.ret_stmts(None))
            return self.close(self.ret_stmts(E.lit(0) if s.value is None else self.expr(s.value)))
        raise SyntaxError(f"line {s.lineno}: unsupported statement {type(s).__name__}")

    def terminates(self, name):
        return name == "halt" or (name in self.low.builtins and self.low.builtins[name][1])

    def builtin_stmt(self, c):
        name = c.func.id if isinstance(c.func, ast.Name) else None
        if name == "push":
            self.cur.append(E.append(self.array(c.args[0]), self.expr(c.args[1])))
            return
        if name == "pop":
            lst = self.array(c.args[0])
            self.cur.append(E.remove_at(lst, E.list_len(lst)))
            return
        if name == "insert":
            self.cur.append(E.insert_at(self.array(c.args[0]), self.expr(c.args[1]), self.expr(c.args[2])))
            return
        if name == "remove":
            self.cur.append(E.remove_at(self.array(c.args[0]), self.expr(c.args[1])))
            return
        if name == "halt":
            return self.close([self.state_is(0)])
        if name == "reset_globals":
            self.cur.extend(E.setitem(self.low.G, slot, self.low.initial.get(n, 0))
                            for n, slot in sorted(self.low.global_slot.items(), key=lambda x: x[1]))
            return
        if name in self.low.builtins:
            lower, terminates = self.low.builtins[name]
            stmts = lower(*[self.expr(a) for a in c.args])
            if terminates:
                return self.close(stmts)
            self.cur.extend(stmts)
            return
        raise SyntaxError(f"line {c.lineno}: unknown statement call {name}")

    def inline_ok(self, body):
        for s in body:
            for n in ast.walk(s):
                if isinstance(n, (ast.While, ast.For)) or self.is_dsl_call(n) and n.func.id not in self.low.flat:
                    return False
        return True

    def if_stmt(self, s):
        setup, c = self.cond(s.test)
        self.cur.extend(setup)
        node = _If(c)
        self.cur.append(node)
        after = self.cur
        ends = []
        for lst, body in ((node.then, s.body), (node.els, s.orelse)):
            self.cur = lst
            if self.inline_ok(body):
                for st in body:
                    if self.cur is None:
                        break
                    self.stmt(st)
            else:
                block = self.low._new_block()
                lst.append(self.state_is(block))
                self.line = body[0].lineno
                self.start(block)
                self.stmts(body)
            if self.cur is not None:
                ends.append(self.cur)
        if len(ends) == 2 and ends[0] is node.then and ends[1] is node.els:
            self.cur = after
        elif len(ends) == 2:
            join = self.low._new_block()
            for end in ends:
                end.append(self.state_is(join))
            self.line = s.lineno
            self.start(join)
        else:
            self.cur = ends[0] if ends else None

    def loop_test(self, test, body, exit_):
        if isinstance(test, ast.Constant) and test.value is True:
            return [self.state_is(body)]
        setup, c = self.cond(test)
        return setup + [E.if_else(c, [self.state_is(body)], [self.state_is(exit_)])]

    def while_stmt(self, s):
        if s.orelse:
            raise SyntaxError(f"line {s.lineno}: while/else is not supported")
        body = self.low._new_block()
        exit_ = self.low._new_block()
        loop = (s.test, body, exit_)
        self.close(self.loop_test(*loop))
        self.loops.append(loop)
        self.line = s.body[0].lineno
        self.start(body)
        self.stmts(s.body)
        if self.cur is not None:
            self.close(self.loop_test(*loop))
        self.loops.pop()
        self.line = s.lineno
        self.start(exit_)

    def call(self, c, target):
        """target: None, an assignment target, or a function from the value block to a statement."""
        callee = self.low.funcs[c.func.id]
        if len(c.args) != len(callee.params):
            raise SyntaxError(f"line {c.lineno}: {callee.name}() takes {len(callee.params)} arguments")
        put = self.putter(target)
        if callee.name in self.low.inlined:
            return self.inline_call(callee, c.args, put)
        cont = self.low._new_block()
        stmts = self.low.call_stmts(callee, [self.expr(a) for a in c.args], cont)
        self.close(stmts)
        self.start(cont)
        if put is not None:
            self.cur.append(put(E.item(self.low.V, RET)))

    def putter(self, target):
        if target is None or callable(target):
            return target
        here = (self.f, self.base)

        def put(v):
            saved = (self.f, self.base)
            self.f, self.base = here
            try:
                return self.store(target, v)
            finally:
                self.f, self.base = saved
        return put

    def inline_call(self, callee, args, put):
        base, top = None, self.top
        if callee.name in self.low.framed:
            base, top = self.top, self.top + len(callee.slots)
        self.cur.extend(E.setitem(*self.var(callee, base, p), self.expr(a)) for p, a in zip(callee.params, args))
        site = self.cur
        saved = (self.f, self.loops, self.inl, self.starts, self.closes, self.line, self.base, self.top)
        self.f, self.loops, self.inl, self.base, self.top = callee, [], {"put": put, "exits": []}, base, top
        self.stmts(callee.node.body)
        if self.cur is not None:
            self.inline_return(None)
        inl, split = self.inl, self.starts != saved[3] or self.closes != saved[4]
        self.f, self.loops, self.inl, self.starts, self.closes, self.line, self.base, self.top = saved
        if not split:
            self.cur = site
            return
        cont = self.low._new_block()
        for end in inl["exits"]:
            end.append(self.state_is(cont))
        self.closes += 1
        self.start(cont)

    def inline_return(self, value):
        put = self.inl["put"]
        if value is not None and self.is_dsl_call(value):
            self.call(value, put)
        elif put is not None:
            self.cur.append(put(E.lit(0) if value is None else self.expr(value)))
        if self.cur is not None:
            self.inl["exits"].append(self.cur)
        self.cur = None

    def ret_stmts(self, value):
        low = self.low
        out = [] if value is None else [E.setitem(low.V, RET, value)]
        if self.f.name not in low.framed:
            return out + [E.setitem(low.V, STATE, E.item(*self.ref("__ret")))]
        return out + [
            E.setitem(low.V, STATE, E.item(low.R, E.item(low.V, DEPTH))),
            E.setitem(low.V, DEPTH, E.sub(E.item(low.V, DEPTH), 1)),
        ]
