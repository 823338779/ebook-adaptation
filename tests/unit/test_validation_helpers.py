import hashlib
import tempfile
import unittest
from pathlib import Path

from tests.helpers.v3_fixtures import write_jsonl

import sys

SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validation import ValidationReport, load_json, load_jsonl, sha256_file, within_root


class ValidationHelperTests(unittest.TestCase):
    def test_malformed_json_is_reported_without_raising(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text("{", encoding="utf-8")
            report = ValidationReport()
            self.assertIsNone(load_json(path, report))
            self.assertIn("invalid JSON broken.json", report.errors[0])

    def test_jsonl_requires_each_nonblank_line_to_be_a_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.jsonl"
            write_jsonl(path, [{"id": 1}])
            path.write_text(path.read_text(encoding="utf-8") + "[]\n", encoding="utf-8")
            report = ValidationReport()
            self.assertEqual([{"id": 1}], load_jsonl(path, report))
            self.assertIn("rows.jsonl line 2 must be an object", report.errors)

    def test_hash_and_root_boundary_use_real_file_and_resolved_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "package"
            root.mkdir()
            path = root / "value.txt"
            path.write_bytes(b"abc")
            self.assertEqual(hashlib.sha256(b"abc").hexdigest(), sha256_file(path))
            self.assertTrue(within_root(root, path))
            self.assertFalse(within_root(root, root.parent / "package-shadow" / "value.txt"))


if __name__ == "__main__":
    unittest.main()
