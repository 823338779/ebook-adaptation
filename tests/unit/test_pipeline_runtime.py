import importlib
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from tests.helpers.v4_fixtures import (
    build_v4_control_fixture,
    read_json,
    sha256_file,
    write_json,
    write_markdown,
    write_png,
)


def load_pipeline_runtime(test_case: unittest.TestCase):
    spec = importlib.util.find_spec("pipeline_runtime")
    test_case.assertIsNotNone(spec, "pipeline_runtime module is missing")
    return importlib.import_module("pipeline_runtime")


class PipelineRuntimeTests(unittest.TestCase):
    def test_begin_step_persists_a_package_local_active_run(self):
        runtime = load_pipeline_runtime(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)

            run_dir = runtime.begin_step(root, 1, "RUN-20260804-001")

            self.assertEqual(
                root / "00-control/internal/workspace/RUN-20260804-001/STEP-01",
                run_dir,
            )
            self.assertEqual(1, runtime.load_active_run(root)["step"])
            self.assertTrue((run_dir / "input-manifest.json").is_file())
            self.assertTrue((run_dir / "drafts").is_dir())
            self.assertTrue((run_dir / "intermediate").is_dir())

    def test_step_inputs_are_only_the_immediate_predecessor_outputs(self):
        runtime = load_pipeline_runtime(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            chapter = write_markdown(
                root / "01-source/chapters/CH-0001/chapter-source.md",
                "# CH-0001\n",
            )
            manifest_path = root / "00-control/internal/package-manifest.json"
            manifest = read_json(manifest_path)
            manifest["step_outputs"] = {
                "step_00": [
                    {
                        "step": 0,
                        "path": "project-brief.md",
                        "sha256": sha256_file(root / "project-brief.md"),
                    }
                ],
                "step_01": [
                    {
                        "step": 1,
                        "path": chapter.relative_to(root).as_posix(),
                        "sha256": sha256_file(chapter),
                    }
                ],
            }
            write_json(manifest_path, manifest)

            inputs = runtime.build_step_inputs(root, 2)

            self.assertEqual({1}, {item["step"] for item in inputs})
            self.assertEqual(
                ["01-source/chapters/CH-0001/chapter-source.md"],
                [item["path"] for item in inputs],
            )

    def test_downstream_run_reloads_chapter_source_as_read_only_evidence(self):
        runtime = load_pipeline_runtime(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            source = write_markdown(
                root / "01-source/chapters/CH-0001/chapter-source.md",
                "# CH-0001 原文\n\n完整章节正文。\n",
            )
            foundation = write_markdown(
                root / "03-foundation/chapters/CH-0001/chapter-foundation.md",
                "# CH-0001 底稿\n",
            )
            manifest_path = root / "00-control/internal/package-manifest.json"
            manifest = read_json(manifest_path)
            manifest["step_outputs"].update(
                {
                    "step_01": [
                        {
                            "step": 1,
                            "path": source.relative_to(root).as_posix(),
                            "sha256": sha256_file(source),
                        }
                    ],
                    "step_03": [
                        {
                            "step": 3,
                            "path": foundation.relative_to(root).as_posix(),
                            "sha256": sha256_file(foundation),
                        }
                    ],
                }
            )
            write_json(manifest_path, manifest)

            run_dir = runtime.begin_step(root, 4, "RUN-SOURCE-REREAD-001")
            assignment = read_json(run_dir / "input-manifest.json")

            self.assertEqual([foundation.relative_to(root).as_posix()], [row["path"] for row in assignment["inputs"]])
            self.assertEqual([source.relative_to(root).as_posix()], [row["path"] for row in assignment["source_evidence"]])

    def test_publish_rejects_json_and_candidates_outside_run_directory(self):
        runtime = load_pipeline_runtime(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            run_dir = runtime.begin_step(root, 1, "RUN-20260804-002")
            candidate = write_markdown(run_dir / "drafts/leak.json", "{}")

            with self.assertRaisesRegex(
                ValueError,
                "public outputs must be Markdown or TXT",
            ):
                runtime.publish_markdown_outputs(
                    root,
                    1,
                    run_dir,
                    {"01-source/leak.json": candidate},
                )

            outside = write_markdown(root / "outside.md", "# outside\n")
            with self.assertRaisesRegex(ValueError, "candidate outside active run"):
                runtime.publish_markdown_outputs(
                    root,
                    1,
                    run_dir,
                    {"01-source/outside.md": outside},
                )

    def test_publish_uses_a_sibling_temporary_file_and_leaves_no_staging_file(self):
        runtime = load_pipeline_runtime(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            run_dir = runtime.begin_step(root, 1, "RUN-20260804-003")
            candidate = write_markdown(run_dir / "drafts/chapter.md", "# chapter\n")

            published = runtime.publish_markdown_outputs(
                root,
                1,
                run_dir,
                {"01-source/chapters/CH-0001/chapter-source.md": candidate},
            )

            destination = root / "01-source/chapters/CH-0001/chapter-source.md"
            self.assertEqual("# chapter\n", destination.read_text(encoding="utf-8"))
            self.assertEqual(destination.relative_to(root).as_posix(), published[0]["path"])
            self.assertEqual([], list(destination.parent.glob("*.publishing")))

    def test_only_step_five_can_publish_reference_png(self):
        runtime = load_pipeline_runtime(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            run_dir = root / "00-control/internal/workspace/RUN-REF/STEP-05"
            candidate = write_png(run_dir / "drafts/turnaround.png")

            published = runtime.publish_markdown_outputs(
                root,
                5,
                run_dir,
                {"05-entity-bible/reference-images/PROV-CHAR-001/turnaround.png": candidate},
            )
            self.assertEqual(1, len(published))

            other_run = root / "00-control/internal/workspace/RUN-REF-2/STEP-01"
            other_candidate = write_png(other_run / "drafts/not-allowed.png")
            with self.assertRaisesRegex(ValueError, "Markdown or TXT"):
                runtime.publish_markdown_outputs(
                    root,
                    1,
                    other_run,
                    {"01-source/not-allowed.png": other_candidate},
                )

    def test_next_action_stops_only_for_review_or_blocker(self):
        runtime = load_pipeline_runtime(self)
        state = {
            "current_step": 2,
            "steps": {"step_02": {"status": "needs_review"}},
        }
        self.assertEqual("await_review", runtime.next_action(state)["action"])

        state["steps"]["step_02"]["status"] = "approved"
        self.assertEqual(
            {"action": "run_step", "step": 3},
            runtime.next_action(state),
        )

        state = {
            "current_step": 3,
            "steps": {"step_03": {"status": "completed"}},
        }
        self.assertEqual(
            {"action": "run_step", "step": 4},
            runtime.next_action(state),
        )


if __name__ == "__main__":
    unittest.main()
