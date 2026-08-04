"""Independent read-only verification for the Step 6 Phase-1 candidate."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import build_candidate as build


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    package = build.PACKAGE_ROOT
    video = build.VIDEO_ROOT
    task = build.TASK_ROOT
    assignment = build.load_json(build.ASSIGNMENT_PATH)
    input_evidence = build.verified_inputs(assignment)

    config = build.load_json(package / "project-config.json")
    state = build.load_json(package / "workflow-state.json")
    scene_index = build.load_json(package / "04-screenplay/data/scene-index.json")
    claims = build.load_jsonl(package / "04-screenplay/data/semantic-action-claims.jsonl")
    cards = build.load_jsonl(package / "05-entity-bible/data/provisional-entity-cards.jsonl")
    registry = build.load_json(package / "05-entity-bible/data/entity-registry.json")
    backfill = build.load_jsonl(package / "05-entity-bible/data/scene-entity-backfill.jsonl")
    shots = build.load_jsonl(video / "data/shot-index.jsonl")
    nodes = build.load_jsonl(video / "data/node-index.jsonl")
    continuity = build.load_jsonl(video / "data/continuity.jsonl")
    review_sidecar = build.load_json(video / "data/video-package-review.json")

    scenes = scene_index["scenes"]
    scene_by_id = {row["scene_id"]: row for row in scenes}
    stable_by_id = {row["entity_id"]: row for row in registry["entities"]}
    card_by_provisional = {row["provisional_id"]: row for row in cards}
    backfill_by_scene = {row["scene_id"]: row["entity_ids"] for row in backfill}
    compiler_entities = {
        entity_id: {
            "description": "; ".join(
                detail["detail"]
                for detail in card_by_provisional[entity["provisional_id"]].get("visual_details", [])
                if isinstance(detail, dict) and isinstance(detail.get("detail"), str) and detail["detail"]
            ),
            "negative_constraints": card_by_provisional[entity["provisional_id"]].get("negative_constraints", []),
        }
        for entity_id, entity in stable_by_id.items()
    }
    project = {
        "platform": build.unwrap_tracked(config["release_brief"]["platforms"])[0],
        "aspect_ratio": build.unwrap_tracked(config["visual_brief"]["aspect_ratio"]),
        "resolution": build.unwrap_tracked(config["visual_brief"]["resolution"]),
        "generation_method": build.unwrap_tracked(config["production_brief"]["generation_method"]),
        "negative_constraints": [
            "不得新增动作、对白或道具",
            "不得新增角色、地点或事件结果",
            "不得改变稳定实体外观、服装与场景归属",
            "不得使用写实摄影镜头、传感器或景深术语",
            "保持9:16字幕安全区净空",
        ],
    }

    require(len(claims) == len(shots) == len(nodes) == len(continuity) == 97, "coverage count")
    require([row["claim_id"] for row in shots] == [row["claim_id"] for row in claims], "claim order")
    require([row["shot_id"] for row in shots] == [f"SHOT-{n:06d}" for n in range(1, 98)], "shot IDs")
    require([row["node_id"] for row in nodes] == [f"NODE-{n:06d}" for n in range(1, 98)], "node IDs")
    require([row["node_id"] for row in continuity] == [row["node_id"] for row in nodes], "continuity order")
    require([sid for node in nodes for sid in node["shot_ids"]] == [row["shot_id"] for row in shots], "node coverage")
    require(all(len(node["shot_ids"]) == 1 for node in nodes), "one shot per node")

    for claim, shot in zip(claims, shots):
        scene = scene_by_id[claim["scene_id"]]
        require(shot["claim_id"] == claim["claim_id"], f"claim id {shot['shot_id']}")
        require(shot["scene_id"] == claim["scene_id"], f"scene id {shot['shot_id']}")
        require(shot["beat_id"] == claim["beat_id"], f"beat id {shot['shot_id']}")
        require(shot["source_atom_ids"] == claim["source_atom_ids"], f"source atoms {shot['shot_id']}")
        require(shot["action_predicate"] == claim["predicate"], f"predicate {shot['shot_id']}")
        require(shot["action_count"] == 1, f"action count {shot['shot_id']}")
        require(shot["start_state"] == scene["start_state"], f"start state {shot['shot_id']}")
        require(shot["end_state"] == scene["end_state"], f"end state {shot['shot_id']}")
        require(shot["dialogue_block_ids"] == scene["dialogue_block_ids"], f"dialogue {shot['shot_id']}")
        require(shot["entity_ids"] == backfill_by_scene[shot["scene_id"]], f"entity backfill {shot['shot_id']}")
        require(all(entity_id in stable_by_id for entity_id in shot["entity_ids"]), f"stable entity {shot['shot_id']}")
        require(all(not entity_id.startswith("PROV-") for entity_id in shot["entity_ids"]), f"temporary entity {shot['shot_id']}")

    compile_video_node = build.load_compiler()
    manifest_entries = []
    for shot, node in zip(shots, nodes):
        node_root = video / "nodes" / node["node_id"]
        compiled_path = node_root / "compiled-task.json"
        task_path = node_root / "video-node-task.md"
        manifest_path = node_root / "manifest.json"
        require(compiled_path.is_file() and task_path.is_file() and manifest_path.is_file(), f"node files {node['node_id']}")
        expected = compile_video_node(node, shot, scene_by_id[shot["scene_id"]], compiler_entities, project)
        actual = build.load_json(compiled_path)
        require(actual == expected, f"compiled task {node['node_id']}")
        require(task_path.read_text(encoding="utf-8") == build.video_markdown(node, shot["shot_id"], expected), f"node markdown {node['node_id']}")
        manifest = build.load_json(manifest_path)
        require(manifest["node_id"] == node["node_id"], f"manifest id {node['node_id']}")
        require(manifest["shot_ids"] == node["shot_ids"], f"manifest shots {node['node_id']}")
        require(manifest["compiled_task_sha256"] == build.sha256_file(compiled_path), f"compiled hash {node['node_id']}")
        require(manifest["video_node_task_sha256"] == build.sha256_file(task_path), f"task hash {node['node_id']}")
        manifest_entries.append(
            {
                "node_id": node["node_id"],
                "path": f"06-video-task-package/nodes/{node['node_id']}/manifest.json",
                "sha256": build.sha256_file(manifest_path),
            }
        )

    arc_ids = []
    for shot in shots:
        if shot["arc_id"] not in arc_ids:
            arc_ids.append(shot["arc_id"])
    require(arc_ids == [f"ARC-{n:03d}" for n in range(1, 9)], "arc order")
    storyboards = []
    for arc_id in arc_ids:
        path = video / "arcs" / arc_id / "storyboard.md"
        require(path.is_file(), f"storyboard {arc_id}")
        for shot in [row for row in shots if row["arc_id"] == arc_id]:
            require(shot["shot_id"] in path.read_text(encoding="utf-8"), f"storyboard shot {shot['shot_id']}")
        storyboards.append(
            {
                "arc_id": arc_id,
                "path": f"06-video-task-package/arcs/{arc_id}/storyboard.md",
                "sha256": build.sha256_file(path),
            }
        )

    review_path = video / "video-package-review.md"
    require(review_path.is_file(), "review markdown")
    require(review_sidecar["shot_index_sha256"] == build.sha256_file(video / "data/shot-index.jsonl"), "review shot hash")
    require(review_sidecar["node_index_sha256"] == build.sha256_file(video / "data/node-index.jsonl"), "review node hash")
    require(review_sidecar["node_manifests"] == manifest_entries, "review manifests")
    require(review_sidecar["storyboards"] == storyboards, "review storyboards")
    require(review_sidecar["review_markdown"]["sha256"] == build.sha256_file(review_path), "review markdown hash")

    media_suffixes = {".mp4", ".mov", ".webm", ".wav", ".mp3", ".m4a", ".png", ".jpg", ".jpeg"}
    media_files = [str(path.relative_to(video)) for path in video.rglob("*") if path.is_file() and path.suffix.lower() in media_suffixes]
    require(not media_files, "media files forbidden")

    mismatches = []
    for previous, current in zip(nodes, nodes[1:]):
        if previous["end_state"] != current["start_state"]:
            mismatches.append(
                {
                    "previous_node_id": previous["node_id"],
                    "node_id": current["node_id"],
                    "same_scene": previous["scene_id"] == current["scene_id"],
                }
            )
    detail_objects = [
        detail
        for card in cards
        for detail in card.get("visual_details", [])
        if isinstance(detail, dict)
    ]
    tracked_fields = {
        "platforms": type(config["release_brief"]["platforms"]).__name__,
        "aspect_ratio": type(config["visual_brief"]["aspect_ratio"]).__name__,
        "resolution": type(config["visual_brief"]["resolution"]).__name__,
        "generation_method": type(config["production_brief"]["generation_method"]).__name__,
    }
    output_files = [path for path in video.rglob("*") if path.is_file()]
    result = {
        "status": "passed_contract_candidate_verification",
        "upstream_inputs_hash_match": all(item["match"] for item in input_evidence),
        "root_state_unchanged_during_candidate_build": build.sha256_file(package / "workflow-state.json") == next(
            item["sha256"] for item in assignment["inputs"] if item["path"] == "workflow-state.json"
        ),
        "counts": {
            "claims": len(claims),
            "shots": len(shots),
            "nodes": len(nodes),
            "scenes": len({row["scene_id"] for row in shots}),
            "arcs": len(arc_ids),
            "node_artifact_files": 3 * len(nodes),
            "storyboards": len(storyboards),
            "total_candidate_files": len(output_files),
            "media_files": len(media_files),
        },
        "risk_levels": dict(Counter(node["risk_level"] for node in nodes)),
        "continuity_validator_delta": {
            "transition_count": len(nodes) - 1,
            "mismatch_count": len(mismatches),
            "same_scene_mismatch_count": sum(1 for row in mismatches if row["same_scene"]),
            "cross_scene_mismatch_count": sum(1 for row in mismatches if not row["same_scene"]),
            "first_examples": mismatches[:8],
        },
        "compiler_adapter_validator_delta": {
            "tracked_field_runtime_types": tracked_fields,
            "card_visual_detail_count": sum(1 for item in detail_objects if item.get("detail")),
            "card_visual_text_count": sum(1 for item in detail_objects if item.get("text")),
            "compiled_task_mismatches_predicted_after_gate": len(nodes),
            "node_markdown_mismatches_predicted_after_gate": len(nodes),
            "project_realization_incomplete_error_predicted_after_gate": 1,
        },
        "official_validator_predicted_after_gate": {
            "errors": 1 + len(mismatches) + len(nodes) + len(nodes),
            "by_message": {
                "video package project realization settings incomplete": 1,
                "adjacent node state mismatch": len(mismatches),
                "compiled node output mismatch": len(nodes),
                "video node markdown mismatch": len(nodes),
            },
            "note": "Prediction from the frozen validator source; official command remains gated until needs_review plus one pending decision.",
        },
        "candidate_hashes": {
            "video_package_review_md": build.sha256_file(review_path),
            "video_package_review_json": build.sha256_file(video / "data/video-package-review.json"),
            "shot_index": build.sha256_file(video / "data/shot-index.jsonl"),
            "node_index": build.sha256_file(video / "data/node-index.jsonl"),
            "continuity": build.sha256_file(video / "data/continuity.jsonl"),
        },
    }
    build.write_json(task / "phase-1-verification.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
