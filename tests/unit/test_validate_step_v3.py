import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_control_fixture, build_v3_step_zero_fixture, write_json


class ValidateStepV3Tests(unittest.TestCase):
    def test_rejects_step_outside_zero_to_six(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = validate_step(Path(tmp), 7)
            self.assertIn("invalid step: 7", report.errors)

    def test_rejects_boolean_step_even_though_bool_is_an_integer_subclass(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = validate_step(Path(tmp), True)
            self.assertIn("invalid step: True", report.errors)

    def test_step_zero_requires_layout_three_and_all_control_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project-config.json").write_text(
                json.dumps({"layout_version": 3}),
                encoding="utf-8",
            )
            report = validate_step(root, 0)
            self.assertIn("missing workflow-state.json", report.errors)
            self.assertIn("missing package-manifest.json", report.errors)
            self.assertIn("missing project-brief.md", report.errors)

    def test_step_zero_accepts_a_complete_minimal_control_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_step_zero_fixture(root)
            report = validate_step(root, 0)
            self.assertEqual([], report.errors)
            self.assertTrue(
                {
                    "project-config.json",
                    "workflow-state.json",
                    "package-manifest.json",
                    "project-brief.md",
                }.issubset(set(report.artifacts))
            )

    def test_step_zero_rejects_missing_required_intake_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_step_zero_fixture(root)
            config_path = root / "project-config.json"
            config = json.loads(config_path.read_text(encoding="utf-8"))
            config["source_scope"]["adaptation_mode"]["status"] = "unconfirmed"
            config["source_scope"]["adaptation_mode"]["value"] = None
            write_json(config_path, config)
            self.assertIn("step 0 intake is not ready", validate_step(root, 0).errors)

    def test_step_zero_rejects_unsupported_answer_basis(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_step_zero_fixture(root)
            config_path = root / "project-config.json"
            config = json.loads(config_path.read_text(encoding="utf-8"))
            config["source_scope"]["adaptation_scope"]["basis"] = "assistant_guessed"
            write_json(config_path, config)
            self.assertIn(
                "unsupported answer basis source_scope.adaptation_scope",
                validate_step(root, 0).errors,
            )

    def test_step_zero_rejects_missing_decision_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_step_zero_fixture(root)
            (root / "00-control/decisions/DEC-V3-003.json").unlink()
            self.assertIn("missing decision record DEC-V3-003", validate_step(root, 0).errors)

    def test_step_zero_rejects_duplicate_decision_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_step_zero_fixture(root)
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["pending_decisions"].append(dict(state["pending_decisions"][0]))
            write_json(state_path, state)
            self.assertIn("duplicate decision_id DEC-V3-001", validate_step(root, 0).errors)

    def test_step_zero_rejects_duplicate_id_in_unindexed_decision_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_step_zero_fixture(root)
            original = json.loads(
                (root / "00-control/decisions/DEC-V3-001.json").read_text(encoding="utf-8")
            )
            write_json(root / "00-control/decisions/duplicate.json", original)
            self.assertIn("duplicate decision_id DEC-V3-001", validate_step(root, 0).errors)


if __name__ == "__main__":
    unittest.main()
