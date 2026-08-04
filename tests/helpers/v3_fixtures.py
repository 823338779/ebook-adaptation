"""Deterministic layout-v3 package fixtures."""

from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def build_v3_control_fixture(root: Path) -> None:
    write_json(
        root / "project-config.json",
        {
            "project_id": "BOOK-001",
            "layout_version": 3,
            "source_scope": {},
            "intake_history": [],
        },
    )
    review_items = {
        2: "story_understanding",
        4: "screenplay",
        5: "entity_bible",
        6: "video_task_package",
    }
    steps = {}
    for step in range(7):
        record = {"status": "in_progress" if step == 0 else "pending"}
        if step in review_items:
            record["review_item"] = review_items[step]
        steps[f"step_{step:02d}"] = record
    write_json(
        root / "workflow-state.json",
        {
            "project_id": "BOOK-001",
            "layout_version": 3,
            "current_step": 0,
            "steps": steps,
            "approved_artifacts": [],
            "pending_decisions": [],
            "revision_history": [],
        },
    )
    write_json(
        root / "package-manifest.json",
        {"project_id": "BOOK-001", "layout_version": 3, "artifacts": []},
    )
    (root / "project-brief.md").write_text(
        "# 项目简报\n\n本夹具用于验证 layout v3 控制文件。\n",
        encoding="utf-8",
    )


def build_v3_step_zero_fixture(root: Path) -> None:
    """Build a complete, persisted Step 0 package ready for validation."""
    build_v3_control_fixture(root)
    selected_source = root / "selected-source.epub"
    selected_source.write_bytes(b"PK\x03\x04step-zero-source")
    selected_value = {
        "source_id": "SRC-001",
        "path": str(selected_source),
        "format": "epub",
        "sha256": _sha256(selected_source),
    }
    fields = [
        ("project.package_root", str(root)),
        ("source_scope.selected_source", selected_value),
        ("source_scope.adaptation_scope", "full_book"),
        ("source_scope.adaptation_mode", "source_locked_limited_adaptation"),
    ]
    config = json.loads((root / "project-config.json").read_text(encoding="utf-8"))
    decisions = []
    recorded_at = "2026-08-03T00:00:00+08:00"
    for position, (field, value) in enumerate(fields, start=1):
        parent = config
        parts = field.split(".")
        for part in parts[:-1]:
            parent = parent.setdefault(part, {})
        parent[parts[-1]] = {
            "value": value,
            "status": "confirmed",
            "basis": "user_supplied",
            "required_by": "step_00",
            "question": "fixture question",
            "updated_at": recorded_at,
        }
        decision_id = f"DEC-V3-{position:03d}"
        record_path = f"00-control/decisions/{decision_id}.json"
        write_json(
            root / record_path,
            {
                "decision_id": decision_id,
                "topic": parts[-1],
                "field": field,
                "basis": "user_supplied",
                "value": value,
                "recorded_at": recorded_at,
            },
        )
        decisions.append(
            {
                "decision_id": decision_id,
                "topic": parts[-1],
                "status": "resolved",
                "basis": "user_supplied",
                "record_path": record_path,
            }
        )
    write_json(root / "project-config.json", config)
    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["pending_decisions"] = decisions
    write_json(state_path, state)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_v3_source_fixture(root: Path) -> None:
    build_v3_control_fixture(root)
    fixture = Path(__file__).parents[1] / "fixtures" / "v3-minimal-book" / "sources" / "book.md"
    source_text = fixture.read_text(encoding="utf-8")
    selected_source_hash = _sha256(fixture)

    step_root = root / "01-source-preparation"
    cache = step_root / "cache" / "book.md"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(source_text, encoding="utf-8")
    source_hash = _sha256(cache)

    starts = [0, source_text.index("# 第二章"), source_text.index("# 第三章")]
    ends = starts[1:] + [len(source_text)]
    chapter_ids = ["CH-0001", "CH-0002", "CH-0003"]
    coverage = []

    for position, (chapter_id, start, end) in enumerate(zip(chapter_ids, starts, ends)):
        coverage.append({"chapter_id": chapter_id, "start_ordinal": start, "end_ordinal": end})
        chapter_root = step_root / "chapters" / chapter_id
        chapter_root.mkdir(parents=True, exist_ok=True)
        chapter_text = source_text[start:end]
        source_path = chapter_root / "source.txt"
        source_path.write_text(chapter_text, encoding="utf-8")

        uninterrupted_ranges = []
        if position == 0:
            dialogue_start = source_text.index("“")
            first_close = source_text.index("”", dialogue_start)
            dialogue_end = source_text.index("”", first_close + 1) + 1
            uninterrupted_ranges.append(
                {"start_ordinal": dialogue_start, "end_ordinal": dialogue_end}
            )
        structure = {
            "chapter_id": chapter_id,
            "title": chapter_text.splitlines()[0].removeprefix("# "),
            "start_ordinal": start,
            "end_ordinal": end,
            "uninterrupted_ranges": uninterrupted_ranges,
        }
        write_json(chapter_root / "structure.json", structure)

        segment_id = f"SEG-{position + 1:05d}"
        write_jsonl(
            chapter_root / "segments.jsonl",
            [
                {
                    "segment_id": segment_id,
                    "chapter_id": chapter_id,
                    "start_ordinal": start,
                    "end_ordinal": end,
                    "anchor": {
                        "source_path": "01-source-preparation/cache/book.md",
                        "source_sha256": source_hash,
                        "start_ordinal": start,
                        "end_ordinal": end,
                    },
                }
            ],
        )
        write_json(
            chapter_root / "manifest.json",
            {
                "chapter_id": chapter_id,
                "start_ordinal": start,
                "end_ordinal": end,
                "predecessor_chapter_id": chapter_ids[position - 1] if position else None,
                "successor_chapter_id": chapter_ids[position + 1] if position + 1 < len(chapter_ids) else None,
                "selected_source_sha256": selected_source_hash,
                "source_cache_path": "01-source-preparation/cache/book.md",
                "source_cache_sha256": source_hash,
                "chapter_source_sha256": _sha256(source_path),
                "segments_sha256": _sha256(chapter_root / "segments.jsonl"),
                "status": "completed",
            },
        )

    write_json(
        step_root / "book-index.json",
        {
            "source_id": "SRC-001",
            "selected_source_path": str(fixture),
            "selected_source_sha256": selected_source_hash,
            "source_cache_path": "01-source-preparation/cache/book.md",
            "source_cache_sha256": source_hash,
            "declared_start_ordinal": 0,
            "declared_end_ordinal": len(source_text),
            "chapter_ids": chapter_ids,
            "coverage": coverage,
        },
    )
    (step_root / "source-preparation-report.md").write_text(
        "# 原文准备报告\n\n已按原书章节建立可逆覆盖；本步骤未进行故事解释。\n",
        encoding="utf-8",
    )

    config_path = root / "project-config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["source_scope"] = {
        "selected_source": {
            "value": {
                "source_id": "SRC-001",
                "path": str(fixture),
                "sha256": selected_source_hash,
            },
            "status": "confirmed",
            "basis": "user_supplied",
        }
    }
    write_json(config_path, config)

    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["current_step"] = 1
    state["steps"]["step_00"]["status"] = "completed"
    state["steps"]["step_01"]["status"] = "in_progress"
    write_json(state_path, state)


