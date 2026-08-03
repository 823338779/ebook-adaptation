# Ebook Adaptation Workflow Aggregation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the 10-stage ebook adaptation suite with one controller and six worker Skills while preserving source lock, chapter sharding, four approval gates, stable IDs, hash-bound approvals, rollback, and read-only v2 compatibility.

**Architecture:** The controller owns Step 0, progressive intake, routing, approval, and global state. Six worker Skills own Steps 1–6; each worker keeps the former fine-grained operations as internal passes and writes human-facing Markdown plus machine-facing JSON/JSONL sidecars. New packages use layout v3, while the new controller detects v2 packages as read-only and requires either the old release or an explicit migration.

**Tech Stack:** Markdown/YAML Skill packages, Python 3.11+ standard library, JSON/JSONL, JSON Schema documents, `unittest`, PowerShell verification commands.

## Global Constraints

- Keep exactly one controller Skill and six installable worker Skills under `skills/`.
- Use worker names `ebook-adaptation-prepare-source`, `ebook-adaptation-understand-story`, `ebook-adaptation-design-story`, `ebook-adaptation-write-screenplay`, `ebook-adaptation-build-entity-bible`, and `ebook-adaptation-build-video-package`.
- Use top-level Steps 0–6 and statuses `pending`, `in_progress`, `needs_review`, `approved`, `revision_required`, `blocked`, and `completed`.
- Use exactly four creative review gates: `story_understanding`, `screenplay`, `entity_bible`, and `video_task_package`.
- Ask at most one decision topic per user turn; reuse resolved answers and distinguish `user_supplied` from `assistant_proposal_approved`.
- Process source preparation and story understanding by source-native chapter; switch to story-arc, scene, shot, and video-node sharding downstream.
- Keep creative prose in Markdown/TXT; keep state, indexes, mappings, hashes, and validation evidence in JSON/JSONL without duplicating long prose.
- Treat platform, resolution, duration, and generation method as realization constraints that cannot rewrite approved story semantics.
- End at per-node AI video generation task packages; do not call image, video, or audio generation services.
- Preserve Python 3.11+ and no third-party Python dependency.
- Do not commit during execution unless the user explicitly authorizes commits. Each task includes an exact optional commit checkpoint for use only after that authorization.

---

### Task 1: Add the layout-v3 workflow state and shared decision authority

**Files:**
- Create: `skills/ebook-adaptation/references/workflow-state-v2.schema.json`
- Replace: `skills/ebook-adaptation/references/workflow-state.schema.json`
- Create: `skills/ebook-adaptation/scripts/decision_index.py`
- Modify: `skills/ebook-adaptation/scripts/workflow_state.py`
- Modify: `tests/unit/test_workflow_state.py`
- Create: `tests/unit/test_decision_index.py`

**Interfaces:**
- Consumes: v3 `workflow-state.json` with `current_step` and `steps.step_00` through `steps.step_06`.
- Produces: `assert_step_allowed(state: dict, step: int) -> None`, `set_step_status(state: dict, step: int, status: str, artifact_manifest: str | None = None) -> dict`, `mark_downstream_steps_stale(state: dict, from_step: int) -> dict`, and `validated_decision_index(records: object) -> dict[str, dict]`.
- Preserves: legacy `assert_stage_allowed`, `set_stage_status`, and `mark_downstream_stale` for v2 audit tests only.

- [ ] **Step 1: Copy the current schema to the explicit v2 filename**

Copy the exact current contents of `workflow-state.schema.json` to `workflow-state-v2.schema.json`. Do not edit its Stage 1–10 grammar.

- [ ] **Step 2: Write failing v3 workflow tests**

Add these cases to `tests/unit/test_workflow_state.py`:

```python
from workflow_state import (
    assert_step_allowed,
    mark_downstream_steps_stale,
    set_step_status,
)


def test_story_understanding_gate_blocks_step_three():
    state = {"steps": {"step_02": {"status": "needs_review"}}}
    with self.assertRaisesRegex(ValueError, "step 2 requires approval"):
        assert_step_allowed(state, 3)


def test_completed_automatic_step_allows_successor():
    state = {"steps": {"step_01": {"status": "completed"}}}
    assert_step_allowed(state, 2)


def test_v3_revision_marks_only_later_steps_stale():
    state = {"steps": {f"step_{n:02d}": {"status": "completed"} for n in range(7)}}
    mark_downstream_steps_stale(state, 3)
    assert state["steps"]["step_03"]["status"] == "completed"
    assert all(state["steps"][f"step_{n:02d}"]["status"] == "revision_required" for n in range(4, 7))
```

Create `tests/unit/test_decision_index.py` with:

```python
import unittest
from decision_index import validated_decision_index


class DecisionIndexTests(unittest.TestCase):
    def test_rejects_duplicate_ids_instead_of_last_write_wins(self):
        records = [{"decision_id": "DEC-V3-001"}, {"decision_id": "DEC-V3-001"}]
        with self.assertRaisesRegex(ValueError, "duplicate decision_id"):
            validated_decision_index(records)

    def test_rejects_non_record_and_non_scalar_id(self):
        for records in (["bad"], [{"decision_id": []}], [{"decision_id": ""}]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                validated_decision_index(records)
```

- [ ] **Step 3: Run the focused tests and verify failure**

Run:

```powershell
$env:PYTHONUTF8='1'
python -B -m unittest tests.unit.test_workflow_state tests.unit.test_decision_index
```

Expected: import failures for the new step functions and `decision_index` module.

- [ ] **Step 4: Implement the v3 state functions and decision index**

In `workflow_state.py`, add:

