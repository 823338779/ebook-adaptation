"""Shared layout-v4 path and machine-file boundary helpers."""

from __future__ import annotations

from pathlib import Path


INTERNAL_RELATIVE = Path("00-control/internal")
MACHINE_SUFFIXES = {".json", ".jsonl"}


def internal_root(root: Path) -> Path:
    """Return the only directory allowed to contain v4 machine files."""
    return root / INTERNAL_RELATIVE


def machine_file_violations(root: Path) -> list[str]:
    """Return JSON/JSONL paths that escape the v4 internal directory."""
    allowed = internal_root(root).resolve()
    violations: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in MACHINE_SUFFIXES:
            continue
        resolved = path.resolve()
        if allowed != resolved and allowed not in resolved.parents:
            violations.append(path.relative_to(root).as_posix())
    return sorted(violations)