def _raw_anchor(root: Path, chapter_id: str, excerpt: str) -> dict:
    relative = Path("01-source-preparation") / "chapters" / chapter_id / "source.txt"
    path = root / relative
    text = path.read_text(encoding="utf-8")
    start = text.index(excerpt)
    return {
        "chapter_id": chapter_id,
        "path": relative.as_posix(),
        "sha256": _sha256(path),
        "start_offset": start,
        "end_offset": start + len(excerpt),
        "excerpt": excerpt,
    }


def _compact_raw_anchor(anchor: dict) -> dict:
    return {
        "chapter_id": anchor["chapter_id"],
        "path": anchor["path"],
        "sha256": anchor["sha256"],
        "start_offset": anchor["start_offset"],
        "end_offset": anchor["end_offset"],
    }


def _finalize_story_candidate(root: Path) -> None:
    """Write compact claim evidence, freeze it, then bind review and decision evidence."""
    story_root = root / "02-story-understanding"
    chapter_index = json.loads((story_root / "chapter-index.json").read_text(encoding="utf-8"))
    chapter_ids = [item["chapter_id"] for item in chapter_index["chapters"]]
    audit_rows = []
    for chapter_id in chapter_ids:
        chapter_root = story_root / "chapters" / chapter_id
        for filename, claim_id_key, claim_type in (
            ("facts.jsonl", "finding_id", "finding"),
            ("story-atoms.jsonl", "atom_id", "story_atom"),
        ):
            claim_path = chapter_root / filename
            rows = [
                json.loads(line)
                for line in claim_path.read_text(encoding="utf-8").splitlines()
                if line
            ]
            for row in rows:
                audit_rows.append(
                    {
                        "audit_version": 1,
                        "claim_id": row[claim_id_key],
                        "claim_type": claim_type,
                        "chapter_id": chapter_id,
                        "claim_record": {
                            "path": claim_path.relative_to(root).as_posix(),
                            "sha256": _sha256(claim_path),
                        },
                        "raw_anchors": [_compact_raw_anchor(anchor) for anchor in row["raw_anchors"]],
                    }
                )

    data_root = story_root / "data"
    audit_path = data_root / "claim-support-audit.jsonl"
    write_jsonl(audit_path, audit_rows)
    registers = json.loads((data_root / "global-registers.json").read_text(encoding="utf-8"))
    climax_atom_id = registers["climax_atom_id"]
    review_path = story_root / "story-understanding-review.md"
    frozen_paths = [
        story_root / "chapter-index.json",
        data_root / "global-registers.json",
        audit_path,
        review_path,
        *(
            story_root / "chapters" / chapter_id / filename
            for chapter_id in chapter_ids
            for filename in (
                "chapter-analysis.md",
                "facts.jsonl",
                "story-atoms.jsonl",
                "ambiguities.json",
                "manifest.json",
            )
        ),
    ]
    freeze_path = data_root / "story-understanding-freeze.json"
    freeze_value = {
        "freeze_version": 1,
        "status": "frozen",
        "climax_atom_id": climax_atom_id,
        "artifacts": [
            {"path": path.relative_to(root).as_posix(), "sha256": _sha256(path)}
            for path in frozen_paths
        ],
    }
    freeze_text = json.dumps(freeze_value, ensure_ascii=False, indent=2) + "\n"
    freeze_bytes = freeze_text.replace("\n", os.linesep).encode("utf-8")
    freeze_reference = {
        "path": "02-story-understanding/data/story-understanding-freeze.json",
        "sha256": hashlib.sha256(freeze_bytes).hexdigest(),
    }
    write_json(
        data_root / "story-understanding-review.json",
        {
            "review_item": "story_understanding",
            "climax_atom_id": climax_atom_id,
            "chapter_manifests": [
                {
                    "chapter_id": chapter_id,
                    "path": f"02-story-understanding/chapters/{chapter_id}/manifest.json",
                    "sha256": _sha256(story_root / "chapters" / chapter_id / "manifest.json"),
                }
                for chapter_id in chapter_ids
            ],
            "claim_support_audit": {
                "path": "02-story-understanding/data/claim-support-audit.jsonl",
                "sha256": _sha256(audit_path),
            },
            "freeze_manifest": freeze_reference,
            "review_markdown": {
                "path": "02-story-understanding/story-understanding-review.md",
                "sha256": _sha256(review_path),
            },
        },
    )
    write_json(freeze_path, freeze_value)

    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    for decision in state.get("pending_decisions", []):
        if decision.get("review_item") == "story_understanding":
            decision["freeze_manifest"] = freeze_reference
    write_json(state_path, state)


