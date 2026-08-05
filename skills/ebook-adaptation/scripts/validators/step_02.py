"""校验 Step 2 逐章故事理解与全书聚合。"""

from __future__ import annotations

import re
from pathlib import Path

from decision_index import validated_decision_index
from layout_version import detect_layout_version
from markdown_contract import parse_stable_blocks, validate_self_contained_document
from story_integrity import (
    FREEZE_PATH,
    V4_FREEZE_PATH,
    validate_freeze_reference,
    validate_v4_story_freeze,
)
from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root
from v4_layout import internal_root, machine_file_violations


ID_PATTERNS = {
    "finding": re.compile(r"^(FACT|EVENT)-\d{6}$"),
    "actor": re.compile(r"^ACTOR-\d{4}$"),
    "atom": re.compile(r"^ATOM-SRC-\d{4}$"),
}
CLASSIFICATIONS = {"source_direct", "source_inferred", "ambiguous"}
V4_INDEX_KEYS = {"chapter_ids", "chapters", "global_canon", "review"}
V4_CHAPTER_KEYS = {"chapter_id", "path", "sha256", "facts", "atoms", "source_regions"}
V4_CLAIM_KEYS = {"id", "markdown_anchor", "source_anchor"}
V4_REGION_KEYS = {"id", "markdown_anchor", "source_anchor", "disposition", "target_ids"}
V4_ANCHOR_KEYS = {"path", "sha256", "start_offset", "end_offset"}
V4_CANON_KEYS = {"path", "sha256", "version", "arc_ids", "climax_atom_id"}
V4_REVIEW_KEYS = {"path", "sha256"}
V4_REGION_ID = re.compile(r"^REGION-CH-\d{4}-\d{4}$")
V4_REGION_DISPOSITIONS = {
    "story_bearing",
    "character_texture",
    "atmosphere",
    "repetition",
    "excluded",
    "ambiguous",
}


def _json(path: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.as_posix()}")
        return None
    return load_json(path, report)


def _anchor_valid(root: Path, anchor: object, owner: str, report: ValidationReport) -> bool:
    if not isinstance(anchor, dict):
        report.errors.append(f"raw source anchor required {owner}")
        return False
    chapter_id = anchor.get("chapter_id")
    relative = anchor.get("path")
    if not isinstance(chapter_id, str) or not isinstance(relative, str):
        report.errors.append(f"raw source anchor required {owner}")
        return False
    expected = f"01-source-preparation/chapters/{chapter_id}/source.txt"
    path = root / relative
    if relative != expected or not within_root(root, path) or not path.is_file():
        report.errors.append(f"raw source anchor path invalid {owner}")
        return False
    if anchor.get("sha256") != sha256_file(path):
        report.errors.append(f"raw source anchor hash mismatch {owner}")
        return False
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    excerpt = anchor.get("excerpt")
    if (
        not isinstance(start, int)
        or isinstance(start, bool)
        or not isinstance(end, int)
        or isinstance(end, bool)
        or not isinstance(excerpt, str)
    ):
        report.errors.append(f"raw source anchor range invalid {owner}")
        return False
    text = path.read_text(encoding="utf-8")
    if not 0 <= start < end <= len(text) or text[start:end] != excerpt:
        report.errors.append(f"raw source anchor excerpt mismatch {owner}")
        return False
    return True


def _anchors_valid(root: Path, anchors: object, owner: str, report: ValidationReport) -> bool:
    if not isinstance(anchors, list) or not anchors:
        return False
    return all(_anchor_valid(root, anchor, owner, report) for anchor in anchors)


def _register_id(identifier: object, pattern: re.Pattern[str], seen: set[str], report: ValidationReport) -> bool:
    if not isinstance(identifier, str) or pattern.fullmatch(identifier) is None:
        report.errors.append(f"invalid story understanding id {identifier}")
        return False
    if identifier in seen:
        report.errors.append(f"duplicate story understanding id {identifier}")
        return False
    seen.add(identifier)
    return True


def _compact_anchor(anchor: object) -> dict:
    if not isinstance(anchor, dict):
        return {}
    return {
        "chapter_id": anchor.get("chapter_id"),
        "path": anchor.get("path"),
        "sha256": anchor.get("sha256"),
        "start_offset": anchor.get("start_offset"),
        "end_offset": anchor.get("end_offset"),
    }


