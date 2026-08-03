"""校验 Step 2 逐章故事理解与全书聚合。"""

from __future__ import annotations

import re
from pathlib import Path

from decision_index import validated_decision_index
from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root


ID_PATTERNS = {
    "finding": re.compile(r"^(FACT|EVENT)-\d{6}$"),
    "actor": re.compile(r"^ACTOR-\d{4}$"),
    "atom": re.compile(r"^ATOM-SRC-\d{4}$"),
}
CLASSIFICATIONS = {"source_direct", "source_inferred", "ambiguous"}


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


def validate(root: Path) -> ValidationReport:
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

    current_story_manifests = [
        {
            "chapter_id": chapter_id,
            "path": f"02-story-understanding/chapters/{chapter_id}/manifest.json",
            "sha256": sha256_file(story_root / "chapters" / chapter_id / "manifest.json"),
        }
        for chapter_id in expected_chapters
        if (story_root / "chapters" / chapter_id / "manifest.json").is_file()
    ]
    if isinstance(review_evidence, dict):
        if review_evidence.get("review_item") != "story_understanding":
            report.errors.append("story understanding review item mismatch")
        if review_evidence.get("chapter_manifests") != current_story_manifests:
            report.errors.append("story understanding review chapter hashes mismatch")
        review_markdown = review_evidence.get("review_markdown")
        if (
            not isinstance(review_markdown, dict)
            or not review_path.is_file()
            or review_markdown.get("path") != "02-story-understanding/story-understanding-review.md"
            or review_markdown.get("sha256") != sha256_file(review_path)
        ):
            report.errors.append("story understanding review markdown hash mismatch")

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
            "02-story-understanding/story-understanding-review.md",
        ]
    )
    return report
