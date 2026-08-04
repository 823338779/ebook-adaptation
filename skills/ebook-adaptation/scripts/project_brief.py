"""Collect and render the single layout-v4 project intake brief."""

from __future__ import annotations

from typing import Any

from intake_readiness import REQUIREMENTS, _lookup, is_resolved, record_answer


INITIAL_GROUPS = (
    (
        "source",
        (
            "project.package_root",
            "source_scope.selected_source",
            "source_scope.adaptation_scope",
            "source_scope.adaptation_mode",
        ),
    ),
    (
        "creative",
        (
            "creative_brief.language",
            "creative_brief.narration_mode",
            "creative_brief.dialogue_policy",
        ),
    ),
    (
        "visual",
        (
            "visual_brief.visual_medium",
            "visual_brief.art_style",
            "visual_brief.realism_level",
        ),
    ),
    (
        "production",
        (
            "release_brief.platforms",
            "visual_brief.aspect_ratio",
            "visual_brief.resolution",
            "production_brief.generation_method",
            "episode_brief.duration_preference",
        ),
    ),
)


def _question_index() -> dict[str, str]:
    return {
        field: question
        for requirements in REQUIREMENTS.values()
        for field, question in requirements
    }


def _display_value(value: Any) -> Any:
    if isinstance(value, dict) and "value" in value:
        return value.get("value")
    return value


def collect_initial_brief(config: dict[str, Any]) -> dict[str, Any]:
    """Collect all initial decisions and classify them for one review."""
    questions = _question_index()
    groups: list[dict[str, Any]] = []
    classified: dict[str, list[dict[str, Any]]] = {
        "recognized": [],
        "suggested": [],
        "must_confirm": [],
        "deferred": [],
    }

    for group_id, fields in INITIAL_GROUPS:
        group_items: list[dict[str, Any]] = []
        for field in fields:
            raw = _lookup(config, field)
            item: dict[str, Any] = {
                "field": field,
                "question": questions[field],
            }
            if is_resolved(raw):
                category = "recognized"
                item["value"] = _display_value(raw)
            elif isinstance(raw, dict) and raw.get("status") == "deferred":
                category = "deferred"
            elif isinstance(raw, dict) and raw.get("proposed_value") not in (
                None,
                "",
                [],
                {},
            ):
                category = "suggested"
                item["value"] = raw["proposed_value"]
            else:
                category = "must_confirm"
            item["category"] = category
            classified[category].append(item)
            group_items.append(item)
        groups.append({"group_id": group_id, "fields": group_items})

    return {
        "groups": groups,
        **classified,
        "ready": not classified["must_confirm"] and not classified["suggested"],
    }


def _render_items(items: list[dict[str, Any]], include_value: bool) -> str:
    if not items:
        return "- 无"
    lines = []
    for item in items:
        suffix = f"：{item['value']}" if include_value else ""
        lines.append(f"- {item['question']}{suffix}")
    return "\n".join(lines)


def render_project_brief(config: dict[str, Any]) -> str:
    """Render a human-facing brief without exposing machine records."""
    report = collect_initial_brief(config)
    return "\n\n".join(
        (
            "# 项目简报",
            "## 已识别\n\n" + _render_items(report["recognized"], True),
            "## 建议采用\n\n" + _render_items(report["suggested"], True),
            "## 必须确认\n\n" + _render_items(report["must_confirm"], False),
            "## 主动延后\n\n" + _render_items(report["deferred"], False),
        )
    ) + "\n"


def apply_brief_answers(
    config: dict[str, Any],
    answers: dict[str, object],
    basis: str,
    updated_at: str,
) -> dict[str, Any]:
    """Record all answers from one approved brief without losing provenance."""
    for dotted_path, value in answers.items():
        record_answer(config, dotted_path, value, basis, updated_at)
    return config