```python
REVIEW_STEPS = {2, 4, 5, 6}
_STEP_COUNT = 6


def assert_step_allowed(state: dict, step: int) -> None:
    _assert_valid_step(step)
    if step == 0:
        return
    predecessor = step - 1
    record = state.get("steps", {}).get(f"step_{predecessor:02d}")
    if not isinstance(record, dict):
        raise ValueError(f"step {step} requires step {predecessor} to be completed")
    status = record.get("status")
    if predecessor in REVIEW_STEPS and status != "approved":
        raise ValueError(f"step {predecessor} requires approval")
    if predecessor not in REVIEW_STEPS and status not in {"completed", "approved"}:
        raise ValueError(f"step {step} requires step {predecessor} to be completed")


def set_step_status(state: dict, step: int, status: str, artifact_manifest: str | None = None) -> dict:
    _assert_valid_step(step)
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid step status: {status}")
    record = state.setdefault("steps", {}).setdefault(f"step_{step:02d}", {})
    record["status"] = status
    if artifact_manifest is not None:
        record["artifact_manifest"] = artifact_manifest
    return state


def mark_downstream_steps_stale(state: dict, from_step: int) -> dict:
    _assert_valid_step(from_step)
    for step in range(from_step + 1, _STEP_COUNT + 1):
        state.setdefault("steps", {}).setdefault(f"step_{step:02d}", {})["status"] = "revision_required"
    return state
```

In `decision_index.py`, implement strict record, scalar-string, grammar, non-blank, and global-uniqueness checks. Use the grammar `^DEC-[A-Z0-9][A-Z0-9-]*$` and raise `ValueError` before constructing the index.

Replace `workflow-state.schema.json` with a v3 schema requiring `project_id`, `layout_version: 3`, `current_step` from 0 to 6, `steps` matching `^step_0[0-6]$`, `approved_artifacts`, `pending_decisions`, and `revision_history`. Require the four review step records to use the same status vocabulary; do not encode approval solely from status.

- [ ] **Step 5: Run the focused and legacy tests**

Run:

```powershell
python -B -m unittest tests.unit.test_workflow_state tests.unit.test_decision_index tests.unit.test_validate_release
```

Expected: PASS; legacy release decision tests continue to pass.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization:

```powershell
git add skills/ebook-adaptation/references/workflow-state*.json skills/ebook-adaptation/scripts/workflow_state.py skills/ebook-adaptation/scripts/decision_index.py tests/unit/test_workflow_state.py tests/unit/test_decision_index.py
git commit -m "feat: add v3 workflow state model"
```

---

### Task 2: Implement Step 0 progressive intake and controller routing

**Files:**
- Modify: `skills/ebook-adaptation/scripts/intake_readiness.py`
- Modify: `skills/ebook-adaptation/references/project-intake.md`
- Modify: `skills/ebook-adaptation/SKILL.md`
- Modify: `skills/ebook-adaptation/agents/openai.yaml`
- Modify: `tests/unit/test_intake_readiness.py`
- Modify: `tests/unit/test_orchestration_contracts.py`

**Interfaces:**
- Consumes: tracked fields in `project-config.json` and the latest explicit user answer.
- Produces: `check_readiness(config: dict, checkpoint: str, max_questions: int = 1) -> dict`, `record_answer(config: dict, dotted_path: str, value: object, basis: str, updated_at: str) -> dict`, and a controller route table from Step 1–6 to exactly six worker names.

- [ ] **Step 1: Write failing one-question and route tests**

Update `tests/unit/test_intake_readiness.py` with:

```python
def test_step_zero_returns_only_one_decision_topic(self):
    report = MODULE.check_readiness({}, "step_00")
    self.assertFalse(report["ready"])
    self.assertEqual(len(report["questions"]), 1)
    self.assertGreater(report["remaining_question_count"], 0)


def test_record_answer_preserves_basis_and_history(self):
    config = {"source_scope": {"adaptation_mode": {"value": "strict", "status": "confirmed", "basis": "user_supplied"}}, "intake_history": []}
    MODULE.record_answer(config, "source_scope.adaptation_mode", "approved_flexible", "assistant_proposal_approved", "2026-08-03T00:00:00+08:00")
    self.assertEqual(config["source_scope"]["adaptation_mode"]["basis"], "assistant_proposal_approved")
    self.assertEqual(len(config["intake_history"]), 1)
```

Update `tests/unit/test_orchestration_contracts.py` to assert the controller contains exactly these route names:

```python
EXPECTED_WORKERS = {
    "ebook-adaptation-prepare-source",
    "ebook-adaptation-understand-story",
    "ebook-adaptation-design-story",
    "ebook-adaptation-write-screenplay",
    "ebook-adaptation-build-entity-bible",
    "ebook-adaptation-build-video-package",
}
```

- [ ] **Step 2: Run focused tests and verify failure**

Run:

```powershell
python -B -m unittest tests.unit.test_intake_readiness tests.unit.test_orchestration_contracts
```

Expected: FAIL because the old checkpoints return up to three questions and the old controller routes ten stages.

- [ ] **Step 3: Replace intake checkpoints and implement answer recording**

Use these checkpoint requirements in `intake_readiness.py`:

```python
REQUIREMENTS = {
    "step_00": [
        ("source_scope.selected_source", "本次使用哪一个原文版本？"),
        ("source_scope.adaptation_scope", "本次改编覆盖整本、指定章节，还是指定故事线？"),
        ("source_scope.adaptation_mode", "采用严格忠于原著，还是允许经批准的有限改编？"),
        ("project.package_root", "改编包保存到哪个目录？"),
    ],
    "step_04": [
        ("creative_brief.language", "剧本和成片使用什么语言？"),
        ("creative_brief.narration_mode", "旁白采用第一人称、第三人称，还是无旁白？"),
        ("creative_brief.dialogue_policy", "对白偏原著保留、口语化改写，还是尽量少对白？"),
    ],
    "step_05": [
        ("visual_brief.visual_medium", "采用二维动画、三维动画、真人写实、绘本动态或其他视觉媒介？"),
        ("visual_brief.art_style", "希望采用什么画风？"),
        ("visual_brief.realism_level", "写实与风格化程度如何？"),
    ],
    "step_06": [
        ("release_brief.platforms", "主要发布平台是什么？"),
        ("visual_brief.aspect_ratio", "视频画幅是什么？"),
        ("visual_brief.resolution", "目标分辨率是什么？"),
        ("production_brief.generation_method", "使用哪个 AI 视频平台或生成方式？"),
        ("episode_brief.duration_preference", "每个视频节点希望多长？"),
    ],
}
```

