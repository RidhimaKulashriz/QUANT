#!/usr/bin/env bash
# Build and run the FastBook benchmark (5 runs, same workload as the baseline).
# Writes results/engine_latency_fast.json. Fails if the fill count or final resting count
# differ from the baseline result (results/engine_latency.json), because that means the semantics differ.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build_bench
g++ -std=c++20 -O2 -DNDEBUG -Iinclude src/book.cpp src/fast_book.cpp bench/bench_fast.cpp -o build_bench/bench_fast
ROOT="$(cd .. && pwd)"
python3 - "$ROOT" <<'PY'
import json, platform, statistics, subprocess, sys
root = sys.argv[1]
runs = [json.loads(subprocess.run(["build_bench/bench_fast", "1000000"], capture_output=True, text=True, check=True).stdout) for _ in range(5)]
base = json.load(open(f"{root}/results/engine_latency.json"))
for r in runs:
    assert r["fills"] == base["fills"], ("fills differ from baseline", r["fills"], base["fills"])
    assert r["resting_orders_end"] == base["resting_orders_end"], "resting orders differ from baseline"
    assert r["allocations_in_timed_loop"] == 0, "allocation on the hot path"
data = dict(runs[0])
data["runs"] = len(runs)
data["ops_per_second_runs"] = [r["ops_per_second"] for r in runs]
data["ops_per_second_median"] = round(statistics.median(data["ops_per_second_runs"]))
data["latency_ns_median_of_runs"] = {k: statistics.median(r["latency_ns"][k] for r in runs) for k in ("p50", "p90", "p99", "p99_9")}
data["latency_ns_first_run"] = data.pop("latency_ns")
data["allocations_in_timed_loop_all_runs"] = [r["allocations_in_timed_loop"] for r in runs]
data["fills_match_baseline"] = True
data["book"] = "FastBook: fixed 256-tick window, preallocated pool, open-addressing index, intrusive FIFO per level"
data["note"] = "same workload and seed as results/engine_latency.json; prices shifted into the window; 5 runs; medians and per-run values reported; timer overhead not separately measured; the timed loop counts heap allocations with a replaced operator new"
data["compiler"] = subprocess.run(["g++", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
data["flags"] = "-std=c++20 -O2 -DNDEBUG"
cpu = "unknown"
for line in open("/proc/cpuinfo"):
    if line.startswith("model name"):
        cpu = line.split(":", 1)[1].strip(); break
data["cpu"] = cpu
data["machine"] = platform.machine()
open(f"{root}/results/engine_latency_fast.json", "w").write(json.dumps(data, indent=1) + "\n")
print(json.dumps({k: data[k] for k in ("ops_per_second_median", "latency_ns_median_of_runs", "allocations_in_timed_loop_all_runs", "fills_match_baseline")}, indent=1))
PY
