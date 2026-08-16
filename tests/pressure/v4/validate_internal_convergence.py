#!/usr/bin/env python3
"""Require all machine and temporary artifacts to converge under internal/."""

from __future__ import annotations

from support import complete_v4_package, require
from markdown_contract import MACHINE_REFERENCE_PATTERN
from v4_layout import internal_root, machine_file_violations


def main() -> None:
    with complete_v4_package() as root:
        internal = internal_root(root).resolve()
        require(not machine_file_violations(root), "JSON/JSONL escaped 00-control/internal")

        for path in root.rglob("*"):
            if not path.is_file():
                continue
            resolved = path.resolve()
            if internal == resolved or internal in resolved.parents:
                continue
            relative = path.relative_to(root).as_posix()
            suffix = path.suffix.lower()
            allowed_reference_image = (
                relative.startswith("05-entity-bible/reference-images/")
                and suffix == ".png"
            )
            require(
                suffix in {".md", ".txt"}
                or allowed_reference_image,
                f"unexpected public artifact: {relative}",
            )
            if suffix == ".md":
                require(
                    not MACHINE_REFERENCE_PATTERN.search(path.read_text(encoding="utf-8")),
                    f"public meaning delegates to a machine file: {relative}",
                )

    print("layout v4 internal convergence: PASS")


if __name__ == "__main__":
    main()
