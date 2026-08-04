import json
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_step import validate_step
from tests.helpers.v3_fixtures import build_v3_source_fixture, write_json, write_jsonl


class StepOneSourcePreparationTests(unittest.TestCase):
    def _configure_distinct_epub_identity(self, root: Path, live_aliases: bool = False) -> tuple[str, str]:
        build_v3_source_fixture(root)
        selected_source = root / "input/book.epub"
        selected_source.parent.mkdir(parents=True, exist_ok=True)
        selected_source.write_bytes(b"PK\x03\x04synthetic-epub-bytes")
        selected_hash = hashlib.sha256(selected_source.read_bytes()).hexdigest()

        config_path = root / "project-config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["source_scope"]["selected_source"]["value"] = {
            "source_id": "SRC-001",
            "path": str(selected_source),
            "format": "epub",
            "sha256": selected_hash,
        }
        write_json(config_path, config)

        index_path = root / "01-source-preparation/book-index.json"
        index = json.loads(index_path.read_text(encoding="utf-8"))
        cache_path = index["source_cache_path"]
        cache_hash = index["source_cache_sha256"]
        index["selected_source_path"] = str(selected_source)
        if live_aliases:
            index.pop("selected_source_sha256")
            index.pop("source_cache_path")
            index.pop("source_cache_sha256")
            index["selected_source_file_sha256"] = selected_hash
            index["cache_sha256"] = cache_hash
            index["source_path"] = cache_path
            index["source_sha256"] = cache_hash
        else:
            index["selected_source_sha256"] = selected_hash
            index["source_cache_sha256"] = cache_hash
        write_json(index_path, index)

        for manifest_path in (root / "01-source-preparation/chapters").glob("CH-*/manifest.json"):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if live_aliases:
                manifest.pop("source_cache_sha256")
                manifest["selected_source_path"] = str(selected_source)
                manifest["selected_source_file_sha256"] = selected_hash
                manifest["source_cache_path"] = cache_path
                manifest["selected_source_sha256"] = cache_hash
            else:
                manifest["selected_source_sha256"] = selected_hash
                manifest["source_cache_path"] = cache_path
                manifest["source_cache_sha256"] = cache_hash
            write_json(manifest_path, manifest)
        return selected_hash, cache_hash

    def test_epub_original_and_utf8_cache_use_distinct_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            selected_hash, cache_hash = self._configure_distinct_epub_identity(root)
            self.assertNotEqual(selected_hash, cache_hash)
            self.assertEqual([], validate_step(root, 1).errors)

    def test_accepts_live_step_one_aliases_with_distinct_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            selected_hash, cache_hash = self._configure_distinct_epub_identity(root, live_aliases=True)
            self.assertNotEqual(selected_hash, cache_hash)
            self.assertEqual([], validate_step(root, 1).errors)

    def test_rejects_original_source_identity_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._configure_distinct_epub_identity(root)
            config_path = root / "project-config.json"
            config = json.loads(config_path.read_text(encoding="utf-8"))
            config["source_scope"]["selected_source"]["value"]["sha256"] = "0" * 64
            write_json(config_path, config)
            self.assertIn("project selected source hash mismatch", validate_step(root, 1).errors)

    def test_step_one_requires_chapter_files_and_exact_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            report = validate_step(root, 1)
            self.assertFalse(report.errors, report.errors)
            index = json.loads(
                (root / "01-source-preparation/book-index.json").read_text(encoding="utf-8")
            )
            self.assertEqual(index["chapter_ids"], ["CH-0001", "CH-0002", "CH-0003"])
            self.assertEqual(
                sum(item["end_ordinal"] - item["start_ordinal"] for item in index["coverage"]),
                index["declared_end_ordinal"],
            )

    def test_rejects_overlapping_chapter_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            path = root / "01-source-preparation/book-index.json"
            index = json.loads(path.read_text(encoding="utf-8"))
            index["coverage"][1]["start_ordinal"] -= 1
            write_json(path, index)
            self.assertTrue(any("overlap" in error for error in validate_step(root, 1).errors))

    def test_rejects_gap_in_chapter_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            path = root / "01-source-preparation/book-index.json"
            index = json.loads(path.read_text(encoding="utf-8"))
            index["coverage"][1]["start_ordinal"] += 1
            write_json(path, index)
            self.assertTrue(any("gap" in error for error in validate_step(root, 1).errors))

    def test_rejects_missing_source_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            (root / "01-source-preparation/cache/book.md").unlink()
            self.assertIn("missing source cache", validate_step(root, 1).errors)

    def test_rejects_changed_source_cache_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            cache = root / "01-source-preparation/cache/book.md"
            cache.write_text(cache.read_text(encoding="utf-8") + "篡改", encoding="utf-8")
            self.assertIn("source cache hash mismatch", validate_step(root, 1).errors)

    def test_rejects_segment_split_inside_uninterrupted_dialogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            chapter = root / "01-source-preparation/chapters/CH-0001"
            structure = json.loads((chapter / "structure.json").read_text(encoding="utf-8"))
            start, end = structure["uninterrupted_ranges"][0].values()
            boundary = start + 1
            write_jsonl(
                chapter / "segments.jsonl",
                [
                    {
                        "segment_id": "SEG-00001",
                        "chapter_id": "CH-0001",
                        "start_ordinal": structure["start_ordinal"],
                        "end_ordinal": boundary,
                        "anchor": {
                            "source_path": "01-source-preparation/cache/book.md",
                            "start_ordinal": structure["start_ordinal"],
                            "end_ordinal": boundary,
                        },
                    },
                    {
                        "segment_id": "SEG-00002",
                        "chapter_id": "CH-0001",
                        "start_ordinal": boundary,
                        "end_ordinal": structure["end_ordinal"],
                        "anchor": {
                            "source_path": "01-source-preparation/cache/book.md",
                            "start_ordinal": boundary,
                            "end_ordinal": structure["end_ordinal"],
                        },
                    },
                ],
            )
            errors = validate_step(root, 1).errors
            self.assertTrue(any("unsafe split inside uninterrupted range" in error for error in errors))

    def test_rejects_failed_chapter_marked_globally_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v3_source_fixture(root)
            manifest_path = root / "01-source-preparation/chapters/CH-0002/manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["status"] = "failed"
            write_json(manifest_path, manifest)
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["steps"]["step_01"]["status"] = "completed"
            write_json(state_path, state)
            self.assertIn(
                "failed chapter cannot be marked globally complete CH-0002",
                validate_step(root, 1).errors,
            )


if __name__ == "__main__":
    unittest.main()