def build_v3_story_fixture(root: Path) -> None:
    build_v3_source_fixture(root)
    source_root = root / "01-source-preparation"
    story_root = root / "02-story-understanding"
    chapter_specs = [
        ("CH-0001", "“别走，雨还没有停。”", "FACT-000001", "source_direct"),
        ("CH-0002", "她抵达废弃站台", "EVENT-000001", "source_direct"),
        ("CH-0003", "她终于明白那行字来自谁", "FACT-000002", "ambiguous"),
    ]
    chapter_index = []
    actor_anchors = []
    all_atom_ids = []

    for position, (chapter_id, excerpt, finding_id, classification) in enumerate(chapter_specs):
        chapter_root = story_root / "chapters" / chapter_id
        chapter_root.mkdir(parents=True, exist_ok=True)
        anchor = _raw_anchor(root, chapter_id, excerpt)
        actor_anchors.append(anchor)
        finding = {
            "finding_id": finding_id,
            "kind": "event" if finding_id.startswith("EVENT-") else "fact",
            "statement": excerpt,
            "actor_ids": ["ACTOR-0001"],
            "raw_anchors": [anchor],
        }
        write_jsonl(chapter_root / "facts.jsonl", [finding])
        atom_id = f"ATOM-SRC-{position + 1:04d}"
        all_atom_ids.append(atom_id)
        atom = {
            "atom_id": atom_id,
            "chapter_id": chapter_id,
            "subject_id": "ACTOR-0001",
            "predicate": "encounters_story_evidence",
            "classification": classification,
            "raw_anchors": [anchor],
        }
        write_jsonl(chapter_root / "story-atoms.jsonl", [atom])
        ambiguity_regions = []
        if classification == "ambiguous":
            ambiguity_regions.append(
                {
                    "atom_id": atom_id,
                    "reason": "原文保留了指代对象的不确定性",
                    "raw_anchors": [anchor],
                }
            )
        write_json(chapter_root / "ambiguities.json", {"regions": ambiguity_regions})

        source_segments = [
            json.loads(line)
            for line in (source_root / "chapters" / chapter_id / "segments.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line
        ]
        chapter_analysis = chapter_root / "chapter-analysis.md"
        chapter_analysis.write_text(
            f"# {chapter_id} 章节理解\n\n依据原文锚点记录事实与最小因果原子，不进行改编补写。\n",
            encoding="utf-8",
        )
        source_manifest = source_root / "chapters" / chapter_id / "manifest.json"
        manifest_path = chapter_root / "manifest.json"
        write_json(
            manifest_path,
            {
                "chapter_id": chapter_id,
                "source_manifest": {
                    "path": str(source_manifest.relative_to(root)).replace("\\", "/"),
                    "sha256": _sha256(source_manifest),
                },
                "source_region_outcomes": [
                    {
                        "segment_id": row["segment_id"],
                        "outcome": "atomized",
                        "atom_ids": [atom_id],
                    }
                    for row in source_segments
                ],
                "artifacts": {
                    "chapter_analysis_sha256": _sha256(chapter_analysis),
                    "facts_sha256": _sha256(chapter_root / "facts.jsonl"),
                    "story_atoms_sha256": _sha256(chapter_root / "story-atoms.jsonl"),
                    "ambiguities_sha256": _sha256(chapter_root / "ambiguities.json"),
                },
                "status": "completed",
            },
        )
        chapter_index.append(
            {
                "chapter_id": chapter_id,
                "owner": f"chapter:{chapter_id}",
                "path": str(chapter_root.relative_to(root)).replace("\\", "/"),
                "manifest_sha256": _sha256(manifest_path),
            }
        )

    write_json(story_root / "chapter-index.json", {"chapters": chapter_index})
    data_root = story_root / "data"
    source_manifest_inputs = [
        {
            "chapter_id": item["chapter_id"],
            "path": f"01-source-preparation/chapters/{item['chapter_id']}/manifest.json",
            "sha256": _sha256(source_root / "chapters" / item["chapter_id"] / "manifest.json"),
        }
        for item in chapter_index
    ]
    write_json(
        data_root / "global-registers.json",
        {
            "chapter_manifests": source_manifest_inputs,
            "climax_atom_id": "ATOM-SRC-0003",
            "actors": [
                {
                    "actor_id": "ACTOR-0001",
                    "canonical_name": "她",
                    "aliases": [
                        {
                            "name": "她",
                            "chapter_ids": [item["chapter_id"] for item in chapter_index],
                            "raw_anchors": actor_anchors,
                        }
                    ],
                }
            ],
            "relationships": [],
            "timeline": [{"event_id": "EVENT-000001", "atom_ids": all_atom_ids}],
            "plot_threads": [{"thread_id": "THREAD-0001", "atom_ids": all_atom_ids}],
        },
    )
    review_path = story_root / "story-understanding-review.md"
    review_path.write_text(
        "# 故事理解审核\n\n请审核三章事实、原子、跨章别名、时间线与保留的歧义。\n\n"
        "- climax_atom_id: ATOM-SRC-0003\n",
        encoding="utf-8",
    )
    write_json(
        data_root / "story-understanding-review.json",
        {
            "review_item": "story_understanding",
            "chapter_manifests": [
                {
                    "chapter_id": item["chapter_id"],
                    "path": f"02-story-understanding/chapters/{item['chapter_id']}/manifest.json",
                    "sha256": _sha256(story_root / "chapters" / item["chapter_id"] / "manifest.json"),
                }
                for item in chapter_index
            ],
            "review_markdown": {
                "path": "02-story-understanding/story-understanding-review.md",
                "sha256": _sha256(review_path),
            },
        },
    )

    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["current_step"] = 2
    state["steps"]["step_01"]["status"] = "completed"
    state["steps"]["step_02"]["status"] = "needs_review"
    state["pending_decisions"] = [
        {
            "decision_id": "DEC-V3-STORY-001",
            "step": 2,
            "status": "pending",
            "review_item": "story_understanding",
            "artifact": {
                "path": "02-story-understanding/story-understanding-review.md",
                "sha256": _sha256(review_path),
            },
        }
    ]
    write_json(state_path, state)
    _finalize_story_candidate(root)


def build_v3_adaptation_fixture(root: Path) -> None:
    build_v3_story_fixture(root)
    story_root = root / "02-story-understanding"
    design_root = root / "03-adaptation-design"
    atom_ids = []
    for chapter_id in ("CH-0001", "CH-0002", "CH-0003"):
        atom_ids.extend(
            json.loads(line)["atom_id"]
            for line in (story_root / "chapters" / chapter_id / "story-atoms.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line
        )

    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    decision = state["pending_decisions"][0]
    story_review = root / decision["artifact"]["path"]
    approved_artifact = {
        "step": 2,
        "review_item": "story_understanding",
        "path": decision["artifact"]["path"],
        "sha256": _sha256(story_review),
        "decision_id": decision["decision_id"],
    }
    decision["status"] = "approved"
    decision["resolution"] = {"outcome": "approved", "approved_artifacts": [approved_artifact]}
    state["approved_artifacts"] = [approved_artifact]
    state["steps"]["step_02"]["status"] = "approved"
    state["steps"]["step_03"]["status"] = "completed"
    state["current_step"] = 3
    write_json(state_path, state)

    data_root = design_root / "data"
    write_json(
        data_root / "relation-graph.json",
        {
            "nodes": atom_ids,
            "relations": [
                {"relation_id": "REL-000001", "from_atom_id": atom_ids[0], "to_atom_id": atom_ids[1], "type": "causes"},
                {"relation_id": "REL-000003", "from_atom_id": atom_ids[0], "to_atom_id": atom_ids[2], "type": "setup_for", "pair_id": "PAIR-0001"},
                {"relation_id": "REL-000004", "from_atom_id": atom_ids[2], "to_atom_id": atom_ids[0], "type": "payoff_of", "pair_id": "PAIR-0001"},
            ],
        },
    )
    dispositions = [
        {"atom_id": atom_ids[0], "disposition": "retained", "operation": "direct", "arc_id": "ARC-001", "beat_ids": ["BEAT-0001"]},
        {"atom_id": atom_ids[1], "disposition": "retained", "operation": "direct", "arc_id": "ARC-001", "beat_ids": ["BEAT-0002"]},
        {"atom_id": atom_ids[2], "disposition": "retained", "operation": "direct", "arc_id": "ARC-002", "beat_ids": ["BEAT-0003"]},
    ]
    write_jsonl(data_root / "atom-dispositions.jsonl", dispositions)
    write_jsonl(
        data_root / "source-to-beat-map.jsonl",
        [
            {"atom_id": row["atom_id"], "arc_id": row["arc_id"], "beat_id": row["beat_ids"][0], "operation": row["operation"]}
            for row in dispositions
        ],
    )
    write_jsonl(data_root / "omission-register.jsonl", [])
    write_jsonl(
        data_root / "bridge-claims.jsonl",
        [
            {
                "atom_id": "ATOM-ADP-0001",
                "kind": "continuity_link",
                "claim": "以抵达后的连续状态连接相邻故事弧",
                "basis_atom_ids": [atom_ids[1], atom_ids[2]],
                "changes_story_fact": False,
            }
        ],
    )

    arc_specs = [
        {
            "arc_id": "ARC-001",
            "chapter_ids": ["CH-0001", "CH-0002"],
            "atom_ids": atom_ids[:2],
            "beat_ids": ["BEAT-0001", "BEAT-0002"],
            "start_state": {"location": "rain-road", "knowledge": "message-unknown"},
            "end_state": {"location": "old-station", "knowledge": "message-found"},
        },
        {
            "arc_id": "ARC-002",
            "chapter_ids": ["CH-0003"],
            "atom_ids": atom_ids[2:],
            "beat_ids": ["BEAT-0003"],
            "start_state": {"location": "old-station", "knowledge": "message-found"},
            "end_state": {"location": "old-station", "knowledge": "message-understood"},
        },
    ]
    arc_index_rows = []
    for arc in arc_specs:
        arc_root = design_root / "arcs" / arc["arc_id"]
        arc_root.mkdir(parents=True, exist_ok=True)
        foundation = arc_root / "story-foundation.md"
        foundation.write_text(
            f"# {arc['arc_id']} 连续故事底稿\n\n按已批准原子顺序组织自然故事弧，不按时长均分。\n",
            encoding="utf-8",
        )
        beats = [
            {
                "beat_id": beat_id,
                "arc_id": arc["arc_id"],
                "source_atom_ids": [atom_id],
                "operation": "direct",
                "summary": "保持已批准原子语义",
            }
            for beat_id, atom_id in zip(arc["beat_ids"], arc["atom_ids"])
        ]
        if arc["arc_id"] == "ARC-002":
            beats[0]["bridge_atom_ids"] = ["ATOM-ADP-0001"]
        write_jsonl(arc_root / "beats.jsonl", beats)
        write_json(
            arc_root / "continuity.json",
            {"arc_id": arc["arc_id"], "start_state": arc["start_state"], "end_state": arc["end_state"]},
        )
        manifest_path = arc_root / "manifest.json"
        write_json(
            manifest_path,
            {
                "arc_id": arc["arc_id"],
                "chapter_ids": arc["chapter_ids"],
                "source_atom_ids": arc["atom_ids"],
                "story_understanding_approval": approved_artifact,
                "artifacts": {
                    "story_foundation_sha256": _sha256(foundation),
                    "beats_sha256": _sha256(arc_root / "beats.jsonl"),
                    "continuity_sha256": _sha256(arc_root / "continuity.json"),
                },
                "status": "completed",
            },
        )
        arc_index_rows.append(
            {
                "arc_id": arc["arc_id"],
                "chapter_ids": arc["chapter_ids"],
                "source_atom_ids": arc["atom_ids"],
                "path": f"03-adaptation-design/arcs/{arc['arc_id']}",
                "manifest_sha256": _sha256(manifest_path),
            }
        )

    write_json(
        data_root / "arc-index.json",
        {
            "arc_strategy": "natural_story_boundaries",
            "ordered_source_atom_ids": atom_ids,
            "climax_atom_id": "ATOM-SRC-0003",
            "arcs": arc_index_rows,
        },
    )
    (design_root / "adaptation-design-overview.md").write_text(
        "# 改编设计总览\n\n两个自然故事弧完整覆盖已批准原子；第一弧跨越相邻章节。\n",
        encoding="utf-8",
    )


def build_v3_screenplay_fixture(root: Path) -> None:
    build_v3_adaptation_fixture(root)
    design_root = root / "03-adaptation-design"
    screenplay_root = root / "04-screenplay"
    data_root = screenplay_root / "data"

    config_path = root / "project-config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["creative_brief"] = {
        "language": "zh-CN",
        "narration_mode": "none",
        "dialogue_policy": "source_first",
    }
    write_json(config_path, config)

    scenes = [
        {
            "scene_id": "SCENE-0001",
            "arc_id": "ARC-001",
            "beat_ids": ["BEAT-0001"],
            "source_atom_ids": ["ATOM-SRC-0001"],
            "goal": "阻止她冒雨离开",
            "conflict": "她必须在天亮前抵达旧站",
            "observable_action": "劝阻离开",
            "dialogue_block_ids": ["DIALOGUE-0001"],
            "narration": None,
            "sound": "雨声",
            "start_state": {"location": "rain-road", "knowledge": "message-unknown"},
            "end_state": {"location": "rain-road", "knowledge": "destination-declared"},
        },
        {
            "scene_id": "SCENE-0002",
            "arc_id": "ARC-001",
            "beat_ids": ["BEAT-0002"],
            "source_atom_ids": ["ATOM-SRC-0002"],
            "goal": "寻找旧站留下的线索",
            "conflict": "站台已经废弃",
            "observable_action": "发现字迹",
            "dialogue_block_ids": [],
            "narration": None,
            "sound": "远处列车回响",
            "start_state": {"location": "rain-road", "knowledge": "destination-declared"},
            "end_state": {"location": "old-station", "knowledge": "message-found"},
        },
        {
            "scene_id": "SCENE-0003",
            "arc_id": "ARC-002",
            "beat_ids": ["BEAT-0003"],
            "source_atom_ids": ["ATOM-SRC-0003"],
            "goal": "辨认字迹的来源",
            "conflict": "原文保留指代的不确定性",
            "observable_action": "理解来源",
            "dialogue_block_ids": [],
            "narration": None,
            "sound": "钟声",
            "start_state": {"location": "old-station", "knowledge": "message-found"},
            "end_state": {"location": "old-station", "knowledge": "message-understood"},
        },
    ]
    write_json(data_root / "scene-index.json", {"ordered_scene_ids": [row["scene_id"] for row in scenes], "scenes": scenes})
    write_jsonl(
        data_root / "scene-continuity.jsonl",
        [
            {
                "scene_id": row["scene_id"],
                "start_state": row["start_state"],
                "end_state": row["end_state"],
            }
            for row in scenes
        ],
    )
    dialogue_anchor = _raw_anchor(root, "CH-0001", "别走，雨还没有停。")
    write_jsonl(
        data_root / "dialogue-blocks.jsonl",
        [
            {
                "dialogue_id": "DIALOGUE-0001",
                "scene_id": "SCENE-0001",
                "block_type": "dialogue",
                "speaker_label": "未具名说话者",
                "text": "别走，雨还没有停。",
                "provenance": "source_direct",
                "source_atom_id": "ATOM-SRC-0001",
                "raw_anchor": dialogue_anchor,
            }
        ],
    )
    claims = [
        {
            "claim_id": "CLAIM-000001",
            "scene_id": "SCENE-0001",
            "beat_id": "BEAT-0001",
            "relation_id": "REL-000001",
            "source_atom_ids": ["ATOM-SRC-0001"],
            "actor_label": "未具名说话者",
            "predicate": "劝阻离开",
            "target_label": "她",
            "action_count": 1,
        },
        {
            "claim_id": "CLAIM-000002",
            "scene_id": "SCENE-0002",
            "beat_id": "BEAT-0002",
            "relation_id": "REL-000003",
            "source_atom_ids": ["ATOM-SRC-0002"],
            "actor_label": "她",
            "predicate": "发现字迹",
            "target_label": "时刻表背面",
            "action_count": 1,
        },
        {
            "claim_id": "CLAIM-000003",
            "scene_id": "SCENE-0003",
            "beat_id": "BEAT-0003",
            "relation_id": "REL-000004",
            "source_atom_ids": ["ATOM-SRC-0003"],
            "actor_label": "她",
            "predicate": "理解来源",
            "target_label": "那行字",
            "action_count": 1,
        },
    ]
    write_jsonl(data_root / "semantic-action-claims.jsonl", claims)

    dialogue_by_scene = {"SCENE-0001": ["DIALOGUE: DIALOGUE-0001 | 未具名说话者 | 别走，雨还没有停。"]}
    arc_manifests = []
    for arc_id in ("ARC-001", "ARC-002"):
        arc_scenes = [row for row in scenes if row["arc_id"] == arc_id]
        blocks = [f"# ARC {arc_id}"]
        for scene in arc_scenes:
            blocks.extend(
                [
                    f"## SCENE {scene['scene_id']}",
                    f"GOAL: {scene['goal']}",
                    f"CONFLICT: {scene['conflict']}",
                    f"ACTION: {scene['observable_action']}",
                    *(dialogue_by_scene.get(scene["scene_id"], ["DIALOGUE: NONE"])),
                    "NARRATION: NONE",
                    f"SOUND: {scene['sound']}",
                ]
            )
        arc_root = screenplay_root / "arcs" / arc_id
        arc_root.mkdir(parents=True, exist_ok=True)
        screenplay_path = arc_root / "screenplay.md"
        screenplay_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
        design_manifest = design_root / "arcs" / arc_id / "manifest.json"
        manifest_path = arc_root / "manifest.json"
        write_json(
            manifest_path,
            {
                "arc_id": arc_id,
                "scene_ids": [row["scene_id"] for row in arc_scenes],
                "adaptation_manifest": {
                    "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
                    "sha256": _sha256(design_manifest),
                },
                "screenplay_sha256": _sha256(screenplay_path),
                "status": "completed",
            },
        )
        arc_manifests.append(
            {
                "arc_id": arc_id,
                "path": f"04-screenplay/arcs/{arc_id}/manifest.json",
                "sha256": _sha256(manifest_path),
            }
        )

    review_path = screenplay_root / "screenplay-review.md"
    review_path.write_text(
        "# 剧本审核\n\n请审核连续场景、原文对白、语义动作声明和首尾状态。\n",
        encoding="utf-8",
    )
    adaptation_inputs = [
        {
            "arc_id": arc_id,
            "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
            "sha256": _sha256(design_root / "arcs" / arc_id / "manifest.json"),
        }
        for arc_id in ("ARC-001", "ARC-002")
    ]
    write_json(
        data_root / "screenplay-review.json",
        {
            "review_item": "screenplay",
            "adaptation_inputs": adaptation_inputs,
            "screenplay_manifests": arc_manifests,
            "semantic_action_claims_sha256": _sha256(data_root / "semantic-action-claims.jsonl"),
            "review_markdown": {
                "path": "04-screenplay/screenplay-review.md",
                "sha256": _sha256(review_path),
            },
        },
    )

    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["current_step"] = 4
    state["steps"]["step_04"]["status"] = "needs_review"
    state["pending_decisions"].append(
        {
            "decision_id": "DEC-V3-SCREENPLAY-001",
            "step": 4,
            "status": "pending",
            "review_item": "screenplay",
            "artifact": {
                "path": "04-screenplay/screenplay-review.md",
                "sha256": _sha256(review_path),
            },
        }
    )
    write_json(state_path, state)


def build_v3_entity_fixture(root: Path, approved: bool) -> None:
    build_v3_screenplay_fixture(root)
    screenplay_root = root / "04-screenplay"
    entity_root = root / "05-entity-bible"
    data_root = entity_root / "data"

    config_path = root / "project-config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["visual_brief"] = {
        "visual_medium": "2D animation",
        "art_style": "ink storybook",
        "realism_level": "stylized",
    }
    write_json(config_path, config)

    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    screenplay_decision = next(
        item for item in state["pending_decisions"] if item["review_item"] == "screenplay"
    )
    screenplay_review = root / screenplay_decision["artifact"]["path"]
    screenplay_artifact = {
        "step": 4,
        "review_item": "screenplay",
        "path": screenplay_decision["artifact"]["path"],
        "sha256": _sha256(screenplay_review),
        "decision_id": screenplay_decision["decision_id"],
    }
    screenplay_decision["status"] = "approved"
    screenplay_decision["resolution"] = {
        "outcome": "approved",
        "approved_artifacts": [screenplay_artifact],
    }
    state["approved_artifacts"].append(screenplay_artifact)
    state["steps"]["step_04"]["status"] = "approved"
    state["steps"]["step_05"]["status"] = "needs_review"
    state["current_step"] = 5

    character_anchor = _raw_anchor(root, "CH-0002", "她")
    location_anchor = _raw_anchor(root, "CH-0002", "废弃站台")
    background_anchor = _raw_anchor(root, "CH-0001", "雨")
    inventory = [
        {
            "candidate_id": "CAND-CHAR-001",
            "label": "她",
            "kind": "character",
            "scene_ids": ["SCENE-0001", "SCENE-0002", "SCENE-0003"],
            "raw_anchors": [character_anchor],
        },
        {
            "candidate_id": "CAND-LOC-001",
            "label": "旧站",
            "kind": "location",
            "scene_ids": ["SCENE-0002", "SCENE-0003"],
            "raw_anchors": [location_anchor],
        },
        {
            "candidate_id": "CAND-BG-001",
            "label": "雨",
            "kind": "ordinary_background",
            "scene_ids": ["SCENE-0001"],
            "raw_anchors": [background_anchor],
        },
    ]
    write_jsonl(data_root / "scene-noun-inventory.jsonl", inventory)
    candidates = [
        {**inventory[0], "selected": True, "selection_reason": "recurring_story_bearing_character"},
        {**inventory[1], "selected": True, "selection_reason": "recurring_story_bearing_location"},
        {**inventory[2], "selected": False, "selection_reason": "ordinary_background"},
    ]
    write_jsonl(data_root / "entity-candidates.jsonl", candidates)
    cards = [
        {
            "provisional_id": "PROV-CHAR-001",
            "candidate_id": "CAND-CHAR-001",
            "kind": "character",
            "label": "她",
            "scene_ids": inventory[0]["scene_ids"],
            "negative_constraints": ["保持红色外套不变"],
            "visual_details": [
                {
                    "text": "红色外套",
                    "provenance": "visualization_inference",
                    "basis": "为跨场景视觉一致性采用的可撤销设计",
                },
                {
                    "text": "人物称谓为她",
                    "provenance": "source_locked",
                    "raw_anchors": [character_anchor],
                },
            ],
        },
        {
            "provisional_id": "PROV-LOC-001",
            "candidate_id": "CAND-LOC-001",
            "kind": "location",
            "label": "旧站",
            "scene_ids": inventory[1]["scene_ids"],
            "negative_constraints": ["保持旧站结构一致"],
            "visual_details": [
                {
                    "text": "废弃站台",
                    "provenance": "source_locked",
                    "raw_anchors": [location_anchor],
                }
            ],
        },
    ]
    cards_path = data_root / "provisional-entity-cards.jsonl"
    write_jsonl(cards_path, cards)
    bible_path = entity_root / "entity-bible.md"
    bible_path.parent.mkdir(parents=True, exist_ok=True)
    bible_path.write_text(
        "# 实体圣经\n\n候选筛选与最小视觉卡：角色“她”、地点“旧站”；普通背景“雨”不建卡。\n",
        encoding="utf-8",
    )
    review_path = entity_root / "entity-bible-review.md"
    review_path.write_text(
        "# 实体圣经审核\n\n一次审核同时覆盖候选选择理由、原文锁定细节和可撤销视觉化推断。\n",
        encoding="utf-8",
    )
    review_sidecar = data_root / "entity-bible-review.json"
    write_json(
        review_sidecar,
        {
            "review_item": "entity_bible",
            "screenplay_approval": screenplay_artifact,
            "scene_noun_inventory_sha256": _sha256(data_root / "scene-noun-inventory.jsonl"),
            "entity_candidates_sha256": _sha256(data_root / "entity-candidates.jsonl"),
            "provisional_cards_sha256": _sha256(cards_path),
            "entity_bible": {"path": "05-entity-bible/entity-bible.md", "sha256": _sha256(bible_path)},
            "review_markdown": {"path": "05-entity-bible/entity-bible-review.md", "sha256": _sha256(review_path)},
        },
    )
    entity_decision = {
        "decision_id": "DEC-V3-ENTITY-001",
        "step": 5,
        "status": "pending",
        "review_item": "entity_bible",
        "artifact": {
            "path": "05-entity-bible/entity-bible-review.md",
            "sha256": _sha256(review_path),
        },
    }
    state["pending_decisions"].append(entity_decision)

    if approved:
        entity_decision["status"] = "approved"
        approved_entity_artifacts = [
            {
                "step": 5,
                "review_item": "entity_bible",
                "path": "05-entity-bible/entity-bible-review.md",
                "sha256": _sha256(review_path),
                "decision_id": entity_decision["decision_id"],
            },
            {
                "step": 5,
                "review_item": "entity_bible",
                "path": "05-entity-bible/data/provisional-entity-cards.jsonl",
                "sha256": _sha256(cards_path),
                "decision_id": entity_decision["decision_id"],
            },
            {
                "step": 5,
                "review_item": "entity_bible",
                "path": "05-entity-bible/entity-bible.md",
                "sha256": _sha256(bible_path),
                "decision_id": entity_decision["decision_id"],
            },
        ]
        entity_decision["resolution"] = {
            "outcome": "approved",
            "approved_artifacts": approved_entity_artifacts,
        }
        state["approved_artifacts"].extend(approved_entity_artifacts)
        state["steps"]["step_05"]["status"] = "approved"
        write_json(
            data_root / "entity-registry.json",
            {
                "review_decision_id": entity_decision["decision_id"],
                "approved_cards_sha256": _sha256(cards_path),
                "entities": [
                    {
                        "entity_id": "CHAR-001",
                        "provisional_id": "PROV-CHAR-001",
                        "candidate_id": "CAND-CHAR-001",
                        "kind": "character",
                        "label": "她",
                        "scene_ids": inventory[0]["scene_ids"],
                    },
                    {
                        "entity_id": "LOC-001",
                        "provisional_id": "PROV-LOC-001",
                        "candidate_id": "CAND-LOC-001",
                        "kind": "location",
                        "label": "旧站",
                        "scene_ids": inventory[1]["scene_ids"],
                    },
                ],
            },
        )
        write_jsonl(
            data_root / "scene-entity-backfill.jsonl",
            [
                {"scene_id": "SCENE-0001", "entity_ids": ["CHAR-001"]},
                {"scene_id": "SCENE-0002", "entity_ids": ["CHAR-001", "LOC-001"]},
                {"scene_id": "SCENE-0003", "entity_ids": ["CHAR-001", "LOC-001"]},
            ],
        )

    write_json(state_path, state)


