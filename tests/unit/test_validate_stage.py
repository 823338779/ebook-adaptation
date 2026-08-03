import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_stage import validate_stage


def write_json(root: Path, name: str, value: object) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(root: Path, name: str, rows: list[object]) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def state(stage: int = 2) -> dict:
    return {
        "project_id": "ADAPT-001",
        "execution_mode": "key-gates",
        "current_stage": stage,
        "current_arc_id": None,
        "stages": {f"stage_{number:02d}": {"status": "completed"} for number in range(1, stage + 1)},
        "approved_artifacts": [],
        "pending_decisions": [],
        "revision_history": [],
    }


def make_stage_two(root: Path) -> None:
    write_json(root, "project-config.json", {"project_id": "ADAPT-001", "prompt_language": "en"})
    write_json(root, "source-inventory.json", {"sources": [{"source_id": "SRC-001"}]})
    write_json(root, "workflow-state.json", state())
    write_json(root, "package-manifest.json", {"project_id": "ADAPT-001", "artifacts": []})
    anchor = "SRC-001#CH-001#P-0001"
    write_json(root, "source-index.json", {"sources": [{"source_id": "SRC-001", "anchors": [anchor]}]})
    write_json(root, "source-structure.json", {"chapters": ["CH-001"]})
    cache = root / "working/source-cache/SHARD-001/SEG-00001.txt"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text("A source sentence.", encoding="utf-8")
    write_jsonl(root, "source-segments.jsonl", [{
        "segment_id": "SEG-00001", "source_id": "SRC-001", "start_anchor": anchor,
        "end_anchor": anchor, "cache_path": "working/source-cache/SHARD-001/SEG-00001.txt",
    }])


