import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_control_fixture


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
            build_v3_control_fixture(root)
            report = validate_step(root, 0)
            self.assertEqual([], report.errors)
            self.assertEqual(
                {
                    "project-config.json",
                    "workflow-state.json",
                    "package-manifest.json",
                    "project-brief.md",
                },
                set(report.artifacts),
            )


if __name__ == "__main__":
    unittest.main()
