"""Reveal: records older than the reveal window are published; newer ones stay sealed."""
import json
import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from jodicheck.record import reveal
from jodicheck.record.sealed import GENESIS, append_record, make_record, new_key

REPO = Path(__file__).resolve().parents[1]


def _rec(day: str, prev: str) -> dict:
    return make_record(date=day, data_date=day, data_checksum="c" * 64, rule_version="1.0.0",
                       pairs=[], prev_hash=prev)


def test_reveal_publishes_only_old_records(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    shutil.copy(REPO / "config.yaml", tmp_path / "config.yaml")
    key = new_key()
    monkeypatch.setenv("JODICHECK_RECORD_KEY", key)
    old = (date.today() - timedelta(days=40)).isoformat()
    new = (date.today() - timedelta(days=5)).isoformat()
    chain_dir = tmp_path / "record_chain"
    r1 = _rec(old, GENESIS)
    l1 = append_record(chain_dir, r1, key)
    r2 = _rec(new, l1["record_sha256"])
    append_record(chain_dir, r2, key)

    reveal.main()

    revealed_old = chain_dir / "revealed" / f"{old}.json"
    assert revealed_old.exists()
    assert json.loads(revealed_old.read_text())["date"] == old
    assert not (chain_dir / "revealed" / f"{new}.json").exists()


def test_reveal_refuses_without_key(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    shutil.copy(REPO / "config.yaml", tmp_path / "config.yaml")
    monkeypatch.delenv("JODICHECK_RECORD_KEY", raising=False)
    with pytest.raises(SystemExit):
        reveal.main()
