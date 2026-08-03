#!/usr/bin/env python3
"""为 layout v2 包生成或应用可逆的 layout v3 迁移计划。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

from layout_version import detect_layout_version


STEP_MAPPING = {
    "stage_01": "step_00",
    "stage_02": "step_01",
    "stage_03": "step_02",
    "stage_04": "step_02",
    "stage_05": "step_03",
    "stage_06": "step_03",
    "stage_07": "step_04",
    "stage_08": "step_05",
    "stage_09": "step_06",
    "stage_10": "step_06",
}
APPROVAL_ACTIONS = {
    "step_00": "revalidate",
    "step_01": "revalidate",
    "step_02": "review_required",
    "step_03": "revalidate",
    "step_04": "review_required",
    "step_05": "review_required",
    "step_06": "review_required",
}
STABLE_ID_PATTERN = re.compile(
    r"\b(?:SRC|SEG|ATOM-SRC|ATOM-ADP|ARC|BEAT|SCENE|SHOT|CHAR|LOC|PROP|COSTUME|CLIP)-\d+\b"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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


def _new_evidence_path(old_path: str) -> str:
    return f"00-control/migration/evidence/{old_path}"


def _collect_source_anchors(root: Path) -> list[dict]:
    anchors: list[dict] = []
    for path in sorted(root.rglob("*.jsonl")):
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and isinstance(row.get("anchor"), dict):
                anchors.append(
                    {
                        "path": path.relative_to(root).as_posix(),
                        "line": line_number,
                        "record_id": row.get("segment_id") or row.get("atom_id"),
                        "anchor": row["anchor"],
                    }
                )
    return anchors


def _collect_decision_ids(root: Path) -> list[str]:
    state_path = root / "workflow-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    records = state.get("pending_decisions", []) if isinstance(state, dict) else []
    return sorted(
        record["decision_id"]
        for record in records
        if isinstance(record, dict) and isinstance(record.get("decision_id"), str)
    )


def build_migration_plan(v2_root: Path, v3_root: Path) -> dict:
    """构建描述性计划；不创建或修改任何目录。"""
    source, destination = _assert_distinct_non_nested(v2_root, v3_root)
    if destination.exists():
        raise ValueError("migration destination already exists")
    if not source.is_dir() or detect_layout_version(source) != 2:
        raise ValueError("migration source must be a layout v2 package")

    source_files = [
        {
            "path": path.relative_to(source).as_posix(),
            "sha256": _sha256(path),
            "size": path.stat().st_size,
        }
        for path in sorted(source.rglob("*"))
        if path.is_file()
    ]
    stable_ids: set[str] = set()
    for row in source_files:
        path = source / row["path"]
        try:
            stable_ids.update(STABLE_ID_PATTERN.findall(path.read_text(encoding="utf-8")))
        except UnicodeError:
            continue
    path_mapping = [
        {"old_path": row["path"], "new_path": _new_evidence_path(row["path"]), "sha256": row["sha256"]}
        for row in source_files
    ]
    fingerprint = hashlib.sha256(
        json.dumps(source_files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "migration_id": f"MIG-{fingerprint[:16].upper()}",
        "source_layout_version": 2,
        "target_layout_version": 3,
        "source_root": source.as_posix(),
        "destination_root": destination.as_posix(),
        "source_package_sha256": fingerprint,
        "step_mapping": dict(STEP_MAPPING),
        "approval_actions": dict(APPROVAL_ACTIONS),
        "source_files": source_files,
        "source_anchors": _collect_source_anchors(source),
        "stable_ids": sorted(stable_ids),
        "id_mapping": [{"old_id": value, "new_id": value, "action": "preserve"} for value in sorted(stable_ids)],
        "decision_ids": _collect_decision_ids(source),
        "path_mapping": path_mapping,
        "source_mutation": "forbidden",
        "approval_inheritance": "forbidden_for_merged_steps",
    }


def apply_migration(v2_root: Path, v3_root: Path) -> dict:
    """把 v2 作为不可变证据复制到全新 v3 包。"""
    plan = build_migration_plan(v2_root, v3_root)
    source = Path(plan["source_root"])
    destination = Path(plan["destination_root"])

    for row in plan["source_files"]:
        path = source / row["path"]
        if not path.is_file() or _sha256(path) != row["sha256"]:
            raise ValueError(f"source changed during migration preflight: {row['path']}")

    destination.mkdir(parents=False, exist_ok=False)
    _write_json(destination / "migration-plan.json", plan)

    review_items = {2: "story_understanding", 4: "screenplay", 5: "entity_bible", 6: "video_task_package"}
    steps = {}
    for step in range(7):
        record = {"status": "completed" if step == 0 else "revision_required"}
        if step in review_items:
            record["review_item"] = review_items[step]
        steps[f"step_{step:02d}"] = record
    _write_json(
        destination / "project-config.json",
        {
            "project_id": f"MIGRATED-{plan['migration_id']}",
            "layout_version": 3,
            "migrated_from": {
                "layout_version": 2,
                "source_root": plan["source_root"],
                "source_package_sha256": plan["source_package_sha256"],
            },
            "intake_history": [],
        },
    )
    _write_json(
        destination / "workflow-state.json",
        {
            "project_id": f"MIGRATED-{plan['migration_id']}",
            "layout_version": 3,
            "current_step": 0,
            "steps": steps,
            "approved_artifacts": [],
            "pending_decisions": [],
            "revision_history": [
                {
                    "reason": "explicit_v2_to_v3_migration_requires_revalidation",
                    "source_package_sha256": plan["source_package_sha256"],
                }
            ],
        },
    )
    _write_json(
        destination / "package-manifest.json",
        {
            "project_id": f"MIGRATED-{plan['migration_id']}",
            "layout_version": 3,
            "artifacts": [],
            "v2_evidence_map": "00-control/migration/v2-source-map.json",
        },
    )
    (destination / "project-brief.md").write_text(
        "# 迁移项目简报\n\n旧 layout v2 包仅作为不可变证据；所有合并步骤需要重新验证或审核。\n",
        encoding="utf-8",
    )

    evidence_root = destination / "00-control" / "migration" / "evidence"
    for row in plan["source_files"]:
        source_path = source / row["path"]
        target_path = evidence_root / row["path"]
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)
        if _sha256(target_path) != row["sha256"]:
            raise ValueError(f"copied evidence hash mismatch: {row['path']}")
    _write_json(
        destination / "00-control" / "migration" / "v2-source-map.json",
        {
            "migration_id": plan["migration_id"],
            "source_root": plan["source_root"],
            "source_package_sha256": plan["source_package_sha256"],
            "source_files": plan["source_files"],
            "source_anchors": plan["source_anchors"],
            "stable_ids": plan["stable_ids"],
            "id_mapping": plan["id_mapping"],
            "decision_ids": plan["decision_ids"],
            "path_mapping": plan["path_mapping"],
        },
    )
    return plan


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    plan = apply_migration(args.source, args.destination) if args.apply else build_migration_plan(args.source, args.destination)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
