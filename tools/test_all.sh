#!/usr/bin/env bash
# Full test run: reference VM and compiler checks, then every program on the Entry blocks.
#   ENTRYJS=<built entryjs checkout> tools/test_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ENTRYJS:?set ENTRYJS to a built entryjs checkout}"
mkdir -p build

python3 tests/gen_alu.py build/alu --check
python3 tools/test_c.py --entry build
python3 tools/test_asm.py build tests/*.s build/alu/*.s
mapfile -t names < <(cat build/asm_tests.txt build/c_tests.txt)
TEST_TIMEOUT_MS=${TEST_TIMEOUT_MS:-120000} node tools/run_tests.mjs "${names[@]}"
