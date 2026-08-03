import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from migrate_v2_to_v3 import apply_migration, build_migration_plan
from tests.helpers.v2_fixtures import build_v2_fixture


class MigrateV2ToV3Tests(unittest.TestCase):
    def test_migration_plan_maps_all_old_stages_without_inheriting_partial_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "v2"
            build_v2_fixture(source)
            destination = base / "new-v3"
            plan = build_migration_plan(source, destination)
            self.assertEqual(plan["step_mapping"]["stage_03"], "step_02")
            self.assertEqual(plan["step_mapping"]["stage_04"], "step_02")
            self.assertEqual(plan["approval_actions"]["step_02"], "review_required")
            self.assertFalse(destination.exists())
            self.assertTrue(plan["source_files"])
            self.assertTrue(plan["source_anchors"])
            self.assertIn("CHAR-001", plan["stable_ids"])
            self.assertIn("DEC-003-001", plan["decision_ids"])
            self.assertTrue(all(row["old_path"] and row["new_path"] for row in plan["path_mapping"]))

    def test_rejects_identical_or_nested_destinations(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "v2"
            build_v2_fixture(source)
            for destination in (source, source / "nested", source.parent):
                with self.subTest(destination=destination), self.assertRaisesRegex(ValueError, "distinct and non-nested"):
                    build_migration_plan(source, destination)

    def test_apply_copies_evidence_preserves_hashes_and_leaves_source_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "v2"
            destination = base / "v3"
            build_v2_fixture(source)
            before = {path.relative_to(source).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in source.rglob("*") if path.is_file()}
            plan = apply_migration(source, destination)
            after = {path.relative_to(source).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in source.rglob("*") if path.is_file()}
            self.assertEqual(before, after)
            self.assertEqual(json.loads((destination / "project-config.json").read_text(encoding="utf-8"))["layout_version"], 3)
            self.assertTrue((destination / "migration-plan.json").is_file())
            source_map = json.loads((destination / "00-control/migration/v2-source-map.json").read_text(encoding="utf-8"))
            self.assertEqual(source_map["source_files"], plan["source_files"])
            for row in plan["source_files"]:
                copied = destination / "00-control/migration/evidence" / row["path"]
                self.assertEqual(hashlib.sha256(copied.read_bytes()).hexdigest(), row["sha256"])

    def test_cli_requires_apply_flag_before_creating_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "v2"
            destination = base / "v3"
            build_v2_fixture(source)
            script = SCRIPT_DIR / "migrate_v2_to_v3.py"
            result = subprocess.run(
                [sys.executable, "-B", str(script), str(source), str(destination)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(destination.exists())
            self.assertEqual(json.loads(result.stdout)["target_layout_version"], 3)


if __name__ == "__main__":
    unittest.main()
