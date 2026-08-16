#!/usr/bin/env python3
from __future__ import annotations

import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "ebook-adaptation" / "scripts"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from validate_step import validate_step  # noqa: E402
from v4_layout import machine_file_violations  # noqa: E402
from tests.helpers.v4_fixtures import build_v4_step_six_fixture  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "adaptation-package"
        build_v4_step_six_fixture(root)
        for step in range(7):
            report = validate_step(root, step)
            if report.errors:
                raise AssertionError(f"step {step}: {report.errors}")
        violations = machine_file_violations(root)
        if violations:
            raise AssertionError(f"public machine files: {violations}")
        if (root / "06-video-package/nodes").exists():
            raise AssertionError("shot-only package must not contain node artifacts")
    print("layout v4 full pipeline: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