def _claim_audit_row(
    chapter_id: str,
    claim_id: object,
    claim_type: str,
    claim_path: Path,
    root: Path,
    anchors: object,
) -> dict:
    return {
        "audit_version": 1,
        "claim_id": claim_id,
        "claim_type": claim_type,
        "chapter_id": chapter_id,
        "claim_record": {
            "path": claim_path.relative_to(root).as_posix(),
            "sha256": sha256_file(claim_path),
        },
        "raw_anchors": [_compact_anchor(anchor) for anchor in anchors] if isinstance(anchors, list) else [],
    }


def _exact_keys(value: object, allowed: set[str], report: ValidationReport) -> bool:
    if not isinstance(value, dict):
        return False
    if set(value) != allowed:
        if set(value) - allowed:
            report.errors.append("step 2 index contains semantic prose")
        else:
            report.errors.append("step 2 index record is incomplete")
        return False
    return True


def _v4_anchor_valid(root: Path, anchor: object, owner: str, report: ValidationReport) -> bool:
    if not _exact_keys(anchor, V4_ANCHOR_KEYS, report):
        report.errors.append(f"invalid source anchor {owner}")
        return False
    relative = anchor.get("path")
    digest = anchor.get("sha256")
    start = anchor.get("start_offset")
    end = anchor.get("end_offset")
    path = root / relative if isinstance(relative, str) else root
    if (
        not isinstance(relative, str)
        or not within_root(internal_root(root), path)
        or not path.is_file()
        or digest != sha256_file(path)
    ):
        report.errors.append(f"invalid source anchor {owner}")
        return False
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeError:
        report.errors.append(f"invalid source anchor {owner}")
        return False
    if (
        not isinstance(start, int)
        or isinstance(start, bool)
        or not isinstance(end, int)
        or isinstance(end, bool)
        or not 0 <= start < end <= len(text)
    ):
        report.errors.append(f"invalid source anchor {owner}")
        return False
    return True