Clamp returned questions to one even if callers pass a larger value. `record_answer` must create intermediate dictionaries, append any superseded value to `intake_history`, and write `{value, status: "confirmed", basis, required_by, question, updated_at}` without changing unrelated fields.

- [ ] **Step 4: Rewrite the controller and intake contract**

Update `project-intake.md` to require one decision topic per turn, recommended options first, immediate recording, a Step 0 summary with four groups (`已确认`, `采用推荐`, `稍后确认`, `当前阻塞`), and just-in-time reuse.

Rewrite the controller route table to Step 1–6 and the six exact worker names. Absorb initialization into Step 0. Keep the controller as the only writer of root control files, approvals, stable global registries, and global manifests. State that layout v2 is read-only in the new controller.

Update `openai.yaml` to Chinese-facing metadata and a default prompt that starts or resumes the v3 workflow.

- [ ] **Step 5: Run focused tests and Skill validation**

Run:

```powershell
python -B -m unittest tests.unit.test_intake_readiness tests.unit.test_orchestration_contracts
$env:PYTHONUTF8='1'
python 'C:\Users\82333\.codex\skills\.system\skill-creator\scripts\quick_validate.py' skills\ebook-adaptation
```

Expected: PASS and `Skill is valid!`.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization:

```powershell
git add skills/ebook-adaptation tests/unit/test_intake_readiness.py tests/unit/test_orchestration_contracts.py
git commit -m "feat: add progressive v3 controller intake"
```

---

### Task 3: Add layout-v3 contracts and the step validator framework

**Files:**
- Modify: `skills/ebook-adaptation/references/artifact-layout.md`
- Modify: `skills/ebook-adaptation/references/common-contract.md`
- Modify: `skills/ebook-adaptation/references/subagent-protocol.md`
- Create: `skills/ebook-adaptation/scripts/validation.py`
- Create: `skills/ebook-adaptation/scripts/validate_step.py`
- Create: `skills/ebook-adaptation/scripts/validators/__init__.py`
- Create: `skills/ebook-adaptation/scripts/validators/step_00.py`
- Create: `tests/helpers/__init__.py`
- Create: `tests/helpers/v3_fixtures.py`
- Create: `tests/unit/test_validate_step_v3.py`

**Interfaces:**
- Produces: `ValidationReport(errors: list[str], warnings: list[str], artifacts: list[str])`, `load_json(path: Path, report: ValidationReport) -> object`, `load_jsonl(path: Path, report: ValidationReport) -> list[dict]`, `sha256_file(path: Path) -> str`, `within_root(root: Path, candidate: Path) -> bool`, and `validate_step(root: Path, step: int) -> ValidationReport`.
- Validator modules expose `validate(root: Path) -> ValidationReport`.
- Test helpers expose `write_json(path: Path, value: object) -> None`, `write_jsonl(path: Path, rows: list[dict]) -> None`, and `build_v3_control_fixture(root: Path) -> None`.

- [ ] **Step 1: Write failing dispatcher and layout tests**

Create `tests/unit/test_validate_step_v3.py`:

```python
import json
import tempfile
import unittest
from pathlib import Path
from validate_step import validate_step


class ValidateStepV3Tests(unittest.TestCase):
    def test_rejects_step_outside_zero_to_six(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = validate_step(Path(tmp), 7)
            self.assertIn("invalid step: 7", report.errors)

    def test_step_zero_requires_layout_three_and_all_control_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project-config.json").write_text(json.dumps({"layout_version": 3}), encoding="utf-8")
            report = validate_step(root, 0)
            self.assertIn("missing workflow-state.json", report.errors)
            self.assertIn("missing package-manifest.json", report.errors)
            self.assertIn("missing project-brief.md", report.errors)
```

- [ ] **Step 2: Run the test and verify failure**

Run:

```powershell
python -B -m unittest tests.unit.test_validate_step_v3
```

Expected: import failure for `validate_step`.

- [ ] **Step 3: Implement shared validation and the dispatcher**

Use a dataclass:

```python
@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)
```

`validate_step` must reject booleans and integers outside 0–6, then import the requested module from a fixed `{0: "validators.step_00", ..., 6: "validators.step_06"}` dictionary rather than user-controlled module text. Import only the requested module so later validator files can be added incrementally. `step_00.validate` must require `layout_version: 3`, `project-config.json`, `workflow-state.json`, `package-manifest.json`, and `project-brief.md`; parse all JSON; require `current_step: 0`; and ensure no Step 1–6 directory exists before initialization completes.

Create `tests/helpers/v3_fixtures.py` with UTF-8 JSON/JSONL writers and `build_v3_control_fixture(root)`. The builder writes a minimal layout-v3 `project-config.json`, `workflow-state.json` with all seven step records, `package-manifest.json`, and `project-brief.md`; later tasks extend this module with step-specific builders.

- [ ] **Step 4: Rewrite the three shared contracts for layout v3**

`artifact-layout.md` must define the exact root directories `01-source-preparation` through `06-video-task-package`, chapter/arcs/nodes subtrees, Markdown/TXT creative authority, and JSON/JSONL sidecars. `common-contract.md` must define four gates, source lock, stable IDs including `NODE-000001`, chapter-to-arc aggregation, and Step 0–6 rollback. `subagent-protocol.md` must define one Step Owner SubAgent per worker, exclusive chapter/arc/entity/node writes, controller-only approval, and single-writer global aggregates.

- [ ] **Step 5: Run focused tests and Markdown link checks**

Run:

```powershell
python -B -m unittest tests.unit.test_validate_step_v3
rg -n '01-source-ingestion|09-release|Stage 10|stage_10' skills\ebook-adaptation\references -g '*.md'
```

Expected: unit PASS; `rg` returns no active v3 contract references to old paths or Stage 10.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization:

