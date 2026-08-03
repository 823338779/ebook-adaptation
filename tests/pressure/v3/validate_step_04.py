#!/usr/bin/env python3
import hashlib
from pathlib import Path

from support import load_json, load_jsonl, run_pressure
from tests.helpers.v3_fixtures import build_v3_screenplay_fixture, write_json, write_jsonl


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invented_dialogue(root: Path) -> None:
    path = root / "04-screenplay/data/dialogue-blocks.jsonl"
    rows = load_jsonl(path)
    rows[0]["text"] = "原文中不存在的直接对白。"
    write_jsonl(path, rows)


def coordinated_hash_forgery(root: Path) -> None:
    screenplay = root / "04-screenplay/arcs/ARC-001/screenplay.md"
    screenplay.write_text(screenplay.read_text(encoding="utf-8") + "\nACTION: 未经批准的新动作\n", encoding="utf-8")
    manifest_path = root / "04-screenplay/arcs/ARC-001/manifest.json"
    manifest = load_json(manifest_path)
    manifest["screenplay_sha256"] = sha256(screenplay)
    write_json(manifest_path, manifest)
    review_path = root / "04-screenplay/data/screenplay-review.json"
    review = load_json(review_path)
    review["screenplay_manifests"][0]["sha256"] = sha256(manifest_path)
    write_json(review_path, review)


run_pressure(
    4,
    build_v3_screenplay_fixture,
    [
        ("invented_dialogue", invented_dialogue, "direct dialogue span mismatch"),
        ("coordinated_hash_forgery", coordinated_hash_forgery, "screenplay markdown block order/content mismatch"),
    ],
)
