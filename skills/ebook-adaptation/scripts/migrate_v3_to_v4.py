#!/usr/bin/env python3
"""Plan and apply a destination-only layout-v3 to layout-v4 migration."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import uuid
from pathlib import Path

from layout_version import detect_layout_version
from markdown_contract import parse_sections, parse_stable_blocks
from validate_step import validate_step
from validation import sha256_file


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot losslessly aggregate invalid {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"cannot losslessly aggregate non-object {path.name}")
    return value


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        raise ValueError(f"cannot losslessly aggregate missing {path.as_posix()}")
    rows: list[dict] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"cannot losslessly aggregate invalid {path.name} line {line_number}: {exc}"
            ) from exc
        if not isinstance(value, dict):
            raise ValueError(f"cannot losslessly aggregate non-object {path.name} line {line_number}")
        rows.append(value)
    return rows


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_markdown(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _assert_distinct_non_nested(source: Path, destination: Path) -> tuple[Path, Path]:
    source_resolved = source.resolve()
    destination_resolved = destination.resolve()
    if (
        source_resolved == destination_resolved
        or source_resolved in destination_resolved.parents
        or destination_resolved in source_resolved.parents
    ):
        raise ValueError("source and destination must be distinct and non-nested")
    return source_resolved, destination_resolved


def _highest_step(root: Path) -> int:
    probes = (
        (6, "06-video-task-package/data/node-index.jsonl"),
        (5, "05-entity-bible/data/entity-bible-review.json"),
        (4, "04-screenplay/data/scene-index.json"),
        (3, "03-adaptation-design/data/arc-index.json"),
        (2, "02-story-understanding/data/global-registers.json"),
        (1, "01-source-preparation/book-index.json"),
    )
    return next((step for step, relative in probes if (root / relative).is_file()), 0)


def _required_v3_files(root: Path, highest_step: int) -> None:
    required = [
        "project-config.json",
        "workflow-state.json",
        "package-manifest.json",
    ]
    if highest_step >= 1:
        required.append("01-source-preparation/book-index.json")
    if highest_step >= 2:
        required.extend(
            (
                "02-story-understanding/chapter-index.json",
                "02-story-understanding/data/global-registers.json",
                "02-story-understanding/data/story-understanding-freeze.json",
                "02-story-understanding/story-understanding-review.md",
            )
        )
    if highest_step >= 3:
        required.extend(
            (
                "03-adaptation-design/data/arc-index.json",
                "03-adaptation-design/data/atom-dispositions.jsonl",
                "03-adaptation-design/data/source-to-beat-map.jsonl",
                "03-adaptation-design/data/bridge-claims.jsonl",
            )
        )
    if highest_step >= 4:
        required.extend(
            (
                "04-screenplay/data/scene-index.json",
                "04-screenplay/data/dialogue-blocks.jsonl",
                "04-screenplay/data/semantic-action-claims.jsonl",
                "04-screenplay/screenplay-review.md",
            )
        )
    if highest_step >= 5:
        required.extend(
            (
                "05-entity-bible/data/entity-candidates.jsonl",
                "05-entity-bible/data/provisional-entity-cards.jsonl",
                "05-entity-bible/data/entity-bible-review.json",
                "05-entity-bible/entity-bible.md",
                "05-entity-bible/entity-bible-review.md",
            )
        )
    if highest_step >= 6:
        required.extend(
            (
                "05-entity-bible/data/entity-registry.json",
                "06-video-task-package/data/shot-index.jsonl",
                "06-video-task-package/data/node-index.jsonl",
                "06-video-task-package/data/video-package-review.json",
                "06-video-task-package/video-package-review.md",
            )
        )
    missing = [relative for relative in required if not (root / relative).is_file()]
    if missing:
        raise ValueError(f"cannot losslessly aggregate missing {', '.join(missing)}")


def _source_files(root: Path) -> list[dict[str, object]]:
    return [
        {
            "path": path.relative_to(root).as_posix(),
            "sha256": sha256_file(path),
            "size": path.stat().st_size,
        }
        for path in sorted(root.rglob("*"))
        if path.is_file()
    ]


def _public_outputs(root: Path, highest_step: int) -> list[str]:
    chapter_ids: list[str] = []
    source_index = root / "01-source-preparation/book-index.json"
    if source_index.is_file():
        value = _read_json(source_index).get("chapter_ids")
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            chapter_ids = value
    outputs = ["project-brief.md"]
    if highest_step >= 1:
        outputs.extend(f"01-source/chapters/{chapter_id}/chapter-source.md" for chapter_id in chapter_ids)
    if highest_step >= 2:
        outputs.extend(f"02-story/chapters/{chapter_id}/chapter-story.md" for chapter_id in chapter_ids)
        outputs.extend(("02-story/global-story-canon.md", "reviews/story-understanding-review.md"))
    if highest_step >= 3:
        outputs.extend(
            f"03-foundation/chapters/{chapter_id}/chapter-foundation.md"
            for chapter_id in chapter_ids
        )
    if highest_step >= 4:
        outputs.extend(
            f"04-screenplay/chapters/{chapter_id}/chapter-screenplay.md"
            for chapter_id in chapter_ids
        )
        outputs.append("reviews/screenplay-review.md")
    if highest_step >= 5:
        outputs.extend(("05-entity-bible/entity-bible.md", "reviews/entity-bible-review.md"))
    if highest_step >= 6:
        outputs.extend(
            f"06-video-package/chapters/{chapter_id}/chapter-storyboard.md"
            for chapter_id in chapter_ids
        )
        outputs.append("reviews/video-package-review.md")
    return outputs


def build_migration_plan(v3_root: Path, v4_root: Path) -> dict:
    """Build a read-only migration plan without creating the destination."""
    source, destination = _assert_distinct_non_nested(v3_root, v4_root)
    if destination.exists():
        raise ValueError("migration destination already exists")
    if not source.is_dir() or detect_layout_version(source) != 3:
        raise ValueError("migration source must be a layout v3 package")
    highest_step = _highest_step(source)
    _required_v3_files(source, highest_step)
    files = _source_files(source)
    fingerprint = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "migration_id": f"MIG-V4-{fingerprint[:16].upper()}",
        "source_layout_version": 3,
        "destination_layout_version": 4,
        "source_root": source.as_posix(),
        "destination_root": destination.as_posix(),
        "source_package_sha256": fingerprint,
        "highest_complete_step": highest_step,
        "public_outputs": _public_outputs(source, highest_step),
        "source_files": files,
        "path_mapping": [
            {
                "old_path": row["path"],
                "evidence_path": f"00-control/internal/migration/evidence/v3/{row['path']}",
                "sha256": row["sha256"],
            }
            for row in files
        ],
        "source_mutation": "forbidden",
        "publish_policy": "staging_then_atomic_rename",
    }


def _initial_state(project_id: str) -> dict:
    return {
        "project_id": project_id,
        "layout_version": 4,
        "current_step": 0,
        "steps": {f"step_{step:02d}": {"status": "pending"} for step in range(7)},
        "approved_artifacts": [],
        "pending_decisions": [],
        "revision_history": [],
    }


def _register_outputs(manifest: dict, step: int, root: Path, paths: list[Path]) -> None:
    manifest.setdefault("step_outputs", {})[f"step_{step:02d}"] = [
        {
            "step": step,
            "path": path.relative_to(root).as_posix(),
            "sha256": sha256_file(path),
        }
        for path in paths
    ]


def _copy_evidence(source: Path, staging: Path, plan: dict) -> None:
    evidence = staging / "00-control/internal/migration/evidence/v3"
    for row in plan["source_files"]:
        source_path = source / row["path"]
        if not source_path.is_file() or sha256_file(source_path) != row["sha256"]:
            raise ValueError(f"source changed during migration preflight: {row['path']}")
        target = evidence / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target)
        if sha256_file(target) != row["sha256"]:
            raise ValueError(f"copied evidence hash mismatch: {row['path']}")


def _build_control(staging: Path, source: Path, plan: dict) -> tuple[dict, dict]:
    internal = staging / "00-control/internal"
    project_id = f"MIGRATED-{plan['migration_id']}"
    _write_markdown(
        staging / "project-brief.md",
        "# 迁移项目简报\n\n"
        "## 已识别\n\n来源为只读 layout v3 包，原文范围与既有语义全部保留。\n\n"
        "## 建议采用\n\n采用 layout v4 自包含 Markdown 和四道审核。\n\n"
        "## 必须确认\n\n迁移目标目录已由调用者明确。\n\n"
        "## 主动延后\n\n未完成阶段沿用待处理状态。\n",
    )
    old_config = _read_json(source / "project-config.json")
    migrated_config = {
        key: value
        for key, value in old_config.items()
        if key not in {"project_id", "layout_version"}
    }
    migrated_config.update(
        {
            "project_id": project_id,
            "layout_version": 4,
            "migrated_from": {
                "source_root": source.as_posix(),
                "source_package_sha256": plan["source_package_sha256"],
            },
        }
    )
    visual = migrated_config.get("visual_brief")
    if isinstance(visual, dict) and not visual.get("visual_style"):
        visual["visual_style"] = "；".join(
            str(value) for key, value in visual.items()
            if key != "visual_style" and value
        ) or "沿用 layout v3 已批准视觉约束"
    _write_json(internal / "project-config.json", migrated_config)
    state = _initial_state(project_id)
    manifest = {"project_id": project_id, "layout_version": 4, "step_outputs": {}}
    _register_outputs(manifest, 0, staging, [staging / "project-brief.md"])
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)
    return state, manifest


def _build_source(staging: Path, source: Path, state: dict, manifest: dict) -> list[str]:
    internal = staging / "00-control/internal"
    v3_index = _read_json(source / "01-source-preparation/book-index.json")
    chapter_ids = v3_index.get("chapter_ids")
    if not isinstance(chapter_ids, list) or not chapter_ids or not all(isinstance(item, str) for item in chapter_ids):
        raise ValueError("cannot losslessly aggregate invalid v3 chapter order")
    chapter_texts: list[str] = []
    for chapter_id in chapter_ids:
        path = source / f"01-source-preparation/chapters/{chapter_id}/source.txt"
        if not path.is_file():
            raise ValueError(f"cannot losslessly aggregate missing chapter source {chapter_id}")
        chapter_texts.append(path.read_text(encoding="utf-8").strip())

    selected = Path(str(v3_index.get("selected_source_path", "")))
    if not selected.is_absolute():
        selected = source / selected
    if not selected.is_file():
        selected = source / str(v3_index.get("source_cache_path", ""))
    if not selected.is_file():
        raise ValueError("cannot losslessly aggregate unavailable selected source")
    original = internal / "source/original-source.bin"
    original.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(selected, original)
    cache_text = "".join(chapter_texts)
    cache = _write_markdown(internal / "source/source-cache.txt", cache_text)

    coverage: list[dict[str, object]] = []
    public_paths: list[Path] = []
    cursor = 0
    for position, (chapter_id, chapter_text) in enumerate(zip(chapter_ids, chapter_texts)):
        end = cursor + len(chapter_text)
        predecessor = chapter_ids[position - 1] if position else None
        successor = chapter_ids[position + 1] if position + 1 < len(chapter_ids) else None
        public = _write_markdown(
            staging / f"01-source/chapters/{chapter_id}/chapter-source.md",
            f"# {chapter_id} 迁移章节原文\n\n"
            "## 原文版本\n\nlayout v3 只读证据迁移，字节证据保存在内部迁移区。\n\n"
            f"## 章节范围\n\n字符区间 [{cursor}, {end})。\n\n"
            f"## 完整章节文本\n\n{chapter_text}\n\n"
            "## 提取风险\n\n未改写 v3 章节文本；原排版差异保留在迁移证据中。\n\n"
            f"## 前后章节\n\n前章：{predecessor or '无'}；后章：{successor or '无'}。\n",
        )
        public_paths.append(public)
        coverage.append(
            {
                "chapter_id": chapter_id,
                "start_ordinal": cursor,
                "end_ordinal": end,
                "chapter_path": public.relative_to(staging).as_posix(),
                "chapter_sha256": sha256_file(public),
                "predecessor_chapter_id": predecessor,
                "successor_chapter_id": successor,
            }
        )
        cursor = end
    _write_json(
        internal / "indices/step-01.json",
        {
            "selected_source_path": original.relative_to(staging).as_posix(),
            "selected_source_sha256": sha256_file(original),
            "source_cache_path": cache.relative_to(staging).as_posix(),
            "source_cache_sha256": sha256_file(cache),
            "declared_start_ordinal": 0,
            "declared_end_ordinal": len(cache_text),
            "chapter_ids": chapter_ids,
            "coverage": coverage,
        },
    )
    state["current_step"] = 1
    state["steps"]["step_00"]["status"] = "completed"
    state["steps"]["step_01"]["status"] = "completed"
    _register_outputs(manifest, 1, staging, public_paths)
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)
    return chapter_ids


def _evidence_anchor(staging: Path, anchor: object) -> dict:
    if not isinstance(anchor, dict) or not isinstance(anchor.get("path"), str):
        raise ValueError("cannot losslessly aggregate unanchored v3 story claim")
    relative = f"00-control/internal/migration/evidence/v3/{anchor['path']}"
    path = staging / relative
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    if (
        not path.is_file()
        or not isinstance(start, int)
        or isinstance(start, bool)
        or not isinstance(end, int)
        or isinstance(end, bool)
    ):
        raise ValueError("cannot losslessly aggregate invalid v3 source anchor")
    text = path.read_text(encoding="utf-8")
    if not 0 <= start < end <= len(text):
        raise ValueError("cannot losslessly aggregate invalid v3 source anchor range")
    return {
        "path": relative,
        "sha256": sha256_file(path),
        "start_offset": start,
        "end_offset": end,
    }


def _human(value: object) -> str:
    if value is None:
        return "无"
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "、".join(_human(item) for item in value) or "无"
    if isinstance(value, dict):
        return "；".join(f"{key}：{_human(item)}" for key, item in value.items()) or "无"
    return str(value)


def _build_story(
    staging: Path,
    source: Path,
    chapter_ids: list[str],
    state: dict,
    manifest: dict,
) -> tuple[dict, dict, Path]:
    internal = staging / "00-control/internal"
    registers = _read_json(source / "02-story-understanding/data/global-registers.json")
    story_records: list[dict[str, object]] = []
    public_paths: list[Path] = []
    all_atom_ids: list[str] = []
    for position, chapter_id in enumerate(chapter_ids):
        v3_root = source / f"02-story-understanding/chapters/{chapter_id}"
        facts = _read_jsonl(v3_root / "facts.jsonl")
        atoms = _read_jsonl(v3_root / "story-atoms.jsonl")
        ambiguities = _read_json(v3_root / "ambiguities.json")
        fact_blocks: list[str] = []
        fact_index: list[dict[str, object]] = []
        for fact in facts:
            fact_id = fact.get("finding_id")
            anchors = fact.get("raw_anchors")
            anchor = _evidence_anchor(staging, anchors[0] if isinstance(anchors, list) and anchors else None)
            statement = fact.get("statement") or "v3 事实记录"
            fact_blocks.append(
                f"### {fact_id}\n\n- 事实：{statement}\n- 来源：layout v3 原文锚点\n"
            )
            fact_index.append({"id": fact_id, "markdown_anchor": fact_id, "source_anchor": anchor})
        atom_blocks: list[str] = []
        atom_index: list[dict[str, object]] = []
        for atom in atoms:
            atom_id = atom.get("atom_id")
            anchors = atom.get("raw_anchors")
            source_anchor = anchors[0] if isinstance(anchors, list) and anchors else None
            anchor = _evidence_anchor(staging, source_anchor)
            excerpt = source_anchor.get("excerpt") if isinstance(source_anchor, dict) else None
            event = excerpt or atom.get("predicate") or "v3 故事原子"
            atom_blocks.append(
                f"### {atom_id}\n\n- 事件：{event}\n- 分类：{atom.get('classification', 'source_direct')}\n- 结果：保留 v3 原子语义\n"
            )
            atom_index.append({"id": atom_id, "markdown_anchor": atom_id, "source_anchor": anchor})
            if isinstance(atom_id, str):
                all_atom_ids.append(atom_id)
        complete_story = "；".join(str(item.get("statement")) for item in facts) or "本章只保留上下文。"
        ambiguity_text = _human(ambiguities.get("regions", []))
        path = _write_markdown(
            staging / f"02-story/chapters/{chapter_id}/chapter-story.md",
            f"# {chapter_id} 迁移章节故事\n\n"
            f"## 完整故事\n\n{complete_story}\n\n"
            "## 人物与关系\n\n"
            f"涉及演员：{_human(sorted({actor for fact in facts for actor in fact.get('actor_ids', [])}))}。\n\n"
            "## 事实与来源\n\n" + "\n".join(fact_blocks) + "\n"
            "## 因果故事原子\n\n" + "\n".join(atom_blocks) + "\n"
            "## 原文区域处置\n\nlayout v3 未提供可无损映射的连续原文区域账本；迁移不伪造覆盖，下一次 Step 2 修订时必须补齐。\n\n"
            "## 跨章故事线\n\n### ARC-001\n\n- 名称：迁移自 v3 全书情节线\n- 进展：本章原子按原顺序归入全书故事弧\n\n"
            f"## 进入状态\n\n迁移顺序位置：{position + 1}/{len(chapter_ids)}，进入本章。\n\n"
            f"## 离开状态\n\n迁移顺序位置：{position + 1}/{len(chapter_ids)}，本章原子已发生。\n\n"
            f"## 下一章交接\n\n后续章节：{chapter_ids[position + 1] if position + 1 < len(chapter_ids) else '无'}；v3 歧义：{ambiguity_text}。\n",
        )
        public_paths.append(path)
        story_records.append(
            {
                "chapter_id": chapter_id,
                "path": path.relative_to(staging).as_posix(),
                "sha256": sha256_file(path),
                "facts": fact_index,
                "atoms": atom_index,
                "source_regions": [],
            }
        )

    actors = registers.get("actors", [])
    relationships = registers.get("relationships", [])
    timeline = registers.get("timeline", [])
    threads = registers.get("plot_threads", [])
    climax = registers.get("climax_atom_id")
    if climax not in all_atom_ids:
        raise ValueError("cannot losslessly aggregate unknown v3 climax")
    canon = _write_markdown(
        staging / "02-story/global-story-canon.md",
        "# 全局故事权威 CANON-MIG-v1\n\n"
        f"## 人物与别名\n\n{_human(actors)}\n\n"
        f"## 人物关系\n\n{_human(relationships)}\n\n"
        f"## 时间线\n\n{_human(timeline)}\n\n"
        "## 故事弧\n\n### ARC-001\n\n"
        f"- 名称：迁移自 v3 情节线\n- 原子：{_human(all_atom_ids)}\n- 原寄存器：{_human(threads)}\n\n"
        f"## 高潮\n\n获批候选高潮保持为 {climax}。\n\n"
        "## 伏笔与回收\n\n保留 v3 关系与情节线中的 setup/payoff 证据，详见本规范的故事弧和迁移证据。\n\n"
        "## 全局连续性\n\n章节顺序、原子顺序和高潮身份与 v3 冻结候选一致。\n\n"
        "## 未解决歧义\n\n所有 v3 ambiguity 区域继续保持未决，不在迁移中猜测。\n",
    )
    review = _write_markdown(
        staging / "reviews/story-understanding-review.md",
        "# 迁移故事理解审核\n\n"
        f"共迁移 {len(chapter_ids)} 章、{len(all_atom_ids)} 个来源原子；高潮为 {climax}。请重新审核聚合后的 Markdown。\n",
    )
    public_paths.extend((canon, review))
    index = {
        "chapter_ids": chapter_ids,
        "chapters": story_records,
        "global_canon": {
            "path": canon.relative_to(staging).as_posix(),
            "sha256": sha256_file(canon),
            "version": "CANON-MIG-v1",
            "arc_ids": ["ARC-001"],
            "climax_atom_id": climax,
        },
        "review": {
            "path": review.relative_to(staging).as_posix(),
            "sha256": sha256_file(review),
        },
    }
    _write_json(internal / "indices/step-02.json", index)
    freeze_path = internal / "freezes/story-understanding-freeze.json"
    _write_json(
        freeze_path,
        {
            "freeze_version": 1,
            "status": "frozen",
            "climax_atom_id": climax,
            "artifacts": [
                {"path": path.relative_to(staging).as_posix(), "sha256": sha256_file(path)}
                for path in public_paths
            ],
        },
    )
    old_state = _read_json(source / "workflow-state.json")
    old_story = next(
        (
            item for item in old_state.get("pending_decisions", [])
            if isinstance(item, dict) and item.get("review_item") == "story_understanding"
        ),
        None,
    )
    decision_id = (
        old_story.get("decision_id")
        if isinstance(old_story, dict) and isinstance(old_story.get("decision_id"), str)
        else "DEC-MIG-STORY"
    )
    decision = {
        "decision_id": decision_id,
        "review_item": "story_understanding",
        "status": "pending",
        "artifact": index["review"],
        "freeze_manifest": {
            "path": freeze_path.relative_to(staging).as_posix(),
            "sha256": sha256_file(freeze_path),
        },
    }
    state["current_step"] = 2
    state["steps"]["step_02"] = {"status": "needs_review", "review_item": "story_understanding"}
    state["pending_decisions"] = [decision]
    _register_outputs(manifest, 2, staging, public_paths)
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)
    return index, decision, freeze_path


def _story_was_approved(source: Path) -> bool:
    state = _read_json(source / "workflow-state.json")
    return any(
        isinstance(item, dict)
        and item.get("review_item") == "story_understanding"
        and item.get("status") == "approved"
        for item in state.get("pending_decisions", [])
    )


def _build_foundations(
    staging: Path,
    source: Path,
    story_index: dict,
    decision: dict,
    freeze_path: Path,
    state: dict,
    manifest: dict,
) -> dict:
    if not _story_was_approved(source):
        raise ValueError("cannot losslessly aggregate Step 3 without approved v3 story understanding")
    internal = staging / "00-control/internal"
    arc_index = _read_json(source / "03-adaptation-design/data/arc-index.json")
    dispositions = _read_jsonl(source / "03-adaptation-design/data/atom-dispositions.jsonl")
    source_map = _read_jsonl(source / "03-adaptation-design/data/source-to-beat-map.jsonl")
    bridges = _read_jsonl(source / "03-adaptation-design/data/bridge-claims.jsonl")
    disposition_by_atom = {item.get("atom_id"): item for item in dispositions}
    mapped = {(item.get("atom_id"), item.get("beat_id")) for item in source_map}
    bridge_by_id = {item.get("atom_id"): item for item in bridges}
    arcs = arc_index.get("arcs")
    if not isinstance(arcs, list):
        raise ValueError("cannot losslessly aggregate invalid v3 arc index")
    arc_by_id = {item.get("arc_id"): item for item in arcs if isinstance(item, dict)}
    beats_by_id: dict[str, dict] = {}
    continuity_by_arc: dict[str, dict] = {}
    foundation_text_by_arc: dict[str, str] = {}
    for arc_id in arc_by_id:
        arc_root = source / f"03-adaptation-design/arcs/{arc_id}"
        for beat in _read_jsonl(arc_root / "beats.jsonl"):
            beats_by_id[beat.get("beat_id")] = beat
        continuity_by_arc[arc_id] = _read_json(arc_root / "continuity.json")
        foundation_text_by_arc[arc_id] = (arc_root / "story-foundation.md").read_text(encoding="utf-8").strip()

    story_chapters = {
        item.get("chapter_id"): item
        for item in story_index.get("chapters", [])
        if isinstance(item, dict)
    }
    chapter_ids = story_index["chapter_ids"]
    chapter_arc_ids: dict[str, list[str]] = {
        chapter_id: [
            arc_id for arc_id, arc in arc_by_id.items()
            if chapter_id in arc.get("chapter_ids", [])
        ]
        for chapter_id in chapter_ids
    }

    def boundary(position: int, side: str) -> str:
        chapter_id = chapter_ids[position]
        arcs_here = chapter_arc_ids[chapter_id]
        if not arcs_here:
            raise ValueError(f"cannot losslessly aggregate chapter without arc {chapter_id}")
        if side == "entry":
            if position == 0:
                return _human(continuity_by_arc[arcs_here[0]].get("start_state"))
            previous = chapter_ids[position - 1]
            shared = set(chapter_arc_ids[previous]).intersection(arcs_here)
            if shared:
                return f"{sorted(shared)[0]} 内部章节边界：{previous} → {chapter_id}"
            return _human(continuity_by_arc[arcs_here[0]].get("start_state"))
        if position + 1 == len(chapter_ids):
            return _human(continuity_by_arc[arcs_here[-1]].get("end_state"))
        following = chapter_ids[position + 1]
        shared = set(arcs_here).intersection(chapter_arc_ids[following])
        if shared:
            return f"{sorted(shared)[0]} 内部章节边界：{chapter_id} → {following}"
        return _human(continuity_by_arc[arcs_here[-1]].get("end_state"))

    records: list[dict[str, object]] = []
    public_paths: list[Path] = []
    status_labels = {"retained": "保留", "omitted": "省略", "deferred": "延后"}
    for position, chapter_id in enumerate(chapter_ids):
        story_record = story_chapters[chapter_id]
        story_path = staging / story_record["path"]
        story_sections = parse_sections(story_path.read_text(encoding="utf-8"))
        atom_ids = [item.get("id") for item in story_record.get("atoms", [])]
        atom_blocks: list[str] = []
        disposition_records: list[dict[str, object]] = []
        beat_ids: list[str] = []
        for atom_id in atom_ids:
            disposition = disposition_by_atom.get(atom_id)
            if not isinstance(disposition, dict):
                raise ValueError(f"cannot losslessly aggregate missing disposition {atom_id}")
            current_beats = disposition.get("beat_ids")
            if not isinstance(current_beats, list) or any((atom_id, beat_id) not in mapped for beat_id in current_beats):
                raise ValueError(f"cannot losslessly aggregate incomplete source-to-beat map {atom_id}")
            beat_ids.extend(beat_id for beat_id in current_beats if beat_id not in beat_ids)
            atom_blocks.append(
                f"### {atom_id}\n\n- 事件：迁移自 v3 获批故事原子\n"
                f"- 处置：{status_labels.get(disposition.get('disposition'), disposition.get('disposition'))}\n"
                f"- 节拍：{_human(current_beats)}\n"
            )
            disposition_records.append(
                {
                    "id": atom_id,
                    "markdown_anchor": atom_id,
                    "status": disposition.get("disposition"),
                    "beat_ids": current_beats,
                }
            )
        beat_blocks: list[str] = []
        beat_records: list[dict[str, object]] = []
        for beat_id in beat_ids:
            beat = beats_by_id.get(beat_id)
            if not isinstance(beat, dict):
                raise ValueError(f"cannot losslessly aggregate missing beat {beat_id}")
            bridge_ids = beat.get("bridge_atom_ids", [])
            if not isinstance(bridge_ids, list) or any(bridge_id not in bridge_by_id for bridge_id in bridge_ids):
                raise ValueError(f"cannot losslessly aggregate invalid bridge for {beat_id}")
            beat_blocks.append(
                f"### {beat_id}\n\n- 内容：{beat.get('summary', '保持已批准原子语义')}\n"
                f"- 来源原子：{_human(beat.get('source_atom_ids', []))}\n"
                f"- 桥接原子：{_human(bridge_ids)}\n"
            )
            beat_records.append(
                {
                    "id": beat_id,
                    "markdown_anchor": beat_id,
                    "source_atom_ids": beat.get("source_atom_ids", []),
                    "bridge_atom_ids": bridge_ids,
                }
            )
        bridge_blocks = "\n".join(
            f"### {bridge_id}\n\n- 类型：{bridge_by_id[bridge_id].get('kind')}\n"
            f"- 声明：{bridge_by_id[bridge_id].get('claim')}\n"
            f"- 依据原子：{_human(bridge_by_id[bridge_id].get('basis_atom_ids', []))}\n"
            for beat in beat_records for bridge_id in beat["bridge_atom_ids"]
        )
        arc_ids = chapter_arc_ids[chapter_id]
        arc_blocks = "\n".join(
            f"### {arc_id}\n\n- 名称：迁移自 v3 自然故事弧\n- 来源原子：{_human(arc_by_id[arc_id].get('source_atom_ids', []))}\n"
            for arc_id in arc_ids
        )
        entry = boundary(position, "entry")
        exit_state = boundary(position, "exit")
        path = _write_markdown(
            staging / f"03-foundation/chapters/{chapter_id}/chapter-foundation.md",
            f"# {chapter_id} 迁移章节故事底稿\n\n"
            f"## 原文范围与版本\n\n{chapter_id}，layout v3 冻结证据。\n\n"
            "## 适用的全局约束\n\nCANON-MIG-v1；保持 v3 章序、原子序与高潮身份。\n\n"
            f"## 进入本章前的连续状态\n\n{entry}\n\n"
            f"## 本章完整故事\n\n{story_sections.get('完整故事', '见本章获批故事')}\n\n"
            f"## 涉及人物与关系\n\n{story_sections.get('人物与关系', '保留 v3 人物关系')}\n\n"
            f"## 相关全局故事弧\n\n{arc_blocks}\n"
            "## 本章在故事弧中的位置\n\n按 v3 arc index 的 chapter_ids 顺序，不按时长重切。\n\n"
            "## 原文事实与来源依据\n\n事实与锚点完整保留在本章故事和内部只读迁移证据中。\n\n"
            "## 因果事件与故事原子\n\n" + "\n".join(atom_blocks) + "\n"
            "## 改编取舍与理由\n\n"
            f"### ADAPT-DEC-{position + 1:04d}\n\n- 决定：保持 v3 disposition 与 operation\n- 理由：无损迁移，不重新创作\n\n"
            "## 完整节拍序列\n\n" + "\n".join(beat_blocks) + bridge_blocks + "\n"
            "## 连续故事底稿\n\n" + "\n\n".join(foundation_text_by_arc[arc_id] for arc_id in arc_ids) + "\n\n"
            "## 伏笔、回收与未解决事项\n\n保留 v3 relation graph、omission 与 bridge 证据。\n\n"
            "## 歧义与风险\n\n弧内章节边界若 v3 未提供独立状态，已明确标记为迁移边界，不补写故事事实。\n\n"
            f"## 本章结束状态\n\n{exit_state}\n\n"
            f"## 向下一章的交接\n\n{exit_state}\n",
        )
        public_paths.append(path)
        records.append(
            {
                "chapter_id": chapter_id,
                "path": path.relative_to(staging).as_posix(),
                "sha256": sha256_file(path),
                "source_atom_ids": atom_ids,
                "dispositions": disposition_records,
                "beats": beat_records,
                "entry_state_sha256": hashlib.sha256(entry.encode("utf-8")).hexdigest(),
                "exit_state_sha256": hashlib.sha256(exit_state.encode("utf-8")).hexdigest(),
            }
        )
    decision["status"] = "approved"
    state["steps"]["step_02"]["status"] = "approved"
    state["approved_artifacts"] = [
        {**decision["artifact"], "decision_id": decision["decision_id"]}
    ]
    state["current_step"] = 3
    state["steps"]["step_03"]["status"] = "completed"
    index = {
        "chapter_ids": chapter_ids,
        "chapters": records,
        "upstream": {
            "story_freeze": {
                "path": freeze_path.relative_to(staging).as_posix(),
                "sha256": sha256_file(freeze_path),
            },
            "global_canon": story_index["global_canon"],
            "approval_decision_id": decision["decision_id"],
        },
        "climax_atom_id": arc_index.get("climax_atom_id"),
    }
    _write_json(internal / "indices/step-03.json", index)
    _register_outputs(manifest, 3, staging, public_paths)
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)
    return index


def _build_screenplay(
    staging: Path,
    source: Path,
    foundation_index: dict,
    state: dict,
    manifest: dict,
    approved: bool,
) -> dict:
    internal = staging / "00-control/internal"
    scene_index = _read_json(source / "04-screenplay/data/scene-index.json")
    scenes = scene_index.get("scenes")
    if not isinstance(scenes, list) or not all(isinstance(item, dict) for item in scenes):
        raise ValueError("cannot losslessly aggregate invalid v3 scene index")
    dialogues = _read_jsonl(source / "04-screenplay/data/dialogue-blocks.jsonl")
    claims = _read_jsonl(source / "04-screenplay/data/semantic-action-claims.jsonl")
    dialogues_by_scene: dict[str, list[dict]] = {}
    claims_by_scene: dict[str, list[dict]] = {}
    for item in dialogues:
        dialogues_by_scene.setdefault(str(item.get("scene_id")), []).append(item)
    for item in claims:
        claims_by_scene.setdefault(str(item.get("scene_id")), []).append(item)

    atom_to_chapter = {
        atom_id: chapter["chapter_id"]
        for chapter in foundation_index["chapters"]
        for atom_id in chapter.get("source_atom_ids", [])
    }
    scenes_by_chapter: dict[str, list[dict]] = {
        chapter_id: [] for chapter_id in foundation_index["chapter_ids"]
    }
    for scene in scenes:
        atom_ids = scene.get("source_atom_ids")
        chapter_id = next(
            (atom_to_chapter.get(atom_id) for atom_id in atom_ids if atom_to_chapter.get(atom_id)),
            None,
        ) if isinstance(atom_ids, list) else None
        if not chapter_id:
            raise ValueError(f"cannot losslessly aggregate scene without chapter {scene.get('scene_id')}")
        scenes_by_chapter[chapter_id].append(scene)

    records: list[dict[str, object]] = []
    public_paths: list[Path] = []
    foundation_by_chapter = {
        item["chapter_id"]: item for item in foundation_index["chapters"]
    }
    for chapter_id in foundation_index["chapter_ids"]:
        chapter_scenes = scenes_by_chapter[chapter_id]
        if not chapter_scenes:
            raise ValueError(f"cannot losslessly aggregate chapter without screenplay scene {chapter_id}")
        foundation_record = foundation_by_chapter[chapter_id]
        foundation_path = staging / foundation_record["path"]
        foundation_sections = parse_sections(foundation_path.read_text(encoding="utf-8"))
        entry = foundation_sections["进入本章前的连续状态"].strip()
        exit_state = foundation_sections["本章结束状态"].strip()

        scene_blocks: list[str] = []
        dialogue_blocks: list[str] = []
        claim_blocks: list[str] = []
        scene_records: list[dict[str, object]] = []
        dialogue_records: list[dict[str, object]] = []
        claim_records: list[dict[str, object]] = []
        for scene in chapter_scenes:
            scene_id = scene.get("scene_id")
            scene_claims = claims_by_scene.get(str(scene_id), [])
            if not scene_claims:
                raise ValueError(f"cannot losslessly aggregate scene without action claim {scene_id}")
            main_action = scene_claims[0].get("predicate")
            scene_blocks.append(
                f"### {scene_id}\n\n"
                f"- 目标：{_human(scene.get('goal'))}\n"
                f"- 冲突：{_human(scene.get('conflict'))}\n"
                f"- 主动作：{_human(main_action)}\n"
                f"- 节拍：{_human(scene.get('beat_ids', []))}\n"
                f"- 来源原子：{_human(scene.get('source_atom_ids', []))}\n"
                f"- 声音：{_human(scene.get('sound'))}\n"
                f"- 开始状态：{entry}\n"
                f"- 结束状态：{exit_state}\n"
            )
            scene_records.append(
                {
                    "id": scene_id,
                    "markdown_anchor": scene_id,
                    "beat_ids": scene.get("beat_ids", []),
                    "source_atom_ids": scene.get("source_atom_ids", []),
                }
            )
            for dialogue in dialogues_by_scene.get(str(scene_id), []):
                dialogue_id = dialogue.get("dialogue_id")
                source_anchor = _evidence_anchor(staging, dialogue.get("raw_anchor"))
                provenance = "原文直接" if dialogue.get("provenance") == "source_direct" else "改编声明"
                dialogue_blocks.append(
                    f"### {dialogue_id}\n\n"
                    f"- 说话人：{_human(dialogue.get('speaker_label'))}\n"
                    f"- 文本：{_human(dialogue.get('text'))}\n"
                    f"- 来源：{provenance}\n"
                    f"- 所属场景：{scene_id}\n"
                )
                dialogue_records.append(
                    {
                        "id": dialogue_id,
                        "markdown_anchor": dialogue_id,
                        "scene_id": scene_id,
                        "source_anchor": source_anchor,
                    }
                )
            for claim in scene_claims:
                claim_id = claim.get("claim_id")
                claim_blocks.append(
                    f"### {claim_id}\n\n"
                    f"- 所属场景：{scene_id}\n"
                    f"- 主动作：{_human(claim.get('predicate'))}\n"
                    "- 动作数量：1\n"
                    f"- 节拍：{_human(claim.get('beat_id'))}\n"
                    f"- 来源原子：{_human(claim.get('source_atom_ids', []))}\n"
                )
                claim_records.append(
                    {
                        "id": claim_id,
                        "markdown_anchor": claim_id,
                        "scene_id": scene_id,
                        "beat_id": claim.get("beat_id"),
                        "source_atom_ids": claim.get("source_atom_ids", []),
                    }
                )

        path = _write_markdown(
            staging / f"04-screenplay/chapters/{chapter_id}/chapter-screenplay.md",
            f"# {chapter_id} 迁移章节剧本\n\n"
            f"## 适用底稿\n\n{foundation_record['path']} 的完整章节故事底稿语义已在本剧本展开。\n\n"
            f"## 进入状态\n\n{entry}\n\n"
            "## 场景剧本\n\n" + "\n".join(scene_blocks) + "\n"
            "## 对白与来源\n\n" + ("\n".join(dialogue_blocks) or "本章无对白。\n") + "\n"
            "## 动作声明\n\n" + "\n".join(claim_blocks) + "\n"
            f"## 离开状态\n\n{exit_state}\n\n"
            f"## 跨章交接\n\n{exit_state}\n",
        )
        public_paths.append(path)
        records.append(
            {
                "chapter_id": chapter_id,
                "path": path.relative_to(staging).as_posix(),
                "sha256": sha256_file(path),
                "foundation": {
                    "path": foundation_record["path"],
                    "sha256": foundation_record["sha256"],
                },
                "scenes": scene_records,
                "dialogues": dialogue_records,
                "claims": claim_records,
                "entry_state_sha256": hashlib.sha256(entry.encode("utf-8")).hexdigest(),
                "exit_state_sha256": hashlib.sha256(exit_state.encode("utf-8")).hexdigest(),
            }
        )

    review = _write_markdown(
        staging / "reviews/screenplay-review.md",
        "# 迁移剧本审核\n\n请审核按原书章节聚合后的场景、对白、动作声明与连续状态。\n",
    )
    index = {
        "chapter_ids": foundation_index["chapter_ids"],
        "chapters": records,
        "review": {"path": review.relative_to(staging).as_posix(), "sha256": sha256_file(review)},
    }
    _write_json(internal / "indices/step-04.json", index)
    decision = {
        "decision_id": "DEC-SCREENPLAY",
        "review_item": "screenplay",
        "status": "approved" if approved else "pending",
        "artifact": index["review"],
    }
    state["pending_decisions"].append(decision)
    state["current_step"] = 4
    state["steps"]["step_04"]["status"] = "approved" if approved else "needs_review"
    if approved:
        approved_artifact = {
            "step": 4,
            "review_item": "screenplay",
            **index["review"],
            "decision_id": decision["decision_id"],
        }
        decision["resolution"] = {"outcome": "approved", "approved_artifacts": [approved_artifact]}
        state["approved_artifacts"].append(approved_artifact)
    public_paths.append(review)
    _register_outputs(manifest, 4, staging, public_paths)
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)
    return index


def _build_entity_bible(
    staging: Path,
    source: Path,
    screenplay_index: dict,
    state: dict,
    manifest: dict,
) -> dict:
    internal = staging / "00-control/internal"
    candidates = _read_jsonl(source / "05-entity-bible/data/entity-candidates.jsonl")
    cards = _read_jsonl(source / "05-entity-bible/data/provisional-entity-cards.jsonl")
    old_registry_path = source / "05-entity-bible/data/entity-registry.json"
    old_registry = _read_json(old_registry_path) if old_registry_path.is_file() else None
    approved = isinstance(old_registry, dict)
    stable_entities = old_registry.get("entities", []) if approved else []
    stable_by_provisional = {
        item.get("provisional_id"): item for item in stable_entities if isinstance(item, dict)
    }
    card_by_provisional = {
        item.get("provisional_id"): item for item in cards if isinstance(item, dict)
    }
    kind_headings = {"character": "角色", "location": "地点", "prop": "道具", "costume": "服装"}
    section_blocks: dict[str, list[str]] = {heading: [] for heading in kind_headings.values()}
    registry_rows: list[dict[str, object]] = []
    entity_ids: list[str] = []
    appearance_lines: list[str] = []
    inference_lines: list[str] = []
    for card in cards:
        provisional_id = card.get("provisional_id")
        stable = stable_by_provisional.get(provisional_id)
        identifier = stable.get("entity_id") if isinstance(stable, dict) else provisional_id
        kind = card.get("kind")
        heading = kind_headings.get(kind)
        if not isinstance(identifier, str) or heading is None:
            raise ValueError(f"cannot losslessly aggregate invalid entity card {provisional_id}")
        details = [
            item for item in card.get("visual_details", []) if isinstance(item, dict)
        ]
        description = "；".join(str(item.get("text")) for item in details if item.get("text")) or "无额外视觉描述"
        scene_ids = card.get("scene_ids", [])
        section_blocks[heading].append(
            f"### {identifier}\n\n"
            f"- 名称：{_human(card.get('label'))}\n"
            f"- 类型：{heading}\n"
            f"- 描述：{description}\n"
            f"- 出现场景：{_human(scene_ids)}\n"
        )
        appearance_lines.append(f"- {identifier}：{_human(scene_ids)}")
        for detail in details:
            inference_lines.append(
                f"- {identifier}｜{detail.get('provenance', 'unknown')}：{detail.get('text')}；依据：{_human(detail.get('basis'))}"
            )
        if isinstance(stable, dict):
            entity_id = stable["entity_id"]
            entity_ids.append(entity_id)
            registry_rows.append(
                {
                    "entity_id": entity_id,
                    "kind": kind,
                    "markdown_path": "05-entity-bible/entity-bible.md",
                    "markdown_anchor": entity_id,
                    "approved_sha256": "",
                    "scene_ids": scene_ids,
                }
            )

    config = _read_json(internal / "project-config.json")
    visual_style = config.get("visual_brief", {}).get("visual_style", "沿用 layout v3 视觉约束")
    candidate_lines = [
        f"- {item.get('candidate_id')}｜{item.get('label')}｜"
        f"{'保留' if item.get('selected') else '不建立稳定实体'}｜{item.get('selection_reason')}"
        for item in candidates
    ]
    bible = _write_markdown(
        staging / "05-entity-bible/entity-bible.md",
        "# 全局实体圣经 ENTITY-MIG-v1\n\n"
        f"## 全局画面风格\n\n{visual_style}\n\n"
        "## 候选与取舍\n\n" + "\n".join(candidate_lines) + "\n\n"
        "## 角色\n\n" + ("\n".join(section_blocks["角色"]) or "无角色实体。\n") + "\n"
        "## 地点\n\n" + ("\n".join(section_blocks["地点"]) or "无地点实体。\n") + "\n"
        "## 道具\n\n" + ("\n".join(section_blocks["道具"]) or "无道具实体。\n") + "\n"
        "## 服装\n\n" + ("\n".join(section_blocks["服装"]) or "服装约束并入角色描述。\n") + "\n"
        "## 来源与推断\n\n" + ("\n".join(inference_lines) or "无额外推断。") + "\n\n"
        "## 场景出现\n\n" + ("\n".join(appearance_lines) or "无稳定实体出现。") + "\n\n"
        "## 连续性规则\n\n保持每张获批卡的描述、负面约束和场景出现关系；迁移不新增视觉事实。\n",
    )
    review = _write_markdown(
        staging / "reviews/entity-bible-review.md",
        "# 迁移实体圣经审核\n\n请审核候选取舍、全局风格、来源细节、视觉推断与场景出现。\n",
    )
    bible_ref = {
        "path": bible.relative_to(staging).as_posix(),
        "sha256": sha256_file(bible),
        "version": "ENTITY-MIG-v1",
    }
    review_ref = {"path": review.relative_to(staging).as_posix(), "sha256": sha256_file(review)}
    screenplay_decisions = [
        item
        for item in state.get("pending_decisions", [])
        if isinstance(item, dict) and item.get("review_item") == "screenplay"
    ]
    if len(screenplay_decisions) != 1:
        raise ValueError("migration requires exactly one screenplay decision")
    screenplay_decision = screenplay_decisions[0]
    if (
        screenplay_decision.get("status") != "approved"
        or screenplay_decision.get("artifact") != screenplay_index["review"]
    ):
        raise ValueError("migration requires approved screenplay identity")
    index = {
        "screenplay_approval": {
            **screenplay_index["review"],
            "decision_id": screenplay_decision["decision_id"],
        },
        "entity_bible": bible_ref,
        "review": review_ref,
        "reference_images": [],
        "phase": "approved" if approved else "needs_review",
        "entity_ids": entity_ids,
    }
    _write_json(internal / "indices/step-05.json", index)
    decision = {
        "decision_id": "DEC-ENTITY-BIBLE",
        "review_item": "entity_bible",
        "status": "approved" if approved else "pending",
        "artifact": review_ref,
    }
    state["pending_decisions"].append(decision)
    state["current_step"] = 5
    state["steps"]["step_05"]["status"] = index["phase"]
    if approved:
        for row in registry_rows:
            row["approved_sha256"] = bible_ref["sha256"]
        _write_json(internal / "entity-registry/entities.json", {"entities": registry_rows})
        approved_artifacts = [
            {
                "step": 5,
                "review_item": "entity_bible",
                "path": artifact["path"],
                "sha256": artifact["sha256"],
                "decision_id": decision["decision_id"],
            }
            for artifact in (review_ref, bible_ref)
        ]
        decision["resolution"] = {
            "outcome": "approved",
            "approved_artifacts": approved_artifacts,
        }
        state["approved_artifacts"].extend(approved_artifacts)
    _register_outputs(manifest, 5, staging, [bible, review])
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)
    return index


def _build_video_package(
    staging: Path,
    source: Path,
    screenplay_index: dict,
    entity_index: dict,
    state: dict,
    manifest: dict,
) -> None:
    internal = staging / "00-control/internal"
    old_shots = _read_jsonl(source / "06-video-task-package/data/shot-index.jsonl")
    old_nodes = _read_jsonl(source / "06-video-task-package/data/node-index.jsonl")
    old_registry = _read_json(source / "05-entity-bible/data/entity-registry.json")
    bible_path = staging / entity_index["entity_bible"]["path"]
    bible_blocks = parse_stable_blocks(bible_path.read_text(encoding="utf-8"))
    entity_snapshots: dict[str, dict[str, str]] = {}
    for entity in old_registry.get("entities", []):
        entity_id = entity["entity_id"]
        fields = bible_blocks[entity_id]
        entity_snapshots[entity_id] = {
            "entity_id": entity_id,
            "name": fields["名称"],
            "description": fields["描述"],
        }
    reference_paths_by_entity: dict[str, list[str]] = {}
    for image in entity_index.get("reference_images", []):
        reference_paths_by_entity.setdefault(str(image.get("entity_ref")), []).append(
            str(image.get("path"))
        )

    config = _read_json(internal / "project-config.json")
    project = {
        "platform": config.get("release_brief", {}).get("platforms", [""])[0],
        "aspect_ratio": config.get("visual_brief", {}).get("aspect_ratio", ""),
        "resolution": config.get("visual_brief", {}).get("resolution", ""),
        "generation_method": config.get("production_brief", {}).get("generation_method", ""),
        "negative_constraints": ["不得新增动作、对白或道具"],
    }
    visual_style = config.get("visual_brief", {}).get("visual_style", "")
    if any(not project[key] for key in ("platform", "aspect_ratio", "resolution", "generation_method")) or not visual_style:
        raise ValueError("cannot losslessly aggregate incomplete v3 video realization settings")

    chapter_for_scene = {
        scene["id"]: chapter["chapter_id"]
        for chapter in screenplay_index["chapters"]
        for scene in chapter["scenes"]
    }
    shots_by_chapter: dict[str, list[dict]] = {chapter_id: [] for chapter_id in screenplay_index["chapter_ids"]}
    node_by_shot: dict[str, dict] = {}
    for shot in old_shots:
        chapter_id = chapter_for_scene.get(shot.get("scene_id"))
        if not chapter_id:
            raise ValueError(f"cannot losslessly aggregate shot without chapter {shot.get('shot_id')}")
        shots_by_chapter[chapter_id].append(shot)
    for node in old_nodes:
        for shot_id in node.get("shot_ids", []):
            if shot_id in node_by_shot:
                raise ValueError(f"cannot losslessly aggregate duplicate shot ownership {shot_id}")
            node_by_shot[shot_id] = node

    screenplay_by_chapter = {item["chapter_id"]: item for item in screenplay_index["chapters"]}
    chapter_records: list[dict[str, object]] = []
    shot_records: list[dict[str, object]] = []
    public_paths: list[Path] = []
    all_entity_text = "\n".join(
        f"{item['entity_id']} {item['name']}：{item['description']}。"
        for item in entity_snapshots.values()
    )
    previous_migrated_shot_id: str | None = None
    previous_migrated_scene_id: str | None = None
    completed_action_predicates: list[str] = []
    for chapter_id in screenplay_index["chapter_ids"]:
        chapter_shots = shots_by_chapter[chapter_id]
        screenplay_path = staging / screenplay_by_chapter[chapter_id]["path"]
        screenplay_text = screenplay_path.read_text(encoding="utf-8")
        screenplay_sections = parse_sections(screenplay_text)
        entry = screenplay_sections["进入状态"].strip()
        exit_state = screenplay_sections["离开状态"].strip()
        shot_blocks: list[str] = []
        sound_blocks: list[str] = []
        for shot in chapter_shots:
            shot_id = shot["shot_id"]
            source_task = node_by_shot.get(shot_id, {})
            dialogue_ids = source_task.get("dialogue_block_ids", shot.get("dialogue_block_ids", []))
            sound = (
                f"对白块={_human(dialogue_ids)}；旁白={_human(source_task.get('narration'))}；"
                f"音乐={_human(source_task.get('music'))}；音效={_human(source_task.get('sfx', []))}"
            )
            start_state = _human(source_task.get("start_state") or entry)
            end_state = _human(source_task.get("end_state") or exit_state)
            reference_roles: list[str] = []
            for entity_id in shot.get("entity_ids", []):
                if str(entity_id).startswith("CHAR-"):
                    role = "角色身份"
                elif str(entity_id).startswith("LOC-"):
                    role = "地点"
                elif str(entity_id).startswith("PROP-"):
                    role = "持久道具"
                else:
                    role = "实体连续性"
                reference_roles.extend(
                    f"{path} 负责{role}"
                    for path in reference_paths_by_entity.get(str(entity_id), [])
                    if path and path != "None"
                )
            if reference_roles:
                mode_candidate = "I2V" if len(reference_roles) == 1 else "R2V"
                reference_text = "；".join(reference_roles)
            else:
                mode_candidate = "T2V"
                reference_text = "无图像参考；仅使用获批镜头语义"
            scene_id = str(shot.get("scene_id"))
            if previous_migrated_shot_id is None:
                continuity_type = "首镜建立"
                predecessor_basis = f"首镜；planned；从进入状态“{start_state}”和权威实体参考建立画面，无前镜实际尾态"
            elif previous_migrated_scene_id == scene_id:
                continuity_type = "同场景连续"
                predecessor_basis = (
                    f"前镜 {previous_migrated_shot_id}；planned；计划从前镜离开状态“{start_state}”续接；"
                    "外部提交前必须以已接受前镜视频或尾帧的实际尾态校正"
                )
            else:
                continuity_type = "有动机剪切"
                predecessor_basis = (
                    f"前镜 {previous_migrated_shot_id}；planned；跨场景使用动作因果或声音桥完成有动机剪切，"
                    f"本镜从进入状态“{start_state}”和权威实体参考重新建立画面"
                )
            completed_text = "、".join(completed_action_predicates) or "无"
            generation_prompt = (
                f"{mode_candidate}。{reference_text}。开始于{start_state}；"
                f"构图为{_human(shot.get('static_composition', []))}；"
                f"当前镜头只完成一个主事件：{shot.get('action_predicate')}；"
                f"摄影机{_human(shot.get('camera'))}；声音保持{sound}；"
                f"不得重演已完成动作“{completed_text}”，不得提前演出后续镜头事件；"
                f"停止于{end_state}"
            )
            next_anchor = (
                f"{end_state}；开放运动以本镜可见终点为准；"
                f"摄影机阶段={_human(shot.get('camera'))}；光线继承全局风格；声音阶段={sound}"
            )
            scope_guard = (
                f"已完成={completed_text}、{shot.get('action_predicate')}；"
                "后续保留=尚未分配到本镜的后续动作、揭示与结果，不在本镜提前演出"
            )
            shot_blocks.append(
                f"### {shot_id}\n\n"
                f"- 场景：{shot.get('scene_id')}\n"
                f"- 故事位置：{chapter_id} / {shot.get('scene_id')}\n"
                f"- 镜头目标：保持获批主动作与连续状态\n"
                f"- 实体：{_human(shot.get('entity_ids', []))}\n"
                f"- 主动作：{shot.get('action_predicate')}\n"
                f"- 动作时间线：起始状态 → {shot.get('action_predicate')} → 明确收束\n"
                f"- 静态构图：{_human(shot.get('static_composition', []))}\n"
                f"- 摄影机：{_human(shot.get('camera'))}\n"
                f"- 镜头时长：{_human(source_task.get('estimated_seconds') or '按获批节奏确定')}\n"
                f"- 声音与对白：{sound}\n"
                f"- 进入状态：{start_state}\n"
                f"- 离开状态：{end_state}\n"
                f"- 相邻镜头交接：{end_state}\n"
                f"- 负面约束：{_human(shot.get('negative_constraints', []) + source_task.get('negative_constraints', []))}\n"
                f"- 风险与降级方案：{_human(source_task.get('fallback') or '保持主动作、实体与首尾状态')}\n"
                f"- 即梦参考素材职责：{reference_text}\n"
                f"- 即梦生成模式建议：{mode_candidate}；迁移结果只准备语料，不调用模型\n"
                f"- 片段衔接类型：{continuity_type}\n"
                f"- 前镜衔接依据：{predecessor_basis}\n"
                f"- 即梦提交提示词：{generation_prompt}\n"
                f"- 下一镜交接锚点：{next_anchor}\n"
                f"- 已完成动作与后续保留：{scope_guard}\n"
            )
            sound_blocks.append(f"- {shot_id}：{sound}")
            shot_records.append(
                {
                    "id": shot_id,
                    "markdown_anchor": shot_id,
                    "scene_id": shot.get("scene_id"),
                    "claim_id": shot.get("claim_id"),
                }
            )
            completed_action_predicates.append(str(shot.get("action_predicate")))
            previous_migrated_shot_id = shot_id
            previous_migrated_scene_id = scene_id
        storyboard = _write_markdown(
            staging / f"06-video-package/chapters/{chapter_id}/chapter-storyboard.md",
            f"# {chapter_id} 迁移章节分镜\n\n"
            f"## 剧本上下文\n\n{screenplay_by_chapter[chapter_id]['path']}；本章场景、动作与对白均按获批剧本展开。\n\n"
            f"## 适用实体与全局风格\n\n{all_entity_text}\n全局风格：{visual_style}\n\n"
            "## 镜头顺序\n\n" + ("\n".join(shot_blocks) or "本章无独立镜头。\n") + "\n"
            "## 声音与对白\n\n" + ("\n".join(sound_blocks) or "本章无旁白或对白。\n") + "\n\n"
            f"## 连续性\n\n进入：{entry}\n\n离开：{exit_state}\n",
        )
        public_paths.append(storyboard)

        chapter_records.append(
            {
                "chapter_id": chapter_id,
                "storyboard_path": storyboard.relative_to(staging).as_posix(),
                "storyboard_sha256": sha256_file(storyboard),
                "shot_ids": [item["shot_id"] for item in chapter_shots],
            }
        )

    review = _write_markdown(
        staging / "reviews/video-package-review.md",
        "# 迁移镜头分镜包审核\n\n请审核章节分镜、SHOT 镜头、实体快照、连续性、声音与降级策略。\n",
    )
    public_paths.append(review)
    index = {
        "chapter_ids": screenplay_index["chapter_ids"],
        "chapters": chapter_records,
        "shots": shot_records,
        "review": {"path": review.relative_to(staging).as_posix(), "sha256": sha256_file(review)},
    }
    _write_json(internal / "indices/step-06.json", index)
    state["current_step"] = 6
    state["steps"]["step_06"]["status"] = "needs_review"
    state["pending_decisions"].append(
        {
            "decision_id": "DEC-VIDEO-PACKAGE",
            "review_item": "video_task_package",
            "status": "pending",
            "artifact": index["review"],
        }
    )
    _register_outputs(manifest, 6, staging, public_paths)
    _write_json(internal / "workflow-state.json", state)
    _write_json(internal / "package-manifest.json", manifest)


def _assert_valid(root: Path, steps: list[int]) -> None:
    for step in steps:
        if step >= 1:
            internal = root / "00-control/internal"
            config = _read_json(internal / "project-config.json")
            if isinstance(config.get("migrated_from"), dict):
                step_index = internal / f"indices/step-{step:02d}.json"
                manifest = _read_json(internal / "package-manifest.json")
                _write_json(
                    internal / f"migration/audit-exemptions/step-{step:02d}.json",
                    {
                        "schema_version": 1,
                        "step": step,
                        "reason": "lossless_v3_migration",
                        "step_index": {
                            "path": step_index.relative_to(root).as_posix(),
                            "sha256": sha256_file(step_index),
                        },
                        "step_outputs": manifest.get("step_outputs", {}).get(f"step_{step:02d}", []),
                    },
                )
        report = validate_step(root, step)
        if report.errors:
            raise ValueError(f"cannot losslessly aggregate Step {step}: {report.errors}")


def apply_migration(v3_root: Path, v4_root: Path) -> dict:
    """Aggregate v3 split semantics in a staging tree, then atomically publish v4."""
    plan = build_migration_plan(v3_root, v4_root)
    source = Path(plan["source_root"])
    destination = Path(plan["destination_root"])
    if not destination.parent.is_dir():
        raise ValueError("migration destination parent must already exist")
    staging = destination.with_name(f".{destination.name}.v4-migration-{uuid.uuid4().hex}")
    if staging.exists():
        raise ValueError("migration staging directory already exists")
    before = {row["path"]: row["sha256"] for row in plan["source_files"]}
    try:
        staging.mkdir()
        _copy_evidence(source, staging, plan)
        state, manifest = _build_control(staging, source, plan)
        _assert_valid(staging, [0])
        highest = plan["highest_complete_step"]
        chapter_ids: list[str] = []
        if highest >= 1:
            chapter_ids = _build_source(staging, source, state, manifest)
            _assert_valid(staging, [1])
        story_index = None
        decision = None
        freeze_path = None
        if highest >= 2:
            story_index, decision, freeze_path = _build_story(
                staging, source, chapter_ids, state, manifest
            )
            _assert_valid(staging, [2])
        foundation_index = None
        if highest >= 3:
            foundation_index = _build_foundations(
                staging,
                source,
                story_index,
                decision,
                freeze_path,
                state,
                manifest,
            )
            _assert_valid(staging, [3])
        screenplay_index = None
        if highest >= 4:
            screenplay_index = _build_screenplay(
                staging,
                source,
                foundation_index,
                state,
                manifest,
                approved=highest >= 5,
            )
            _assert_valid(staging, [4])
        entity_index = None
        if highest >= 5:
            entity_index = _build_entity_bible(
                staging,
                source,
                screenplay_index,
                state,
                manifest,
            )
            _assert_valid(staging, [5])
        if highest >= 6:
            _build_video_package(
                staging,
                source,
                screenplay_index,
                entity_index,
                state,
                manifest,
            )
            _assert_valid(staging, [6])
        _write_json(staging / "00-control/internal/migration/plan.json", plan)
        _write_json(
            staging / "00-control/internal/migration/source-map.json",
            {
                "migration_id": plan["migration_id"],
                "source_root": plan["source_root"],
                "source_package_sha256": plan["source_package_sha256"],
                "path_mapping": plan["path_mapping"],
            },
        )
        after = _source_files(source)
        if {row["path"]: row["sha256"] for row in after} != before:
            raise ValueError("source changed during migration")
        staging.rename(destination)
        return plan
    except Exception:
        if staging.exists() and staging.parent == destination.parent:
            shutil.rmtree(staging)
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    plan = (
        apply_migration(args.source, args.destination)
        if args.apply
        else build_migration_plan(args.source, args.destination)
    )
    mode = "已迁移" if args.apply else "迁移预检（未写入）"
    print(mode)
    print(f"来源：{plan['source_root']}")
    print(f"目标：{plan['destination_root']}")
    print(f"已完成最高阶段：Step {plan['highest_complete_step']}")
    print(f"将生成公开 Markdown/TXT：{len(plan['public_outputs'])} 个")
    print(f"迁移标识：{plan['migration_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
