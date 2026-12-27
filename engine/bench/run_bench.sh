#!/usr/bin/env bash
# Build with -O2 and run the latency benchmark. Writes results/engine_latency.json.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build_bench
g++ -std=c++20 -O2 -DNDEBUG -Iinclude src/book.cpp bench/bench.cpp -o build_bench/bench
ROOT="$(cd .. && pwd)"
python3 - "$ROOT" <<'PY'
import json, platform, subprocess, sys
root = sys.argv[1]
import statistics
runs = [json.loads(subprocess.run(["build_bench/bench", "1000000"], capture_output=True, text=True, check=True).stdout) for _ in range(5)]
data = dict(runs[0])
data["runs"] = len(runs)
data["ops_per_second_runs"] = [r["ops_per_second"] for r in runs]
data["ops_per_second_median"] = round(statistics.median(data["ops_per_second_runs"]))
data["latency_ns_median_of_runs"] = {k: statistics.median(r["latency_ns"][k] for r in runs) for k in ("p50", "p90", "p99", "p99_9")}
data["latency_ns_first_run"] = data.pop("latency_ns")
data["note"] = data["note"] + "; 5 runs, same seed, same workload; medians and range reported, not one run"
cpu = "unknown"
try:
    for line in open("/proc/cpuinfo"):
        if line.startswith("model name"):
            cpu = line.split(":", 1)[1].strip(); break
except OSError:
    pass
gxx = subprocess.run(["g++", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
data["compiler"] = gxx
data["flags"] = "-std=c++20 -O2 -DNDEBUG"
data["cpu"] = cpu
data["machine"] = platform.machine()
open(f"{root}/results/engine_latency.json", "w").write(json.dumps(data, indent=1) + "\n")
print(json.dumps(data, indent=1))
PY
