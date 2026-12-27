#!/usr/bin/env python3
"""Check the JodiCheck sealed record. Anyone can run this.

Usage:
  python verify.py                      # checks record_chain/ without the key
  python verify.py record_chain         # same, with an explicit folder
  python verify.py record_chain --key KEY   # also decrypts the encrypted copies
  JODICHECK_RECORD_KEY=... python verify.py  # key from the environment

What it checks, for every record in public/chain.jsonl:
  1. prev_hash equals the record_sha256 of the record before it.
  2. The encrypted file exists and its SHA-256 matches enc_sha256.
  3. With a key: the decrypted record hashes to record_sha256.
  4. If revealed/<date>.json exists: it hashes to record_sha256.

Exit code 0 means every check passed. Exit code 1 means something failed.
Only the standard library is needed, plus the 'cryptography' package for step 3.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

GENESIS = "0" * 64


def canonical_bytes(record: dict) -> bytes:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check(chain_dir: Path, key: str | None) -> list[tuple[str, bool, list[str]]]:
    lines_path = chain_dir / "public" / "chain.jsonl"
    if not lines_path.exists():
        return []
    lines = [json.loads(x) for x in lines_path.read_text().splitlines() if x.strip()]
    fernet = None
    if key:
        from cryptography.fernet import Fernet

        fernet = Fernet(key.encode("ascii"))
    results = []
    prev = GENESIS
    for line in lines:
        problems = []
        if line["prev_hash"] != prev:
            problems.append("prev_hash does not match the record before it")
        enc = chain_dir / "encrypted" / f"{line['date']}.enc"
        if not enc.exists():
            problems.append("encrypted copy is missing")
        else:
            token = enc.read_bytes()
            if sha256_hex(token) != line["enc_sha256"]:
                problems.append("encrypted copy has changed")
            if fernet is not None:
                try:
                    rec = json.loads(fernet.decrypt(token))
                    if sha256_hex(canonical_bytes(rec)) != line["record_sha256"]:
                        problems.append("decrypted record does not match its hash")
                except Exception:
                    problems.append("could not decrypt with this key")
        rev = chain_dir / "revealed" / f"{line['date']}.json"
        if rev.exists():
            rec = json.loads(rev.read_text())
            if sha256_hex(canonical_bytes(rec)) != line["record_sha256"]:
                problems.append("revealed record does not match its hash")
        results.append((line["date"], not problems, problems))
        prev = line["record_sha256"]
    return results


def head_check(chain_dir: Path) -> list[str]:
    """Compare the public chain with public/head.json. Standalone: no package import.

    An empty chain with a head is a failure. Records without a head are a failure too.
    """
    head_path = chain_dir / "public" / "head.json"
    chain_path = chain_dir / "public" / "chain.jsonl"
    lines = []
    if chain_path.exists():
        lines = [json.loads(x) for x in chain_path.read_text().splitlines() if x.strip()]
    if not head_path.exists():
        return ["head anchor is missing; the chain cannot be checked against it"] if lines else []
    head = json.loads(head_path.read_text())
    problems = []
    if len(lines) != head["count"]:
        problems.append(f"chain has {len(lines)} records, head anchor says {head['count']}")
    last = lines[-1]["record_sha256"] if lines else "0" * 64
    if last != head["last_hash"]:
        problems.append("last record does not match the head anchor")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify the JodiCheck sealed record.")
    ap.add_argument("chain_dir", nargs="?", default="record_chain")
    ap.add_argument("--key", default=os.environ.get("JODICHECK_RECORD_KEY", ""))
    args = ap.parse_args()
    chain_dir = Path(args.chain_dir)
    results = check(chain_dir, args.key or None)
    head_problems = head_check(chain_dir)
    if not results and not head_problems:
        print(f"No records found in {chain_dir}/public/chain.jsonl")
        return 0
    failed = 0
    if head_problems:
        failed += 1
        print("HEAD  FAIL  " + "; ".join(head_problems))
    for date, ok, problems in results:
        if ok:
            print(f"{date}  PASS")
        else:
            failed += 1
            print(f"{date}  FAIL  " + "; ".join(problems))
    mode = "with key (encrypted copies decrypted)" if args.key else "without key (hashes and links only)"
    print(f"\n{len(results)} records checked {mode}. Head anchor: {'FAIL' if head_problems else 'ok'}. Failed: {failed}.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
