"""校验 Step 0 项目定义。"""

from __future__ import annotations

from pathlib import Path

from decision_index import validated_decision_index
from intake_readiness import ALLOWED_ANSWER_BASES, REQUIREMENTS, check_readiness
from layout_version import detect_layout_version
from markdown_contract import parse_sections
from validation import ValidationReport, load_json, within_root
from v4_layout import internal_root, machine_file_violations


REQUIRED_FILES = (
    "project-config.json",
    "workflow-state.json",
    "package-manifest.json",
    "project-brief.md",
)
STEP_DIRECTORIES = (
    "01-source-preparation",
    "02-story-understanding",
    "03-adaptation-design",
    "04-screenplay",
    "05-entity-bible",
    "06-video-task-package",
)
V4_BRIEF_SECTIONS = ("已识别", "建议采用", "必须确认", "主动延后")


def _validate_v4(root: Path) -> ValidationReport:
    report = ValidationReport()
    internal = internal_root(root)
    values: dict[str, object] = {}
    for filename in ("project-config.json", "workflow-state.json", "package-manifest.json"):
        path = internal / filename
        if not path.is_file():
            report.errors.append(f"missing 00-control/internal/{filename}")
            continue
        values[filename] = load_json(path, report)
        report.artifacts.append(path.relative_to(root).as_posix())
    for filename, value in values.items():
        if isinstance(value, dict) and value.get("layout_version") != 4:
            report.errors.append(f"{filename} requires layout_version 4")

    brief_path = root / "project-brief.md"
    if not brief_path.is_file():
        report.errors.append("missing project-brief.md")
    else:
        sections = parse_sections(brief_path.read_text(encoding="utf-8"))
        for heading in V4_BRIEF_SECTIONS:
            if not sections.get(heading, "").strip():
                report.errors.append(f"missing project brief section: {heading}")
        report.artifacts.append("project-brief.md")

    for _path in machine_file_violations(root):
        if "machine file outside internal root" not in report.errors:
            report.errors.append("machine file outside internal root")
    return report


def _lookup(data: dict, dotted: str):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _validate_intake(config: dict, report: ValidationReport) -> None:
    readiness = check_readiness(config, "step_00")
    if not readiness["ready"]:
        report.errors.append("step 0 intake is not ready")
        report.errors.extend(
            f"missing required intake field {field}"
            for field in readiness["missing_required"]
        )
    for field, _question in REQUIREMENTS["step_00"]:
        tracked = _lookup(config, field)
        if not isinstance(tracked, dict):
            continue
        if tracked.get("basis") not in ALLOWED_ANSWER_BASES:
            report.errors.append(f"unsupported answer basis {field}")


def _validate_decisions(root: Path, config: dict, state: dict, report: ValidationReport) -> None:
    records = state.get("pending_decisions")
    try:
        state_index = validated_decision_index(records)
    except ValueError as exc:
        report.errors.append(str(exc))
        return

    loaded_by_id: dict[str, dict] = {}
    for decision_id, summary in state_index.items():
        record_path_value = summary.get("record_path")
        if not isinstance(record_path_value, str):
            report.errors.append(f"missing decision record {decision_id}")
            continue
        record_path = root / record_path_value
        expected_prefix = "00-control/decisions/"
        if (
            not record_path_value.replace("\\", "/").startswith(expected_prefix)
            or not within_root(root, record_path)
            or not record_path.is_file()
        ):
            report.errors.append(f"missing decision record {decision_id}")
            continue
        record = load_json(record_path, report)
        if not isinstance(record, dict):
            report.errors.append(f"invalid decision record {decision_id}")
            continue
        loaded_by_id[decision_id] = record
        report.artifacts.append(record_path_value.replace("\\", "/"))
        if (
            record.get("decision_id") != decision_id
            or summary.get("status") != "resolved"
            or summary.get("basis") != record.get("basis")
        ):
            report.errors.append(f"decision summary mismatch {decision_id}")

    decision_files = sorted((root / "00-control" / "decisions").glob("*.json"))
    all_file_records = [load_json(path, report) for path in decision_files]
    try:
        file_index = validated_decision_index(all_file_records)
    except ValueError as exc:
        report.errors.append(str(exc))
        return
    if set(file_index) != set(state_index):
        report.errors.append("decision state/file index mismatch")

    for field, _question in REQUIREMENTS["step_00"]:
        matches = [record for record in loaded_by_id.values() if record.get("field") == field]
        if len(matches) != 1:
            report.errors.append(f"step 0 decision required for {field}")
            continue
        tracked = _lookup(config, field)
        record = matches[0]
        if not isinstance(tracked, dict) or (
            record.get("value") != tracked.get("value")
            or record.get("basis") != tracked.get("basis")
            or not isinstance(record.get("recorded_at"), str)
            or not record.get("recorded_at")
        ):
            report.errors.append(f"decision does not match intake field {field}")


def validate(root: Path) -> ValidationReport:
    if detect_layout_version(root) == 4:
        return _validate_v4(root)

    report = ValidationReport()
    values: dict[str, object] = {}

    for filename in REQUIRED_FILES:
        path = root / filename
        if not path.is_file():
            report.errors.append(f"missing {filename}")
            continue
        report.artifacts.append(filename)
        if path.suffix == ".json":
            values[filename] = load_json(path, report)

    for filename in ("project-config.json", "workflow-state.json", "package-manifest.json"):
        value = values.get(filename)
        if isinstance(value, dict) and value.get("layout_version") != 3:
            report.errors.append(f"{filename} requires layout_version 3")

    state = values.get("workflow-state.json")
    if isinstance(state, dict) and state.get("current_step") != 0:
        report.errors.append("workflow-state.json requires current_step 0")

    config = values.get("project-config.json")
    if isinstance(config, dict):
        _validate_intake(config, report)
    if isinstance(config, dict) and isinstance(state, dict):
        _validate_decisions(root, config, state, report)

    for directory in STEP_DIRECTORIES:
        if (root / directory).exists():
            report.errors.append(f"step directory exists before initialization completes: {directory}")

    return report
