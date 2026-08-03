#!/usr/bin/env python3
from pathlib import Path

from support import load_json, load_jsonl, run_pressure
from tests.helpers.v3_fixtures import build_v3_long_book_fixture, write_json, write_jsonl


def coverage_gap(root: Path) -> None:
    path = root / "01-source-preparation/book-index.json"
    index = load_json(path)
    index["coverage"][1]["start_ordinal"] += 1
    write_json(path, index)


def unsafe_chapter_split(root: Path) -> None:
    chapter = root / "01-source-preparation/chapters/CH-0004"
    structure = load_json(chapter / "structure.json")
    rows = load_jsonl(chapter / "segments.jsonl")
    boundary = structure["uninterrupted_ranges"][0]["start_ordinal"] + 1
    rows[0]["end_ordinal"] = boundary
    rows[0]["anchor"]["end_ordinal"] = boundary
    rows[1]["start_ordinal"] = boundary
    rows[1]["anchor"]["start_ordinal"] = boundary
    write_jsonl(chapter / "segments.jsonl", rows)


def failed_chapter_marked_globally_complete(root: Path) -> None:
    manifest_path = root / "01-source-preparation/chapters/CH-0006/manifest.json"
    manifest = load_json(manifest_path)
    manifest["status"] = "failed"
    write_json(manifest_path, manifest)
    state_path = root / "workflow-state.json"
    state = load_json(state_path)
    state["steps"]["step_01"]["status"] = "completed"
    write_json(state_path, state)


run_pressure(
    1,
    build_v3_long_book_fixture,
    [
        ("coverage_gap", coverage_gap, "chapter coverage gap"),
        ("unsafe_chapter_split", unsafe_chapter_split, "unsafe split inside uninterrupted range"),
        ("failed_chapter_marked_globally_complete", failed_chapter_marked_globally_complete, "failed chapter cannot be marked globally complete"),
    ],
)
