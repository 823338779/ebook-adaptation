"""Deterministic minimal layout-v2 package fixture."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_v2_fixture(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    _write_json(root / "project-config.json", {"project_id": "V2-BOOK-001", "layout_version": 2})

    source_cache = root / "01-source-ingestion/cache/book.txt"
    source_cache.parent.mkdir(parents=True, exist_ok=True)
    source_cache.write_text("第一章\n她抵达旧站。\n", encoding="utf-8")
    _write_jsonl(
        root / "01-source-ingestion/source-segments.jsonl",
        [
            {
                "segment_id": "SEG-00001",
                "source_path": "01-source-ingestion/cache/book.txt",
                "source_sha256": _sha(source_cache),
                "anchor": {"page": 1, "start_offset": 0, "end_offset": 9},
            }
        ],
    )
    _write_json(root / "02-story-analysis/analysis.json", {"facts": ["FACT-000001"]})
    _write_jsonl(root / "03-story-atoms/story-atoms.jsonl", [{"atom_id": "ATOM-SRC-0001"}])
    _write_json(root / "04-story-graph/story-graph.json", {"arc_ids": ["ARC-001"]})
    (root / "05-story-foundation/foundation.md").parent.mkdir(parents=True, exist_ok=True)
    (root / "05-story-foundation/foundation.md").write_text("# ARC-001\n", encoding="utf-8")
    (root / "06-screenplay/screenplay.md").parent.mkdir(parents=True, exist_ok=True)
    (root / "06-screenplay/screenplay.md").write_text("# SCENE-0001\n", encoding="utf-8")
    _write_json(
        root / "07-entity-assets/entity-registry.json",
        {"entities": [{"entity_id": "CHAR-001"}, {"entity_id": "LOC-001"}]},
    )
    _write_jsonl(root / "08-storyboard/shots.jsonl", [{"shot_id": "SHOT-000001", "entity_ids": ["CHAR-001"]}])
    _write_json(root / "09-release/release-slices.json", {"clips": [{"clip_id": "CLIP-001", "shot_ids": ["SHOT-000001"]}]})

    stages = {}
    for stage in range(1, 11):
        status = "approved" if stage in {3, 5, 6, 7, 8, 9, 10} else "completed"
        stages[f"stage_{stage:02d}"] = {"status": status}
    decisions = [
        {
            "decision_id": f"DEC-{stage:03d}-001",
            "stage": stage,
            "status": "approved",
            "resolution": {"outcome": "approved"},
        }
        for stage in (3, 5, 6, 7, 8, 9, 10)
    ]
    _write_json(
        root / "workflow-state.json",
        {
            "project_id": "V2-BOOK-001",
            "layout_version": 2,
            "current_stage": 10,
            "current_arc_id": "ARC-001",
            "stages": stages,
            "approved_artifacts": [],
            "pending_decisions": decisions,
            "revision_history": [],
        },
    )

    stage_paths = {
        2: "01-source-ingestion/source-segments.jsonl",
        3: "02-story-analysis/analysis.json",
        4: "03-story-atoms/story-atoms.jsonl",
        5: "04-story-graph/story-graph.json",
        6: "05-story-foundation/foundation.md",
        7: "06-screenplay/screenplay.md",
        8: "07-entity-assets/entity-registry.json",
        9: "08-storyboard/shots.jsonl",
        10: "09-release/release-slices.json",
    }
    _write_json(
        root / "package-manifest.json",
        {
            "project_id": "V2-BOOK-001",
            "layout_version": 2,
            "artifacts": [
                {"stage": stage, "path": path, "sha256": _sha(root / path)}
                for stage, path in stage_paths.items()
            ],
        },
    )
