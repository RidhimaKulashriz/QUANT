"""Sealed daily record: hash chain + encrypted copy.

Each weekday the GitHub Action writes one record. The public side holds only
a SHA-256 hash per record and the hash of its encrypted copy. The full record
is encrypted with a key stored in GitHub Secrets. After 31 days the reveal job
decrypts it and publishes the plain file, so anyone can recompute the hash.

Files (inside the chain directory, default ``record_chain/``):
  public/chain.jsonl          one line per day: hashes only, no signals
  encrypted/<date>.enc        Fernet-encrypted record (needs the key)
  revealed/<date>.json        plain record, added 31 days later

Rules:
* Never overwrite: appending a date that already exists raises an error.
* A rule change means a new RULE_VERSION and a new chain directory.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from pathlib import Path

GENESIS = "0" * 64  # hash placed before the first record; it is a marker, not data


def canonical_bytes(record: dict) -> bytes:
    """Stable bytes for hashing: sorted keys, no extra spaces."""
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record_hash(record: dict) -> str:
    return sha256_hex(canonical_bytes(record))


def new_salt() -> str:
    """Random salt so the public hash cannot be guessed from the signals."""
    return secrets.token_hex(16)


def make_record(*, date: str, data_date: str, data_checksum: str, rule_version: str,
                pairs: list[dict], prev_hash: str, salt: str | None = None) -> dict:
    return {
        "date": date,
        "data_date": data_date,
        "data_checksum_sha256": data_checksum,
        "rule_version": rule_version,
        "pairs": pairs,
        "salt": salt or new_salt(),
        "prev_hash": prev_hash,
    }


def _fernet(key: str):
    from cryptography.fernet import Fernet

    return Fernet(key.encode("ascii") if isinstance(key, str) else key)


def read_chain(chain_dir: Path) -> list[dict]:
    p = chain_dir / "public" / "chain.jsonl"
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def append_record(chain_dir: Path, record: dict, key: str) -> dict:
    """Encrypt and publish one record. Refuses to overwrite an existing date."""
    chain_dir = Path(chain_dir)
    if not key:
        raise RuntimeError("No encryption key. Refusing to publish an unencrypted record.")
    chain = read_chain(chain_dir)
    if any(line["date"] == record["date"] for line in chain):
        raise FileExistsError(f"Record for {record['date']} already exists. Never overwrite.")
    expected_prev = chain[-1]["record_sha256"] if chain else GENESIS
    if record["prev_hash"] != expected_prev:
        raise ValueError("prev_hash does not match the last record in the chain.")
    enc_dir = chain_dir / "encrypted"
    pub_dir = chain_dir / "public"
    enc_dir.mkdir(parents=True, exist_ok=True)
    pub_dir.mkdir(parents=True, exist_ok=True)
    token = _fernet(key).encrypt(canonical_bytes(record))
    enc_path = enc_dir / f"{record['date']}.enc"
    enc_path.write_bytes(token)
    line = {
        "date": record["date"],
        "rule_version": record["rule_version"],
        "record_sha256": record_hash(record),
        "enc_sha256": sha256_hex(token),
        "prev_hash": record["prev_hash"],
    }
    with (pub_dir / "chain.jsonl").open("a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    # Head anchor: the record count and last hash. A truncated chain no longer matches it.
    # Limit: anyone who can rewrite both files can rewrite both. Keep a copy outside the repo
    # (for example the git history of the record workflow) to close that gap.
    head = {"count": len(chain) + 1, "last_hash": line["record_sha256"]}
    (pub_dir / "head.json").write_text(json.dumps(head, sort_keys=True) + "\n")
    return line


def chain_status(chain_dir: Path, key: str | None = None) -> dict:
    """Whole-chain check used by verify.py and the app.

    An empty chain with a head anchor is a failure: the records were removed.
    Records without a head anchor are also a failure, because nothing can be checked against them.
    """
    chain_dir = Path(chain_dir)
    head_exists = (chain_dir / "public" / "head.json").exists()
    records = verify_chain(chain_dir, key) if (chain_dir / "public" / "chain.jsonl").exists() else []
    if not records and not head_exists:
        return {"ok": True, "empty": True, "records": [], "head_problems": []}
    head_problems = verify_head(chain_dir)
    ok = not head_problems and all(r["ok"] for r in records)
    return {"ok": ok, "empty": not records, "records": records, "head_problems": head_problems}


def verify_head(chain_dir: Path) -> list[str]:
    """Compare the public chain with the head anchor. Returns a list of problems (empty = ok)."""
    chain_dir = Path(chain_dir)
    head_path = chain_dir / "public" / "head.json"
    if not head_path.exists():
        return ["head anchor is missing"]
    head = json.loads(head_path.read_text())
    chain = read_chain(chain_dir)
    problems = []
    if len(chain) != head["count"]:
        problems.append(f"chain has {len(chain)} records, head anchor says {head['count']}")
    last = chain[-1]["record_sha256"] if chain else GENESIS
    if last != head["last_hash"]:
        problems.append("last record does not match the head anchor")
    return problems


def verify_chain(chain_dir: Path, key: str | None = None) -> list[dict]:
    """Check every record. Returns one result dict per record with ok/problems."""
    chain_dir = Path(chain_dir)
    results = []
    prev = GENESIS
    for line in read_chain(chain_dir):
        problems = []
        if line["prev_hash"] != prev:
            problems.append("prev_hash does not link to the record before it")
        enc_path = chain_dir / "encrypted" / f"{line['date']}.enc"
        if not enc_path.exists():
            problems.append("encrypted copy is missing")
        else:
            token = enc_path.read_bytes()
            if sha256_hex(token) != line["enc_sha256"]:
                problems.append("encrypted copy was changed")
            if key:
                try:
                    plain = _fernet(key).decrypt(token)
                    rec = json.loads(plain)
                    if record_hash(rec) != line["record_sha256"]:
                        problems.append("decrypted record does not match its hash")
                except Exception:
                    problems.append("encrypted copy could not be decrypted with this key")
        rev = chain_dir / "revealed" / f"{line['date']}.json"
        if rev.exists():
            rec = json.loads(rev.read_text())
            if record_hash(rec) != line["record_sha256"]:
                problems.append("revealed record does not match its hash")
        results.append({"date": line["date"], "ok": not problems, "problems": problems})
        prev = line["record_sha256"]
    return results


def new_key() -> str:
    from cryptography.fernet import Fernet

    return Fernet.generate_key().decode("ascii")


def key_from_env(name: str = "JODICHECK_RECORD_KEY") -> str | None:
    v = os.environ.get(name, "").strip()
    return v or None