def build_v3_video_package_fixture(root: Path) -> None:
    build_v3_entity_fixture(root, approved=True)
    screenplay_root = root / "04-screenplay"
    entity_root = root / "05-entity-bible"
    video_root = root / "06-video-task-package"
    data_root = video_root / "data"

    config_path = root / "project-config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["release_brief"] = {"platforms": ["Douyin"]}
    config["visual_brief"].update({"aspect_ratio": "9:16", "resolution": "1080x1920"})
    config["production_brief"] = {"generation_method": "Seedance 2.0"}
    config["episode_brief"] = {"duration_preference": 5}
    write_json(config_path, config)

    scenes_data = json.loads((screenplay_root / "data/scene-index.json").read_text(encoding="utf-8"))
    scenes = scenes_data["scenes"]
    scene_by_id = {row["scene_id"]: row for row in scenes}
    claims = [
        json.loads(line)
        for line in (screenplay_root / "data/semantic-action-claims.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    backfill = [
        json.loads(line)
        for line in (entity_root / "data/scene-entity-backfill.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    entity_ids_by_scene = {row["scene_id"]: row["entity_ids"] for row in backfill}
    registry = json.loads((entity_root / "data/entity-registry.json").read_text(encoding="utf-8"))
    cards = [
        json.loads(line)
        for line in (entity_root / "data/provisional-entity-cards.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    card_by_provisional = {row["provisional_id"]: row for row in cards}
    compiler_entities = {}
    for entity in registry["entities"]:
        card = card_by_provisional[entity["provisional_id"]]
        compiler_entities[entity["entity_id"]] = {
            "description": "; ".join(detail["text"] for detail in card["visual_details"]),
            "negative_constraints": card.get("negative_constraints", []),
        }

    shots = []
    nodes = []
    project = {
        "platform": "Douyin",
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "generation_method": "Seedance 2.0",
        "negative_constraints": ["不得新增动作、对白或道具"],
    }
    node_manifests = []
    for position, claim in enumerate(claims, start=1):
        scene = scene_by_id[claim["scene_id"]]
        shot_id = f"SHOT-{position:06d}"
        node_id = f"NODE-{position:06d}"
        entity_ids = entity_ids_by_scene[scene["scene_id"]]
        shot = {
            "shot_id": shot_id,
            "arc_id": scene["arc_id"],
            "scene_id": scene["scene_id"],
            "claim_id": claim["claim_id"],
            "source_atom_ids": claim["source_atom_ids"],
            "action_predicate": claim["predicate"],
            "action_count": 1,
            "entity_ids": entity_ids,
            "static_composition": [f"medium view of {claim['actor_label']}", "composition single-subject"],
            "camera": "locked medium",
            "negative_constraints": ["不得改变已批准动作"],
            "start_state": scene["start_state"],
            "end_state": scene["end_state"],
            "dialogue_block_ids": scene["dialogue_block_ids"],
            "estimated_seconds": 5,
        }
        shots.append(shot)
        risk_level = "medium" if position == 2 else "low"
        fallback = (
            {
                "strategy": "split_static_and_motion",
                "preserve": ["action_predicate", "entity_ids", "start_state", "end_state"],
            }
            if risk_level == "medium"
            else None
        )
        node = {
            "node_id": node_id,
            "arc_id": scene["arc_id"],
            "scene_id": scene["scene_id"],
            "shot_ids": [shot_id],
            "dialogue_block_ids": scene["dialogue_block_ids"],
            "narration": scene["narration"],
            "music": None,
            "sfx": [scene["sound"]],
            "start_state": scene["start_state"],
            "end_state": scene["end_state"],
            "negative_constraints": ["保持首尾状态"],
            "estimated_seconds": 5,
            "preferred_duration_seconds": 5,
            "duration_policy": "soft_preference",
            "risk_level": risk_level,
            "fallback": fallback,
        }
        nodes.append(node)

        static_parts = shot["static_composition"] + [compiler_entities[entity_id]["description"] for entity_id in entity_ids]
        negative_parts = (
            project["negative_constraints"]
            + shot["negative_constraints"]
            + node["negative_constraints"]
            + [constraint for entity_id in entity_ids for constraint in compiler_entities[entity_id]["negative_constraints"]]
        )
        compiled = {
            "node_id": node_id,
            "static_first_frame": "; ".join(dict.fromkeys(static_parts)),
            "dynamic_motion": shot["action_predicate"],
            "camera": shot["camera"],
            "audio": {
                "dialogue_block_ids": node["dialogue_block_ids"],
                "narration": node["narration"],
                "music": node["music"],
                "sfx": node["sfx"],
            },
            "negative_prompt": "; ".join(dict.fromkeys(negative_parts)),
            "continuity": {"start_state": node["start_state"], "end_state": node["end_state"]},
            "platform": {
                "name": project["platform"],
                "aspect_ratio": project["aspect_ratio"],
                "resolution": project["resolution"],
                "generation_method": project["generation_method"],
            },
            "fallback": fallback,
        }
        node_root = video_root / "nodes" / node_id
        write_json(node_root / "compiled-task.json", compiled)
        markdown = (
            f"# 视频节点 {node_id}\n\n"
            f"- 镜头：{shot_id}\n"
            f"- 静态首帧：{compiled['static_first_frame']}\n"
            f"- 动态动作：{compiled['dynamic_motion']}\n"
            f"- Camera：{compiled['camera']}\n"
            f"- 对白块：{','.join(compiled['audio']['dialogue_block_ids']) or 'NONE'}\n"
            f"- 旁白：{compiled['audio']['narration'] or 'NONE'}\n"
            f"- 音乐：{compiled['audio']['music'] or 'NONE'}\n"
            f"- 音效：{','.join(compiled['audio']['sfx']) or 'NONE'}\n"
            f"- 负向约束：{compiled['negative_prompt']}\n"
            f"- 平台：{compiled['platform']['name']}\n"
            f"- 画幅：{compiled['platform']['aspect_ratio']}\n"
            f"- 分辨率：{compiled['platform']['resolution']}\n"
            f"- 生成方式：{compiled['platform']['generation_method']}\n"
            f"- 首状态：{json.dumps(compiled['continuity']['start_state'], ensure_ascii=False, separators=(',', ':'))}\n"
            f"- 尾状态：{json.dumps(compiled['continuity']['end_state'], ensure_ascii=False, separators=(',', ':'))}\n"
            f"- 降级：{json.dumps(compiled['fallback'], ensure_ascii=False, separators=(',', ':')) if compiled['fallback'] else 'NONE'}\n"
        )
        task_path = node_root / "video-node-task.md"
        task_path.write_text(markdown, encoding="utf-8")
        manifest_path = node_root / "manifest.json"
        write_json(
            manifest_path,
            {
                "node_id": node_id,
                "shot_ids": [shot_id],
                "compiled_task_sha256": _sha256(node_root / "compiled-task.json"),
                "video_node_task_sha256": _sha256(task_path),
                "status": "completed",
            },
        )
        node_manifests.append(
            {"node_id": node_id, "path": f"06-video-task-package/nodes/{node_id}/manifest.json", "sha256": _sha256(manifest_path)}
        )

    write_jsonl(data_root / "shot-index.jsonl", shots)
    write_jsonl(data_root / "node-index.jsonl", nodes)
    write_jsonl(
        data_root / "continuity.jsonl",
        [
            {"node_id": row["node_id"], "start_state": row["start_state"], "end_state": row["end_state"]}
            for row in nodes
        ],
    )

    storyboards = []
    for arc_id in ("ARC-001", "ARC-002"):
        arc_shots = [row for row in shots if row["arc_id"] == arc_id]
        arc_nodes = [row for row in nodes if row["arc_id"] == arc_id]
        storyboard_path = video_root / "arcs" / arc_id / "storyboard.md"
        storyboard_path.parent.mkdir(parents=True, exist_ok=True)
        storyboard_path.write_text(
            f"# {arc_id} 分镜\n\n"
            + "\n".join(
                f"- {shot['shot_id']} / {node['node_id']}：{shot['action_predicate']}"
                for shot, node in zip(arc_shots, arc_nodes)
            )
            + "\n",
            encoding="utf-8",
        )
        storyboards.append(
            {"arc_id": arc_id, "path": f"06-video-task-package/arcs/{arc_id}/storyboard.md", "sha256": _sha256(storyboard_path)}
        )

    review_path = video_root / "video-package-review.md"
    review_path.write_text(
        "# 视频任务包审核\n\n请审核语义镜头、视频节点、分层提示词、连续性、降级策略与平台实现参数。\n",
        encoding="utf-8",
    )
    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    entity_decision = next(item for item in state["pending_decisions"] if item["review_item"] == "entity_bible")
    screenplay_artifact = next(item for item in state["approved_artifacts"] if item.get("review_item") == "screenplay")
    entity_artifacts = entity_decision["resolution"]["approved_artifacts"]
    write_json(
        data_root / "video-package-review.json",
        {
            "review_item": "video_task_package",
            "screenplay_approval": screenplay_artifact,
            "entity_approval_artifacts": entity_artifacts,
            "semantic_action_claims_sha256": _sha256(screenplay_root / "data/semantic-action-claims.jsonl"),
            "entity_registry_sha256": _sha256(entity_root / "data/entity-registry.json"),
            "entity_cards_sha256": _sha256(entity_root / "data/provisional-entity-cards.jsonl"),
            "scene_backfill_sha256": _sha256(entity_root / "data/scene-entity-backfill.jsonl"),
            "shot_index_sha256": _sha256(data_root / "shot-index.jsonl"),
            "node_index_sha256": _sha256(data_root / "node-index.jsonl"),
            "node_manifests": node_manifests,
            "storyboards": storyboards,
            "review_markdown": {"path": "06-video-task-package/video-package-review.md", "sha256": _sha256(review_path)},
        },
    )
    state["current_step"] = 6
    state["steps"]["step_06"]["status"] = "needs_review"
    state["pending_decisions"].append(
        {
            "decision_id": "DEC-V3-VIDEO-001",
            "step": 6,
            "status": "pending",
            "review_item": "video_task_package",
            "artifact": {"path": "06-video-task-package/video-package-review.md", "sha256": _sha256(review_path)},
        }
    )
    write_json(state_path, state)


def upgrade_v3_package_to_long_book(root: Path) -> None:
    """Replace the three-chapter source with the deterministic eight-chapter fixture.

    The first three chapter slices are byte-identical to the minimal fixture, so
    downstream source anchors remain valid. Source and story manifests are
    refreshed to prove that chapter-scale sharding does not invalidate approved
    adaptation semantics.
    """
    fixture = Path(__file__).parents[1] / "fixtures" / "v3-long-book" / "sources" / "book.md"
    source_text = fixture.read_text(encoding="utf-8")
    selected_source_hash = _sha256(fixture)
    headings = [
        "第一章 离别",
        "第二章 旧站",
        "第三章 回声",
        "第四章 长廊（第一卷）",
        "第五章 潮线（第二卷）",
        "第六章 名册（第二卷）",
        "第七章 对岸（第二卷）",
        "第八章 归航（第二卷）",
    ]
    chapter_ids = [f"CH-{position:04d}" for position in range(1, 9)]
    starts = [source_text.index(f"# {heading}") for heading in headings]
    ends = starts[1:] + [len(source_text)]

    source_root = root / "01-source-preparation"
    cache = source_root / "cache" / "book.md"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(source_text, encoding="utf-8")
    source_hash = _sha256(cache)
    coverage = []
    segment_counter = 1

    for position, (chapter_id, title, start, end) in enumerate(zip(chapter_ids, headings, starts, ends)):
        coverage.append({"chapter_id": chapter_id, "start_ordinal": start, "end_ordinal": end})
        chapter_root = source_root / "chapters" / chapter_id
        chapter_root.mkdir(parents=True, exist_ok=True)
        chapter_text = source_text[start:end]
        chapter_source = chapter_root / "source.txt"
        chapter_source.write_text(chapter_text, encoding="utf-8")

        uninterrupted_ranges = []
        if chapter_id == "CH-0001":
            dialogue = "“别走，雨还没有停。”\n“我必须在天亮前赶到旧站。”"
            dialogue_start = source_text.index(dialogue)
            uninterrupted_ranges.append(
                {"start_ordinal": dialogue_start, "end_ordinal": dialogue_start + len(dialogue)}
            )
        elif chapter_id == "CH-0004":
            dialogue = "“听见三次回声后再开门。”\n“如果只听见两次呢？”\n“那就继续走，直到灯重新亮起。”"
            dialogue_start = source_text.index(dialogue)
            uninterrupted_ranges.append(
                {"start_ordinal": dialogue_start, "end_ordinal": dialogue_start + len(dialogue)}
            )

        write_json(
            chapter_root / "structure.json",
            {
                "chapter_id": chapter_id,
                "title": title,
                "volume_id": "VOL-001" if position < 4 else "VOL-002",
                "start_ordinal": start,
                "end_ordinal": end,
                "uninterrupted_ranges": uninterrupted_ranges,
                "subshard_reason": "long_chapter_natural_paragraph_boundary" if chapter_id == "CH-0004" else None,
            },
        )

        boundaries = [start, end]
        if chapter_id == "CH-0004":
            boundaries.insert(1, source_text.index("长廊尽头", start, end))
        segments = []
        for segment_start, segment_end in zip(boundaries, boundaries[1:]):
            segment_id = f"SEG-{segment_counter:05d}"
            segment_counter += 1
            segments.append(
                {
                    "segment_id": segment_id,
                    "chapter_id": chapter_id,
                    "start_ordinal": segment_start,
                    "end_ordinal": segment_end,
                    "anchor": {
                        "source_path": "01-source-preparation/cache/book.md",
                        "source_sha256": source_hash,
                        "start_ordinal": segment_start,
                        "end_ordinal": segment_end,
                    },
                }
            )
        write_jsonl(chapter_root / "segments.jsonl", segments)
        write_json(
            chapter_root / "manifest.json",
            {
                "chapter_id": chapter_id,
                "start_ordinal": start,
                "end_ordinal": end,
                "predecessor_chapter_id": chapter_ids[position - 1] if position else None,
                "successor_chapter_id": chapter_ids[position + 1] if position + 1 < len(chapter_ids) else None,
                "selected_source_sha256": selected_source_hash,
                "source_cache_path": "01-source-preparation/cache/book.md",
                "source_cache_sha256": source_hash,
                "chapter_source_sha256": _sha256(chapter_source),
                "segments_sha256": _sha256(chapter_root / "segments.jsonl"),
                "status": "completed",
            },
        )

    write_json(
        source_root / "book-index.json",
        {
            "source_id": "SRC-001",
            "selected_source_path": str(fixture),
            "selected_source_sha256": selected_source_hash,
            "source_cache_path": "01-source-preparation/cache/book.md",
            "source_cache_sha256": source_hash,
            "declared_start_ordinal": 0,
            "declared_end_ordinal": len(source_text),
            "chapter_ids": chapter_ids,
            "coverage": coverage,
            "volumes": [
                {"volume_id": "VOL-001", "chapter_ids": chapter_ids[:4]},
                {"volume_id": "VOL-002", "chapter_ids": chapter_ids[4:]},
            ],
        },
    )

    config_path = root / "project-config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["source_scope"]["selected_source"]["value"]["path"] = str(fixture)
    config["source_scope"]["selected_source"]["value"]["sha256"] = selected_source_hash
    write_json(config_path, config)

    story_root = root / "02-story-understanding"
    if not story_root.is_dir():
        return

    chapter_index = []
    source_manifest_inputs = []
    for position, chapter_id in enumerate(chapter_ids):
        story_chapter = story_root / "chapters" / chapter_id
        story_chapter.mkdir(parents=True, exist_ok=True)
        facts_path = story_chapter / "facts.jsonl"
        atoms_path = story_chapter / "story-atoms.jsonl"
        ambiguities_path = story_chapter / "ambiguities.json"
        analysis_path = story_chapter / "chapter-analysis.md"
        if position >= 3:
            write_jsonl(facts_path, [])
            write_jsonl(atoms_path, [])
            write_json(ambiguities_path, {"regions": []})
            analysis_path.write_text(
                f"# {chapter_id} 章节理解\n\n本章已逐段审阅；当前改编范围未提取独立故事原子，处置依据记录在 manifest 中。\n",
                encoding="utf-8",
            )

        source_manifest = source_root / "chapters" / chapter_id / "manifest.json"
        source_segments = [
            json.loads(line)
            for line in (source_root / "chapters" / chapter_id / "segments.jsonl").read_text(encoding="utf-8").splitlines()
            if line
        ]
        existing_atoms = [
            json.loads(line)
            for line in atoms_path.read_text(encoding="utf-8").splitlines()
            if line
        ]
        outcomes = []
        for segment in source_segments:
            if existing_atoms:
                outcomes.append(
                    {
                        "segment_id": segment["segment_id"],
                        "outcome": "atomized",
                        "atom_ids": [row["atom_id"] for row in existing_atoms],
                    }
                )
            else:
                outcomes.append(
                    {
                        "segment_id": segment["segment_id"],
                        "outcome": "excluded",
                        "atom_ids": [],
                        "basis": "outside_current_adaptation_scope",
                    }
                )
        manifest_path = story_chapter / "manifest.json"
        write_json(
            manifest_path,
            {
                "chapter_id": chapter_id,
                "source_manifest": {
                    "path": f"01-source-preparation/chapters/{chapter_id}/manifest.json",
                    "sha256": _sha256(source_manifest),
                },
                "source_region_outcomes": outcomes,
                "artifacts": {
                    "chapter_analysis_sha256": _sha256(analysis_path),
                    "facts_sha256": _sha256(facts_path),
                    "story_atoms_sha256": _sha256(atoms_path),
                    "ambiguities_sha256": _sha256(ambiguities_path),
                },
                "status": "completed",
            },
        )
        chapter_index.append(
            {
                "chapter_id": chapter_id,
                "owner": f"chapter:{chapter_id}",
                "path": f"02-story-understanding/chapters/{chapter_id}",
                "manifest_sha256": _sha256(manifest_path),
            }
        )
        source_manifest_inputs.append(
            {
                "chapter_id": chapter_id,
                "path": f"01-source-preparation/chapters/{chapter_id}/manifest.json",
                "sha256": _sha256(source_manifest),
            }
        )

    write_json(story_root / "chapter-index.json", {"chapters": chapter_index})
    registers_path = story_root / "data" / "global-registers.json"
    registers = json.loads(registers_path.read_text(encoding="utf-8"))
    registers["chapter_manifests"] = source_manifest_inputs
    write_json(registers_path, registers)
    review_path = story_root / "data" / "story-understanding-review.json"
    review = json.loads(review_path.read_text(encoding="utf-8"))
    review["chapter_manifests"] = [
        {
            "chapter_id": item["chapter_id"],
            "path": f"02-story-understanding/chapters/{item['chapter_id']}/manifest.json",
            "sha256": _sha256(story_root / "chapters" / item["chapter_id"] / "manifest.json"),
        }
        for item in chapter_index
    ]
    write_json(review_path, review)
    _finalize_story_candidate(root)


def build_v3_long_book_fixture(root: Path) -> None:
    """Build the final Step 6 package against the eight-chapter source fixture."""
    build_v3_video_package_fixture(root)
    upgrade_v3_package_to_long_book(root)
