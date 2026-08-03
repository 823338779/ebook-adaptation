"""校验 Step 0 项目定义。"""

from __future__ import annotations

from pathlib import Path

from validation import ValidationReport, load_json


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


def validate(root: Path) -> ValidationReport:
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

    for directory in STEP_DIRECTORIES:
        if (root / directory).exists():
            report.errors.append(f"step directory exists before initialization completes: {directory}")

    return report
