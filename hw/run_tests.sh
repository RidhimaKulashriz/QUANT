#!/usr/bin/env bash
# Compile the top-of-book RTL with its self-checking testbench and run it.
# Fails on any compile error, any non-zero simulator exit, or any FAIL line.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT
iverilog -g2012 -Wall -o "$OUT/tob.out" hw/rtl/top_of_book.v hw/tb/tb_top_of_book.v
set +e
vvp -n "$OUT/tob.out" | tee "$OUT/log.txt"
rc=${PIPESTATUS[0]}
set -e
if [ "$rc" -ne 0 ]; then echo "simulator exited $rc"; exit 1; fi
if grep -q "FAIL" "$OUT/log.txt"; then echo "testbench reported FAIL"; exit 1; fi
grep -q "TB PASS" "$OUT/log.txt" || { echo "no TB PASS line"; exit 1; }
echo "verilog tests: OK"
