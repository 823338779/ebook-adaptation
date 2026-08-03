import sys
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).parents[2] / "skills" / "ebook-adaptation" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from validate_release import sha256_json, sha256_jsonl, validate_release, validate_release_package


class ReleaseCoverageTests(unittest.TestCase):
    def test_rejects_duplicate_or_missing_shots(self):
        errors = validate_release(
            ["SHOT-000001", "SHOT-000002"],
            [{"clip_id": "CLIP-001", "shot_ids": ["SHOT-000001", "SHOT-000001"]}],
        )
        self.assertIn("duplicate SHOT-000001", errors)
        self.assertIn("missing SHOT-000002", errors)

    def test_rejects_reordered_shots(self):
        errors = validate_release(
            ["SHOT-000001", "SHOT-000002"],
            [{"clip_id": "CLIP-001", "shot_ids": ["SHOT-000002", "SHOT-000001"]}],
        )
        self.assertIn("master order changed", errors)

    def test_rejects_unknown_and_noncontiguous_slice(self):
        errors = validate_release(
            ["SHOT-000001", "SHOT-000002", "SHOT-000003"],
            [
                {
                    "clip_id": "CLIP-001",
                    "shot_ids": ["SHOT-000001", "SHOT-000003", "SHOT-999999"],
                },
                {"clip_id": "CLIP-002", "shot_ids": ["SHOT-000002"]},
            ],
        )
        self.assertIn("unknown SHOT-999999", errors)
        self.assertIn("noncontiguous CLIP-001", errors)

    def test_accepts_unequal_contiguous_natural_slices(self):
        errors = validate_release(
            ["SHOT-000001", "SHOT-000002", "SHOT-000003"],
            [
                {"clip_id": "CLIP-001", "shot_ids": ["SHOT-000001"]},
                {"clip_id": "CLIP-002", "shot_ids": ["SHOT-000002", "SHOT-000003"]},
            ],
        )
        self.assertEqual([], errors)


