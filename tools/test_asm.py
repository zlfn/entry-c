"""Assembly tests on the Entry blocks: each program is loaded into the entry-c project in place of
a compiled one, and the reference VM gives the expected output.

    python3 tools/test_asm.py DIR PROGRAM.s...   # write DIR/<name>.json, DIR/<name>.expected.json, DIR/asm_tests.txt
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_entryc  # noqa: E402
import build_vm  # noqa: E402
import risa  # noqa: E402


def main():
    out_dir, paths = sys.argv[1], sys.argv[2:]
    programs = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            programs.append((os.path.splitext(os.path.basename(path))[0], risa.assemble(f.read())))
    p, *_ = build_entryc.build([""], run_on_start=True, program=programs[0][1])
    lists = {v["name"]: v for v in p.variables if v["variableType"] == "list"}
    names = []
    for name, prog in programs:
        for list_name, values in build_vm.program_lists(prog["code"], prog["data"], prog["frames"]).items():
            lists[list_name]["array"] = [{"data": d} for d in values]
        with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(p.to_json(), f, ensure_ascii=False)
        ref = risa.run(prog, build_vm.MEM_SIZE)
        with open(os.path.join(out_dir, f"{name}.expected.json"), "w", encoding="utf-8") as f:
            json.dump({"out": ref["out"], "exit": ref["exit"]}, f, ensure_ascii=False)
        names.append(name)
    with open(os.path.join(out_dir, "asm_tests.txt"), "w") as f:
        f.write("".join(n + "\n" for n in names))


if __name__ == "__main__":
    main()
