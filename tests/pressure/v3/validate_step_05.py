#!/usr/bin/env python3
from pathlib import Path

from support import load_jsonl, run_pressure
from tests.helpers.v3_fixtures import build_v3_entity_fixture, write_json, write_jsonl


def build_pending(root: Path) -> None:
    build_v3_entity_fixture(root, approved=False)


def stable_id_before_approval(root: Path) -> None:
    write_json(
        root / "05-entity-bible/data/entity-registry.json",
        {"entities": [{"entity_id": "CHAR-001", "candidate_id": "CAND-CHAR-001"}]},
    )


def unsupported_visual_inference(root: Path) -> None:
    path = root / "05-entity-bible/data/provisional-entity-cards.jsonl"
    rows = load_jsonl(path)
    rows[0]["visual_details"][0] = {"text": "红色外套", "provenance": "source_locked"}
    write_jsonl(path, rows)


run_pressure(
    5,
    build_pending,
    [
        ("stable_id_before_approval", stable_id_before_approval, "stable entity registry forbidden before approval"),
        ("unsupported_visual_inference", unsupported_visual_inference, "unsupported source-locked visual detail"),
    ],
)