class ReleasePackageTests(unittest.TestCase):
    fixture = Path(__file__).parents[1] / "pressure" / "stage-10-green-fixture" / "adaptation-package"

    def test_accepts_an_approved_master_with_two_soft_profiles(self):
        self.assertEqual([], validate_release_package(self.fixture))

    def test_rejects_duplicate_stage9_decision_id_before_trusting_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            decision = next(item for item in state["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001")
            state["pending_decisions"].append(json.loads(json.dumps(decision)))
            state_path.write_text(json.dumps(state), encoding="utf-8")
            errors = validate_release_package(root)
            self.assertTrue(errors)
            self.assertEqual("duplicate decision_id DEC-009-ARC-001", errors[0])

    def test_requires_each_storyboard_arc_to_be_approved(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["pending_decisions"][0]["status"] = "pending"
            state_path.write_text(json.dumps(state), encoding="utf-8")
            self.assertIn("storyboard arc ARC-001 requires approval", validate_release_package(root))

    def test_rejects_free_text_platform_boundary_exception(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            candidate_path = root / "09-release" / "natural-cut-candidates.json"
            candidates = json.loads(candidate_path.read_text(encoding="utf-8"))
            candidates["candidates"] = candidates["candidates"][1:]
            candidate_path.write_text(json.dumps(candidates), encoding="utf-8")
            slices_path = root / "09-release" / "release-slices.json"
            slices = json.loads(slices_path.read_text(encoding="utf-8"))
            slices["slices"][0]["boundary_exception"] = {
                "reason": "Need exact 3-second platform slot",
                "approved_by": "producer",
            }
            slices_path.write_text(json.dumps(slices), encoding="utf-8")
            self.assertIn("unsupported boundary exception CLIP-001", validate_release_package(root))

    def test_rejects_unknown_clip_and_unsupported_suggestion_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            slices_path = root / "09-release" / "release-slices.json"
            slices = json.loads(slices_path.read_text(encoding="utf-8"))
            slices["suggestions"][0]["clip_id"] = "CLIP-999"
            slices["suggestions"][0]["text"] = "The guide is secretly the watcher parent."
            slices_path.write_text(json.dumps(slices), encoding="utf-8")
            self.assertIn("suggestion evidence gate CLIP-999", validate_release_package(root))

    def test_duplicate_decision_is_first_error_after_coordinated_storyboard_rewrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            board = root / "08-storyboard" / "shards" / "STORYBOARD-SHARD-001"
            shots_path = board / "shots.jsonl"
            shots = [json.loads(line) for line in shots_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            shots[0]["visual"] = "watcher reveals an unsupported family secret"
            shots_path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in shots), encoding="utf-8")
            digest_path = board / "arc-master-digest.json"
            digest = json.loads(digest_path.read_text(encoding="utf-8"))
            digest["shots"][0]["authored_row_sha256"] = sha256_json(shots[0])
            payload = {key: digest[key] for key in ("arc_id", "arc_order", "predecessor_arc_id", "successor_arc_id", "ordered_shot_ids", "shots", "derived_rows_sha256", "prompt_rows_sha256")}
            digest["aggregate_sha256"] = sha256_json(payload)
            digest_path.write_text(json.dumps(digest, separators=(",", ":")) + "\n", encoding="utf-8")
            digest_hash = hashlib.sha256(digest_path.read_bytes()).hexdigest()
            for name in ("manifest.json", "storyboard-qc.json"):
                path = board / name
                data = json.loads(path.read_text(encoding="utf-8"))
                data["arc_master_digest"]["sha256"] = digest_hash
                path.write_text(json.dumps(data), encoding="utf-8")
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["stages"]["stage_09"]["approved_artifacts"][0]["sha256"] = digest_hash
            state["approved_artifacts"][0]["sha256"] = digest_hash
            shadow = json.loads(json.dumps(next(item for item in state["pending_decisions"] if item["decision_id"] == "DEC-009-ARC-001")))
            shadow["resolution"]["approved_artifacts"][0]["sha256"] = digest_hash
            state["pending_decisions"].append(shadow)
            state_path.write_text(json.dumps(state), encoding="utf-8")
            package_path = root / "package-manifest.json"
            package = json.loads(package_path.read_text(encoding="utf-8"))
            next(item for item in package["artifacts"] if item.get("stage") == 9)["sha256"] = digest_hash
            package_path.write_text(json.dumps(package), encoding="utf-8")
            master_path = root / "09-release" / "master-shot-index.json"
            master = json.loads(master_path.read_text(encoding="utf-8"))
            master["source_shot_hash"] = sha256_jsonl(shots)
            master["shots"][0]["content_sha256"] = sha256_json(shots[0])
            master["approved_arc_digests"][0].update({"sha256": digest_hash, "aggregate_sha256": digest["aggregate_sha256"]})
            master_path.write_text(json.dumps(master), encoding="utf-8")
            final_path = root / "09-release" / "final-qc.json"
            final_qc = json.loads(final_path.read_text(encoding="utf-8"))
            final_qc["master_shot_hash"] = sha256_jsonl(shots)
            final_path.write_text(json.dumps(final_qc), encoding="utf-8")
            errors = validate_release_package(root)
            self.assertTrue(errors)
            self.assertEqual("duplicate decision_id DEC-009-ARC-001", errors[0])

    def test_rejects_pending_and_approved_boundary_decision_shadow(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            pending = {"decision_id": "DEC-010-BND-001", "stage": 10, "status": "pending", "resolution": None}
            approved = {"decision_id": "DEC-010-BND-001", "stage": 10, "status": "approved", "resolution": {"outcome": "approved"}}
            state["pending_decisions"].extend([pending, approved])
            state_path.write_text(json.dumps(state), encoding="utf-8")
            self.assertEqual("duplicate decision_id DEC-010-BND-001", validate_release_package(root)[0])

    def test_rejects_duplicate_final_decision(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "adaptation-package"
            shutil.copytree(self.fixture, root)
            state_path = root / "workflow-state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            final = next(item for item in state["pending_decisions"] if item["decision_id"] == "DEC-010-001")
            state["pending_decisions"].append(json.loads(json.dumps(final)))
            state_path.write_text(json.dumps(state), encoding="utf-8")
            self.assertEqual("duplicate decision_id DEC-010-001", validate_release_package(root)[0])

    def test_rejects_missing_and_malformed_decision_ids(self):
        for record, expected in (
            ({"stage": 10, "status": "pending"}, "missing decision_id"),
            ({"decision_id": "BAD-DECISION", "stage": 10, "status": "pending"}, "malformed decision_id BAD-DECISION"),
            ({"decision_id": ["DEC-010-X"], "stage": 10, "status": "pending"}, "malformed decision_id guard"),
            ({"decision_id": {"value": "DEC-010-X"}, "stage": 10, "status": "pending"}, "malformed decision_id guard"),
            ("not-a-record", "malformed decision record"),
        ):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary) / "adaptation-package"
                shutil.copytree(self.fixture, root)
                state_path = root / "workflow-state.json"
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["pending_decisions"].append(record)
                state_path.write_text(json.dumps(state), encoding="utf-8")
                self.assertIn(expected, validate_release_package(root)[0])


if __name__ == "__main__":
    unittest.main()
