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
    write_json,
)


class StepFiveV4Tests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