```powershell
git add skills/ebook-adaptation/references skills/ebook-adaptation/scripts/validation.py skills/ebook-adaptation/scripts/validate_step.py skills/ebook-adaptation/scripts/validators tests/unit/test_validate_step_v3.py
git commit -m "feat: define layout v3 contracts"
```

---

### Task 4: Build Worker 1 for chapter-based source preparation

**Files:**
- Create: `skills/ebook-adaptation-prepare-source/SKILL.md`
- Create: `skills/ebook-adaptation-prepare-source/agents/openai.yaml`
- Create: `skills/ebook-adaptation-prepare-source/references/source-preparation-contract.md`
- Create: `skills/ebook-adaptation/scripts/validators/step_01.py`
- Create: `tests/unit/test_step_01_source_preparation.py`
- Create: `tests/fixtures/v3-minimal-book/sources/book.md`
- Modify: `tests/helpers/v3_fixtures.py`

**Interfaces:**
- Consumes: selected source identity/hash and Step 0 project scope.
- Produces: `01-source-preparation/book-index.json`, `source-preparation-report.md`, and per-chapter `source.txt`, `structure.json`, `segments.jsonl`, `manifest.json`.
- Test helper produces: `build_v3_source_fixture(root: Path) -> None`.

- [ ] **Step 1: Write the failing chapter coverage test**

Create a three-chapter fixture and test:

```python
def test_step_one_requires_chapter_files_and_exact_coverage(self):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build_v3_source_fixture(root)
        report = validate_step(root, 1)
        self.assertFalse(report.errors, report.errors)
        index = json.loads((root / "01-source-preparation/book-index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["chapter_ids"], ["CH-0001", "CH-0002", "CH-0003"])
        self.assertEqual(sum(item["end_ordinal"] - item["start_ordinal"] for item in index["coverage"]), index["declared_end_ordinal"])
```

Add negative cases for overlap, gap, missing cache, changed source hash, and a split inside a declared uninterrupted dialogue range.

- [ ] **Step 2: Run and verify failure**

Run `python -B -m unittest tests.unit.test_step_01_source_preparation`.

Expected: FAIL because the worker and `step_01` validator do not exist.

- [ ] **Step 3: Write the Worker Skill and contract**

Use frontmatter:

```yaml
---
name: ebook-adaptation-prepare-source
description: 用于把已选电子书原文按原书卷、部、章节执行可逆提取、结构识别、自然分片和原文锚点索引，供故事理解使用。
---
```

The body must forbid story analysis, require source-native chapter order, permit OCR only where embedded text is unusable, preserve uninterrupted dialogue/action, write Markdown/TXT for human inspection, and return `candidate_ready` only after exact coverage validation.

- [ ] **Step 4: Implement `step_01.validate`**

Require every chapter index entry to resolve to a chapter directory and manifest; require ordered, non-overlapping half-open ordinal ranges; verify source and cache hashes; verify reciprocal predecessor/successor chapter IDs; require each segment to have one reversible source anchor; require report text to state no story interpretation occurred; and reject any Step 2 story atom file under Step 1.

Add `build_v3_source_fixture(root)` to `tests/helpers/v3_fixtures.py`. It calls `build_v3_control_fixture`, copies the three-chapter source fixture, and writes a complete green Step 1 package with deterministic hashes and reciprocal chapter links.

- [ ] **Step 5: Run focused validation and Skill validation**

Run:

```powershell
python -B -m unittest tests.unit.test_step_01_source_preparation
$env:PYTHONUTF8='1'
python 'C:\Users\82333\.codex\skills\.system\skill-creator\scripts\quick_validate.py' skills\ebook-adaptation-prepare-source
```

Expected: PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: add chapter source preparation worker`.

---

### Task 5: Build Worker 2 for chapter understanding and story atoms

**Files:**
- Create: `skills/ebook-adaptation-understand-story/SKILL.md`
- Create: `skills/ebook-adaptation-understand-story/agents/openai.yaml`
- Create: `skills/ebook-adaptation-understand-story/references/story-understanding-contract.md`
- Create: `skills/ebook-adaptation/scripts/validators/step_02.py`
- Create: `tests/unit/test_step_02_story_understanding.py`
- Modify: `tests/helpers/v3_fixtures.py`

**Interfaces:**
- Consumes: every Step 1 chapter manifest, segment, cache path, and source hash.
- Produces: per-chapter `chapter-analysis.md`, `story-atoms.jsonl`, `ambiguities.json`, `manifest.json`; global registers; `story-understanding-review.md`; decision `story_understanding`.
- Test helper produces: `build_v3_story_fixture(root: Path) -> None`.

- [ ] **Step 1: Write failing source-lock and aggregation tests**

Add tests asserting that every chapter appears exactly once, every atom has direct raw anchors, alias IDs are global and unique, and the review packet references all chapter manifests by hash:

```python
def test_story_understanding_is_chapter_sharded_and_review_gated(self):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build_v3_story_fixture(root)
        report = validate_step(root, 2)
        self.assertFalse(report.errors, report.errors)
        state = load_json(root / "workflow-state.json")
        self.assertEqual(state["steps"]["step_02"]["status"], "needs_review")
        self.assertEqual(state["pending_decisions"][-1]["review_item"], "story_understanding")
