"""校验 Step 1 章节化原文准备。"""

from __future__ import annotations

from pathlib import Path

from layout_version import detect_layout_version
from markdown_contract import parse_sections, validate_self_contained_document
from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root
from v4_layout import internal_root, machine_file_violations


REQUIRED_CHAPTER_FILES = ("source.txt", "structure.json", "segments.jsonl", "manifest.json")


def _required_json(path: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.as_posix()}")
        return None
    return load_json(path, report)


def _integer_range(record: object) -> tuple[int, int] | None:
    if not isinstance(record, dict):
        return None
    start = record.get("start_ordinal")
    end = record.get("end_ordinal")
    if not isinstance(start, int) or isinstance(start, bool):
        return None
    if not isinstance(end, int) or isinstance(end, bool) or end <= start:
        return None
    return start, end


def _v4_required_json(path: Path, root: Path, report: ValidationReport) -> object:
    if not path.is_file():
        report.errors.append(f"missing {path.relative_to(root).as_posix()}")
        return None
    report.artifacts.append(path.relative_to(root).as_posix())
    return load_json(path, report)


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    index = _v4_required_json(internal / "indices/step-01.json", root, report)
    state = _v4_required_json(internal / "workflow-state.json", root, report)
    manifest = _v4_required_json(internal / "package-manifest.json", root, report)
    if machine_file_violations(root):
        report.errors.append("machine file outside internal root")
    if not isinstance(index, dict):
        return report

    if isinstance(state, dict):
        step_zero = state.get("steps", {}).get("step_00", {}).get("status")
        if step_zero not in {"completed", "approved"}:
            report.errors.append("step 1 requires step 0 to be completed")

    source_path_value = index.get("selected_source_path")
    cache_path_value = index.get("source_cache_path")
    if not isinstance(source_path_value, str) or not isinstance(cache_path_value, str):
        report.errors.append("step 1 index requires original and cache paths")
        return report
    source_path = root / source_path_value
    cache_path = root / cache_path_value
    if not within_root(internal, source_path) or not within_root(internal, cache_path):
        report.errors.append("step 1 source evidence must be inside internal root")
        return report
    if not source_path.is_file() or not cache_path.is_file():
        report.errors.append("missing step 1 source evidence")
        return report
    if index.get("selected_source_sha256") != sha256_file(source_path):
        report.errors.append("selected source file hash mismatch")
    if index.get("source_cache_sha256") != sha256_file(cache_path):
        report.errors.append("source cache hash mismatch")
    try:
        cache_text = cache_path.read_text(encoding="utf-8")
    except UnicodeError as exc:
        report.errors.append(f"source cache is not UTF-8: {exc}")
        return report

    chapter_ids = index.get("chapter_ids")
    coverage = index.get("coverage")
    if not isinstance(chapter_ids, list) or not all(isinstance(item, str) for item in chapter_ids):
        report.errors.append("step 1 index requires ordered chapter_ids")
        return report
    if len(chapter_ids) != len(set(chapter_ids)):
        report.errors.append("duplicate chapter_id")
    if not isinstance(coverage, list) or len(coverage) != len(chapter_ids):
        report.errors.append("step 1 coverage must match chapter_ids")
        return report
    declared_start = index.get("declared_start_ordinal")
    declared_end = index.get("declared_end_ordinal")
    if declared_start != 0 or declared_end != len(cache_text):
        report.errors.append("declared source ordinal range mismatch")
    cursor = 0
    expected_outputs: dict[str, str] = {}
    for position, record in enumerate(coverage):
        interval = _integer_range(record)
        if interval is None or not isinstance(record, dict):
            report.errors.append(f"invalid chapter coverage at index {position}")
            continue
        start, end = interval
        chapter_id = record.get("chapter_id")
        if position >= len(chapter_ids) or chapter_id != chapter_ids[position]:
            report.errors.append(f"chapter coverage order mismatch at index {position}")
            continue
        if start != cursor:
            problem = "overlap" if start < cursor else "gap"
            report.errors.append(f"chapter coverage {problem} at {chapter_id}")
        cursor = end
        expected_predecessor = chapter_ids[position - 1] if position else None
        expected_successor = chapter_ids[position + 1] if position + 1 < len(chapter_ids) else None
        if record.get("predecessor_chapter_id") != expected_predecessor:
            report.errors.append(f"predecessor chapter mismatch {chapter_id}")
        if record.get("successor_chapter_id") != expected_successor:
            report.errors.append(f"successor chapter mismatch {chapter_id}")

        expected_relative = f"01-source/chapters/{chapter_id}/chapter-source.md"
        if record.get("chapter_path") != expected_relative:
            report.errors.append(f"chapter path mismatch {chapter_id}")
        chapter_path = root / expected_relative
        if not chapter_path.is_file():
            report.errors.append(f"missing {expected_relative}")
            continue
        expected_outputs[expected_relative] = sha256_file(chapter_path)
        if record.get("chapter_sha256") != expected_outputs[expected_relative]:
            report.errors.append(f"chapter source hash mismatch {chapter_id}")
        report.extend(validate_self_contained_document(chapter_path, "chapter_source"))
        chapter_text = parse_sections(chapter_path.read_text(encoding="utf-8")).get(
            "完整章节文本", ""
        )
        if chapter_text != cache_text[start:end]:
            report.errors.append(f"chapter source is not reversible {chapter_id}")
    if isinstance(declared_end, int) and cursor != declared_end:
        report.errors.append("chapter coverage does not reach declared source end")

    if isinstance(manifest, dict):
        outputs = manifest.get("step_outputs", {}).get("step_01", [])
        registered = {
            item.get("path"): item.get("sha256")
            for item in outputs
            if isinstance(item, dict) and item.get("step") == 1
        }
        if registered != expected_outputs:
            report.errors.append("step 1 package manifest mismatch")
    return report


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

    report = ValidationReport()
    step_root = root / "01-source-preparation"
    state = _required_json(root / "workflow-state.json", report)
    global_step_status = None
    if isinstance(state, dict):
        if state.get("steps", {}).get("step_00", {}).get("status") not in {"completed", "approved"}:
            report.errors.append("step 1 requires step 0 to be completed")
        global_step_status = state.get("steps", {}).get("step_01", {}).get("status")

    index_path = step_root / "book-index.json"
    index = _required_json(index_path, report)
    report_path = step_root / "source-preparation-report.md"
    if not report_path.is_file():
        report.errors.append("missing source-preparation-report.md")
    elif "未进行故事解释" not in report_path.read_text(encoding="utf-8"):
        report.errors.append("source preparation report must state no story interpretation occurred")

    if not isinstance(index, dict):
        return report

    source_path_value = index.get("source_cache_path", index.get("source_path"))
    if not isinstance(source_path_value, str):
        report.errors.append("book index requires source_cache_path")
        return report
    source_path = root / source_path_value
    if not within_root(root, source_path):
        report.errors.append("source cache path escapes package root")
        return report
    if not source_path.is_file():
        report.errors.append("missing source cache")
        return report
    expected_source_hash = index.get(
        "source_cache_sha256",
        index.get("cache_sha256", index.get("source_sha256")),
    )
    actual_source_hash = sha256_file(source_path)
    if expected_source_hash != actual_source_hash:
        report.errors.append("source cache hash mismatch")

    config = _required_json(root / "project-config.json", report)
    selected_source_hash = index.get("selected_source_file_sha256")
    if not isinstance(selected_source_hash, str):
        candidate_hash = index.get("selected_source_sha256")
        if isinstance(candidate_hash, str) and (
            "source_cache_sha256" in index or candidate_hash != expected_source_hash
        ):
            selected_source_hash = candidate_hash
        else:
            selected_source_hash = None
    if isinstance(config, dict):
        selected = config.get("source_scope", {}).get("selected_source", {})
        selected_value = selected.get("value", {}) if isinstance(selected, dict) else {}
        config_selected_hash = selected_value.get("sha256") if isinstance(selected_value, dict) else None
        if selected_source_hash is None and isinstance(config_selected_hash, str):
            selected_source_hash = config_selected_hash
            report.warnings.append("book index uses legacy cache-only source identity fields")
        if not isinstance(selected_value, dict) or config_selected_hash != selected_source_hash:
            report.errors.append("project selected source hash mismatch")
        else:
            selected_path_value = index.get("selected_source_path", selected_value.get("path"))
            if (
                isinstance(index.get("selected_source_path"), str)
                and isinstance(selected_value.get("path"), str)
                and index.get("selected_source_path") != selected_value.get("path")
            ):
                report.errors.append("project selected source path mismatch")
            if isinstance(selected_path_value, str):
                selected_path = Path(selected_path_value)
                if not selected_path.is_absolute():
                    selected_path = root / selected_path
                if selected_path.is_file():
                    if sha256_file(selected_path) != selected_source_hash:
                        report.errors.append("selected source file hash mismatch")
                else:
                    report.warnings.append("selected source file unavailable for byte verification")

    try:
        source_text = source_path.read_text(encoding="utf-8")
    except UnicodeError as exc:
        report.errors.append(f"source cache is not UTF-8: {exc}")
        return report

    chapter_ids = index.get("chapter_ids")
    coverage = index.get("coverage")
    declared_start = index.get("declared_start_ordinal")
    declared_end = index.get("declared_end_ordinal")
    if not isinstance(chapter_ids, list) or not all(isinstance(item, str) for item in chapter_ids):
        report.errors.append("book index requires ordered chapter_ids")
        return report
    if len(chapter_ids) != len(set(chapter_ids)):
        report.errors.append("duplicate chapter_id")
    if not isinstance(coverage, list) or len(coverage) != len(chapter_ids):
        report.errors.append("book index coverage must match chapter_ids")
        return report
    if declared_start != 0 or declared_end != len(source_text):
        report.errors.append("declared source ordinal range mismatch")

    cursor = declared_start if isinstance(declared_start, int) else 0
    normalized: list[tuple[str, int, int]] = []
    for position, record in enumerate(coverage):
        interval = _integer_range(record)
        if interval is None or not isinstance(record, dict):
            report.errors.append(f"invalid chapter coverage at index {position}")
            continue
        start, end = interval
        if start < cursor:
            report.errors.append(f"chapter coverage overlap at {record.get('chapter_id')}")
        elif start > cursor:
            report.errors.append(f"chapter coverage gap before {record.get('chapter_id')}")
        cursor = max(cursor, end)
        chapter_id = record.get("chapter_id")
        if position >= len(chapter_ids) or chapter_id != chapter_ids[position]:
            report.errors.append(f"chapter coverage order mismatch at index {position}")
            continue
        normalized.append((chapter_id, start, end))
    if isinstance(declared_end, int) and cursor < declared_end:
        report.errors.append("chapter coverage gap at source tail")
    elif isinstance(declared_end, int) and cursor > declared_end:
        report.errors.append("chapter coverage exceeds declared source range")

    for position, (chapter_id, start, end) in enumerate(normalized):
        chapter_root = step_root / "chapters" / chapter_id
        for filename in REQUIRED_CHAPTER_FILES:
            if not (chapter_root / filename).is_file():
                report.errors.append(f"missing {chapter_id}/{filename}")
        if any(not (chapter_root / filename).is_file() for filename in REQUIRED_CHAPTER_FILES):
            continue

        chapter_source = chapter_root / "source.txt"
        if chapter_source.read_text(encoding="utf-8") != source_text[start:end]:
            report.errors.append(f"chapter source is not reversible {chapter_id}")
        structure = load_json(chapter_root / "structure.json", report)
        manifest = load_json(chapter_root / "manifest.json", report)
        segments = load_jsonl(chapter_root / "segments.jsonl", report)
        if not isinstance(structure, dict) or not isinstance(manifest, dict):
            continue

        if (structure.get("start_ordinal"), structure.get("end_ordinal")) != (start, end):
            report.errors.append(f"chapter structure range mismatch {chapter_id}")
        expected_predecessor = chapter_ids[position - 1] if position else None
        expected_successor = chapter_ids[position + 1] if position + 1 < len(chapter_ids) else None
        if manifest.get("predecessor_chapter_id") != expected_predecessor:
            report.errors.append(f"predecessor chapter mismatch {chapter_id}")
        if manifest.get("successor_chapter_id") != expected_successor:
            report.errors.append(f"successor chapter mismatch {chapter_id}")
        manifest_selected_hash = manifest.get("selected_source_file_sha256")
        if not isinstance(manifest_selected_hash, str) and "source_cache_sha256" in manifest:
            manifest_selected_hash = manifest.get("selected_source_sha256")
        if isinstance(manifest_selected_hash, str) and manifest_selected_hash != selected_source_hash:
            report.errors.append(f"selected source identity mismatch {chapter_id}")
        manifest_cache_hash = manifest.get("source_cache_sha256")
        if not isinstance(manifest_cache_hash, str):
            manifest_cache_hash = manifest.get("selected_source_sha256")
        if manifest_cache_hash != expected_source_hash:
            report.errors.append(f"source cache hash mismatch {chapter_id}")
        manifest_cache_path = manifest.get("source_cache_path")
        if isinstance(manifest_cache_path, str) and manifest_cache_path != source_path_value:
            report.errors.append(f"source cache path mismatch {chapter_id}")
        if manifest.get("chapter_source_sha256") != sha256_file(chapter_source):
            report.errors.append(f"chapter source hash mismatch {chapter_id}")
        if manifest.get("segments_sha256") != sha256_file(chapter_root / "segments.jsonl"):
            report.errors.append(f"segment manifest hash mismatch {chapter_id}")
        if global_step_status in {"completed", "approved"} and manifest.get("status") != "completed":
            report.errors.append(f"failed chapter cannot be marked globally complete {chapter_id}")

        segment_cursor = start
        boundaries: list[int] = []
        for segment_position, segment in enumerate(segments):
            interval = _integer_range(segment)
            if interval is None:
                report.errors.append(f"invalid segment range {chapter_id}:{segment_position}")
                continue
            segment_start, segment_end = interval
            if segment_start != segment_cursor:
                report.errors.append(f"segment coverage discontinuity {chapter_id}")
            segment_cursor = segment_end
            if segment_end != end:
                boundaries.append(segment_end)
            anchor = segment.get("anchor")
            if not isinstance(anchor, dict):
                report.errors.append(f"segment requires one reversible source anchor {chapter_id}")
                continue
            if (
                anchor.get("source_path") != source_path_value
                or anchor.get("source_sha256") != expected_source_hash
                or anchor.get("start_ordinal") != segment_start
                or anchor.get("end_ordinal") != segment_end
            ):
                report.errors.append(f"segment source anchor mismatch {chapter_id}")
        if segment_cursor != end:
            report.errors.append(f"segment coverage gap {chapter_id}")

        uninterrupted = structure.get("uninterrupted_ranges", [])
        if not isinstance(uninterrupted, list):
            report.errors.append(f"uninterrupted_ranges must be a list {chapter_id}")
            uninterrupted = []
        for protected in uninterrupted:
            protected_range = _integer_range(protected)
            if protected_range is None:
                report.errors.append(f"invalid uninterrupted range {chapter_id}")
                continue
            protected_start, protected_end = protected_range
            if any(protected_start < boundary < protected_end for boundary in boundaries):
                report.errors.append(f"unsafe split inside uninterrupted range {chapter_id}")

        report.artifacts.extend(
            str(path.relative_to(root)).replace("\\", "/")
            for path in (chapter_source, chapter_root / "structure.json", chapter_root / "segments.jsonl", chapter_root / "manifest.json")
        )

    if any(step_root.rglob("story-atoms.jsonl")):
        report.errors.append("step 1 must not contain story atom files")
    report.artifacts.extend(["01-source-preparation/book-index.json", "01-source-preparation/source-preparation-report.md"])
    return report
