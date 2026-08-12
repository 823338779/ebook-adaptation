"""校验 Step 5 单门实体圣经审核与批准后稳定 ID。"""

from __future__ import annotations

import re
import struct
from pathlib import Path

from decision_index import validated_decision_index
from integrity_audit import valid_migration_audit_exemption
from layout_version import detect_layout_version
from markdown_contract import parse_sections, parse_stable_blocks, validate_self_contained_document
from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root
from v4_layout import internal_root, machine_file_violations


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
V4_INDEX_KEYS = {
    "screenplay_approval",
    "entity_bible",
    "review",
    "reference_images",
    "phase",
    "entity_ids",
}
V4_APPROVAL_KEYS = {"path", "sha256", "decision_id"}
V4_BIBLE_KEYS = {"path", "sha256", "version"}
V4_REVIEW_KEYS = {"path", "sha256"}
V4_REGISTRY_KEYS = {
    "entity_id",
    "kind",
    "markdown_path",
    "markdown_anchor",
    "approved_sha256",
    "scene_ids",
}
V4_KIND_LABELS = {"character": "角色", "location": "地点", "prop": "道具", "costume": "服装"}
V4_LABEL_KINDS = {label: kind for kind, label in V4_KIND_LABELS.items()}
V4_REFERENCE_IMAGE_KEYS = {
    "entity_ref",
    "kind",
    "role",
    "path",
    "sha256",
    "width",
    "height",
}
V4_REQUIRED_CARD_FIELDS = {
    "名称",
    "类型",
    "描述",
    "出现场景",
    "参考图提示词",
    "参考图负面约束",
    "参考图规格",
    "参考图版式",
    "参考图",
    "参考图验收标准",
}
V4_ALLOWED_IMAGE_ROLES = {
    "character": {"character_sheet", "turnaround", "expressions"},
    "location": {"master_ultrawide", "reverse_ultrawide", "left_oblique", "right_oblique"},
    "prop": {"turnaround"},
    "costume": {"turnaround"},
}
V4_REQUIRED_IMAGE_ROLE_ALTERNATIVES = {
    "character": ({"character_sheet"}, {"turnaround", "expressions"}),
    "location": ({"master_ultrawide", "reverse_ultrawide", "left_oblique", "right_oblique"},),
    "prop": ({"turnaround"},),
    "costume": ({"turnaround"},),
}
V4_REFERENCE_DIMENSIONS = {(1280, 720), (720, 1280)}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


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


def _v4_exact_keys(value: object, allowed: set[str], report: ValidationReport, label: str) -> bool:
    if not isinstance(value, dict) or set(value) != allowed:
        report.errors.append(f"invalid step 5 {label} record")
        return False
    return True


def _validate_v4_screenplay_approval(
    state: object,
    decisions: dict[str, dict],
    screenplay_review: object,
    screenplay_approval: dict,
    report: ValidationReport,
) -> None:
    """Bind Step 5 to the one real approved screenplay decision, whatever its ID."""
    if not isinstance(state, dict) or not isinstance(screenplay_review, dict):
        report.errors.append("step 5 requires approved screenplay")
        return
    screenplay_matches = [
        item for item in decisions.values() if item.get("review_item") == "screenplay"
    ]
    if len(screenplay_matches) != 1:
        report.errors.append("step 5 requires exactly one screenplay decision")
        return

    decision = screenplay_matches[0]
    if decision.get("status") != "approved":
        report.errors.append("step 5 requires approved screenplay")
    if decision.get("artifact") != screenplay_review:
        report.errors.append("step 5 screenplay decision artifact mismatch")

    expected_approval = {
        **screenplay_review,
        "decision_id": decision.get("decision_id"),
    }
    if screenplay_approval != expected_approval:
        report.errors.append("step 5 screenplay approval identity mismatch")

    approved = state.get("approved_artifacts")
    if not isinstance(approved, list) or not any(
        isinstance(item, dict)
        and item.get("path") == screenplay_review.get("path")
        and item.get("sha256") == screenplay_review.get("sha256")
        and item.get("decision_id") == decision.get("decision_id")
        for item in approved
    ):
        report.errors.append("screenplay approved artifact mismatch")


