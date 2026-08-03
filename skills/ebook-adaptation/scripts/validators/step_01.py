"""校验 Step 1 章节化原文准备。"""

from __future__ import annotations

from pathlib import Path

from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root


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


def validate(root: Path) -> ValidationReport:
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

    source_path_value = index.get("source_path")
    if not isinstance(source_path_value, str):
        report.errors.append("book index requires source_path")
        return report
    source_path = root / source_path_value
    if not within_root(root, source_path):
        report.errors.append("source cache path escapes package root")
        return report
    if not source_path.is_file():
        report.errors.append("missing source cache")
        return report
    expected_source_hash = index.get("source_sha256")
    actual_source_hash = sha256_file(source_path)
    if expected_source_hash != actual_source_hash:
        report.errors.append("selected source hash mismatch")

    config = _required_json(root / "project-config.json", report)
    if isinstance(config, dict):
        selected = config.get("source_scope", {}).get("selected_source", {})
        selected_value = selected.get("value", {}) if isinstance(selected, dict) else {}
        if not isinstance(selected_value, dict) or selected_value.get("sha256") != expected_source_hash:
            report.errors.append("project selected source hash mismatch")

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
        if manifest.get("selected_source_sha256") != expected_source_hash:
            report.errors.append(f"selected source hash mismatch {chapter_id}")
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
