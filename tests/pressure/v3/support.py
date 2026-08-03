"""Shared runner for standalone layout-v3 pressure checks."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "ebook-adaptation" / "scripts"))

from validate_step import validate_step  # noqa: E402


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def run_pressure(step: int, builder, cases: list[tuple[str, object, str]]) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        builder(root)
        green = validate_step(root, step)
        assert not green.errors, f"green fixture failed: {green.errors}"

    for name, mutate, expected in cases:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            builder(root)
            mutate(root)
            errors = validate_step(root, step).errors
            assert any(expected in error for error in errors), f"{name}: expected {expected!r}, got {errors}"
    print(f"PASS: Step {step} green fixture and {len(cases)} named negative mutations")