```

Add negatives for an unanchored fact, summary-only evidence, duplicated chapter ownership, `project_override`, missing ambiguous region, and a cross-chapter alias without evidence.

- [ ] **Step 2: Run and verify failure**

Run `python -B -m unittest tests.unit.test_step_02_story_understanding`.

Expected: FAIL because the worker and validator do not exist.

- [ ] **Step 3: Write the two-pass Worker Skill**

Use frontmatter name `ebook-adaptation-understand-story`. Require Pass A chapter findings and Pass B minimal causal atoms. Require classifications `source_direct`, `source_inferred`, and `ambiguous`; forbid adaptation supplements; aggregate aliases, relationships, timeline, and plot threads through one global writer. Require the Markdown review packet and stop at the `story_understanding` gate.

- [ ] **Step 4: Implement `step_02.validate`**

Check exact-once Step 1 chapter coverage, raw anchor resolution to chapter `source.txt`, unique `FACT-*`, `EVENT-*`, `ACTOR-*`, and `ATOM-SRC-*` IDs, one coverage outcome per source region, no `ATOM-ADP-*`, reciprocal alias evidence, global register references, review packet input hashes, and a valid pending decision with no matching approved artifact.

Add `build_v3_story_fixture(root)` to the shared helper. It builds the green Step 1 package, writes one analysis/atom/ambiguity/manifest set per chapter, creates global alias/relationship/timeline/plot-thread registers, writes the review packet and its hash evidence, and sets Step 2 to `needs_review` with one `story_understanding` decision.

- [ ] **Step 5: Run focused tests and Skill validation**

Run the unit module and `quick_validate.py skills\ebook-adaptation-understand-story`; expect PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: add story understanding worker`.

---

### Task 6: Build Worker 3 for story graph and adaptation foundation

**Files:**
- Create: `skills/ebook-adaptation-design-story/SKILL.md`
- Create: `skills/ebook-adaptation-design-story/agents/openai.yaml`
- Create: `skills/ebook-adaptation-design-story/references/adaptation-design-contract.md`
- Create: `skills/ebook-adaptation/scripts/validators/step_03.py`
- Create: `tests/unit/test_step_03_adaptation_design.py`
- Modify: `tests/helpers/v3_fixtures.py`

**Interfaces:**
- Consumes: approved `story_understanding` evidence and every Step 2 story atom.
- Produces: `03-adaptation-design/adaptation-design-overview.md`, per-arc `story-foundation.md` and manifests, relation graph, source-to-beat map, omission register, and continuity states.
- Test helper produces: `build_v3_adaptation_fixture(root: Path) -> None`.

- [ ] **Step 1: Write failing cross-chapter arc tests**

Test that an arc may own atoms from adjacent chapters without duplicating atoms, every atom has exactly one retained/omitted/deferred disposition, and Step 3 completes automatically:

```python
def test_cross_chapter_arcs_preserve_source_order_and_auto_complete(self):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build_v3_adaptation_fixture(root)
        report = validate_step(root, 3)
        self.assertFalse(report.errors, report.errors)
        state = load_json(root / "workflow-state.json")
        self.assertEqual(state["steps"]["step_03"]["status"], "completed")
```

Add negatives for moved climax, duration-balanced arcs, causal cycle, unpaired setup/payoff, unsupported bridge claim, unmapped atom, and mismatched adjacent arc handoff.

- [ ] **Step 2: Run and verify failure**

Run `python -B -m unittest tests.unit.test_step_03_adaptation_design`; expect missing worker/validator failure.

- [ ] **Step 3: Write the two-pass design Worker**

Use frontmatter name `ebook-adaptation-design-story`. Pass A must build supported relations and natural arcs; Pass B must write continuous foundations with exact operations `direct`, `compress`, `merge`, `reorder`, `externalize`, `omit`, and `defer`. Allow `ATOM-ADP-*` only for implied movement, elapsed time, internal-state externalization, and continuity links with closed claim ledgers.

- [ ] **Step 4: Implement `step_03.validate`**

Validate the Step 2 approval path/hash, exact atom coverage, allowed relation vocabulary, no causal cycles, reciprocal setup/payoff, source-order arc ownership, unchanged climax, complete operation ledger, reciprocal beat/source/adaptation mappings, resolvable claim bases, no new story facts, per-arc Markdown paths/hashes, and automatic `completed` state with no review decision.

Add `build_v3_adaptation_fixture(root)` to the shared helper. It promotes the Step 2 review to an exact approved decision, writes a two-arc cross-chapter graph and foundation with complete reciprocal mappings, and sets Step 3 to `completed`.

- [ ] **Step 5: Run focused tests and Skill validation**

Run the unit module and `quick_validate.py skills\ebook-adaptation-design-story`; expect PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: add adaptation design worker`.

---

### Task 7: Refactor Worker 4 into the v3 screenplay boundary

**Files:**
- Modify: `skills/ebook-adaptation-write-screenplay/SKILL.md`
- Modify: `skills/ebook-adaptation-write-screenplay/agents/openai.yaml`
- Replace: `skills/ebook-adaptation-write-screenplay/references/screenplay-contract.md`
- Create: `skills/ebook-adaptation/scripts/validators/step_04.py`
- Create: `tests/unit/test_step_04_screenplay.py`
- Modify: `tests/helpers/v3_fixtures.py`

**Interfaces:**
- Consumes: validated Step 3 arc foundations and Step 2 raw anchors.
- Produces: per-arc `screenplay.md`, scene index, dialogue provenance, continuity, semantic action claims, `screenplay-review.md`, and decision `screenplay`.
- Test helper produces: `build_v3_screenplay_fixture(root: Path) -> None`.

- [ ] **Step 1: Write failing screenplay boundary tests**

Test one scene goal/conflict/action, exact dialogue provenance, cross-arc handoff equality, semantic claims without production fields, and review status:

```python
def test_screenplay_stops_at_review_without_entity_or_camera_fields(self):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build_v3_screenplay_fixture(root)
        report = validate_step(root, 4)
        self.assertFalse(report.errors, report.errors)
        claims = load_jsonl(root / "04-screenplay/data/semantic-action-claims.jsonl")
        forbidden = {"entity_id", "shot_size", "camera", "framing", "prompt", "duration"}
        self.assertTrue(all(not forbidden.intersection(row) for row in claims))