def _png_dimensions(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) != 24 or header[:8] != PNG_SIGNATURE or header[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", header[16:24])


def _validate_reference_images(
    root: Path,
    records: object,
    blocks: dict[str, dict[str, str]],
    review_text: str,
    report: ValidationReport,
) -> dict[str, str]:
    if not isinstance(records, list) or not records:
        report.errors.append("step 5 reference_images must be a non-empty list")
        return {}

    expected_outputs: dict[str, str] = {}
    roles_by_entity: dict[str, set[str]] = {entity_ref: set() for entity_ref in blocks}
    seen_paths: set[str] = set()
    for record in records:
        if not _v4_exact_keys(record, V4_REFERENCE_IMAGE_KEYS, report, "reference image"):
            continue
        entity_ref = record.get("entity_ref")
        kind = record.get("kind")
        role = record.get("role")
        relative = record.get("path")
        if not isinstance(entity_ref, str) or entity_ref not in blocks:
            report.errors.append(f"reference image has unknown entity {entity_ref}")
            continue
        expected_kind = V4_LABEL_KINDS.get(blocks[entity_ref].get("类型"))
        if kind != expected_kind:
            report.errors.append(f"reference image kind mismatch {entity_ref}")
        if role not in V4_ALLOWED_IMAGE_ROLES.get(str(kind), set()):
            report.errors.append(f"invalid reference image role {entity_ref}:{role}")
        else:
            roles_by_entity[entity_ref].add(str(role))
        if not isinstance(relative, str) or relative in seen_paths:
            report.errors.append(f"invalid or duplicate reference image path {relative}")
            continue
        seen_paths.add(relative)
        prefix = f"05-entity-bible/reference-images/{entity_ref}/"
        if not relative.startswith(prefix) or Path(relative).suffix.lower() != ".png":
            report.errors.append(f"reference image outside entity directory {relative}")
            continue
        path = root / relative
        if not within_root(root / "05-entity-bible/reference-images", path) or not path.is_file():
            report.errors.append(f"missing reference image {relative}")
            continue
        digest = sha256_file(path)
        if record.get("sha256") != digest:
            report.errors.append(f"reference image hash mismatch {relative}")
        dimensions = _png_dimensions(path)
        declared = (record.get("width"), record.get("height"))
        if dimensions is None or dimensions != declared or dimensions not in V4_REFERENCE_DIMENSIONS:
            report.errors.append(f"reference image must be 720P PNG {relative}")
        if relative not in blocks[entity_ref].get("参考图", ""):
            report.errors.append(f"reference image missing from entity card {relative}")
        if relative not in review_text:
            report.errors.append(f"reference image missing from review Markdown {relative}")
        expected_outputs[relative] = digest

    for entity_ref, fields in blocks.items():
        missing_fields = sorted(
            field for field in V4_REQUIRED_CARD_FIELDS if not fields.get(field, "").strip()
        )
        if missing_fields:
            report.errors.append(
                f"entity visual card incomplete {entity_ref}: {', '.join(missing_fields)}"
            )
        kind = V4_LABEL_KINDS.get(fields.get("类型"))
        if kind is None:
            report.errors.append(f"unsupported entity kind in Markdown {entity_ref}")
            continue
        actual_roles = roles_by_entity.get(entity_ref, set())
        alternatives = V4_REQUIRED_IMAGE_ROLE_ALTERNATIVES[kind]
        if not any(required.issubset(actual_roles) for required in alternatives):
            expected = " or ".join("+".join(sorted(required)) for required in alternatives)
            report.errors.append(
                f"reference image roles missing {entity_ref}: requires {expected}"
            )
    return expected_outputs


def _v4_outputs(manifest: object) -> dict[str, str]:
    if not isinstance(manifest, dict):
        return {}
    return {
        row.get("path"): row.get("sha256")
        for row in manifest.get("step_outputs", {}).get("step_05", [])
        if isinstance(row, dict) and row.get("step") == 5
    }


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    index = _json(internal / "indices/step-05.json", report)
    screenplay_index = _json(internal / "indices/step-04.json", report)
    state = _json(internal / "workflow-state.json", report)
    manifest = _json(internal / "package-manifest.json", report)
    if machine_file_violations(root):
        report.errors.append("machine file outside internal root")
    if not _v4_exact_keys(index, V4_INDEX_KEYS, report, "index") or not isinstance(screenplay_index, dict):
        return report
    screenplay_approval = index.get("screenplay_approval")
    bible_ref = index.get("entity_bible")
    review_ref = index.get("review")
    if not _v4_exact_keys(screenplay_approval, V4_APPROVAL_KEYS, report, "screenplay approval"):
        return report
    if not _v4_exact_keys(bible_ref, V4_BIBLE_KEYS, report, "entity bible"):
        return report
    if not _v4_exact_keys(review_ref, V4_REVIEW_KEYS, report, "review"):
        return report

    decisions: dict[str, dict] = {}
    if isinstance(state, dict):
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
    screenplay_review = screenplay_index.get("review")
    _validate_v4_screenplay_approval(
        state,
        decisions,
        screenplay_review,
        screenplay_approval,
        report,
    )

    bible_path = root / str(bible_ref.get("path", ""))
    review_path = root / str(review_ref.get("path", ""))
    if bible_ref.get("path") != "05-entity-bible/entity-bible.md" or not bible_path.is_file():
        report.errors.append("missing entity-bible.md")
        return report
    if review_ref.get("path") != "reviews/entity-bible-review.md" or not review_path.is_file():
        report.errors.append("missing entity-bible-review.md")
        return report
    bible_digest = sha256_file(bible_path)
    review_digest = sha256_file(review_path)
    if bible_ref.get("sha256") != bible_digest:
        report.errors.append("entity bible hash mismatch")
    if review_ref.get("sha256") != review_digest:
        report.errors.append("entity bible review hash mismatch")
    report.extend(validate_self_contained_document(bible_path, "entity_bible"))
    bible_text = bible_path.read_text(encoding="utf-8")
    review_text = review_path.read_text(encoding="utf-8")
    sections = parse_sections(bible_text)
    blocks = parse_stable_blocks(bible_text)
    stable_blocks = {
        entity_id: fields
        for entity_id, fields in blocks.items()
        if any(pattern.fullmatch(entity_id) for pattern in STABLE_PATTERNS.values())
    }
    phase = index.get("phase")
    if phase == "needs_review":
        entity_blocks = {
            entity_id: fields
            for entity_id, fields in blocks.items()
            if entity_id.startswith("PROV-") and fields.get("类型") in V4_LABEL_KINDS
        }
    else:
        entity_blocks = stable_blocks
    legacy_migration_without_images = (
        bible_ref.get("version") == "ENTITY-MIG-v1"
        and index.get("reference_images") == []
        and valid_migration_audit_exemption(root, 5, index)
    )
    reference_outputs = (
        {}
        if legacy_migration_without_images
        else _validate_reference_images(
            root,
            index.get("reference_images"),
            entity_blocks,
            review_text,
            report,
        )
    )
    scene_ids = {
        scene.get("id")
        for chapter in screenplay_index.get("chapters", [])
        if isinstance(chapter, dict)
        for scene in chapter.get("scenes", [])
        if isinstance(scene, dict) and isinstance(scene.get("id"), str)
    }
    registry_path = internal / "entity-registry/entities.json"
    entity_matches = [item for item in decisions.values() if item.get("review_item") == "entity_bible"]
    if len(entity_matches) != 1:
        report.errors.append("entity_bible requires exactly one decision")
        entity_decision = None
    else:
        entity_decision = entity_matches[0]
        if entity_decision.get("artifact") != review_ref:
            report.errors.append("entity bible decision hash mismatch")

    if phase == "needs_review":
        if stable_blocks or index.get("entity_ids"):
            report.errors.append("stable entity id forbidden before approval")
        if registry_path.exists():
            report.errors.append("stable entity registry forbidden before approval")
        if entity_decision is None or entity_decision.get("status") != "pending":
            report.errors.append("entity_bible pending phase requires pending decision")
    elif phase == "approved":
        if entity_decision is None or entity_decision.get("status") != "approved":
            report.errors.append("approved entity bible requires approved decision")
        registry = _json(registry_path, report)
        if not isinstance(registry, dict) or set(registry) != {"entities"}:
            report.errors.append("invalid stable entity registry")
            entities: list[object] = []
        else:
            entities = registry.get("entities")
            if not isinstance(entities, list):
                report.errors.append("stable registry entities must be a list")
                entities = []
        registry_ids: list[str] = []
        for entity in entities:
            if not isinstance(entity, dict):
                report.errors.append("invalid stable entity registry record")
                continue
            if set(entity) != V4_REGISTRY_KEYS:
                if "description" in entity or set(entity) - V4_REGISTRY_KEYS:
                    report.errors.append("registry contains semantic description")
                else:
                    report.errors.append("invalid stable entity registry record")
                continue
            entity_id = entity.get("entity_id")
            kind = entity.get("kind")
            pattern = STABLE_PATTERNS.get(kind)
            if not isinstance(entity_id, str) or pattern is None or pattern.fullmatch(entity_id) is None:
                report.errors.append(f"invalid stable entity id {entity_id}")
                continue
            registry_ids.append(entity_id)
            if (
                entity.get("markdown_path") != bible_ref.get("path")
                or entity.get("markdown_anchor") != entity_id
                or entity.get("approved_sha256") != bible_digest
                or entity_id not in stable_blocks
            ):
                report.errors.append(f"stable entity Markdown identity mismatch {entity_id}")
            if entity_id not in stable_blocks:
                continue
            fields = stable_blocks[entity_id]
            if fields.get("类型") != V4_KIND_LABELS[kind] or not fields.get("名称") or not fields.get("描述"):
                report.errors.append(f"entity description incomplete in Markdown {entity_id}")
            appearances = entity.get("scene_ids")
            if not isinstance(appearances, list) or not set(appearances).issubset(scene_ids):
                report.errors.append(f"entity references unknown scene {entity_id}")
                continue
            appearance_text = fields.get("出现场景", "") + sections.get("场景出现", "")
            if any(scene_id not in appearance_text for scene_id in appearances):
                report.errors.append("entity appearance missing from Markdown")
        if set(registry_ids) != set(stable_blocks) or registry_ids != index.get("entity_ids"):
            report.errors.append("stable entity registry coverage mismatch")
        if isinstance(state, dict):
            approved = state.get("approved_artifacts", [])
            approved_entity_artifacts = [
                review_ref,
                {"path": bible_ref["path"], "sha256": bible_ref["sha256"]},
                *(
                    {"path": path, "sha256": digest}
                    for path, digest in reference_outputs.items()
                ),
            ]
            for artifact in approved_entity_artifacts:
                if not any(
                    isinstance(item, dict)
                    and item.get("path") == artifact.get("path")
                    and item.get("sha256") == artifact.get("sha256")
                    and item.get("decision_id") == entity_decision.get("decision_id")
                    for item in approved
                ):
                    report.errors.append("entity bible approved artifacts missing from state")
    else:
        report.errors.append("step 5 must be needs_review or approved")

    expected_outputs = {
        bible_ref["path"]: bible_digest,
        review_ref["path"]: review_digest,
        **reference_outputs,
    }
    if _v4_outputs(manifest) != expected_outputs:
        report.errors.append("step 5 package manifest mismatch")
    if isinstance(state, dict):
        if state.get("steps", {}).get("step_04", {}).get("status") != "approved":
            report.errors.append("step 5 requires step 4 approval")
        if state.get("steps", {}).get("step_05", {}).get("status") != phase:
            report.errors.append("step 5 phase/state mismatch")
    return report


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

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
