import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from layout_version import assert_v3_writable, detect_layout_version
from tests.helpers.v2_fixtures import build_v2_fixture


class LayoutVersionTests(unittest.TestCase):
    def test_new_controller_refuses_to_write_layout_v2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v2_fixture(root)
            before = {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}
            with self.assertRaisesRegex(ValueError, "layout v2 is read-only"):
                assert_v3_writable(root)
            after = {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}
            self.assertEqual(before, after)

    def test_v3_is_writable_and_legacy_one_is_v2_audit_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v3.mkdir()
            (v3 / "project-config.json").write_text(json.dumps({"layout_version": 3}), encoding="utf-8")
            self.assertEqual(detect_layout_version(v3), 3)
            assert_v3_writable(v3)
            legacy = base / "legacy"
            legacy.mkdir()
            (legacy / "project-config.json").write_text(json.dumps({"layout_version": "1-legacy"}), encoding="utf-8")
            self.assertEqual(detect_layout_version(legacy), 2)

    def test_rejects_missing_and_conflicting_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "layout version missing"):
                detect_layout_version(root)
            (root / "project-config.json").write_text(json.dumps({"layout_version": 2}), encoding="utf-8")
            (root / "package-manifest.json").write_text(json.dumps({"layout_version": 3}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "conflicting layout versions"):
                detect_layout_version(root)


if __name__ == "__main__":
    unittest.main()
