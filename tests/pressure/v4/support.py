"""Shared helpers for layout-v4 pressure checks."""

from __future__ import annotations

import json
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = REPOSITORY_ROOT / "skills" / "ebook-adaptation" / "scripts"
for candidate in (REPOSITORY_ROOT, SCRIPTS):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from tests.helpers.v4_fixtures import build_v4_step_six_fixture  # noqa: E402


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"expected JSON object: {path}")
    return value


@contextmanager
def complete_v4_package():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        build_v4_step_six_fixture(root)
        yield root


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
