"""Publish the plain record once it is 31 days old.

Run with:  python -m jodicheck.record.reveal
Decrypts every encrypted record older than the reveal delay and writes it to
record_chain/revealed/<date>.json. Existing reveals are never overwritten.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from ..config import load_config
from .sealed import _fernet, key_from_env, read_chain


def main() -> None:
    cfg = load_config().raw
    key = key_from_env()
    if not key:
        raise SystemExit("JODICHECK_RECORD_KEY is not set.")
    days = cfg["record"]["reveal_days"]
    cutoff = date.today() - timedelta(days=days)
    chain_dir = Path("record_chain")
    rev_dir = chain_dir / "revealed"
    rev_dir.mkdir(parents=True, exist_ok=True)
    for line in read_chain(chain_dir):
        d = date.fromisoformat(line["date"])
        target = rev_dir / f"{line['date']}.json"
        if d > cutoff or target.exists():
            continue
        token = (chain_dir / "encrypted" / f"{line['date']}.enc").read_bytes()
        plain = _fernet(key).decrypt(token)
        target.write_text(json.dumps(json.loads(plain), indent=2, sort_keys=True))
        print("revealed", line["date"])


if __name__ == "__main__":
    main()
