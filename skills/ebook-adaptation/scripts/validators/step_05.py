"""校验 Step 5 单门实体圣经审核与批准后稳定 ID。"""

from __future__ import annotations

import re
from pathlib import Path

from decision_index import validated_decision_index
from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root


SELECTION_REASONS = {
    "recurring_story_bearing_character",
    "recurring_story_bearing_location",
    "story_bearing_prop",
    "continuity_critical_costume",
    "ordinary_background",
    "one_off_non_reusable",
    "unsupported",
}
STABLE_PATTERNS = {
    "character": re.compile(r"^CHAR-\d{3}$"),
    "location": re.compile(r"^LOC-\d{3}$"),
    "prop": re.compile(r"^PROP-\d{3}$"),
    "costume": re.compile(r"^COSTUME-\d{3}$"),
}


def _json(path: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.as_posix()}")
        return None
    return load_json(path, report)


def _raw_anchor_valid(root: Path, anchor: object) -> bool:
    if not isinstance(anchor, dict):
        return False
    relative = anchor.get("path")
    chapter_id = anchor.get("chapter_id")
    if relative != f"01-source-preparation/chapters/{chapter_id}/source.txt":
        return False
    path = root / str(relative)
    if not within_root(root, path) or not path.is_file() or anchor.get("sha256") != sha256_file(path):
        return False
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    excerpt = anchor.get("excerpt")
    if not isinstance(start, int) or isinstance(start, bool) or not isinstance(end, int) or isinstance(end, bool) or not isinstance(excerpt, str):
        return False
    text = path.read_text(encoding="utf-8")
    return 0 <= start < end <= len(text) and text[start:end] == excerpt


def _approved_screenplay(root: Path, state: dict, decisions: dict[str, dict], report: ValidationReport) -> dict | None:
    matches = [item for item in decisions.values() if item.get("review_item") == "screenplay"]
    if len(matches) != 1 or matches[0].get("status") != "approved":
        report.errors.append("step 5 requires approved screenplay")
        return None
    decision = matches[0]
    artifact = decision.get("artifact")
    if not isinstance(artifact, dict):
        report.errors.append("screenplay approval artifact missing")
        return None
    path = root / str(artifact.get("path", ""))
    if not path.is_file() or artifact.get("sha256") != sha256_file(path):
        report.errors.append("screenplay approval path/hash mismatch")
        return None
    expected = {
        "step": 4,
        "review_item": "screenplay",
        "path": artifact.get("path"),
        "sha256": artifact.get("sha256"),
        "decision_id": decision.get("decision_id"),
    }
    if expected not in state.get("approved_artifacts", []):
        report.errors.append("screenplay approved artifact mismatch")
        return None
    return expected