def _v4_registered_outputs(manifest: object, step: int) -> dict[str, str]:
    if not isinstance(manifest, dict):
        return {}
    rows = manifest.get("step_outputs", {}).get(f"step_{step:02d}", [])
    return {
        row.get("path"): row.get("sha256")
        for row in rows
        if isinstance(row, dict) and row.get("step") == step
    }


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    index = _json(internal / "indices/step-02.json", report)
    source_index = _json(internal / "indices/step-01.json", report)
    state = _json(internal / "workflow-state.json", report)
    manifest = _json(internal / "package-manifest.json", report)
    if machine_file_violations(root):
        report.errors.append("machine file outside internal root")
    if not _exact_keys(index, V4_INDEX_KEYS, report) or not isinstance(source_index, dict):
        return report

    chapter_ids = index.get("chapter_ids")
    if chapter_ids != source_index.get("chapter_ids"):
        report.errors.append("story chapter coverage mismatch")
        return report
    chapters = index.get("chapters")
    if not isinstance(chapters, list) or len(chapters) != len(chapter_ids):
        report.errors.append("story chapter ownership mismatch")
        return report

    source_coverage = source_index.get("coverage")
    coverage_by_chapter = {
        row.get("chapter_id"): row
        for row in source_coverage
        if isinstance(row, dict) and isinstance(row.get("chapter_id"), str)
    } if isinstance(source_coverage, list) else {}
    canon_ref = index.get("global_canon")
    legacy_migration = (
        isinstance(canon_ref, dict) and canon_ref.get("version") == "CANON-MIG-v1"
    )

    all_atom_ids: set[str] = set()
    public_paths: dict[str, str] = {}
    for position, chapter in enumerate(chapters):
        if not _exact_keys(chapter, V4_CHAPTER_KEYS, report):
            continue
        chapter_id = chapter.get("chapter_id")
        if position >= len(chapter_ids) or chapter_id != chapter_ids[position]:
            report.errors.append("story chapter order mismatch")
            continue
        expected_path = f"02-story/chapters/{chapter_id}/chapter-story.md"
        path = root / expected_path
        if chapter.get("path") != expected_path or not path.is_file():
            report.errors.append(f"missing {expected_path}")
            continue
        digest = sha256_file(path)
        public_paths[expected_path] = digest
        if chapter.get("sha256") != digest:
            report.errors.append(f"chapter story hash mismatch {chapter_id}")
        report.extend(validate_self_contained_document(path, "chapter_story"))
        blocks = parse_stable_blocks(path.read_text(encoding="utf-8"))
        chapter_claim_ids: set[str] = set()
        for kind, records in (("fact", chapter.get("facts")), ("atom", chapter.get("atoms"))):
            if not isinstance(records, list):
                report.errors.append(f"story {kind} index must be a list")
                continue
            for record in records:
                if not _exact_keys(record, V4_CLAIM_KEYS, report):
                    continue
                identifier = record.get("id")
                if isinstance(identifier, str):
                    chapter_claim_ids.add(identifier)
                anchor = record.get("markdown_anchor")
                if not isinstance(identifier, str) or anchor != identifier or identifier not in blocks:
                    report.errors.append(
                        "indexed story atom missing from Markdown"
                        if kind == "atom"
                        else "indexed story fact missing from Markdown"
                    )
                elif kind == "atom":
                    if not ID_PATTERNS["atom"].fullmatch(identifier):
                        report.errors.append(f"invalid story understanding id {identifier}")
                    all_atom_ids.add(identifier)
                _v4_anchor_valid(root, record.get("source_anchor"), str(identifier), report)

        regions = chapter.get("source_regions")
        if not isinstance(regions, list):
            report.errors.append(f"source region ledger must be a list {chapter_id}")
            continue
        if legacy_migration and not regions:
            continue
        chapter_coverage = coverage_by_chapter.get(chapter_id)
        if not isinstance(chapter_coverage, dict):
            report.errors.append(f"source region chapter coverage missing {chapter_id}")
            continue
        cursor = chapter_coverage.get("start_ordinal")
        chapter_end = chapter_coverage.get("end_ordinal")
        source_cache_path = source_index.get("source_cache_path")
        source_cache_sha256 = source_index.get("source_cache_sha256")
        if not isinstance(cursor, int) or not isinstance(chapter_end, int):
            report.errors.append(f"source region chapter bounds invalid {chapter_id}")
            continue
        seen_region_ids: set[str] = set()
        for region in regions:
            if not _exact_keys(region, V4_REGION_KEYS, report):
                continue
            region_id = region.get("id")
            anchor = region.get("source_anchor")
            disposition = region.get("disposition")
            target_ids = region.get("target_ids")
            if (
                not isinstance(region_id, str)
                or V4_REGION_ID.fullmatch(region_id) is None
                or region_id in seen_region_ids
                or region.get("markdown_anchor") != region_id
                or region_id not in blocks
            ):
                report.errors.append(f"invalid source region identity {region_id}")
                continue
            seen_region_ids.add(region_id)
            fields = blocks[region_id]
            if not fields.get("处置") or not fields.get("去向") or not fields.get("理由"):
                report.errors.append(f"source region disposition missing from Markdown {region_id}")
            if disposition not in V4_REGION_DISPOSITIONS:
                report.errors.append(f"invalid source region disposition {region_id}")
            if not isinstance(target_ids, list) or any(
                not isinstance(target_id, str) or target_id not in chapter_claim_ids
                for target_id in target_ids
            ):
                report.errors.append(f"invalid source region targets {region_id}")
            if disposition == "story_bearing" and not target_ids:
                report.errors.append(f"story-bearing source region has no target {region_id}")
            if not _v4_anchor_valid(root, anchor, region_id, report):
                continue
            if (
                anchor.get("path") != source_cache_path
                or anchor.get("sha256") != source_cache_sha256
                or anchor.get("start_offset") != cursor
                or not isinstance(anchor.get("end_offset"), int)
                or anchor.get("end_offset") <= cursor
                or anchor.get("end_offset") > chapter_end
            ):
                report.errors.append(f"source region coverage gap or overlap {region_id}")
                continue
            cursor = anchor["end_offset"]
        if cursor != chapter_end:
            report.errors.append(f"source region coverage incomplete {chapter_id}")

    canon = index.get("global_canon")
    if not _exact_keys(canon, V4_CANON_KEYS, report):
        return report
    canon_path_value = canon.get("path")
    canon_path = root / canon_path_value if isinstance(canon_path_value, str) else root
    if canon_path_value != "02-story/global-story-canon.md" or not canon_path.is_file():
        report.errors.append("missing global story canon Markdown")
    else:
        canon_digest = sha256_file(canon_path)
        public_paths[canon_path_value] = canon_digest
        if canon.get("sha256") != canon_digest:
            report.errors.append("global story canon hash mismatch")
        report.extend(validate_self_contained_document(canon_path, "global_story_canon"))
        canon_text = canon_path.read_text(encoding="utf-8")
        canon_blocks = parse_stable_blocks(canon_text)
        arc_ids = canon.get("arc_ids")
        if not isinstance(arc_ids, list) or any(arc_id not in canon_blocks for arc_id in arc_ids):
            report.errors.append("global story arc missing from Markdown")
        climax_atom_id = canon.get("climax_atom_id")
        if climax_atom_id not in all_atom_ids or climax_atom_id not in canon_text:
            report.errors.append("global climax missing from Markdown")

    review = index.get("review")
    if not _exact_keys(review, V4_REVIEW_KEYS, report):
        return report
    review_path_value = review.get("path")
    review_path = root / review_path_value if isinstance(review_path_value, str) else root
    if review_path_value != "reviews/story-understanding-review.md" or not review_path.is_file():
        report.errors.append("missing story understanding review Markdown")
    else:
        review_digest = sha256_file(review_path)
        public_paths[review_path_value] = review_digest
        if review.get("sha256") != review_digest:
            report.errors.append("story understanding review hash mismatch")

    climax_atom_id = canon.get("climax_atom_id")
    validate_v4_story_freeze(
        root,
        report,
        required_paths=set(public_paths),
        climax_atom_id=climax_atom_id if isinstance(climax_atom_id, str) else "",
    )
    if _v4_registered_outputs(manifest, 2) != public_paths:
        report.errors.append("step 2 package manifest mismatch")

    if isinstance(state, dict):
        if state.get("steps", {}).get("step_01", {}).get("status") not in {"completed", "approved"}:
            report.errors.append("step 2 requires step 1 to be completed")
        phase = state.get("steps", {}).get("step_02", {}).get("status")
        if phase not in {"needs_review", "approved"}:
            report.errors.append("step 2 must be needs_review or approved")
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
            decisions = {}
        matching = [
            item for item in decisions.values()
            if item.get("review_item") == "story_understanding"
        ]
        if len(matching) != 1:
            report.errors.append("story_understanding requires one decision")
        elif matching[0].get("artifact") != review:
            report.errors.append("story understanding decision hash mismatch")
        elif matching[0].get("status") != (
            "pending" if phase == "needs_review" else "approved"
        ):
            report.errors.append("story understanding decision phase mismatch")
        freeze_path = root / V4_FREEZE_PATH
        expected_freeze = {
            "path": V4_FREEZE_PATH,
            "sha256": sha256_file(freeze_path),
        } if freeze_path.is_file() else None
        if matching and matching[0].get("freeze_manifest") != expected_freeze:
            report.errors.append("story understanding decision freeze evidence mismatch")
        if phase == "approved" and matching:
            approved = state.get("approved_artifacts", [])
            if not any(
                isinstance(item, dict)
                and item.get("path") == review.get("path")
                and item.get("sha256") == review.get("sha256")
                and item.get("decision_id") == matching[0].get("decision_id")
                for item in approved
            ):
                report.errors.append("story understanding approved artifact mismatch")
    return report


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

    report = ValidationReport()
    source_root = root / "01-source-preparation"
    story_root = root / "02-story-understanding"
    state = _json(root / "workflow-state.json", report)
    source_index = _json(source_root / "book-index.json", report)
    chapter_index = _json(story_root / "chapter-index.json", report)
    registers = _json(story_root / "data/global-registers.json", report)
    review_evidence = _json(story_root / "data/story-understanding-review.json", report)
    review_path = story_root / "story-understanding-review.md"
    if not review_path.is_file():
        report.errors.append("missing story-understanding-review.md")

    if isinstance(state, dict):
        if state.get("steps", {}).get("step_01", {}).get("status") not in {"completed", "approved"}:
            report.errors.append("step 2 requires step 1 to be completed")
        if state.get("steps", {}).get("step_02", {}).get("status") != "needs_review":
            report.errors.append("step 2 must stop at needs_review")

    if not isinstance(source_index, dict) or not isinstance(chapter_index, dict):
        return report
    expected_chapters = source_index.get("chapter_ids")
    ownership = chapter_index.get("chapters")
    if not isinstance(expected_chapters, list) or not all(isinstance(item, str) for item in expected_chapters):
        report.errors.append("invalid source chapter index")
        return report
    if not isinstance(ownership, list):
        report.errors.append("chapter ownership must be a list")
        return report

    owned_ids: list[str] = []
    for item in ownership:
        if not isinstance(item, dict) or not isinstance(item.get("chapter_id"), str):
            report.errors.append("invalid chapter ownership record")
            continue
        chapter_id = item["chapter_id"]
        if chapter_id in owned_ids:
            report.errors.append(f"duplicate chapter ownership {chapter_id}")
        owned_ids.append(chapter_id)
    if set(owned_ids) != set(expected_chapters) or len(owned_ids) != len(expected_chapters):
        report.errors.append("story understanding chapter coverage mismatch")

    seen_ids: set[str] = set()
    known_actor_ids: set[str] = set()
    all_atom_ids: set[str] = set()
    manifest_inputs: list[dict] = []
    expected_audit_rows: list[dict] = []

    if isinstance(registers, dict):
        actors = registers.get("actors")
        if not isinstance(actors, list):
            report.errors.append("global actors must be a list")
            actors = []
        for actor in actors:
            if not isinstance(actor, dict):
                report.errors.append("invalid actor record")
                continue
            actor_id = actor.get("actor_id")
            if _register_id(actor_id, ID_PATTERNS["actor"], seen_ids, report):
                known_actor_ids.add(actor_id)
            aliases = actor.get("aliases")
            if not isinstance(aliases, list):
                report.errors.append(f"actor aliases must be a list {actor_id}")
                continue
            for alias in aliases:
                if not isinstance(alias, dict):
                    report.errors.append(f"invalid alias {actor_id}")
                    continue
                chapter_ids = alias.get("chapter_ids")
                anchors = alias.get("raw_anchors")
                valid_anchor_chapters = {
                    anchor.get("chapter_id")
                    for anchor in anchors
                    if isinstance(anchor, dict) and _anchor_valid(root, anchor, f"alias {actor_id}", report)
                } if isinstance(anchors, list) else set()
                if not isinstance(chapter_ids, list) or not set(chapter_ids).issubset(valid_anchor_chapters):
                    report.errors.append(f"cross-chapter alias evidence incomplete {actor_id}")

    for item in ownership:
        if not isinstance(item, dict) or item.get("chapter_id") not in expected_chapters:
            continue
        chapter_id = item["chapter_id"]
        chapter_root = story_root / "chapters" / chapter_id
        required = (
            "chapter-analysis.md",
            "facts.jsonl",
            "story-atoms.jsonl",
            "ambiguities.json",
            "manifest.json",
        )
        for filename in required:
            if not (chapter_root / filename).is_file():
                report.errors.append(f"missing {chapter_id}/{filename}")
        if any(not (chapter_root / filename).is_file() for filename in required):
            continue
        manifest_path = chapter_root / "manifest.json"
        manifest = load_json(manifest_path, report)
        facts = load_jsonl(chapter_root / "facts.jsonl", report)
        atoms = load_jsonl(chapter_root / "story-atoms.jsonl", report)
        ambiguities = load_json(chapter_root / "ambiguities.json", report)
        if not isinstance(manifest, dict):
            continue
        if item.get("manifest_sha256") != sha256_file(manifest_path):
            report.errors.append(f"chapter ownership manifest hash mismatch {chapter_id}")

        source_manifest_path = source_root / "chapters" / chapter_id / "manifest.json"
        source_manifest_ref = manifest.get("source_manifest")
        if (
            not isinstance(source_manifest_ref, dict)
            or source_manifest_ref.get("path") != f"01-source-preparation/chapters/{chapter_id}/manifest.json"
            or source_manifest_ref.get("sha256") != sha256_file(source_manifest_path)
        ):
            report.errors.append(f"source manifest reference mismatch {chapter_id}")
        manifest_inputs.append(
            {
                "chapter_id": chapter_id,
                "path": f"01-source-preparation/chapters/{chapter_id}/manifest.json",
                "sha256": sha256_file(source_manifest_path),
            }
        )

        for finding in facts:
            finding_id = finding.get("finding_id")
            _register_id(finding_id, ID_PATTERNS["finding"], seen_ids, report)
            anchors = finding.get("raw_anchors")
            if not isinstance(anchors, list) or not anchors:
                report.errors.append(f"unanchored finding {finding_id}")
            else:
                _anchors_valid(root, anchors, f"finding {finding_id}", report)
            for actor_id in finding.get("actor_ids", []):
                if actor_id not in known_actor_ids:
                    report.errors.append(f"unknown actor reference {actor_id}")
            expected_audit_rows.append(
                _claim_audit_row(
                    chapter_id,
                    finding_id,
                    "finding",
                    chapter_root / "facts.jsonl",
                    root,
                    finding.get("raw_anchors"),
                )
            )

        ambiguous_atom_ids: set[str] = set()
        for atom in atoms:
            atom_id = atom.get("atom_id")
            if isinstance(atom_id, str) and atom_id.startswith("ATOM-ADP-"):
                report.errors.append(f"adaptation atom forbidden {atom_id}")
            if _register_id(atom_id, ID_PATTERNS["atom"], seen_ids, report):
                all_atom_ids.add(atom_id)
            classification = atom.get("classification")
            if classification not in CLASSIFICATIONS:
                report.errors.append(f"forbidden story classification {classification}")
            if classification == "ambiguous" and isinstance(atom_id, str):
                ambiguous_atom_ids.add(atom_id)
            if not _anchors_valid(root, atom.get("raw_anchors"), f"atom {atom_id}", report):
                report.errors.append(f"raw source anchor required atom {atom_id}")
            expected_audit_rows.append(
                _claim_audit_row(
                    chapter_id,
                    atom_id,
                    "story_atom",
                    chapter_root / "story-atoms.jsonl",
                    root,
                    atom.get("raw_anchors"),
                )
            )

        regions = ambiguities.get("regions") if isinstance(ambiguities, dict) else None
        if not isinstance(regions, list):
            report.errors.append(f"ambiguity regions must be a list {chapter_id}")
            regions = []
        region_atom_ids = {region.get("atom_id") for region in regions if isinstance(region, dict)}
        for atom_id in ambiguous_atom_ids - region_atom_ids:
            report.errors.append(f"missing ambiguous region {atom_id}")
        for region in regions:
            if isinstance(region, dict):
                _anchors_valid(root, region.get("raw_anchors"), f"ambiguity {region.get('atom_id')}", report)

        source_segments = load_jsonl(source_root / "chapters" / chapter_id / "segments.jsonl", report)
        expected_segments = [row.get("segment_id") for row in source_segments]
        outcomes = manifest.get("source_region_outcomes")
        actual_segments = [row.get("segment_id") for row in outcomes if isinstance(row, dict)] if isinstance(outcomes, list) else []
        if len(actual_segments) != len(set(actual_segments)) or actual_segments != expected_segments:
            report.errors.append(f"source region coverage mismatch {chapter_id}")

    if isinstance(registers, dict):
        if registers.get("chapter_manifests") != manifest_inputs:
            report.errors.append("global register chapter manifest inputs mismatch")
        for timeline in registers.get("timeline", []):
            if isinstance(timeline, dict) and not set(timeline.get("atom_ids", [])).issubset(all_atom_ids):
                report.errors.append("global timeline references unknown atom")
        for thread in registers.get("plot_threads", []):
            if isinstance(thread, dict) and not set(thread.get("atom_ids", [])).issubset(all_atom_ids):
                report.errors.append("global plot thread references unknown atom")

    climax_atom_id = registers.get("climax_atom_id") if isinstance(registers, dict) else None
    if not isinstance(climax_atom_id, str) or climax_atom_id not in all_atom_ids:
        report.errors.append("climax_atom_id must reference an existing ATOM-SRC-* record")

    audit_path = story_root / "data/claim-support-audit.jsonl"
    if not audit_path.is_file():
        report.errors.append("missing claim-support-audit.jsonl")
        audit_rows = []
    else:
        audit_rows = load_jsonl(audit_path, report)
    if audit_rows != expected_audit_rows:
        report.errors.append("claim support audit must be complete, compact, and source-anchor exact")

    current_story_manifests = [
        {
            "chapter_id": chapter_id,
            "path": f"02-story-understanding/chapters/{chapter_id}/manifest.json",
            "sha256": sha256_file(story_root / "chapters" / chapter_id / "manifest.json"),
        }
        for chapter_id in expected_chapters
        if (story_root / "chapters" / chapter_id / "manifest.json").is_file()
    ]
    required_frozen_paths = {
        "02-story-understanding/chapter-index.json",
        "02-story-understanding/data/global-registers.json",
        "02-story-understanding/data/claim-support-audit.jsonl",
        "02-story-understanding/story-understanding-review.md",
        *(
            f"02-story-understanding/chapters/{chapter_id}/{filename}"
            for chapter_id in expected_chapters
            for filename in (
                "chapter-analysis.md",
                "facts.jsonl",
                "story-atoms.jsonl",
                "ambiguities.json",
                "manifest.json",
            )
        ),
    }
    freeze_reference = None
    freeze_path = root / FREEZE_PATH
    if freeze_path.is_file():
        freeze_reference = {"path": FREEZE_PATH, "sha256": sha256_file(freeze_path)}
    freeze, _ = validate_freeze_reference(
        root,
        freeze_reference,
        report,
        required_paths=required_frozen_paths,
    )
    if isinstance(freeze, dict) and freeze.get("climax_atom_id") != climax_atom_id:
        report.errors.append("story understanding freeze climax mismatch")

    if isinstance(review_evidence, dict):
        if review_evidence.get("review_item") != "story_understanding":
            report.errors.append("story understanding review item mismatch")
        if review_evidence.get("chapter_manifests") != current_story_manifests:
            report.errors.append("story understanding review chapter hashes mismatch")
        if review_evidence.get("climax_atom_id") != climax_atom_id:
            report.errors.append("story understanding review climax mismatch")
        if review_evidence.get("freeze_manifest") != freeze_reference:
            report.errors.append("story understanding review freeze evidence mismatch")
        expected_audit_reference = (
            {
                "path": "02-story-understanding/data/claim-support-audit.jsonl",
                "sha256": sha256_file(audit_path),
            }
            if audit_path.is_file()
            else None
        )
        if review_evidence.get("claim_support_audit") != expected_audit_reference:
            report.errors.append("story understanding review claim audit mismatch")
        review_markdown = review_evidence.get("review_markdown")
        if (
            not isinstance(review_markdown, dict)
            or not review_path.is_file()
            or review_markdown.get("path") != "02-story-understanding/story-understanding-review.md"
            or review_markdown.get("sha256") != sha256_file(review_path)
        ):
            report.errors.append("story understanding review markdown hash mismatch")

    if review_path.is_file():
        review_text = review_path.read_text(encoding="utf-8")
        if not isinstance(climax_atom_id, str) or "climax_atom_id" not in review_text or climax_atom_id not in review_text:
            report.errors.append("story understanding review must display the approved climax_atom_id")

    if isinstance(state, dict):
        try:
            decisions = validated_decision_index(state.get("pending_decisions"))
        except ValueError as exc:
            report.errors.append(str(exc))
            decisions = {}
        matching = [item for item in decisions.values() if item.get("review_item") == "story_understanding"]
        if len(matching) != 1 or matching[0].get("status") != "pending":
            report.errors.append("story_understanding requires one pending decision")
        elif review_path.is_file():
            artifact = matching[0].get("artifact")
            if (
                not isinstance(artifact, dict)
                or artifact.get("path") != "02-story-understanding/story-understanding-review.md"
                or artifact.get("sha256") != sha256_file(review_path)
            ):
                report.errors.append("story understanding decision hash mismatch")
            if matching[0].get("freeze_manifest") != freeze_reference:
                report.errors.append("story understanding decision freeze evidence mismatch")
        approved = state.get("approved_artifacts")
        if isinstance(approved, list) and any(
            isinstance(item, dict)
            and item.get("path") == "02-story-understanding/story-understanding-review.md"
            for item in approved
        ):
            report.errors.append("story understanding cannot be approved while needs_review")

    report.artifacts.extend(
        [
            "02-story-understanding/chapter-index.json",
            "02-story-understanding/data/global-registers.json",
            "02-story-understanding/data/claim-support-audit.jsonl",
            FREEZE_PATH,
            "02-story-understanding/story-understanding-review.md",
        ]
    )
    return report
