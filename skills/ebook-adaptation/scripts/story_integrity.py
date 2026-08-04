"""Shared integrity checks for frozen Step 2 story-understanding artifacts."""

from __future__ import annotations

from pathlib import Path

from validation import ValidationReport, load_json, sha256_file, within_root


FREEZE_PATH = "02-story-understanding/data/story-understanding-freeze.json"
V4_FREEZE_PATH = "00-control/internal/freezes/story-understanding-freeze.json"


def validate_freeze_reference(
    root: Path,
    reference: object,
    report: ValidationReport,
    *,
    required_paths: set[str] | None = None,
) -> tuple[dict | None, dict[str, str]]:
    """Validate a freeze reference, its manifest, and every frozen artifact."""
    if not isinstance(reference, dict) or reference.get("path") != FREEZE_PATH:
        report.errors.append("story understanding freeze evidence missing")
        return None, {}

    freeze_path = root / FREEZE_PATH
    if not freeze_path.is_file() or reference.get("sha256") != sha256_file(freeze_path):
        report.errors.append("story understanding freeze evidence hash mismatch")
        return None, {}

    freeze = load_json(freeze_path, report)
    if not isinstance(freeze, dict):
        return None, {}
    if freeze.get("freeze_version") != 1 or freeze.get("status") != "frozen":
        report.errors.append("invalid story understanding freeze manifest")

    artifacts = freeze.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        report.errors.append("story understanding freeze manifest requires artifacts")
        return freeze, {}

    frozen: dict[str, str] = {}
    for item in artifacts:
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            report.errors.append("invalid frozen story artifact record")
            continue
        relative = item.get("path")
        digest = item.get("sha256")
        if not isinstance(relative, str) or not isinstance(digest, str) or relative in frozen:
            report.errors.append(f"duplicate or invalid frozen story artifact {relative}")
            continue
        path = root / relative
        if not within_root(root, path) or not path.is_file():
            report.errors.append(f"missing frozen story artifact {relative}")
            continue
        frozen[relative] = digest
        if sha256_file(path) != digest:
            report.errors.append(f"frozen story artifact hash mismatch {relative}")

    if required_paths is not None:
        missing = sorted(required_paths - set(frozen))
        extra = sorted(set(frozen) - required_paths)
        if missing or extra:
            report.errors.append(
                f"story understanding freeze artifact set mismatch missing={missing} extra={extra}"
            )
    return freeze, frozen


def validate_v4_story_freeze(
    root: Path,
    report: ValidationReport,
    *,
    required_paths: set[str],
    climax_atom_id: str,
) -> tuple[dict | None, dict[str, str]]:
    """Validate the layout-v4 internal freeze for public Markdown artifacts."""
    freeze_path = root / V4_FREEZE_PATH
    if not freeze_path.is_file():
        report.errors.append("story understanding freeze evidence missing")
        return None, {}
    freeze = load_json(freeze_path, report)
    if not isinstance(freeze, dict):
        return None, {}
    if freeze.get("freeze_version") != 1 or freeze.get("status") != "frozen":
        report.errors.append("invalid story understanding freeze manifest")
    if freeze.get("climax_atom_id") != climax_atom_id:
        report.errors.append("story understanding freeze climax mismatch")
    artifacts = freeze.get("artifacts")
    if not isinstance(artifacts, list):
        report.errors.append("story understanding freeze manifest requires artifacts")
        return freeze, {}
    frozen: dict[str, str] = {}
    for item in artifacts:
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            report.errors.append("invalid frozen story artifact record")
            continue
        relative = item.get("path")
        digest = item.get("sha256")
        if not isinstance(relative, str) or not isinstance(digest, str) or relative in frozen:
            report.errors.append(f"duplicate or invalid frozen story artifact {relative}")
            continue
        path = root / relative
        if not within_root(root, path) or not path.is_file():
            report.errors.append(f"missing frozen story artifact {relative}")
            continue
        frozen[relative] = digest
        if sha256_file(path) != digest:
            report.errors.append(f"frozen story artifact hash mismatch {relative}")
    if set(frozen) != required_paths:
        report.errors.append("story understanding freeze artifact set mismatch")
    return freeze, frozen
