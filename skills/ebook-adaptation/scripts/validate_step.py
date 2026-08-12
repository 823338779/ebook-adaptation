#!/usr/bin/env python3
"""按布局分发电子书改编包的固定 Step 校验器。"""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path

from integrity_audit import validate_integrity_audits
from layout_version import detect_layout_version
from validation import ValidationReport


VALIDATORS = {
    0: "validators.step_00",
    1: "validators.step_01",
    2: "validators.step_02",
    3: "validators.step_03",
    4: "validators.step_04",
    5: "validators.step_05",
    6: "validators.step_06",
}


def validate_step(root: Path, step: int) -> ValidationReport:
    """只导入并执行所请求的固定 Step 校验模块。"""
    if not isinstance(step, int) or isinstance(step, bool) or step not in VALIDATORS:
        return ValidationReport(errors=[f"invalid step: {step}"])

    module_name = VALIDATORS[step]
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            return ValidationReport(errors=[f"validator unavailable for step: {step}"])
        raise
    report = module.validate(root)
    if detect_layout_version(root) == 4:
        for audited_step in range(1, step + 1):
            report.extend(validate_integrity_audits(root, audited_step))
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("step", type=int)
    args = parser.parse_args()
    report = validate_step(args.root, args.step)
    print(json.dumps(report.__dict__, ensure_ascii=False, indent=2))
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
