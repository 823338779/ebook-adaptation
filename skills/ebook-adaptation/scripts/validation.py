"""layout v3 校验器共享工具。"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)

    def extend(self, other: "ValidationReport") -> "ValidationReport":
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        self.artifacts.extend(other.artifacts)
        return self


def load_json(path: Path, report: ValidationReport) -> object:
    """读取 JSON；把解析错误加入报告并返回 None。"""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.errors.append(f"invalid JSON {path.name}: {exc}")
        return None


def load_jsonl(path: Path, report: ValidationReport) -> list[dict]:
    """读取 JSONL，仅返回有效对象行，并报告所有无效行。"""
    rows: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        report.errors.append(f"cannot read {path.name}: {exc}")
        return rows

    for line_number, raw_line in enumerate(lines, start=1):
        if not raw_line.strip():
            continue
        try:
            value = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            report.errors.append(f"invalid JSONL {path.name} line {line_number}: {exc}")
            continue
        if not isinstance(value, dict):
            report.errors.append(f"{path.name} line {line_number} must be an object")
            continue
        rows.append(value)
    return rows


def sha256_file(path: Path) -> str:
    """返回文件原始字节的 SHA-256。"""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def within_root(root: Path, candidate: Path) -> bool:
    """判断解析后的候选路径是否位于根目录内。"""
    try:
        candidate.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return False
    return True
