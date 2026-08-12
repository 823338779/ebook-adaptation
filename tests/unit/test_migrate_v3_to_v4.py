from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "ebook-adaptation" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from migrate_v3_to_v4 import apply_migration, build_migration_plan  # noqa: E402
from validate_step import validate_step  # noqa: E402
from tests.helpers.v3_fixtures import (  # noqa: E402
    build_v3_adaptation_fixture,
    build_v3_entity_fixture,
    build_v3_screenplay_fixture,
    build_v3_story_fixture,
    build_v3_video_package_fixture,
)
from tests.helpers.v4_fixtures import read_json, sha256_file, write_json  # noqa: E402


def tree_hashes(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): sha256_file(path)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class MigrateV3ToV4Tests(unittest.TestCase):
    def test_plan_maps_split_semantics_into_chapter_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_adaptation_fixture(v3)
            plan = build_migration_plan(v3, v4)
            self.assertEqual(4, plan["destination_layout_version"])
            self.assertIn(
                "03-foundation/chapters/CH-0001/chapter-foundation.md",
                plan["public_outputs"],
            )
            self.assertFalse(v4.exists())

    def test_apply_never_changes_the_v3_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_story_fixture(v3)
            before = tree_hashes(v3)
            result = apply_migration(v3, v4)
            self.assertEqual(before, tree_hashes(v3))
            self.assertEqual(4, result["destination_layout_version"])
            self.assertTrue((v4 / "02-story/global-story-canon.md").is_file())
            self.assertTrue((v4 / "00-control/internal/migration/source-map.json").is_file())

    def test_unmappable_semantics_stop_without_partial_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_adaptation_fixture(v3)
            (v3 / "03-adaptation-design/data/source-to-beat-map.jsonl").unlink()
            with self.assertRaisesRegex(ValueError, "cannot losslessly aggregate"):
                apply_migration(v3, v4)
            self.assertFalse(v4.exists())

    def test_rejects_nested_or_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            v3 = Path(tmp) / "v3"
            build_v3_story_fixture(v3)
            with self.assertRaisesRegex(ValueError, "distinct and non-nested"):
                build_migration_plan(v3, v3 / "v4")
            existing = Path(tmp) / "existing"
            existing.mkdir()
            with self.assertRaisesRegex(ValueError, "destination already exists"):
                build_migration_plan(v3, existing)

    def test_migrates_screenplay_into_self_contained_chapter_documents(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_screenplay_fixture(v3)

            apply_migration(v3, v4)

            self.assertTrue((v4 / "04-screenplay/chapters/CH-0001/chapter-screenplay.md").is_file())
            self.assertTrue((v4 / "reviews/screenplay-review.md").is_file())

    def test_migrates_pending_and_approved_entity_bibles(self):
        for approved in (False, True):
            with self.subTest(approved=approved), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                v3 = base / "v3"
                v4 = base / "v4"
                build_v3_entity_fixture(v3, approved=approved)

                apply_migration(v3, v4)

                self.assertTrue((v4 / "05-entity-bible/entity-bible.md").is_file())
                registry = v4 / "00-control/internal/entity-registry/entities.json"
                self.assertEqual(approved, registry.is_file())

    def test_revised_migrated_entity_bible_loses_no_image_exemption(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_entity_fixture(v3, approved=False)
            apply_migration(v3, v4)

            bible = v4 / "05-entity-bible/entity-bible.md"
            bible.write_text(bible.read_text(encoding="utf-8") + "\n已修订。\n", encoding="utf-8")
            index_path = v4 / "00-control/internal/indices/step-05.json"
            index = read_json(index_path)
            index["entity_bible"]["sha256"] = sha256_file(bible)
            write_json(index_path, index)
            manifest_path = v4 / "00-control/internal/package-manifest.json"
            manifest = read_json(manifest_path)
            for row in manifest["step_outputs"]["step_05"]:
                if row["path"] == "05-entity-bible/entity-bible.md":
                    row["sha256"] = sha256_file(bible)
            write_json(manifest_path, manifest)

            self.assertIn(
                "step 5 reference_images must be a non-empty list",
                validate_step(v4, 5).errors,
            )

    def test_migrates_storyboards_and_standalone_video_nodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_video_package_fixture(v3)

            apply_migration(v3, v4)

            self.assertTrue((v4 / "06-video-package/chapters/CH-0001/chapter-storyboard.md").is_file())
            self.assertTrue((v4 / "06-video-package/nodes/NODE-000001/video-node-task.md").is_file())
            self.assertTrue((v4 / "00-control/internal/compiled-tasks/NODE-000001.json").is_file())
            self.assertFalse((v4 / "06-video-package/nodes/NODE-000001/compiled-task.json").exists())


if __name__ == "__main__":
    unittest.main()
