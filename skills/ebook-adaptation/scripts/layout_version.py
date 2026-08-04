"""识别电子书改编包布局版本并保护旧布局只读边界。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal


def _read_version(path: Path) -> object:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read layout version from {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"layout metadata must be an object: {path.name}")
    return value.get("layout_version")


def _normalize(version: object, source: str) -> Literal[2, 3, 4]:
    if version in {2, "2", "1-legacy"}:
        return 2
    if version in {3, "3"}:
        return 3
    if version in {4, "4"}:
        return 4
    raise ValueError(f"unsupported layout version {version!r} in {source}")


def detect_layout_version(root: Path) -> Literal[2, 3, 4]:
    """读取规范布局元数据，并拒绝内部与旧根路径之间的冲突。"""
    discovered: list[tuple[str, Literal[2, 3, 4]]] = []
    candidates = (
        "00-control/internal/project-config.json",
        "00-control/internal/package-manifest.json",
        "project-config.json",
        "package-manifest.json",
    )
    for filename in candidates:
        path = root / filename
        if path.is_file():
            discovered.append((filename, _normalize(_read_version(path), filename)))
    if not discovered:
        raise ValueError("layout version missing")
    versions = {version for _, version in discovered}
    if len(versions) != 1:
        raise ValueError("conflicting layout versions")
    return discovered[0][1]


def assert_v3_writable(root: Path) -> None:
    """在任何写入发生前拒绝 v2/legacy 包。"""
    if detect_layout_version(root) == 2:
        raise ValueError("layout v2 is read-only; use an old release or explicit migration")


def assert_v4_writable(root: Path) -> None:
    """在任何 v4 写入发生前拒绝 v2/v3 包。"""
    version = detect_layout_version(root)
    if version == 2:
        raise ValueError("layout v2 is read-only; use explicit migration")
    if version == 3:
        raise ValueError("layout v3 is read-only; use explicit migration")