```

Add negatives for invented dialogue, narration mislabeled as direct dialogue, unknown beat, compound action claim, broken handoff, and missing review hash.

- [ ] **Step 2: Run and verify failure**

Run `python -B -m unittest tests.unit.test_step_04_screenplay`; expect failure because `step_04` is absent.

- [ ] **Step 3: Rewrite the screenplay Skill and contract**

Require per-arc Markdown screenplay, source/bridge dialogue provenance, structured scene state, one-main-action claims, and no entities/camera/prompts. Replace Stage 7 and DEC-007 terminology with Step 4 and the `screenplay` review item. Keep raw-source-first evidence priority.

- [ ] **Step 4: Implement `step_04.validate`**

Validate Step 3 completion, every scene/beat/atom reference, dialogue span identity, screenplay Markdown block order, continuity states, exact claim-to-approved-relation coverage, absence of production fields, review packet hashes, pending decision uniqueness, and `needs_review` with no approved screenplay hash.

Add `build_v3_screenplay_fixture(root)` to the shared helper. It builds the approved upstream package, writes per-arc screenplay Markdown, scene/dialogue/continuity/claim sidecars, a review packet with input hashes, and one pending `screenplay` decision.

- [ ] **Step 5: Run focused tests and Skill validation**

Run the unit module and `quick_validate.py skills\ebook-adaptation-write-screenplay`; expect PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: refactor screenplay for v3 workflow`.

---

### Task 8: Build Worker 5 with one entity-bible review

**Files:**
- Create: `skills/ebook-adaptation-build-entity-bible/SKILL.md`
- Create: `skills/ebook-adaptation-build-entity-bible/agents/openai.yaml`
- Create: `skills/ebook-adaptation-build-entity-bible/references/entity-bible-contract.md`
- Create: `skills/ebook-adaptation/scripts/validators/step_05.py`
- Create: `tests/unit/test_step_05_entity_bible.py`
- Modify: `tests/helpers/v3_fixtures.py`

**Interfaces:**
- Consumes: approved screenplay hash, scene noun inventory, Step 0/5 visual brief, and raw anchors.
- Produces: `entity-bible.md`, `entity-bible-review.md`, provisional registry before approval, stable registry and scene backfill after approval.
- Test helper produces: `build_v3_entity_fixture(root: Path, approved: bool) -> None`.

- [ ] **Step 1: Write failing single-gate entity tests**

Test internal shortlist/card passes but only one user decision:

```python
def test_entity_worker_uses_one_review_and_locks_ids_only_after_approval(self):
    with tempfile.TemporaryDirectory() as tmp:
        pending = Path(tmp)
        build_v3_entity_fixture(pending, approved=False)
        report = validate_step(pending, 5)
        self.assertFalse(report.errors, report.errors)
        self.assertFalse((pending / "05-entity-bible/data/entity-registry.json").exists())
        state = load_json(pending / "workflow-state.json")
        self.assertEqual([d["review_item"] for d in state["pending_decisions"]], ["entity_bible"])
```

Add an approved fixture and assert stable registry/backfill presence. Add negatives for ordinary background card, unsupported visual detail not marked `visualization_inference`, stable IDs before approval, unknown scene, and non-reciprocal appearances.

- [ ] **Step 2: Run and verify failure**

Run `python -B -m unittest tests.unit.test_step_05_entity_bible`; expect missing worker/validator failure.

- [ ] **Step 3: Write the entity-bible Skill and contract**

Use frontmatter name `ebook-adaptation-build-entity-bible`. Internal Pass A must decide every screenplay noun candidate; Pass B must write minimal visual cards. Expose one `entity_bible` review packet containing both selection rationale and visual inference. Lock stable IDs and backfill only after the exact packet and underlying cards are approved.

- [ ] **Step 4: Implement `step_05.validate`**

Validate approved screenplay identity, exact candidate coverage, controlled selection reasons, no cards for ordinary background, source-locked versus visualization-inference provenance, provisional/stable ID phase legality, reciprocal scene/card/backfill appearances, one decision only, and review/approved artifact hashes.

Add `build_v3_entity_fixture(root, approved)` to the shared helper. The pending form writes provisional candidates/cards and one review decision; the approved form additionally writes the exact decision resolution, stable registry, and reciprocal scene backfill.

- [ ] **Step 5: Run focused tests and Skill validation**

Run the unit module and `quick_validate.py skills\ebook-adaptation-build-entity-bible`; expect PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: add single-gate entity bible worker`.

---

### Task 9: Build Worker 6 and the per-node prompt compiler

**Files:**
- Create: `skills/ebook-adaptation-build-video-package/SKILL.md`
- Create: `skills/ebook-adaptation-build-video-package/agents/openai.yaml`
- Create: `skills/ebook-adaptation-build-video-package/references/video-package-contract.md`
- Create: `skills/ebook-adaptation/scripts/compile_video_node.py`
- Create: `skills/ebook-adaptation/scripts/validators/step_06.py`
- Create: `tests/unit/test_compile_video_node.py`
- Create: `tests/unit/test_step_06_video_package.py`
- Modify: `tests/helpers/v3_fixtures.py`

**Interfaces:**
- Consumes: approved screenplay claims/hash, approved stable entity registry/cards/backfill, platform profile, aspect ratio, resolution, generation method, and soft duration preference.
- Produces: `compile_video_node(node: dict, shot: dict, scene: dict, entities: dict, project: dict) -> dict[str, object]`, per-arc `storyboard.md`, per-node `video-node-task.md`, internal shot/node indexes and continuity, `video-package-review.md`, and decision `video_task_package`.
- Test helper produces: `build_v3_video_package_fixture(root: Path) -> None`.

- [ ] **Step 1: Write failing compiler tests**

Create `tests/unit/test_compile_video_node.py`:

```python
def test_compiler_keeps_static_dynamic_audio_and_negative_layers_separate(self):
    result = compile_video_node(NODE, SHOT, SCENE, ENTITIES, PROJECT)
    assert result["static_first_frame"] == "medium view of Mira; composition single-subject; red coat"
    assert result["dynamic_motion"] == "Mira opens the manifest"
    assert result["audio"]["dialogue_block_ids"] == ["DIALOGUE-0001"]
    assert "do not change coat color" in result["negative_prompt"]
    assert result["platform"]["aspect_ratio"] == "9:16"
