"""Load and validate ``config.yaml``.

The config is the single place where rules, costs and data settings live.
Everything else reads from here so the app, the backtest and the sealed
record all agree on the same numbers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config.yaml"


@dataclass
class Config:
    """Typed view over the YAML config. Unknown keys are kept in ``raw``."""

    raw: dict[str, Any]
    path: Path

    # Convenience accessors -------------------------------------------------
    @property
    def data(self) -> dict[str, Any]:
        return self.raw["data"]

    @property
    def selection(self) -> dict[str, Any]:
        return self.raw["selection"]

    @property
    def backtest(self) -> dict[str, Any]:
        return self.raw["backtest"]

    @property
    def costs(self) -> dict[str, Any]:
        return self.raw["costs"]

    @property
    def risk(self) -> dict[str, Any]:
        return self.raw["risk"]

    @property
    def luck(self) -> dict[str, Any]:
        return self.raw["luck"]

    @property
    def record(self) -> dict[str, Any]:
        return self.raw["record"]


def _resolve_end(end: str) -> str:
    if end in ("today", "now", "latest"):
        return date.today().isoformat()
    # Accept already-ISO strings.
    datetime.strptime(end, "%Y-%m-%d")  # raises if malformed
    return end


def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> Config:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"config not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    # Normalise the end date token.
    if "data" in raw and "end" in raw["data"]:
        raw["data"]["end"] = _resolve_end(raw["data"]["end"])
    return Config(raw=raw, path=path)


