"""Sealed record: never overwrite, and any edit or deletion must fail verification."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from jodicheck.record.sealed import (
    GENESIS,
    append_record,
    make_record,
    new_key,
    record_hash,
    verify_chain,
)


def _chain(tmp_path, n=3):
    key = new_key()
    prev = GENESIS
    for i in range(n):
        rec = make_record(date=f"2026-12-{21 + i:02d}", data_date="2026-12-18",
                          data_checksum="ab" * 32, rule_version="1.0.0",
                          pairs=[{"x": "A", "y": "B", "z": 0.5 + i}], prev_hash=prev, salt=f"salt{i}")
        append_record(tmp_path, rec, key)
        prev = record_hash(rec)
    return key


def test_clean_chain_verifies(tmp_path):
    key = _chain(tmp_path)
    assert all(r["ok"] for r in verify_chain(tmp_path, key))
    assert all(r["ok"] for r in verify_chain(tmp_path, None))


def test_editing_an_encrypted_copy_fails(tmp_path):
    key = _chain(tmp_path)
    enc = tmp_path / "encrypted" / "2026-12-22.enc"
    enc.write_bytes(enc.read_bytes()[:-1] + bytes([enc.read_bytes()[-1] ^ 1]))
    res = {r["date"]: r for r in verify_chain(tmp_path, key)}
    assert not res["2026-12-22"]["ok"]


def test_editing_the_public_hash_fails(tmp_path):
    key = _chain(tmp_path)
    p = tmp_path / "public" / "chain.jsonl"
    lines = p.read_text().splitlines()
    rec = json.loads(lines[1])
    rec["record_sha256"] = "f" * 64
    lines[1] = json.dumps(rec, sort_keys=True)
    p.write_text("\n".join(lines) + "\n")
    assert not all(r["ok"] for r in verify_chain(tmp_path, key))


def test_deleting_a_middle_record_fails(tmp_path):
    key = _chain(tmp_path)
    p = tmp_path / "public" / "chain.jsonl"
    lines = p.read_text().splitlines()
    p.write_text("\n".join([lines[0], lines[2]]) + "\n")
    res = verify_chain(tmp_path, key)
    assert not all(r["ok"] for r in res)


def test_deleting_an_encrypted_copy_fails(tmp_path):
    _chain(tmp_path)
    (tmp_path / "encrypted" / "2026-12-21.enc").unlink()
    res = {r["date"]: r for r in verify_chain(tmp_path, None)}
    assert not res["2026-12-21"]["ok"]


def test_cannot_overwrite_a_day(tmp_path):
    key = _chain(tmp_path, n=1)
    rec = make_record(date="2026-12-21", data_date="x", data_checksum="x", rule_version="1.0.0",
                      pairs=[], prev_hash=GENESIS)
    with pytest.raises(FileExistsError):
        append_record(tmp_path, rec, key)


def test_refuses_to_publish_without_key(tmp_path):
    rec = make_record(date="2026-12-21", data_date="x", data_checksum="x", rule_version="1.0.0",
                      pairs=[], prev_hash=GENESIS)
    with pytest.raises(RuntimeError):
        append_record(tmp_path, rec, "")


def test_standalone_verify_script_fails_on_tamper(tmp_path):
    key = _chain(tmp_path)
    root = Path(__file__).resolve().parent.parent
    ok = subprocess.run([sys.executable, str(root / "verify.py"), str(tmp_path), "--key", key],
                        capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    enc = tmp_path / "encrypted" / "2026-12-21.enc"
    enc.write_bytes(b"tampered")
    bad = subprocess.run([sys.executable, str(root / "verify.py"), str(tmp_path), "--key", key],
                         capture_output=True, text=True)
    assert bad.returncode != 0
