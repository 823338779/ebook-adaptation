#!/usr/bin/env python3
"""检查 layout v3 项目在当前步骤是否具备继续执行的信息。"""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path
from typing import Any


RESOLVED_STATUSES = {"confirmed", "approved_default", "not_applicable"}
ALLOWED_ANSWER_BASES = {
    "user_supplied",
    "project_file",
    "approved_project_setting",
    "assistant_proposal_approved",
}

REQUIREMENTS: dict[str, list[tuple[str, str]]] = {
    "step_00": [
        ("project.package_root", "改编包保存到哪个目录？"),
        ("source_scope.selected_source", "本次使用哪一个原文版本？"),
        ("source_scope.adaptation_scope", "本次改编覆盖整本、指定章节，还是指定故事线？"),
        ("source_scope.adaptation_mode", "采用严格忠于原著，还是允许经批准的有限改编？"),
    ],
    "step_01": [],
    "step_02": [],
    "step_03": [],
    "step_04": [
        ("creative_brief.language", "剧本和成片使用什么语言？"),
        ("creative_brief.narration_mode", "旁白采用第一人称、第三人称，还是无旁白？"),
        ("creative_brief.dialogue_policy", "对白偏原著保留、口语化改写，还是尽量少对白？"),
    ],
    "step_05": [
        ("visual_brief.visual_medium", "采用二维动画、三维动画、真人写实、绘本动态或其他视觉媒介？"),
        ("visual_brief.art_style", "希望采用什么画风？"),
        ("visual_brief.realism_level", "写实与风格化程度如何？"),
    ],
    "step_06": [
        ("release_brief.platforms", "主要发布平台是什么？"),
        ("visual_brief.aspect_ratio", "视频画幅是什么？"),
        ("visual_brief.resolution", "目标分辨率是什么？"),
        ("production_brief.generation_method", "使用哪个 AI 视频平台或生成方式？"),
        ("episode_brief.duration_preference", "每个视频节点希望多长？"),
    ],
}


def _lookup(data: dict[str, Any], dotted: str) -> Any:
    value: Any = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _requirement(field: str) -> tuple[str | None, str | None]:
    for checkpoint, requirements in REQUIREMENTS.items():
        for candidate, question in requirements:
            if candidate == field:
                return checkpoint, question
    return None, None


def is_resolved(value: Any) -> bool:
    if isinstance(value, dict) and "status" in value:
        status = value.get("status")
        if status == "not_applicable":
            return True
        resolved_value = value.get("value")
        return status in RESOLVED_STATUSES and resolved_value not in (None, "", [], {})
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().lower() != "unconfirmed"
    return value not in (None, [], {})


def check_readiness(config: dict[str, Any], checkpoint: str, max_questions: int = 1) -> dict[str, Any]:
    """返回当前检查点缺失项；Step 0 集中返回，后续只返回当前阻塞项。"""
    if checkpoint not in REQUIREMENTS:
        raise ValueError(f"unknown checkpoint: {checkpoint}")
    missing = [
        {"field": path, "question": question}
        for path, question in REQUIREMENTS[checkpoint]
        if not is_resolved(_lookup(config, path))
    ]
    question_limit = len(missing) if checkpoint == "step_00" else 1
    return {
        "checkpoint": checkpoint,
        "ready": not missing,
        "missing_required": [item["field"] for item in missing],
        "questions": missing[:question_limit],
        "remaining_question_count": max(0, len(missing) - question_limit),
    }


def record_answer(
    config: dict[str, Any],
    dotted_path: str,
    value: object,
    basis: str,
    updated_at: str,
) -> dict[str, Any]:
    """记录一个明确答案，并把被替代的值追加到采集历史。"""
    if not dotted_path or any(not part for part in dotted_path.split(".")):
        raise ValueError("dotted_path must contain non-empty segments")
    if basis not in ALLOWED_ANSWER_BASES:
        raise ValueError(f"unsupported answer basis: {basis}")

    parts = dotted_path.split(".")
    parent: dict[str, Any] = config
    for part in parts[:-1]:
        child = parent.get(part)
        if child is None:
            child = {}
            parent[part] = child
        if not isinstance(child, dict):
            raise ValueError(f"cannot create tracked field below scalar path: {part}")
        parent = child

    leaf = parts[-1]
    history = config.setdefault("intake_history", [])
    if not isinstance(history, list):
        raise ValueError("intake_history must be a list")
    if leaf in parent:
        history.append(
            {
                "field": dotted_path,
                "previous": deepcopy(parent[leaf]),
                "superseded_at": updated_at,
            }
        )

    required_by, question = _requirement(dotted_path)
    parent[leaf] = {
        "value": value,
        "status": "confirmed",
        "basis": basis,
        "required_by": required_by,
        "question": question,
        "updated_at": updated_at,
    }
    return config


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, choices=sorted(REQUIREMENTS))
    parser.add_argument("--max-questions", type=int, default=1)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    report = check_readiness(config, args.checkpoint, args.max_questions)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