```

Add a test that duration changes node grouping but never mutates `action_predicate`.

- [ ] **Step 2: Write failing package tests**

In `test_step_06_video_package.py`, call `build_v3_video_package_fixture(root)` and assert one main action per shot, default one shot per node, contiguous optional multi-shot nodes, exact screenplay coverage, stable entities only, matching adjacent states, and final `needs_review`. Add negatives for a new prompt action/dialogue/prop, temporary entity ID, unapproved screenplay hash, missing node, duplicated shot, hard duration rewrite, and stale approval after node hash change.

- [ ] **Step 3: Run and verify failure**

Run:

```powershell
python -B -m unittest tests.unit.test_compile_video_node tests.unit.test_step_06_video_package
```

Expected: missing module and validator failures.

- [ ] **Step 4: Implement the deterministic compiler**

Return exactly these top-level keys:

```python
{
    "node_id": node["node_id"],
    "static_first_frame": static_first_frame,
    "dynamic_motion": shot["action_predicate"],
    "camera": shot["camera"],
    "audio": {"dialogue_block_ids": node.get("dialogue_block_ids", []), "narration": node.get("narration"), "music": node.get("music"), "sfx": node.get("sfx", [])},
    "negative_prompt": negative_prompt,
    "continuity": {"start_state": node["start_state"], "end_state": node["end_state"]},
    "platform": {"name": project["platform"], "aspect_ratio": project["aspect_ratio"], "resolution": project["resolution"], "generation_method": project["generation_method"]},
    "fallback": node.get("fallback"),
}
```

Build static text only from approved shot composition and approved entity-card descriptions. Keep action only in `dynamic_motion`. Merge negative constraints without redefining canonical entities.

- [ ] **Step 5: Write the Worker Skill and implement `step_06.validate`**

Use frontmatter name `ebook-adaptation-build-video-package`. Require four internal passes: semantic shots, video-node grouping, prompt compilation, package QC. Fold release slicing into node grouping; keep duration soft. `step_06.validate` must check approval chains, exact claim hash, one action per shot, complete ordered shot coverage, node contiguity, stable entities, state continuity, exact compiler output, medium/high-risk structured fallbacks, per-node Markdown path/hash, and final `video_task_package` review evidence.

Add `build_v3_video_package_fixture(root)` to the shared helper. It starts from an approved entity fixture, writes semantic shots, one-shot default nodes, deterministic compiler outputs, per-node Markdown tasks, arc storyboards, package review hashes, and one pending `video_task_package` decision.

- [ ] **Step 6: Run focused tests and Skill validation**

Run both unit modules and `quick_validate.py skills\ebook-adaptation-build-video-package`; expect PASS.

- [ ] **Step 7: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: add video node task package worker`.

---

### Task 10: Add explicit v2 detection and migration without v2 writes

**Files:**
- Create: `skills/ebook-adaptation/scripts/layout_version.py`
- Create: `skills/ebook-adaptation/scripts/migrate_v2_to_v3.py`
- Create: `tests/unit/test_layout_version.py`
- Create: `tests/unit/test_migrate_v2_to_v3.py`
- Create: `tests/fixtures/v2-read-only-package/README.md`
- Create: `tests/helpers/v2_fixtures.py`

**Interfaces:**
- Produces: `detect_layout_version(root: Path) -> Literal[2, 3]`, `assert_v3_writable(root: Path) -> None`, and `build_migration_plan(v2_root: Path, v3_root: Path) -> dict`.
- Migration plan is descriptive and reversible; applying it requires an explicit `--apply` CLI flag and a distinct destination.
- Test helper produces: `build_v2_fixture(root: Path) -> None`.

- [ ] **Step 1: Write failing read-only and migration-plan tests**

```python
def test_new_controller_refuses_to_write_layout_v2(self):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build_v2_fixture(root)
        with self.assertRaisesRegex(ValueError, "layout v2 is read-only"):
            assert_v3_writable(root)


def test_migration_plan_maps_all_old_stages_without_inheriting_partial_approval(self):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        source = base / "v2"
        build_v2_fixture(source)
        plan = build_migration_plan(source, base / "new-v3")
        assert plan["step_mapping"]["stage_03"] == "step_02"
        assert plan["step_mapping"]["stage_04"] == "step_02"
        assert plan["approval_actions"]["step_02"] == "review_required"
```

Also assert source hashes, anchors, stable IDs, old paths, new paths, and decision IDs are listed; source and destination may not be identical or nested.

- [ ] **Step 2: Run and verify failure**

Run `python -B -m unittest tests.unit.test_layout_version tests.unit.test_migrate_v2_to_v3`; expect missing-module failures.

- [ ] **Step 3: Implement detection and read-only enforcement**

Detect version from `project-config.json` first, then `package-manifest.json`; treat explicit `1-legacy` as v2 audit-only; reject missing or conflicting versions. `assert_v3_writable` must raise before creating a directory or file. Implement `tests/helpers/v2_fixtures.py` by copying the minimal v2 control shapes used in current unit fixtures and parameterizing only the destination root.

- [ ] **Step 4: Implement reversible migration planning and apply mode**

Map old stages exactly as specified in the design. Never copy approval from only half of a merged step. Write `migration-plan.json` before any copied artifact, copy rather than move, preserve hashes, and write `v2-source-map.json` in the new package. Refuse overwrite and destination collisions. `--apply` must create only layout-v3 paths in a new destination.

- [ ] **Step 5: Run focused and legacy tests**

Run the two new unit modules plus `tests.unit.test_validate_stage` and `tests.unit.test_validate_release`; expect PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `feat: add explicit v2 migration boundary`.

---

### Task 11: Retire the nine obsolete installable Skills and update metadata

**Files:**
- Delete: `skills/ebook-adaptation-initialize/`
- Delete: `skills/ebook-adaptation-ingest-source/`
- Delete: `skills/ebook-adaptation-analyze-story/`
- Delete: `skills/ebook-adaptation-atomize-story/`
- Delete: `skills/ebook-adaptation-build-story-graph/`
- Delete: `skills/ebook-adaptation-draft-story-foundation/`
- Delete: `skills/ebook-adaptation-build-entity-assets/`
- Delete: `skills/ebook-adaptation-expand-storyboard/`
- Delete: `skills/ebook-adaptation-package-release/`
- Modify: `tests/unit/test_orchestration_contracts.py`
- Modify: `README.md`

