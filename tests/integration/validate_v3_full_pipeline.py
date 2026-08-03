#!/usr/bin/env python3
"""Deterministic end-to-end verification for the aggregated layout-v3 workflow."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).parents[2]
SCRIPT_DIR = ROOT / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SCRIPT_DIR))

from tests.helpers.v3_fixtures import (  # noqa: E402
    build_v3_entity_fixture,
    build_v3_long_book_fixture,
    build_v3_screenplay_fixture,
    build_v3_story_fixture,
    upgrade_v3_package_to_long_book,
)
from validate_step import validate_step  # noqa: E402


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def assert_valid(root: Path, step: int) -> None:
    report = validate_step(root, step)
    assert not report.errors, f"Step {step} errors: {report.errors}"


def verify_review_checkpoints(work_root: Path) -> None:
    story = work_root / "story-review"
    build_v3_story_fixture(story)
    upgrade_v3_package_to_long_book(story)
    assert_valid(story, 1)
    assert_valid(story, 2)

    screenplay = work_root / "screenplay-review"
    build_v3_screenplay_fixture(screenplay)
    upgrade_v3_package_to_long_book(screenplay)
    assert_valid(screenplay, 4)

    entity = work_root / "entity-review"
    build_v3_entity_fixture(entity, approved=False)
    upgrade_v3_package_to_long_book(entity)
    assert_valid(entity, 5)


def verify_final_package(package: Path) -> None:
    build_v3_long_book_fixture(package)
    for step in (1, 3, 5, 6):
        assert_valid(package, step)

    state = load_json(package / "workflow-state.json")
    assert state["current_step"] == 6
    assert set(state["steps"]) == {f"step_{number:02d}" for number in range(7)}

    chapters = sorted((package / "01-source-preparation/chapters").glob("CH-*"))
    assert len(chapters) >= 8
    assert all((chapter / "manifest.json").exists() for chapter in chapters)
    book_index = load_json(package / "01-source-preparation/book-index.json")
    assert len(book_index["volumes"]) == 2

    long_structure = load_json(package / "01-source-preparation/chapters/CH-0004/structure.json")
    long_segments = load_jsonl(package / "01-source-preparation/chapters/CH-0004/segments.jsonl")
    assert len(long_segments) == 2
    boundary = long_segments[0]["end_ordinal"]
    assert all(
        not protected["start_ordinal"] < boundary < protected["end_ordinal"]
        for protected in long_structure["uninterrupted_ranges"]
    )

    review_items = [item["review_item"] for item in state["pending_decisions"]]
    assert review_items == ["story_understanding", "screenplay", "entity_bible", "video_task_package"]

    registers = load_json(package / "02-story-understanding/data/global-registers.json")
    assert any(len(alias["chapter_ids"]) > 1 for actor in registers["actors"] for alias in actor["aliases"])

    source_atoms = [
        row["atom_id"]
        for chapter in chapters
        for row in load_jsonl(package / f"02-story-understanding/chapters/{chapter.name}/story-atoms.jsonl")
    ]
    dispositions = load_jsonl(package / "03-adaptation-design/data/atom-dispositions.jsonl")
    assert [row["atom_id"] for row in dispositions] == source_atoms
    assert all(row["disposition"] in {"retained", "omitted", "deferred"} for row in dispositions)

    graph = load_json(package / "03-adaptation-design/data/relation-graph.json")
    pairs: dict[str, set[str]] = {}
    for relation in graph["relations"]:
        if relation["type"] in {"setup_for", "payoff_of"}:
            pairs.setdefault(relation["pair_id"], set()).add(relation["type"])
    assert pairs and all(types == {"setup_for", "payoff_of"} for types in pairs.values())
    arc_index = load_json(package / "03-adaptation-design/data/arc-index.json")
    assert any(len(arc["chapter_ids"]) > 1 for arc in arc_index["arcs"])

    scenes = load_json(package / "04-screenplay/data/scene-index.json")["scenes"]
    claims = load_jsonl(package / "04-screenplay/data/semantic-action-claims.jsonl")
    known_atoms = set(source_atoms)
    assert all(set(scene["source_atom_ids"]).issubset(known_atoms) for scene in scenes)
    assert all(set(claim["source_atom_ids"]).issubset(known_atoms) for claim in claims)

    registry = load_json(package / "05-entity-bible/data/entity-registry.json")
    assert state["steps"]["step_05"]["status"] == "approved"
    assert all(re.fullmatch(r"(?:CHAR|LOC|PROP)-\d{3}", row["entity_id"]) for row in registry["entities"])
    assert any(item.get("review_item") == "entity_bible" for item in state["approved_artifacts"])

    shots = load_jsonl(package / "06-video-task-package/data/shot-index.jsonl")
    nodes = load_jsonl(package / "06-video-task-package/data/node-index.jsonl")
    assert all(shot["action_count"] == 1 for shot in shots)
    assert [shot["claim_id"] for shot in shots] == [claim["claim_id"] for claim in claims]
    assert all(node["duration_policy"] == "soft_preference" for node in nodes)
    assert all(node["start_state"] == shots[index]["start_state"] for index, node in enumerate(nodes))
    assert all(node["end_state"] == shots[index]["end_state"] for index, node in enumerate(nodes))

    node_dirs = sorted((package / "06-video-task-package/nodes").glob("NODE-*"))
    assert node_dirs
    assert all(node.joinpath("video-node-task.md").exists() for node in node_dirs)
    media_suffixes = {".mp4", ".wav", ".png"}
    assert not any(path.is_file() and path.suffix.lower() in media_suffixes for path in package.rglob("*"))


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        work_root = Path(tmp)
        verify_review_checkpoints(work_root)
        verify_final_package(work_root / "final-package")
    print("PASS: layout-v3 full pipeline, long-book sharding, reviews, and video task package")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
