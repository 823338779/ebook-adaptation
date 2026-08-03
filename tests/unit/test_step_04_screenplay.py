import json
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_screenplay_fixture, write_json, write_jsonl


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


class StepFourScreenplayTests(unittest.TestCase):
    def test_screenplay_stops_at_review_without_entity_or_camera_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            report = validate_step(root, 4)
            self.assertFalse(report.errors, report.errors)
            claims = load_jsonl(root / "04-screenplay/data/semantic-action-claims.jsonl")
            forbidden = {"entity_id", "shot_size", "camera", "framing", "prompt", "duration"}
            self.assertTrue(all(not forbidden.intersection(row) for row in claims))

    def test_rejects_invented_direct_dialogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            path = root / "04-screenplay/data/dialogue-blocks.jsonl"
            rows = load_jsonl(path)
            rows[0]["text"] = "这是原文没有说过的话。"
            write_jsonl(path, rows)
            self.assertTrue(any("direct dialogue span mismatch" in error for error in validate_step(root, 4).errors))

    def test_rejects_narration_mislabeled_as_direct_dialogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            path = root / "04-screenplay/data/dialogue-blocks.jsonl"
            rows = load_jsonl(path)
            rows[0]["block_type"] = "narration"
            write_jsonl(path, rows)
            self.assertTrue(any("narration cannot use source_direct dialogue" in error for error in validate_step(root, 4).errors))

    def test_rejects_unknown_beat(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            path = root / "04-screenplay/data/scene-index.json"
            index = load_json(path)
            index["scenes"][0]["beat_ids"] = ["BEAT-9999"]
            write_json(path, index)
            self.assertIn("scene references unknown beat SCENE-0001", validate_step(root, 4).errors)

    def test_rejects_compound_action_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            path = root / "04-screenplay/data/semantic-action-claims.jsonl"
            rows = load_jsonl(path)
            rows[0]["action_count"] = 2
            write_jsonl(path, rows)
            self.assertIn("semantic claim requires one main action CLAIM-000001", validate_step(root, 4).errors)

    def test_rejects_broken_scene_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            path = root / "04-screenplay/data/scene-continuity.jsonl"
            rows = load_jsonl(path)
            rows[1]["start_state"]["location"] = "unrelated-place"
            write_jsonl(path, rows)
            self.assertIn("scene handoff mismatch SCENE-0001 -> SCENE-0002", validate_step(root, 4).errors)

    def test_rejects_missing_review_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_screenplay_fixture(root)
            path = root / "04-screenplay/data/screenplay-review.json"
            review = load_json(path)
            review["review_markdown"].pop("sha256")
            write_json(path, review)
            self.assertIn("screenplay review markdown hash mismatch", validate_step(root, 4).errors)


if __name__ == "__main__":
    unittest.main()