**Interfaces:**
- Produces: exactly seven installable Skill directories: controller plus six workers.
- Preserves: old v2 validation scripts and fixtures as non-Skill compatibility code.

- [ ] **Step 1: Add a failing exact-directory test**

```python
def test_installable_skill_set_is_controller_plus_six_workers(self):
    actual = {path.name for path in SKILLS.iterdir() if (path / "SKILL.md").exists()}
    self.assertEqual(actual, {"ebook-adaptation", *EXPECTED_WORKERS})
```

Run `python -B -m unittest tests.unit.test_orchestration_contracts`; expect FAIL while old folders remain.

- [ ] **Step 2: Delete the nine obsolete Skill folders**

Use `apply_patch` for file removal. Do not remove legacy validator scripts or v2 fixtures. Verify no controller route, README table, or active test refers to a deleted Skill name.

- [ ] **Step 3: Update README and metadata assertions**

README must describe Step 0 plus six workers, one-question intake, chapter sharding, Markdown human views, four gates, layout v3, v2 read-only behavior, and final per-node task packages. Installation still copies only top-level directories under `skills/`.

- [ ] **Step 4: Validate all seven Skill folders**

Run:

```powershell
$env:PYTHONUTF8='1'
$validator='C:\Users\82333\.codex\skills\.system\skill-creator\scripts\quick_validate.py'
Get-ChildItem .\skills -Directory | ForEach-Object { python $validator $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
```

Expected: seven `Skill is valid!` results.

- [ ] **Step 5: Run orchestration tests**

Run `python -B -m unittest tests.unit.test_orchestration_contracts`; expect PASS.

- [ ] **Step 6: Optional commit checkpoint**

Only after explicit user authorization, commit with `refactor: aggregate ebook adaptation workers`.

---

### Task 12: Add the full v3 integration, long-book pressure suite, and final verification

**Files:**
- Create: `tests/integration/validate_v3_full_pipeline.py`
- Create: `tests/pressure/v3/validate_step_01.py`
- Create: `tests/pressure/v3/validate_step_02.py`
- Create: `tests/pressure/v3/validate_step_03.py`
- Create: `tests/pressure/v3/validate_step_04.py`
- Create: `tests/pressure/v3/validate_step_05.py`
- Create: `tests/pressure/v3/validate_step_06.py`
- Create: `tests/fixtures/v3-long-book/`
- Modify: `README.md`

**Interfaces:**
- Consumes: the seven installable Skills, layout-v3 validators, and a multi-volume chapter fixture.
- Produces: one deterministic full-pipeline verification command and six step-specific pressure commands.

- [ ] **Step 1: Build the long-book fixture**

Create a synthetic UTF-8 source with two volumes, at least eight chapters, one chapter requiring a natural sub-shard, an uninterrupted dialogue that cannot be split, a cross-chapter alias, a setup in an early chapter, a payoff in a later chapter, and an arc crossing a chapter boundary. Include no names or story facts copied into reusable Skill instructions.

- [ ] **Step 2: Write the end-to-end v3 integration assertions**

`validate_v3_full_pipeline.py` must build or copy a temporary package and assert:

```python
assert state["current_step"] == 6
assert set(state["steps"]) == {f"step_{n:02d}" for n in range(7)}
assert len(list((package / "01-source-preparation/chapters").glob("CH-*"))) >= 8
assert all((chapter / "manifest.json").exists() for chapter in (package / "01-source-preparation/chapters").glob("CH-*"))
assert review_items == ["story_understanding", "screenplay", "entity_bible", "video_task_package"]
assert all(node.joinpath("video-node-task.md").exists() for node in (package / "06-video-task-package/nodes").glob("NODE-*"))
assert not any(path.name.endswith((".mp4", ".wav", ".png")) for path in package.rglob("*"))
```

Also assert every source atom disposition, scene provenance, stable entity approval, one-main-action shot, node start/end state, exact ordered screenplay coverage, and soft platform duration behavior.

- [ ] **Step 3: Write six pressure validators**

Each pressure validator must include a green fixture check plus named negative mutations. Across the six files cover: coverage gap, unsafe chapter split, unanchored fact, duplicate alias ID, moved climax, unsupported bridge, invented dialogue, temporary entity in prompt, prompt-added action/prop, duplicate decision ID, coordinated hash forgery, failed chapter marked globally complete, and stale node approval.

- [ ] **Step 4: Run the new integration and pressure suite**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
python -B .\tests\integration\validate_v3_full_pipeline.py
Get-ChildItem .\tests\pressure\v3\validate_step_*.py | Sort-Object Name | ForEach-Object { python -B $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
```

Expected: all scripts print PASS and exit 0.

- [ ] **Step 5: Run every unit, integration, v2 legacy, and v3 test**

Run:

```powershell
python -B -m unittest discover -s .\tests\unit -p 'test_*.py'
python -B .\tests\integration\validate_full_pipeline.py
python -B .\tests\integration\validate_v3_full_pipeline.py
Get-ChildItem .\tests\pressure\validate_stage_*.py | Sort-Object Name | ForEach-Object { python -B $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
Get-ChildItem .\tests\pressure\v3\validate_step_*.py | Sort-Object Name | ForEach-Object { python -B $_.FullName; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }
git diff --check
```

Expected: all tests pass and `git diff --check` produces no output.

- [ ] **Step 6: Verify spec coverage manually**

Confirm the final tree has seven Skill folders, four review item strings, no active Stage 1–10 routes, no JSON file containing duplicated full screenplay or prompt prose, no generated media, and explicit v2 read-only errors. Record the exact test commands and results in the final handoff.

- [ ] **Step 7: Optional final commit checkpoint**

Only after explicit user authorization:

```powershell
git add README.md skills tests docs/superpowers
git commit -m "feat: ship aggregated ebook adaptation workflow"
```
