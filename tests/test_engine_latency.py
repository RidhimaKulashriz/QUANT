"""The saved latency file has the fields the README and STATUS quote, and is SYNTHETIC-labelled."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_latency_file_is_labelled_and_complete():
    d = json.loads((ROOT / "results" / "engine_latency.json").read_text())
    assert d["label"] == "SYNTHETIC"
    assert d["ops"] == 1_000_000 and d["timed_ops"] == 900_000
    assert d["compiler"].startswith("g++") and "-O2" in d["flags"]
    lat = d["latency_ns_median_of_runs"]
    assert 0 < lat["p50"] <= lat["p90"] <= lat["p99"] <= lat["p99_9"]
    assert d["runs"] == 5 and len(d["ops_per_second_runs"]) == 5
    assert d["ops_per_second_median"] > 0
    assert d["allocates_on_hot_path"] is True
    assert "steady_clock" in d["note"]


def test_mix_matches_the_workload_description():
    text = (ROOT / "engine" / "bench" / "bench.cpp").read_text()
    assert "u < 0.10" in text and "u > 0.80" in text
