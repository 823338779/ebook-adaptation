import importlib
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import layout_version
import workflow_state
from tests.helpers.v4_fixtures import write_json


class LayoutV4Tests(unittest.TestCase):
    def test_detects_v4_only_from_internal_machine_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            internal = root / "00-control" / "internal"
            write_json(internal / "package-manifest.json", {"layout_version": 4})

            try:
                actual = layout_version.detect_layout_version(root)
            except Exception as exc:  # pragma: no cover - RED diagnostic
                self.fail(f"layout-v4 detection raised {type(exc).__name__}: {exc}")

            self.assertEqual(4, actual)

    def test_v3_is_read_only_and_v4_is_writable(self):
        self.assertTrue(
            hasattr(layout_version, "assert_v4_writable"),
            "assert_v4_writable is missing",
        )
        assert_v4_writable = layout_version.assert_v4_writable

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            write_json(v3 / "package-manifest.json", {"layout_version": 3})
            with self.assertRaisesRegex(ValueError, "layout v3 is read-only"):
                assert_v4_writable(v3)

            v4 = base / "v4"
            write_json(
                v4 / "00-control/internal/package-manifest.json",
                {"layout_version": 4},
            )
            assert_v4_writable(v4)

    def test_reports_machine_files_outside_internal_root(self):
        spec = importlib.util.find_spec("v4_layout")
        self.assertIsNotNone(spec, "v4_layout module is missing")
        v4_layout = importlib.import_module("v4_layout")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(root / "03-foundation" / "beats.json", {})
            write_json(root / "00-control/internal/package-manifest.json", {})

            self.assertEqual(
                ["03-foundation/beats.json"],
                v4_layout.machine_file_violations(root),
            )

    def test_workflow_state_uses_internal_path_for_v4(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            internal = root / "00-control" / "internal"
            write_json(internal / "package-manifest.json", {"layout_version": 4})
            write_json(
                internal / "workflow-state.json",
                {"project_id": "BOOK-V4-001", "layout_version": 4},
            )

            try:
                state = workflow_state.load_state(root)
            except Exception as exc:  # pragma: no cover - RED diagnostic
                self.fail(f"layout-v4 state load raised {type(exc).__name__}: {exc}")

            self.assertEqual("BOOK-V4-001", state["project_id"])
            state["current_step"] = 1
            workflow_state.save_state(root, state)
            persisted = importlib.import_module("json").loads(
                (internal / "workflow-state.json").read_text(encoding="utf-8")
            )
            self.assertEqual(1, persisted["current_step"])


if __name__ == "__main__":
    unittest.main()
