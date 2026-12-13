"""C tests: tests/c/<name>.c with the expected output in <name>.expected.

    python3 tests/test_c.py                 # reference compiler + reference VM
    python3 tests/test_c.py --entry DIR     # also write Entry projects (DIR/c_<name>.json) for run_tests.mjs

A program whose expected output starts with "error:" must fail to compile with that message. Afterwards all the
programs are compiled again one after another in one compiler session, as the Entry project does, in reverse order. <name>.input, if
present, holds the lines the program reads.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT] + [os.path.join(ROOT, d) for d in ("entry", "vm", "compiler", "ide")]
import ccref  # noqa: E402
import vmref  # noqa: E402


def read_inputs(path):
    p = os.path.splitext(path)[0] + ".input"
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return f.read().split("\n")[:-1]


def run_reference(path, echo=False):
    with open(path, encoding="utf-8") as f:
        result = ccref.compile_c(f.read())
    if result["error"]:
        return [result["error"]], 0, 0
    r = vmref.run(result, strict=True, inputs=read_inputs(path), echo=echo)
    return r["out"], r["exit"], r["steps"]


def run_in_session(paths):
    """Compiles and runs paths one after another without reloading the compiler; returns the failing names."""
    import cc
    import runtime
    ccref.compile_c("int main(void) { return 0; }")
    bad = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        cc.source.data = lines
        try:
            cc.compile()
            out = vmref.run(ccref._result(), strict=True, inputs=read_inputs(path))["out"]
        except runtime.CompileError as e:
            out = [str(e)]
        with open(os.path.splitext(path)[0] + ".expected", encoding="utf-8") as f:
            want = [line.rstrip() for line in f.read().splitlines()]
        if [line.rstrip() for line in out] != want:
            bad.append(os.path.splitext(os.path.basename(path))[0])
    return bad


def main():
    entry_dir = sys.argv[sys.argv.index("--entry") + 1] if "--entry" in sys.argv else None
    failed = 0
    names = []
    for path in sorted(glob.glob(os.path.join(ROOT, "tests", "c", "*.c"))):
        name = os.path.splitext(os.path.basename(path))[0]
        with open(os.path.splitext(path)[0] + ".expected", encoding="utf-8") as f:
            want = [line.rstrip() for line in f.read().splitlines()]
        try:
            out, code, steps = run_reference(path)
        except Exception as e:  # noqa: BLE001
            out, code, steps = [f"crash: {e}"], 0, 0
        got = [line.rstrip() for line in out]
        ok = got == want
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'} {name:20} {steps:8} steps")
        if not ok:
            print("   got: ", got[:6])
            print("   want:", want[:6])
        if entry_dir:
            import build
            with open(path, encoding="utf-8") as f:
                lines = f.read().split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            p, *_ = build.build(lines, run_on_start=True)
            base = os.path.join(entry_dir, f"c_{name}")
            with open(base + ".json", "w", encoding="utf-8") as f:
                json.dump(p.to_json(), f, ensure_ascii=False)
            if read_inputs(path):
                out, code, _ = run_reference(path, echo=True)
            with open(base + ".expected.json", "w", encoding="utf-8") as f:
                json.dump({"out": out, "exit": code, "inputs": read_inputs(path)}, f,
                          ensure_ascii=False)
            names.append(f"c_{name}")
    paths = sorted(glob.glob(os.path.join(ROOT, "tests", "c", "*.c")))
    bad = run_in_session(paths[::-1])
    failed += len(bad)
    print(f"{'PASS' if not bad else 'FAIL'} one session          {len(paths)} programs" + (f": {bad}" if bad else ""))
    if entry_dir:
        with open(os.path.join(entry_dir, "c_tests.txt"), "w") as f:
            f.write("".join(n + "\n" for n in names))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