class StageValidatorTests(unittest.TestCase):
    def test_stage_two_does_not_require_future_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            report = validate_stage(root, 2)
            self.assertEqual([], report.errors)
            self.assertFalse(any("story-model" in error for error in report.errors))

    def test_stage_two_accepts_layout_v2_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            destinations = {
                "source-index.json": "01-source-ingestion/index/source-index.json",
                "source-structure.json": "01-source-ingestion/structure/source-structure.json",
                "source-segments.jsonl": "01-source-ingestion/segments/source-segments.jsonl",
            }
            for source, destination in destinations.items():
                target = root / destination
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(root / source, target)
            cache = root / "01-source-ingestion/cache/SHARD-001/SEG-00001.txt"
            cache.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(root / "working/source-cache/SHARD-001/SEG-00001.txt", cache)
            segment_path = root / destinations["source-segments.jsonl"]
            segment = json.loads(segment_path.read_text(encoding="utf-8").strip())
            segment["cache_path"] = "01-source-ingestion/cache/SHARD-001/SEG-00001.txt"
            segment_path.write_text(json.dumps(segment) + "\n", encoding="utf-8")
            report = validate_stage(root, 2)
            self.assertEqual([], report.errors)

    def test_stage_two_ignores_future_entity_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_json(root, "07-entity-assets/entity-registry.json", {"entities": []})
            report = validate_stage(root, 2)
            self.assertEqual([], report.errors)

    def test_stage_two_ignores_future_manifest_and_workflow_failures(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            manifest = json.loads((root / "package-manifest.json").read_text(encoding="utf-8"))
            manifest["artifacts"].append({"stage": 8, "path": "07-entity-assets/missing.json", "sha256": "0" * 64})
            write_json(root, "package-manifest.json", manifest)
            workflow = state(2)
            workflow["stages"]["stage_08"] = {"status": "not-a-status"}
            write_json(root, "workflow-state.json", workflow)
            report = validate_stage(root, 2)
            self.assertEqual([], report.errors)

    def test_rejects_invalid_stage_argument_without_exception(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = validate_stage(Path(temporary), 11)
            self.assertIn("invalid stage 11", report.errors)

    def test_malformed_jsonl_and_wrong_root_types_are_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            (root / "source-segments.jsonl").write_text("[]\n{bad}\n", encoding="utf-8")
            write_json(root, "workflow-state.json", [])
            report = validate_stage(root, 2)
            self.assertTrue(any("workflow-state.json must be a JSON object" in error for error in report.errors))
            self.assertTrue(any("source-segments.jsonl:2 invalid JSON" in error for error in report.errors))

    def test_malformed_raw_anchor_and_manifest_directory_return_report(self):
        fixture = Path(__file__).parents[1] / "pressure" / "stage-07-green-fixture" / "adaptation-package"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "package"
            shutil.copytree(fixture, root)
            atoms = root / "03-story-atoms/story-atoms.jsonl"
            rows = [json.loads(line) for line in atoms.read_text(encoding="utf-8").splitlines()]
            rows[0].pop("source_anchor_ids", None)
            rows[0]["raw_anchors"] = None
            atoms.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            manifest = json.loads((root / "package-manifest.json").read_text(encoding="utf-8"))
            manifest["artifacts"].append({"stage": 4, "path": ".", "sha256": "0" * 64})
            (root / "package-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            report = validate_stage(root, 4)
            self.assertIn("source atom ATOM-SRC-0001 raw_anchors must be a list", report.errors)
            self.assertIn("package manifest missing artifact .", report.errors)

    def test_duplicate_ids_and_decisions_are_rejected_before_authority(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            workflow = state()
            workflow["pending_decisions"] = [
                {"decision_id": "DEC-003-001", "stage": 3, "status": "approved", "resolution": {"outcome": "approved"}},
                {"decision_id": "DEC-003-001", "stage": 3, "status": "pending", "resolution": None},
            ]
            write_json(root, "workflow-state.json", workflow)
            write_jsonl(root, "source-segments.jsonl", [
                {"segment_id": "SEG-00001", "source_id": "SRC-001", "start_anchor": "SRC-001#CH-001#P-0001", "end_anchor": "SRC-001#CH-001#P-0001", "cache_path": "working/source-cache/SHARD-001/SEG-00001.txt"},
                {"segment_id": "SEG-00001", "source_id": "SRC-001", "start_anchor": "SRC-001#CH-001#P-0001", "end_anchor": "SRC-001#CH-001#P-0001", "cache_path": "working/source-cache/SHARD-001/SEG-00001.txt"},
            ])
            report = validate_stage(root, 2)
            self.assertIn("duplicate decision_id DEC-003-001", report.errors)
            self.assertIn("duplicate segment_id SEG-00001", report.errors)

    def test_review_gate_status_alone_is_not_approval_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            workflow = state(3)
            workflow["stages"]["stage_03"] = {"status": "approved"}
            write_json(root, "workflow-state.json", workflow)
            report = validate_stage(root, 3)
            self.assertIn("workflow stage_03 approval lacks decision evidence", report.errors)

    def test_review_gate_uses_validated_decision_index(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            workflow = state(3)
            workflow["stages"]["stage_03"] = {"status": "approved"}
            workflow["pending_decisions"] = [{
                "decision_id": "DEC-003-001", "stage": 3, "status": "approved",
                "resolution": {"outcome": "approved"},
            }]
            write_json(root, "workflow-state.json", workflow)
            report = validate_stage(root, 3)
            self.assertNotIn("workflow stage_03 approval lacks decision evidence", report.errors)

    def test_wrong_stage_decision_cannot_approve_review_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            workflow = state(3)
            workflow["stages"]["stage_03"] = {"status": "approved"}
            workflow["pending_decisions"] = [{
                "decision_id": "DEC-003-BOGUS", "stage": 8, "status": "approved",
                "resolution": {"outcome": "approved"},
            }]
            write_json(root, "workflow-state.json", workflow)
            report = validate_stage(root, 3)
            self.assertIn("workflow stage_03 approval lacks decision evidence", report.errors)

    def test_invalid_decision_schema_and_artifact_cannot_authorize_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            workflow = state(3)
            workflow["stages"]["stage_03"] = {"status": "approved"}
            workflow["pending_decisions"] = [{
                "decision_id": "DEC-003-001", "stage": 3, "status": "approved",
                "decision_type": 4, "resolution": {"outcome": "approved", "approved_artifacts": [{"path": ".", "sha256": "0" * 64}]},
            }]
            write_json(root, "workflow-state.json", workflow)
            report = validate_stage(root, 3)
            self.assertIn("decision DEC-003-001 invalid decision_type", report.errors)
            self.assertIn("decision DEC-003-001 artifact evidence missing .", report.errors)
            self.assertIn("workflow stage_03 approval lacks decision evidence", report.errors)

    def test_current_workflow_artifact_entries_need_supported_evidence_shape(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            workflow = state(2)
            workflow["approved_artifacts"] = ["oops"]
            workflow["stages"]["stage_02"]["approved_artifacts"] = ["oops"]
            write_json(root, "workflow-state.json", workflow)
            report = validate_stage(root, 2)
            self.assertIn("workflow approved_artifacts artifact evidence must be an object", report.errors)
            self.assertIn("workflow stage_02 artifact evidence must be an object", report.errors)

    def test_source_atom_requires_valid_anchor(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_jsonl(root, "03-story-atoms/story-atoms.jsonl", [{"atom_id": "ATOM-SRC-0001", "source_anchor_ids": ["SRC-001#CH-999#P-0001"]}])
            report = validate_stage(root, 4)
            self.assertTrue(any("unknown source anchor" in error for error in report.errors))

    def test_structured_source_anchor_must_match_its_cached_text(self):
        fixture = Path(__file__).parents[1] / "pressure" / "stage-07-green-fixture" / "adaptation-package"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "package"
            shutil.copytree(fixture, root)
            atom_path = root / "03-story-atoms/story-atoms.jsonl"
            rows = [json.loads(line) for line in atom_path.read_text(encoding="utf-8").splitlines()]
            rows[0]["raw_anchors"][0]["text_locator"]["exact_text"] = "invented source claim"
            atom_path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            report = validate_stage(root, 4)
            self.assertIn("source atom ATOM-SRC-0001 source anchor text mismatch SEG-00001", report.errors)

    def test_adaptation_atom_requires_served_source_ids(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_jsonl(root, "05-story-foundation/adaptation-atoms.jsonl", [{"atom_id": "ATOM-ADP-0001", "served_source_atom_ids": []}])
            report = validate_stage(root, 6)
            self.assertTrue(any("served_source_atom_ids" in error for error in report.errors))

    def test_foundation_and_screenplay_reference_fields_must_be_lists(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_jsonl(root, "05-story-foundation/adaptation-beats.jsonl", [{"beat_id": "BEAT-0001", "source_atom_ids": "ATOM-SRC-0001", "adaptation_atom_ids": None}])
            write_jsonl(root, "06-screenplay/scenes.jsonl", [{"scene_id": "SCENE-0001", "beat_ids": "BEAT-0001", "source_atom_ids": None, "adaptation_atom_ids": {}, "action_claim_ids": 1}])
            report = validate_stage(root, 7)
            self.assertIn("beat BEAT-0001 source_atom_ids must be a list", report.errors)
            self.assertIn("scene SCENE-0001 beat_ids must be a list", report.errors)
            self.assertIn("scene SCENE-0001 action_claim_ids must be a list", report.errors)

    def test_scene_requires_existing_approved_beat_and_action_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_jsonl(root, "06-screenplay/scenes.jsonl", [{"scene_id": "SCENE-0001", "beat_ids": ["BEAT-9999"], "action_claim_ids": ["CLAIM-999"]}])
            report = validate_stage(root, 7)
            self.assertIn("scene SCENE-0001 unknown beat BEAT-9999", report.errors)
            self.assertIn("scene SCENE-0001 unknown action claim CLAIM-999", report.errors)

    def test_entity_appearance_map_is_bidirectional_and_needs_stable_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_jsonl(root, "06-screenplay/scenes.jsonl", [{"scene_id": "SCENE-0001", "entity_ids": ["CHAR-001"]}])
            write_json(root, "07-entity-assets/entity-registry.json", {"entities": [{"entity_id": "CHAR-001", "appears_in_scenes": []}]})
            report = validate_stage(root, 8)
            self.assertIn("entity registry requires approved DEC-008B", report.errors)
            self.assertIn("appearance map mismatch CHAR-001 SCENE-0001", report.errors)

    def test_shot_requires_approved_entity_timecode_and_digest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_json(root, "07-entity-assets/entity-registry.json", {"entities": []})
            write_json(root, "08-storyboard/shards/BOARD-001/manifest.json", {"shard_id": "BOARD-001", "arc_id": "ARC-001"})
            write_jsonl(root, "08-storyboard/shards/BOARD-001/shots.jsonl", [{"shot_id": "SHOT-000001", "scene_id": "SCENE-0001", "duration_seconds": 0, "entity_ids": ["CHAR-999"]}])
            report = validate_stage(root, 9)
            self.assertIn("shot SHOT-000001 unknown entity CHAR-999", report.errors)
            self.assertIn("shot SHOT-000001 invalid duration_seconds", report.errors)
            self.assertTrue(any("arc-master-digest.json" in error for error in report.errors))

    def test_storyboard_timecodes_and_digest_rows_are_checked(self):
        fixture = Path(__file__).parents[1] / "pressure" / "stage-09-green-fixture" / "adaptation-package"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "package"
            shutil.copytree(fixture, root)
            continuity_path = root / "08-storyboard/shards/STORYBOARD-SHARD-001/shot-continuity.json"
            continuity = json.loads(continuity_path.read_text(encoding="utf-8"))
            continuity["timecodes"][0]["end_seconds"] = 99
            continuity_path.write_text(json.dumps(continuity), encoding="utf-8")
            report = validate_stage(root, 9)
            self.assertIn("storyboard timecode mismatch SHOT-000001", report.errors)

    def test_storyboard_green_fixture_uses_structured_continuity_not_narrative_end_state(self):
        fixture = Path(__file__).parents[1] / "pressure" / "stage-09-green-fixture" / "adaptation-package"
        report = validate_stage(fixture, 9)
        self.assertFalse(any(error.startswith("storyboard continuity mismatch") for error in report.errors))

    def test_storyboard_requires_declared_prompt_and_exact_reverse_appearances(self):
        fixture = Path(__file__).parents[1] / "pressure" / "stage-09-green-fixture" / "adaptation-package"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "package"
            shutil.copytree(fixture, root)
            board = root / "08-storyboard/shards/STORYBOARD-SHARD-001"
            (board / "shot-prompts.jsonl").unlink()
            appearance_path = board / "entity-shot-appearance.json"
            appearance = json.loads(appearance_path.read_text(encoding="utf-8"))
            appearance["by_entity"]["CHAR-001"].append("SHOT-999999")
            appearance_path.write_text(json.dumps(appearance), encoding="utf-8")
            report = validate_stage(root, 9)
            self.assertIn("missing required 08-storyboard/shards/STORYBOARD-SHARD-001/shot-prompts.jsonl", report.errors)
            self.assertIn("storyboard entity appearance reverse mismatch ARC-001", report.errors)

    def test_storyboard_requires_exact_handoff_count_and_typed_references(self):
        fixture = Path(__file__).parents[1] / "pressure" / "stage-09-green-fixture" / "adaptation-package"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "package"
            shutil.copytree(fixture, root)
            board = root / "08-storyboard/shards/STORYBOARD-SHARD-001"
            continuity_path = board / "shot-continuity.json"
            continuity = json.loads(continuity_path.read_text(encoding="utf-8"))
            continuity["handoffs"] = []
            continuity_path.write_text(json.dumps(continuity), encoding="utf-8")
            derived_path = board / "shot-derived.jsonl"
            rows = [json.loads(line) for line in derived_path.read_text(encoding="utf-8").splitlines()]
            rows[0]["claim_ids"] = "ACTION-CLAIM-0001"
            derived_path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            report = validate_stage(root, 9)
            self.assertIn("storyboard continuity handoff coverage mismatch ARC-001", report.errors)
            self.assertIn("shot SHOT-000001 claim_ids must be a list", report.errors)

    def test_release_requires_exact_shot_coverage_and_frozen_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            write_json(root, "09-release/master-shot-index.json", {"shot_ids": ["SHOT-000001", "SHOT-000002"], "source_shot_hash": "wrong"})
            write_json(root, "09-release/release-slices.json", {"slices": [{"clip_id": "CLIP-001", "shot_ids": ["SHOT-000001"]}]})
            report = validate_stage(root, 10)
            self.assertIn("missing SHOT-000002", report.errors)
            self.assertIn("release master frozen identity missing", report.errors)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            make_stage_two(root)
            command = [sys.executable, str(SCRIPT_DIR / "validate_stage.py"), "--root", str(root), "--stage", "2"]
            self.assertEqual(0, subprocess.run(command, capture_output=True, text=True).returncode)
            (root / "source-index.json").write_text("{bad", encoding="utf-8")
            self.assertEqual(1, subprocess.run(command, capture_output=True, text=True).returncode)
            self.assertEqual(2, subprocess.run([sys.executable, str(SCRIPT_DIR / "validate_stage.py")], capture_output=True, text=True).returncode)


if __name__ == "__main__":
    unittest.main()
