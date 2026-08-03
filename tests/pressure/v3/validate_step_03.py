#!/usr/bin/env python3
from pathlib import Path

from support import load_json, load_jsonl, run_pressure
from tests.helpers.v3_fixtures import build_v3_adaptation_fixture, write_json, write_jsonl


def moved_climax(root: Path) -> None:
    path = root / "03-adaptation-design/data/arc-index.json"
    index = load_json(path)
    index["climax_atom_id"] = "ATOM-SRC-0001"
    write_json(path, index)


def unsupported_bridge(root: Path) -> None:
    path = root / "03-adaptation-design/data/bridge-claims.jsonl"
    rows = load_jsonl(path)
    rows[0]["kind"] = "invented_revelation"
    write_jsonl(path, rows)


run_pressure(
    3,
    build_v3_adaptation_fixture,
    [
        ("moved_climax", moved_climax, "approved climax moved"),
        ("unsupported_bridge", unsupported_bridge, "unsupported bridge claim"),
    ],
)