def validate(root: Path) -> ValidationReport:
    report = ValidationReport()
    entity_root = root / "05-entity-bible"
    data_root = entity_root / "data"
    state = _json(root / "workflow-state.json", report)
    scene_index = _json(root / "04-screenplay/data/scene-index.json", report)
    review = _json(data_root / "entity-bible-review.json", report)
    bible_path = entity_root / "entity-bible.md"
    review_path = entity_root / "entity-bible-review.md"
    for path, name in ((bible_path, "entity-bible.md"), (review_path, "entity-bible-review.md")):
        if not path.is_file():
            report.errors.append(f"missing {name}")

    decisions: dict[str, dict] = {}
    screenplay_approval = None
    phase = None
    if isinstance(state, dict):
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
        screenplay_approval = _approved_screenplay(root, state, decisions, report)
        if state.get("steps", {}).get("step_04", {}).get("status") != "approved":
            report.errors.append("step 5 requires step 4 approval")
        phase = state.get("steps", {}).get("step_05", {}).get("status")
        if phase not in {"needs_review", "approved"}:
            report.errors.append("step 5 must be needs_review or approved")

    scenes = scene_index.get("scenes") if isinstance(scene_index, dict) else None
    scene_ids = {row.get("scene_id") for row in scenes if isinstance(row, dict)} if isinstance(scenes, list) else set()
    inventory = load_jsonl(data_root / "scene-noun-inventory.jsonl", report)
    candidates = load_jsonl(data_root / "entity-candidates.jsonl", report)
    cards = load_jsonl(data_root / "provisional-entity-cards.jsonl", report)
    inventory_by_id = {row.get("candidate_id"): row for row in inventory}
    candidate_ids = [row.get("candidate_id") for row in candidates]
    if set(candidate_ids) != set(inventory_by_id) or len(candidate_ids) != len(set(candidate_ids)):
        report.errors.append("entity candidate coverage mismatch")
    candidates_by_id = {row.get("candidate_id"): row for row in candidates}
    selected_ids: set[str] = set()
    ordinary_background_ids: set[str] = set()
    for candidate in candidates:
        candidate_id = candidate.get("candidate_id")
        inventory_row = inventory_by_id.get(candidate_id)
        if not isinstance(inventory_row, dict):
            continue
        for field in ("label", "kind", "scene_ids", "raw_anchors"):
            if candidate.get(field) != inventory_row.get(field):
                report.errors.append(f"candidate inventory mismatch {candidate_id}")
        if candidate.get("selection_reason") not in SELECTION_REASONS:
            report.errors.append(f"unsupported entity selection reason {candidate_id}")
        if candidate.get("kind") == "ordinary_background":
            ordinary_background_ids.add(candidate_id)
            if candidate.get("selected") is not False or candidate.get("selection_reason") != "ordinary_background":
                report.errors.append(f"ordinary background must be rejected {candidate_id}")
        elif candidate.get("selected") is True:
            selected_ids.add(candidate_id)
        if not set(candidate.get("scene_ids", [])).issubset(scene_ids):
            report.errors.append(f"candidate references unknown scene {candidate_id}")
        if not all(_raw_anchor_valid(root, anchor) for anchor in candidate.get("raw_anchors", [])):
            report.errors.append(f"candidate raw anchor mismatch {candidate_id}")

    card_candidate_ids: list[str] = []
    cards_by_candidate: dict[str, dict] = {}
    for card in cards:
        provisional_id = card.get("provisional_id")
        candidate_id = card.get("candidate_id")
        card_candidate_ids.append(candidate_id)
        cards_by_candidate[candidate_id] = card
        if candidate_id in ordinary_background_ids:
            report.errors.append(f"ordinary background must not have entity card {candidate_id}")
        if candidate_id not in selected_ids:
            report.errors.append(f"entity card has unselected candidate {candidate_id}")
        if not isinstance(provisional_id, str) or not provisional_id.startswith("PROV-"):
            report.errors.append(f"invalid provisional entity id {provisional_id}")
        if set(card.get("scene_ids", [])) - scene_ids:
            report.errors.append(f"entity card references unknown scene {provisional_id}")
        candidate = candidates_by_id.get(candidate_id)
        if isinstance(candidate, dict) and card.get("scene_ids") != candidate.get("scene_ids"):
            report.errors.append(f"entity card appearance mismatch {provisional_id}")
        details = card.get("visual_details")
        if not isinstance(details, list):
            report.errors.append(f"visual details must be a list {provisional_id}")
            continue
        for detail in details:
            if not isinstance(detail, dict):
                report.errors.append(f"invalid visual detail {provisional_id}")
                continue
            provenance = detail.get("provenance")
            if provenance == "source_locked":
                anchors = detail.get("raw_anchors")
                if not isinstance(anchors, list) or not anchors or not all(_raw_anchor_valid(root, anchor) for anchor in anchors):
                    report.errors.append(f"unsupported source-locked visual detail {provisional_id}")
            elif provenance == "visualization_inference":
                if not isinstance(detail.get("basis"), str) or not detail.get("basis").strip():
                    report.errors.append(f"visualization inference missing basis {provisional_id}")
            else:
                report.errors.append(f"unsupported visual detail provenance {provisional_id}")
    if set(card_candidate_ids) != selected_ids or len(card_candidate_ids) != len(set(card_candidate_ids)):
        report.errors.append("selected candidate/card coverage mismatch")

    expected_review = {
        "review_item": "entity_bible",
        "screenplay_approval": screenplay_approval,
        "scene_noun_inventory_sha256": sha256_file(data_root / "scene-noun-inventory.jsonl"),
        "entity_candidates_sha256": sha256_file(data_root / "entity-candidates.jsonl"),
        "provisional_cards_sha256": sha256_file(data_root / "provisional-entity-cards.jsonl"),
        "entity_bible": {"path": "05-entity-bible/entity-bible.md", "sha256": sha256_file(bible_path)} if bible_path.is_file() else None,
        "review_markdown": {"path": "05-entity-bible/entity-bible-review.md", "sha256": sha256_file(review_path)} if review_path.is_file() else None,
    }
    if isinstance(review, dict) and review != expected_review:
        report.errors.append("entity bible review evidence mismatch")

    entity_decisions = [item for item in decisions.values() if item.get("review_item") == "entity_bible"]
    if len(entity_decisions) != 1:
        report.errors.append("entity_bible requires exactly one decision")
        entity_decision = None
    else:
        entity_decision = entity_decisions[0]
        if review_path.is_file() and entity_decision.get("artifact") != {
            "path": "05-entity-bible/entity-bible-review.md",
            "sha256": sha256_file(review_path),
        }:
            report.errors.append("entity bible decision hash mismatch")

    registry_path = data_root / "entity-registry.json"
    backfill_path = data_root / "scene-entity-backfill.jsonl"
    if phase == "needs_review":
        if registry_path.exists() or backfill_path.exists():
            report.errors.append("stable entity registry forbidden before approval")
        if entity_decision is None or entity_decision.get("status") != "pending":
            report.errors.append("entity_bible pending phase requires pending decision")
        if isinstance(state, dict) and any(
            isinstance(item, dict) and item.get("review_item") == "entity_bible"
            for item in state.get("approved_artifacts", [])
        ):
            report.errors.append("pending entity bible has approved artifact")
    elif phase == "approved":
        if entity_decision is None or entity_decision.get("status") != "approved":
            report.errors.append("approved entity bible requires approved decision")
        registry = _json(registry_path, report)
        backfill = load_jsonl(backfill_path, report) if backfill_path.is_file() else []
        if not backfill_path.is_file():
            report.errors.append("missing scene-entity-backfill.jsonl")
        if isinstance(entity_decision, dict):
            resolution = entity_decision.get("resolution")
            resolved_artifacts = resolution.get("approved_artifacts") if isinstance(resolution, dict) else None
            expected_paths = {
                "05-entity-bible/entity-bible-review.md": review_path,
                "05-entity-bible/data/provisional-entity-cards.jsonl": data_root / "provisional-entity-cards.jsonl",
                "05-entity-bible/entity-bible.md": bible_path,
            }
            expected_artifacts = [
                {
                    "step": 5,
                    "review_item": "entity_bible",
                    "path": relative,
                    "sha256": sha256_file(path),
                    "decision_id": entity_decision.get("decision_id"),
                }
                for relative, path in expected_paths.items()
            ]
            if resolved_artifacts != expected_artifacts:
                report.errors.append("entity bible approved artifact hashes mismatch")
            if isinstance(state, dict) and not all(item in state.get("approved_artifacts", []) for item in expected_artifacts):
                report.errors.append("entity bible approved artifacts missing from state")
        if isinstance(registry, dict):
            if registry.get("approved_cards_sha256") != sha256_file(data_root / "provisional-entity-cards.jsonl"):
                report.errors.append("stable registry card hash mismatch")
            entities = registry.get("entities")
            if not isinstance(entities, list):
                report.errors.append("stable registry entities must be a list")
                entities = []
            stable_by_id: dict[str, dict] = {}
            if {row.get("candidate_id") for row in entities if isinstance(row, dict)} != selected_ids:
                report.errors.append("stable registry candidate coverage mismatch")
            for entity in entities:
                if not isinstance(entity, dict):
                    continue
                entity_id = entity.get("entity_id")
                pattern = STABLE_PATTERNS.get(entity.get("kind"))
                if not isinstance(entity_id, str) or pattern is None or pattern.fullmatch(entity_id) is None or entity_id in stable_by_id:
                    report.errors.append(f"invalid stable entity id {entity_id}")
                    continue
                stable_by_id[entity_id] = entity
                card = cards_by_candidate.get(entity.get("candidate_id"))
                if not isinstance(card, dict) or entity.get("provisional_id") != card.get("provisional_id") or entity.get("scene_ids") != card.get("scene_ids"):
                    report.errors.append(f"stable entity/card mismatch {entity_id}")
            backfill_by_scene = {row.get("scene_id"): row.get("entity_ids") for row in backfill if isinstance(row, dict)}
            if set(backfill_by_scene) != scene_ids or any(not isinstance(ids, list) for ids in backfill_by_scene.values()):
                report.errors.append("scene entity backfill coverage mismatch")
            reciprocal = True
            for entity_id, entity in stable_by_id.items():
                for scene_id in scene_ids:
                    in_entity = scene_id in entity.get("scene_ids", [])
                    in_scene = entity_id in backfill_by_scene.get(scene_id, [])
                    if in_entity != in_scene:
                        reciprocal = False
            for scene_id, entity_ids in backfill_by_scene.items():
                if any(entity_id not in stable_by_id for entity_id in entity_ids):
                    reciprocal = False
            if not reciprocal:
                report.errors.append("entity appearance backfill is not reciprocal")

    report.artifacts.extend(
        [
            "05-entity-bible/entity-bible.md",
            "05-entity-bible/entity-bible-review.md",
            "05-entity-bible/data/entity-candidates.jsonl",
            "05-entity-bible/data/provisional-entity-cards.jsonl",
        ]
    )
    return report
