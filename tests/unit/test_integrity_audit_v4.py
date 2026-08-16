from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "ebook-adaptation" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from integrity_audit import expected_scope_inputs, expected_scope_outputs  # noqa: E402
from validate_step import validate_step  # noqa: E402
from tests.helpers.v4_fixtures import (  # noqa: E402
    build_v4_step_five_fixture,
    build_v4_step_six_fixture,
    build_v4_step_three_fixture,
    read_json,
    sha256_file,
    write_json,
    write_v4_integrity_audits,
)


class IntegrityAuditV4Tests(unittest.TestCase):
    def _audit_paths(self, root: Path, step: int = 4, scope: str = "CH-0001") -> tuple[Path, Path]:
        audit_root = root / f"00-control/internal/integrity-audits/STEP-{step:02d}"
        return audit_root / scope / "audit.json", audit_root / "index.json"

    def _refresh_scope_hash(self, audit_path: Path, index_path: Path, scope: str) -> None:
        index = read_json(index_path)
        for row in index["scopes"]:
            if row["scope_id"] == scope:
                row["sha256"] = sha256_file(audit_path)
        if scope == "AGGREGATE":
            index["aggregate"]["sha256"] = sha256_file(audit_path)
        write_json(index_path, index)

    def test_all_steps_have_passing_shard_and_aggregate_audits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            for step in range(1, 7):
                self.assertEqual([], validate_step(root, step).errors)

    def test_missing_shard_audit_blocks_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            audit_path, _ = self._audit_paths(root)
            audit_path.unlink()
            self.assertTrue(any("missing integrity audit STEP-04/CH-0001" in error for error in validate_step(root, 4).errors))

    def test_author_cannot_audit_own_shard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            audit_path, index_path = self._audit_paths(root)
            audit = read_json(audit_path)
            audit["auditor"]["agent_id"] = audit["author"]["agent_id"]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            self.assertTrue(any("requires independent auditor" in error for error in validate_step(root, 4).errors))

    def test_unresolved_finding_blocks_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            audit_path, index_path = self._audit_paths(root)
            audit = read_json(audit_path)
            audit["findings"] = [
                {
                    "finding_id": "AUDIT-FINDING-001",
                    "category": "missing",
                    "status": "open",
                    "evidence": "BEAT-0001 未进入候选场景。",
                    "resolution": "等待作者修订。",
                }
            ]
            audit["verdict"] = "revision_required"
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            errors = validate_step(root, 4).errors
            self.assertTrue(any("unresolved findings" in error for error in errors))
            self.assertTrue(any("verdict blocks publication" in error for error in errors))

    def test_missing_required_upstream_input_blocks_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            audit_path, index_path = self._audit_paths(root)
            audit = read_json(audit_path)
            audit["inputs"] = [
                item for item in audit["inputs"]
                if "03-foundation/" not in item["path"]
            ]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            self.assertTrue(any("required input missing" in error for error in validate_step(root, 4).errors))

    def test_step_three_requires_chapter_story_global_canon_and_freeze(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            index = read_json(root / "00-control/internal/indices/step-03.json")
            required = expected_scope_inputs(root, 3, index)["CH-0001"]
            self.assertIn(
                "01-source/chapters/CH-0001/chapter-source.md",
                {item["path"] for item in required},
            )
            canon = index["upstream"]["global_canon"]
            self.assertIn({"path": canon["path"], "sha256": canon["sha256"]}, required)
            self.assertIn(index["upstream"]["story_freeze"], required)
            self.assertEqual([], validate_step(root, 3).errors)

    def test_step_three_binds_only_existing_adjacent_stories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root, chapter_count=2)
            index = read_json(root / "00-control/internal/indices/step-03.json")
            required = expected_scope_inputs(root, 3, index)

            first_paths = {item["path"] for item in required["CH-0001"]}
            last_paths = {item["path"] for item in required["CH-0002"]}
            stories = {
                "02-story/chapters/CH-0001/chapter-story.md",
                "02-story/chapters/CH-0002/chapter-story.md",
            }
            self.assertTrue(stories <= first_paths)
            self.assertTrue(stories <= last_paths)
            self.assertIn("01-source/chapters/CH-0001/chapter-source.md", first_paths)
            self.assertIn("01-source/chapters/CH-0002/chapter-source.md", last_paths)
            self.assertFalse(any("CH-0000" in path or "CH-0003" in path for path in first_paths | last_paths))

    def test_step_three_audit_without_next_story_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root, chapter_count=2)
            audit_path, index_path = self._audit_paths(root, step=3)
            audit = read_json(audit_path)
            audit["inputs"] = [
                item for item in audit["inputs"]
                if item["path"] != "02-story/chapters/CH-0002/chapter-story.md"
            ]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            self.assertTrue(any(
                "required input missing STEP-03/CH-0001" in error
                for error in validate_step(root, 3).errors
            ))

    def test_step_four_binds_current_source_and_adjacent_foundations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root, chapter_count=2)
            index = {
                "chapter_ids": ["CH-0001", "CH-0002"],
                "chapters": [
                    {"chapter_id": chapter_id, "path": f"04-screenplay/chapters/{chapter_id}/chapter-screenplay.md", "sha256": "0" * 64}
                    for chapter_id in ("CH-0001", "CH-0002")
                ],
            }
            required = expected_scope_inputs(root, 4, index)
            first_paths = {item["path"] for item in required["CH-0001"]}
            last_paths = {item["path"] for item in required["CH-0002"]}
            foundations = {
                "03-foundation/chapters/CH-0001/chapter-foundation.md",
                "03-foundation/chapters/CH-0002/chapter-foundation.md",
            }
            self.assertTrue(foundations <= first_paths)
            self.assertTrue(foundations <= last_paths)
            self.assertIn("01-source/chapters/CH-0001/chapter-source.md", first_paths)
            self.assertIn("01-source/chapters/CH-0002/chapter-source.md", last_paths)

    def test_step_four_audit_without_current_chapter_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            audit_path, index_path = self._audit_paths(root, step=4)
            audit = read_json(audit_path)
            audit["inputs"] = [
                item for item in audit["inputs"]
                if item["path"] != "01-source/chapters/CH-0001/chapter-source.md"
            ]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            self.assertTrue(any(
                "required input missing STEP-04/CH-0001" in error
                for error in validate_step(root, 4).errors
            ))

    def test_step_six_binds_current_source_and_adjacent_screenplays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            internal = root / "00-control/internal/indices"
            source_index_path = internal / "step-01.json"
            source_index = read_json(source_index_path)
            source_index["chapter_ids"].append("CH-0002")
            source_index["coverage"].append({
                "chapter_id": "CH-0002",
                "chapter_path": "01-source/chapters/CH-0002/chapter-source.md",
                "chapter_sha256": "1" * 64,
            })
            write_json(source_index_path, source_index)
            screenplay_index_path = internal / "step-04.json"
            screenplay_index = read_json(screenplay_index_path)
            screenplay_index["chapter_ids"].append("CH-0002")
            screenplay_index["chapters"].append({
                "chapter_id": "CH-0002",
                "path": "04-screenplay/chapters/CH-0002/chapter-screenplay.md",
                "sha256": "2" * 64,
            })
            write_json(screenplay_index_path, screenplay_index)
            index = {
                "chapter_ids": ["CH-0001", "CH-0002"],
                "chapters": [
                    {"chapter_id": chapter_id, "storyboard_path": f"06-video-package/chapters/{chapter_id}/chapter-storyboard.md", "storyboard_sha256": "3" * 64, "shot_ids": []}
                    for chapter_id in ("CH-0001", "CH-0002")
                ],
            }
            required = expected_scope_inputs(root, 6, index)
            screenplays = {
                "04-screenplay/chapters/CH-0001/chapter-screenplay.md",
                "04-screenplay/chapters/CH-0002/chapter-screenplay.md",
            }
            self.assertTrue(screenplays <= {item["path"] for item in required["CH-0001"]})
            self.assertTrue(screenplays <= {item["path"] for item in required["CH-0002"]})
            self.assertIn(
                "01-source/chapters/CH-0002/chapter-source.md",
                {item["path"] for item in required["CH-0002"]},
            )

    def test_step_five_global_entity_scope_binds_every_chapter_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root, chapter_count=2)
            internal = root / "00-control/internal/indices"
            write_json(internal / "step-04.json", {
                "chapter_ids": ["CH-0001", "CH-0002"],
                "chapters": [
                    {"chapter_id": chapter_id, "path": f"04-screenplay/chapters/{chapter_id}/chapter-screenplay.md", "sha256": str(number) * 64}
                    for number, chapter_id in enumerate(("CH-0001", "CH-0002"), start=1)
                ],
            })
            index = {
                "entity_bible": {"path": "05-entity-bible/entity-bible.md", "sha256": "3" * 64},
                "reference_images": [
                    {"entity_ref": "CHAR-001", "path": "05-entity-bible/reference-images/CHAR-001/sheet.png", "sha256": "4" * 64}
                ],
            }
            paths = {
                item["path"]
                for item in expected_scope_inputs(root, 5, index)["CHAR-001"]
            }
            self.assertTrue({
                "01-source/chapters/CH-0001/chapter-source.md",
                "01-source/chapters/CH-0002/chapter-source.md",
            } <= paths)

    def test_step_five_audit_without_chapter_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=True)
            audit_path, index_path = self._audit_paths(root, step=5, scope="CHAR-001")
            audit = read_json(audit_path)
            audit["inputs"] = [
                item for item in audit["inputs"]
                if item["path"] != "01-source/chapters/CH-0001/chapter-source.md"
            ]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CHAR-001")
            self.assertTrue(any(
                "required input missing STEP-05/CHAR-001" in error
                for error in validate_step(root, 5).errors
            ))

    def test_step_three_audit_without_global_canon_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            audit_path, index_path = self._audit_paths(root, step=3)
            audit = read_json(audit_path)
            audit["inputs"] = [
                item for item in audit["inputs"]
                if item["path"] != "02-story/global-story-canon.md"
            ]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            self.assertTrue(any("required input missing STEP-03/CH-0001" in error for error in validate_step(root, 3).errors))

    def test_global_and_adjacent_upstream_input_matrix_is_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            internal = root / "00-control/internal/indices"

            def paths(step: int, scope: str) -> set[str]:
                index = read_json(internal / f"step-{step:02d}.json")
                return {
                    item["path"]
                    for item in expected_scope_inputs(root, step, index)[scope]
                }

            self.assertIn("00-control/internal/indices/step-01.json", paths(1, "CH-0001"))
            self.assertIn("00-control/internal/integrity-audits/STEP-01/settings-input.json", paths(1, "CH-0001"))
            self.assertIn("01-source/chapters/CH-0001/chapter-source.md", paths(2, "CH-0001"))
            self.assertIn("01-source/chapters/CH-0001/chapter-source.md", paths(3, "CH-0001"))
            self.assertIn("02-story/global-story-canon.md", paths(3, "CH-0001"))
            self.assertIn("01-source/chapters/CH-0001/chapter-source.md", paths(4, "CH-0001"))
            self.assertIn("03-foundation/chapters/CH-0001/chapter-foundation.md", paths(4, "CH-0001"))
            self.assertIn("00-control/internal/integrity-audits/STEP-04/settings-input.json", paths(4, "CH-0001"))
            for entity_ref in ("CHAR-001", "LOC-001", "PROP-001"):
                self.assertIn("01-source/chapters/CH-0001/chapter-source.md", paths(5, entity_ref))
                self.assertIn("04-screenplay/chapters/CH-0001/chapter-screenplay.md", paths(5, entity_ref))
                self.assertIn("00-control/internal/integrity-audits/STEP-05/settings-input.json", paths(5, entity_ref))
            step_six_paths = paths(6, "CH-0001")
            self.assertIn("01-source/chapters/CH-0001/chapter-source.md", step_six_paths)
            self.assertIn("05-entity-bible/entity-bible.md", step_six_paths)
            self.assertIn("00-control/internal/entity-registry/entities.json", step_six_paths)
            self.assertIn("00-control/internal/integrity-audits/STEP-06/settings-input.json", step_six_paths)
            self.assertTrue(any(path.startswith("05-entity-bible/reference-images/") for path in step_six_paths))

    def test_relevant_settings_changes_invalidate_step_projections(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            config_path = root / "00-control/internal/project-config.json"
            config = read_json(config_path)
            config["creative_brief"] = {"language": "en"}
            write_json(config_path, config)
            self.assertTrue(any("settings projection STEP-04" in error for error in validate_step(root, 4).errors))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            config_path = root / "00-control/internal/project-config.json"
            config = read_json(config_path)
            config["visual_brief"]["art_style"] = "水彩"
            write_json(config_path, config)
            self.assertTrue(any("settings projection STEP-05" in error for error in validate_step(root, 5).errors))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            config_path = root / "00-control/internal/project-config.json"
            config = read_json(config_path)
            config["creative_brief"] = {"language": "en"}
            write_json(config_path, config)
            write_v4_integrity_audits(root, 4)
            errors = validate_step(root, 5).errors
            self.assertFalse(any("settings projection STEP-04" in error for error in errors))
            self.assertTrue(any("settings projection STEP-05" in error for error in errors))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            config_path = root / "00-control/internal/project-config.json"
            config = read_json(config_path)
            config["visual_brief"]["resolution"] = "720x1280"
            write_json(config_path, config)
            self.assertTrue(any("settings projection STEP-06" in error for error in validate_step(root, 6).errors))

    def test_unrelated_config_change_does_not_invalidate_step_six_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            config_path = root / "00-control/internal/project-config.json"
            config = read_json(config_path)
            config["diagnostic_note"] = "does not affect any worker input"
            write_json(config_path, config)
            self.assertEqual([], validate_step(root, 6).errors)

    def test_resolved_finding_requires_nonempty_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            audit_path, index_path = self._audit_paths(root)
            audit = read_json(audit_path)
            audit["findings"] = [
                {
                    "finding_id": "AUDIT-FINDING-002",
                    "category": "missing",
                    "status": "resolved",
                    "evidence": "曾缺少 BEAT-0001。",
                    "resolution": "",
                }
            ]
            write_json(audit_path, audit)
            self._refresh_scope_hash(audit_path, index_path, "CH-0001")
            self.assertTrue(any("finding invalid" in error for error in validate_step(root, 4).errors))

    def test_stale_candidate_hash_invalidates_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            screenplay = root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md"
            screenplay.write_text(screenplay.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            errors = validate_step(root, 4).errors
            self.assertTrue(any("stale file binding" in error for error in errors))

    def test_missing_registered_scope_blocks_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            _, index_path = self._audit_paths(root)
            index = read_json(index_path)
            index["scopes"] = []
            write_json(index_path, index)
            self.assertTrue(any("shard coverage mismatch" in error for error in validate_step(root, 4).errors))

    def test_stale_aggregate_audit_blocks_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            aggregate, _ = self._audit_paths(root, scope="AGGREGATE")
            aggregate.write_text(aggregate.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            self.assertTrue(any("stale aggregate" in error for error in validate_step(root, 4).errors))

    def test_aggregate_actors_must_be_independent_from_shard_actors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            shard_path, _ = self._audit_paths(root)
            aggregate_path, index_path = self._audit_paths(root, scope="AGGREGATE")
            shard = read_json(shard_path)
            aggregate = read_json(aggregate_path)
            aggregate["auditor"]["agent_id"] = shard["auditor"]["agent_id"]
            write_json(aggregate_path, aggregate)
            self._refresh_scope_hash(aggregate_path, index_path, "AGGREGATE")
            self.assertTrue(any("aggregate integrity audit requires independent actors" in error for error in validate_step(root, 4).errors))

    def test_revised_migration_style_entity_bible_still_has_entity_scopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_five_fixture(root, approved=False)
            index_path = root / "00-control/internal/indices/step-05.json"
            index = read_json(index_path)
            index["reference_images"] = []
            scopes = expected_scope_outputs(5, index, root)
            self.assertEqual(
                {"PROV-CHAR-001", "PROV-LOC-001", "PROV-PROP-001"},
                set(scopes),
            )

    def test_downstream_step_rechecks_upstream_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            upstream_audit, _ = self._audit_paths(root, step=2)
            upstream_audit.write_text(upstream_audit.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            self.assertTrue(any("registry hash mismatch STEP-02" in error for error in validate_step(root, 6).errors))


if __name__ == "__main__":
    unittest.main()
