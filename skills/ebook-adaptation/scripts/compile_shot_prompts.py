"""Prompt-layer compiler for source-locked storyboard shots."""
from __future__ import annotations


def _text(value: object) -> str:
    return value.get("text", "") if isinstance(value, dict) else str(value or "")


def compile_shot_prompt(shot: dict, scene: dict, entities: dict, project: dict) -> dict:
    """Compile static first-frame, motion-only, and merged negative prompt layers."""
    language = project.get("prompt_language", "")
    canonical = [_text(entities[entity_id].get("canonical_description")) for entity_id in shot.get("entity_ids", [])]
    static_parts = [part for part in [shot.get("visual", ""), scene.get("lighting", ""), *canonical] if part]
    first_frame = "; ".join(static_parts)
    negatives = [project.get("negative_prompt", "")]
    negatives.extend(_text(entities[entity_id].get("negative_prompt")) for entity_id in shot.get("entity_ids", []))
    negatives.extend(shot.get("negative_constraints", []))
    return {
        "language": language,
        "global_context": _text(project.get("global_prompt")),
        "entity_context": canonical,
        "shot_context": shot.get("visual", ""),
        "static": first_frame,
        "dynamic": shot.get("performance", ""),
        "first_frame": first_frame,
        "motion": shot.get("performance", ""),
        "negative": "; ".join(str(value) for value in negatives if value),
    }
