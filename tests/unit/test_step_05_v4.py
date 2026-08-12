from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "ebook-adaptation" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from validate_step import validate_step  # noqa: E402
from tests.helpers.v4_fixtures import (  # noqa: E402
    build_v4_step_five_fixture,
    read_json,
    sha256_file,
    write_json,
    write_png,
)


class StepFiveV4Tests(unittest.TestCase):
    def test_accepts_real_noncanonical_screenplay_decision_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(
                root,
                approved=False,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            self.assertEqual([], validate_step(root, 5).errors)

    def test_rejects_forged_canonical_screenplay_decision_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(
                root,
                approved=False,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            index_path = root / "00-control/internal/indices/step-05.json"
            index = read_json(index_path)
            index["screenplay_approval"]["decision_id"] = "DEC-SCREENPLAY"
            write_json(index_path, index)
            self.assertIn(
                "step 5 screenplay approval identity mismatch",
                validate_step(root, 5).errors,
            )

    def test_rejects_multiple_screenplay_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(
                root,
                approved=False,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            state_path = root / "00-control/internal/workflow-state.json"
            state = read_json(state_path)
            original = next(
                item for item in state["pending_decisions"]
                if item.get("review_item") == "screenplay"
            )
            state["pending_decisions"].append({
                **original,
                "decision_id": "DEC-SCREENPLAY-REV2",
            })
            write_json(state_path, state)
            self.assertIn(
                "step 5 requires exactly one screenplay decision",
                validate_step(root, 5).errors,
            )

    def test_rejects_screenplay_decision_artifact_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(
                root,
                approved=False,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            state_path = root / "00-control/internal/workflow-state.json"
            state = read_json(state_path)
            decision = next(
                item for item in state["pending_decisions"]
                if item.get("review_item") == "screenplay"
            )
            decision["artifact"]["sha256"] = "0" * 64
            write_json(state_path, state)
            self.assertIn(
                "step 5 screenplay decision artifact mismatch",
                validate_step(root, 5).errors,
            )

    def test_rejects_screenplay_decision_artifact_path_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(
                root,
                approved=False,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            state_path = root / "00-control/internal/workflow-state.json"
            state = read_json(state_path)
            decision = next(
                item for item in state["pending_decisions"]
                if item.get("review_item") == "screenplay"
            )
            decision["artifact"]["path"] = "reviews/forged-screenplay-review.md"
            write_json(state_path, state)
            self.assertIn(
                "step 5 screenplay decision artifact mismatch",
                validate_step(root, 5).errors,
            )

    def test_rejects_approved_artifact_with_wrong_decision_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(
                root,
                approved=False,
                screenplay_decision_id="DEC-SCREENPLAY-REV1",
            )
            state_path = root / "00-control/internal/workflow-state.json"
            state = read_json(state_path)
            screenplay_artifact = next(
                item for item in state["approved_artifacts"]
                if item.get("path") == "reviews/screenplay-review.md"
            )
            screenplay_artifact["decision_id"] = "DEC-SCREENPLAY"
            write_json(state_path, state)
            self.assertIn(
                "screenplay approved artifact mismatch",
                validate_step(root, 5).errors,
            )

    def test_entity_descriptions_are_authoritative_in_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=True)
            self.assertEqual([], validate_step(root, 5).errors)

    def test_rejects_registry_description_not_present_in_entity_bible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=True)
            registry_path = root / "00-control/internal/entity-registry/entities.json"
            registry = read_json(registry_path)
            registry["entities"][0]["description"] = "不应存在于机器注册表的隐藏描述"
            write_json(registry_path, registry)
            self.assertIn("registry contains semantic description", validate_step(root, 5).errors)

    def test_rejects_chapter_appearance_missing_from_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=True)
            bible = root / "05-entity-bible/entity-bible.md"
            bible.write_text(
                bible.read_text(encoding="utf-8").replace("SCENE-0001", "SCENE-REMOVED"),
                encoding="utf-8",
            )
            self.assertIn("entity appearance missing from Markdown", validate_step(root, 5).errors)

    def test_pending_phase_has_no_stable_ids_or_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=False)
            self.assertEqual([], validate_step(root, 5).errors)
            self.assertFalse((root / "00-control/internal/entity-registry/entities.json").exists())

    def test_rejects_visual_card_without_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=False)
            bible = root / "05-entity-bible/entity-bible.md"
            bible.write_text(
                bible.read_text(encoding="utf-8").replace("- 参考图提示词：", "- 缺少提示词：", 1),
                encoding="utf-8",
            )
            errors = validate_step(root, 5).errors
            self.assertTrue(any("entity visual card incomplete" in error for error in errors))

    def test_rejects_missing_character_reference_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=False)
            index_path = root / "00-control/internal/indices/step-05.json"
            index = read_json(index_path)
            index["reference_images"] = [
                item for item in index["reference_images"] if item["role"] != "character_sheet"
            ]
            write_json(index_path, index)
            errors = validate_step(root, 5).errors
            self.assertTrue(any("reference image roles missing PROV-CHAR-001" in error for error in errors))

    def test_rejects_reference_image_that_is_not_720p(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=False)
            index_path = root / "00-control/internal/indices/step-05.json"
            index = read_json(index_path)
            record = index["reference_images"][0]
            image = write_png(root / record["path"], 640, 360)
            record.update({"sha256": sha256_file(image), "width": 640, "height": 360})
            write_json(index_path, index)
            manifest_path = root / "00-control/internal/package-manifest.json"
            manifest = read_json(manifest_path)
            for item in manifest["step_outputs"]["step_05"]:
                if item["path"] == record["path"]:
                    item["sha256"] = record["sha256"]
            write_json(manifest_path, manifest)
            errors = validate_step(root, 5).errors
            self.assertTrue(any("reference image must be 720P PNG" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
