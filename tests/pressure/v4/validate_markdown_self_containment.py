#!/usr/bin/env python3
"""Require every indexed semantic item to have readable Markdown ownership."""

from __future__ import annotations

from support import complete_v4_package, read_json, require
from markdown_contract import parse_stable_blocks, validate_self_contained_document


def require_document(root, relative: str, kind: str, identifiers=()) -> None:
    path = root / relative
    report = validate_self_contained_document(path, kind)
    require(not report.errors, f"{relative}: {report.errors}")
    text = path.read_text(encoding="utf-8")
    blocks = parse_stable_blocks(text)
    for identifier in identifiers:
        require(identifier in blocks, f"{identifier} lacks readable ownership in {relative}")


def main() -> None:
    with complete_v4_package() as root:
        internal = root / "00-control/internal/indices"

        story = read_json(internal / "step-02.json")
        for chapter in story["chapters"]:
            identifiers = [item["id"] for item in chapter["facts"] + chapter["atoms"]]
            require_document(root, chapter["path"], "chapter_story", identifiers)
        require_document(root, story["global_canon"]["path"], "global_story_canon", ["ARC-001"])

        foundation = read_json(internal / "step-03.json")
        for chapter in foundation["chapters"]:
            identifiers = [item["id"] for item in chapter["beats"] + chapter["dispositions"]]
            require_document(root, chapter["path"], "chapter_foundation", identifiers)

        screenplay = read_json(internal / "step-04.json")
        for chapter in screenplay["chapters"]:
            identifiers = [
                item["id"]
                for key in ("scenes", "dialogues", "claims")
                for item in chapter[key]
            ]
            require_document(root, chapter["path"], "chapter_screenplay", identifiers)

        entity_index = read_json(internal / "step-05.json")
        registry = read_json(root / "00-control/internal/entity-registry/entities.json")
        require_document(
            root,
            entity_index["entity_bible"]["path"],
            "entity_bible",
            [item["entity_id"] for item in registry["entities"]],
        )

        video = read_json(internal / "step-06.json")
        for chapter in video["chapters"]:
            require_document(
                root,
                chapter["storyboard_path"],
                "chapter_storyboard",
                chapter["shot_ids"] + chapter["node_ids"],
            )
        for node in video["nodes"]:
            require_document(root, node["path"], "video_node_task")
            require(
                node["id"] in (root / node["path"]).read_text(encoding="utf-8"),
                f"{node['id']} is absent from its standalone task",
            )

    print("layout v4 Markdown self-containment: PASS")


if __name__ == "__main__":
    main()
