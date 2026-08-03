#!/usr/bin/env python3
"""Check just-in-time project intake without inventing missing preferences."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


RESOLVED_STATUSES = {"confirmed", "approved_default", "not_applicable"}

REQUIREMENTS: dict[str, list[tuple[str, str]]] = {
    "stage_01": [
        ("source_scope.adaptation_scope", "本次改编覆盖整本、指定章节，还是指定故事线？"),
    ],
    "stage_03": [
        ("source_scope.adaptation_mode", "本项目采用严格忠于原著，还是允许经批准的自由改编？"),
    ],
    "stage_06": [
        ("source_scope.adaptation_mode", "本项目采用严格忠于原著，还是允许经批准的自由改编？"),
        ("creative_brief.target_audience", "目标观众是谁？"),
        ("creative_brief.narrative_format", "成片采用哪种叙事形式，例如动画短剧、真人短剧或动态漫画？"),
        ("creative_brief.tone", "希望整体基调是什么？"),
    ],
    "stage_07": [
        ("creative_brief.language", "剧本和成片使用什么语言？"),
        ("creative_brief.narration_mode", "旁白采用第一人称、第三人称，还是无旁白？"),
        ("creative_brief.dialogue_policy", "对白希望偏原著保留、口语化改写，还是尽量少对白？"),
    ],
    "stage_08a": [],
    "stage_08b": [
        ("visual_brief.visual_medium", "采用二维动画、三维动画、真人写实、绘本动态或其他视觉媒介？"),
        ("visual_brief.art_style", "希望采用什么画风或美术风格？"),
        ("visual_brief.realism_level", "写实与风格化程度希望如何？"),
    ],
    "stage_09": [
        ("visual_brief.aspect_ratio", "视频画幅是什么，例如 9:16、16:9 或 1:1？"),
        ("production_brief.generation_method", "主要用文生视频、图生视频、AI 图片加动效，还是混合流程？"),
        ("production_brief.consistency_priorities", "最需要优先锁定哪些一致性，例如角色、服装、场景布局或道具状态？"),
    ],
    "stage_10": [
        ("release_brief.platforms", "准备发布到哪些平台？"),
        ("episode_brief.duration_preference", "每段视频希望多长？可以给目标值或可接受范围。"),
        ("release_brief.packaging", "交付是否需要字幕、标题、封面、简介或特定导出规格？"),
    ],
}


def _lookup(data: dict[str, Any], dotted: str) -> Any:
    value: Any = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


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


def check_readiness(config: dict[str, Any], checkpoint: str, max_questions: int = 3) -> dict[str, Any]:
    if checkpoint not in REQUIREMENTS:
        raise ValueError(f"unknown checkpoint: {checkpoint}")
    missing = [
        {"field": path, "question": question}
        for path, question in REQUIREMENTS[checkpoint]
        if not is_resolved(_lookup(config, path))
    ]
    return {
        "checkpoint": checkpoint,
        "ready": not missing,
        "missing_required": [item["field"] for item in missing],
        "questions": missing[:max_questions],
        "remaining_question_count": max(0, len(missing) - max_questions),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, choices=sorted(REQUIREMENTS))
    parser.add_argument("--max-questions", type=int, default=3)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    report = check_readiness(config, args.checkpoint, max(1, args.max_questions))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
