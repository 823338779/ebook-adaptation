#!/usr/bin/env python3
import copy
from pathlib import Path

from support import load_json, load_jsonl, run_pressure
from tests.helpers.v3_fixtures import build_v3_story_fixture, upgrade_v3_package_to_long_book, write_json, write_jsonl


def build(root: Path) -> None:
    build_v3_story_fixture(root)
    upgrade_v3_package_to_long_book(root)


def unanchored_fact(root: Path) -> None:
    path = root / "02-story-understanding/chapters/CH-0001/facts.jsonl"
    rows = load_jsonl(path)
    rows[0]["raw_anchors"] = []
    write_jsonl(path, rows)


def duplicate_alias_id(root: Path) -> None:
    path = root / "02-story-understanding/data/global-registers.json"
    registers = load_json(path)
    registers["actors"].append(copy.deepcopy(registers["actors"][0]))
    write_json(path, registers)


def duplicate_decision_id(root: Path) -> None:
    path = root / "workflow-state.json"
    state = load_json(path)
    state["pending_decisions"].append(copy.deepcopy(state["pending_decisions"][0]))
    write_json(path, state)


run_pressure(
    2,
    build,
    [
        ("unanchored_fact", unanchored_fact, "unanchored finding"),
        ("duplicate_alias_id", duplicate_alias_id, "duplicate story understanding id"),
        ("duplicate_decision_id", duplicate_decision_id, "duplicate decision_id"),
    ],
)
