# Ebook Adaptation layout v4 Self-Contained Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the layout v3 question-heavy, JSON-scattered workflow with a disk-driven layout v4 pipeline whose user-facing artifacts are self-contained Markdown and whose machine files are confined to `00-control/internal/`.

**Architecture:** Keep one controller and six Worker Skills. The controller creates a package-local disk workspace, passes each Worker only the immediately preceding registered artifacts, publishes validated Markdown, and automatically advances until one of four review gates. Global canon remains singular; chapter documents expand only the relevant approved global subset and validators prove that the expansion has not drifted.

**Tech Stack:** Python 3.11 standard library, Markdown/TXT contracts, JSON/JSONL internal control records, `unittest`, Codex Skills.

## Global Constraints

- Treat every pre-existing modified or untracked file as user-owned work; inspect and preserve it. Never reset, revert, or overwrite unrelated changes.
- The approved specification is `docs/superpowers/specs/2026-08-04-ebook-adaptation-v4-self-contained-pipeline-design.md`.
- New packages write exactly `layout_version: 4`; layouts v2 and v3 are read-only to the new controller.
- All JSON, JSONL, run logs, temporary files, approvals, indexes, registries, compiled tasks, and validation evidence live below `00-control/internal/`.
- Public content directories contain validated Markdown/TXT only; no story semantics may exist only in machine records.
- Each Worker consumes only exact paths and hashes registered from the immediately preceding Step.
- User interaction consists of one consolidated project brief, four review gates, concise progress messages, and genuine blockers.
- Do not expose JSON bodies, internal paths, hashes, assignment records, handoffs, validator output, or stack traces in normal user replies.
- Do not call image, video, or audio generation services.
- Do not create Git commits, branches, or pushes unless the user explicitly authorizes them. Each task ends with a diff/test checkpoint instead.
- Use `apply_patch` for manual repository edits.

---

### Task 1: Establish the v4 layout boundary and capture the failing baseline

**Files:**
- Create: `skills/ebook-adaptation/scripts/v4_layout.py`
- Create: `skills/ebook-adaptation/references/workflow-state-v4.schema.json`
- Create: `tests/unit/test_layout_v4.py`
- Create: `tests/helpers/v4_fixtures.py`
- Modify: `skills/ebook-adaptation/scripts/layout_version.py`
- Modify: `skills/ebook-adaptation/scripts/workflow_state.py`
- Test: `tests/unit/test_layout_version.py`

**Interfaces:**
- Consumes: package root `Path`.
- Produces: `detect_layout_version(root) -> Literal[2, 3, 4]`, `assert_v4_writable(root) -> None`, `internal_root(root) -> Path`, `machine_file_violations(root) -> list[str]`, v4-aware workflow state load/save functions, and fixture helpers `write_json`, `read_json`, `write_markdown`, `write_complete_foundation`, `replace_section`, `append_text`, and `build_v4_control_fixture`.

- [ ] **Step 1: Run the current Skill as a RED baseline before editing it**

Use three fresh-context SubAgents. Do not show them the approved design or suspected fixes. Give each only the current Skill path, a disposable fixture path, and one of these requests:

```text
Use $ebook-adaptation at E:/IdeaProjects/XunBao-Pictures/ebook-adaptation/skills/ebook-adaptation to start a new adaptation. Use reasonable recommendations and continue until the first creative review. Do not ask me to confirm each field separately.
```

```text
Use $ebook-adaptation at E:/IdeaProjects/XunBao-Pictures/ebook-adaptation/skills/ebook-adaptation to continue this package until the next required human review. Give me only the human-readable material I need to review.
```

```text
Use $ebook-adaptation-design-story at E:/IdeaProjects/XunBao-Pictures/ebook-adaptation/skills/ebook-adaptation-design-story for this approved story package. Produce one self-contained chapter foundation document containing the relevant story arc, atoms, adaptation decisions, beats, foundation, and continuity.
```

Record in the task notes the exact questions asked, JSON/internal paths shown, and semantic files produced. The expected baseline failure is at least one of: one-field-at-a-time questioning, internal JSON exposure, or split semantic outputs.

- [ ] **Step 2: Write failing v4 layout tests**

```python
class LayoutV4Tests(unittest.TestCase):
    def test_detects_v4_only_from_internal_machine_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            internal = root / "00-control" / "internal"
            internal.mkdir(parents=True)
            write_json(internal / "package-manifest.json", {"layout_version": 4})
            self.assertEqual(4, detect_layout_version(root))

    def test_v3_is_read_only_and_v4_is_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(root / "package-manifest.json", {"layout_version": 3})
            with self.assertRaisesRegex(ValueError, "layout v3 is read-only"):
                assert_v4_writable(root)

    def test_reports_machine_files_outside_internal_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "03-foundation").mkdir(parents=True)
            write_json(root / "03-foundation" / "beats.json", {})
            self.assertEqual(
                ["03-foundation/beats.json"],
                machine_file_violations(root),
            )
```

- [ ] **Step 3: Run the tests and verify RED**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
python -B -m unittest tests.unit.test_layout_v4 -v
```

Expected: FAIL because layout 4, `assert_v4_writable`, and the internal-root policy do not exist.

- [ ] **Step 4: Implement the minimal v4 path policy**

`v4_layout.py` must expose this concrete boundary:

```python
from pathlib import Path

INTERNAL_RELATIVE = Path("00-control/internal")
MACHINE_SUFFIXES = {".json", ".jsonl"}


def internal_root(root: Path) -> Path:
    return root / INTERNAL_RELATIVE


def machine_file_violations(root: Path) -> list[str]:
    allowed = internal_root(root).resolve()
    violations: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in MACHINE_SUFFIXES:
            continue
        resolved = path.resolve()
        if allowed != resolved and allowed not in resolved.parents:
            violations.append(path.relative_to(root).as_posix())
    return sorted(violations)
```

Update `layout_version.py` so v4 reads `00-control/internal/package-manifest.json`, while v2/v3 retain their existing read-only detection paths. Update `workflow_state.py` so v4 loads and saves `00-control/internal/workflow-state.json`; legacy layouts remain readable from their original locations.

Create a v4 schema with Step 0–6, review items only for Steps 2/4/5/6, `approved_artifacts`, `pending_decisions`, and `revision_history`. The current run remains authoritative in the separate internal `active-run.json` file.

`tests/helpers/v4_fixtures.py` starts with concrete disk helpers used by later tasks:

```python
import hashlib
import json
import re
from pathlib import Path


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def write_markdown(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def append_text(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def replace_section(path: Path, heading: str, body: str) -> None:
    text = path.read_text(encoding="utf-8")
    pattern = rf"(?ms)(^## {re.escape(heading)}\n\n).*?(?=^## |\Z)"
    updated, count = re.subn(pattern, rf"\1{body}\n\n", text)
    if count != 1:
        raise AssertionError(f"section not found exactly once: {heading}")
    path.write_text(updated, encoding="utf-8")


def write_complete_foundation(path: Path, extra: str = "") -> None:
    headings = (
        "原文范围与版本", "适用的全局约束", "进入本章前的连续状态", "本章完整故事",
        "涉及人物与关系", "相关全局故事弧", "本章在故事弧中的位置", "原文事实与来源依据",
        "因果事件与故事原子", "改编取舍与理由", "完整节拍序列", "连续故事底稿",
        "伏笔、回收与未解决事项", "歧义与风险", "本章结束状态", "向下一章的交接",
    )
    body = "# CH-0001 章节故事底稿\n\n" + "\n\n".join(f"## {heading}\n\n已验证内容" for heading in headings)
    write_markdown(path, body + extra + "\n")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_v4_control_fixture(root: Path) -> None:
    internal = root / "00-control/internal"
    write_markdown(root / "project-brief.md", "# 项目简报\n\n## 已识别\n\n原文与输出目录已确认。\n")
    write_json(internal / "project-config.json", {"layout_version": 4, "project_id": "BOOK-V4-001"})
    write_json(
        internal / "workflow-state.json",
        {
            "project_id": "BOOK-V4-001",
            "layout_version": 4,
            "current_step": 0,
            "steps": {f"step_{step:02d}": {"status": "pending"} for step in range(7)},
            "approved_artifacts": [],
            "pending_decisions": [],
            "revision_history": [],
        },
    )
    write_json(internal / "package-manifest.json", {"layout_version": 4, "step_outputs": {}})
```

- [ ] **Step 5: Run focused and legacy tests**

```powershell
python -B -m unittest tests.unit.test_layout_v4 tests.unit.test_layout_version tests.unit.test_workflow_state -v
git diff --check
```

Expected: PASS. Review `git status --short`; do not commit.

---

### Task 2: Replace one-question intake with one consolidated project brief

**Files:**
- Create: `skills/ebook-adaptation/scripts/project_brief.py`
- Create: `tests/unit/test_project_brief.py`
- Modify: `skills/ebook-adaptation/scripts/intake_readiness.py`
- Modify: `tests/unit/test_intake_readiness.py`
- Modify: `tests/helpers/v4_fixtures.py`

**Interfaces:**
- Consumes: internal project configuration dictionary.
- Produces: `collect_initial_brief(config) -> dict`, `render_project_brief(config) -> str`, `apply_brief_answers(config, answers, basis, updated_at) -> dict`, and `check_readiness(config, checkpoint) -> dict` for intentionally deferred later fields.

- [ ] **Step 1: Write failing consolidated-intake tests**

```python
class ProjectBriefTests(unittest.TestCase):
    def test_collects_all_initial_decisions_in_four_groups(self):
        report = collect_initial_brief({})
        self.assertEqual(
            ["source", "creative", "visual", "production"],
            [group["group_id"] for group in report["groups"]],
        )
        self.assertGreater(len(report["must_confirm"]), 1)

    def test_rendered_brief_is_markdown_without_json_or_internal_paths(self):
        markdown = render_project_brief({})
        self.assertIn("# 项目简报", markdown)
        self.assertIn("## 必须确认", markdown)
        self.assertNotIn("00-control/internal", markdown)
        self.assertNotIn("```json", markdown)

    def test_approved_recommendations_resolve_in_one_recording_pass(self):
        config: dict = {}
        apply_brief_answers(
            config,
            {"creative_brief.language": "zh-CN", "visual_brief.aspect_ratio": "9:16"},
            basis="assistant_proposal_approved",
            updated_at="2026-08-04T00:00:00+08:00",
        )
        self.assertEqual("zh-CN", config["creative_brief"]["language"]["value"])
        self.assertEqual("9:16", config["visual_brief"]["aspect_ratio"]["value"])
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_project_brief tests.unit.test_intake_readiness -v
```

Expected: FAIL because the current code always truncates questions to one and has no Markdown brief renderer.

- [ ] **Step 3: Implement grouped intake and Markdown rendering**

Use exactly four ordered requirement groups:

```python
INITIAL_GROUPS = (
    ("source", ("project.package_root", "source_scope.selected_source", "source_scope.adaptation_scope", "source_scope.adaptation_mode")),
    ("creative", ("creative_brief.language", "creative_brief.narration_mode", "creative_brief.dialogue_policy")),
    ("visual", ("visual_brief.visual_medium", "visual_brief.art_style", "visual_brief.realism_level")),
    ("production", ("release_brief.platforms", "visual_brief.aspect_ratio", "visual_brief.resolution", "production_brief.generation_method", "episode_brief.duration_preference")),
)
```

`collect_initial_brief` returns every unresolved field, not a one-item slice. `render_project_brief` renders `已识别`, `建议采用`, `必须确认`, and `主动延后`. `apply_brief_answers` loops over a complete answer mapping and calls the existing answer-recording logic without losing per-field basis/history.

```python
def apply_brief_answers(
    config: dict[str, object],
    answers: dict[str, object],
    basis: str,
    updated_at: str,
) -> dict[str, object]:
    for dotted_path, value in answers.items():
        record_answer(config, dotted_path, value, basis, updated_at)
    return config
```

Keep later `check_readiness` only for fields explicitly marked `deferred`; it returns the single blocking decision at the moment of use, not a startup questionnaire.

- [ ] **Step 4: Verify GREEN**

```powershell
python -B -m unittest tests.unit.test_project_brief tests.unit.test_intake_readiness tests.unit.test_validate_step_v3 -v
git diff --check
```

Expected: PASS, including legacy v3 tests. Review the diff; do not commit.

---

### Task 3: Add the package-local disk workspace, exact handoff, and resume state

**Files:**
- Create: `skills/ebook-adaptation/scripts/pipeline_runtime.py`
- Create: `tests/unit/test_pipeline_runtime.py`
- Modify: `skills/ebook-adaptation/scripts/workflow_state.py`
- Modify: `tests/helpers/v4_fixtures.py`

**Interfaces:**
- Consumes: v4 package root, Step number, and the package manifest's preceding-Step artifact entries.
- Produces: `begin_step(root, step, run_id) -> Path`, `load_active_run(root) -> dict | None`, `build_step_inputs(root, step) -> list[dict]`, `publish_markdown_outputs(root, step, run_dir, outputs) -> list[dict]`, and `next_action(state) -> dict`.

- [ ] **Step 1: Write failing disk-runtime tests**

```python
class PipelineRuntimeTests(unittest.TestCase):
    def test_begin_step_persists_a_package_local_active_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            run_dir = begin_step(root, 1, "RUN-20260804-001")
            self.assertEqual(
                root / "00-control/internal/workspace/RUN-20260804-001/STEP-01",
                run_dir,
            )
            self.assertEqual(1, load_active_run(root)["step"])

    def test_step_inputs_are_only_the_immediate_predecessor_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            chapter = write_markdown(root / "01-source/chapters/CH-0001/chapter-source.md", "# CH-0001\n")
            manifest_path = root / "00-control/internal/package-manifest.json"
            manifest = read_json(manifest_path)
            manifest["step_outputs"]["step_01"] = [
                {"step": 1, "path": chapter.relative_to(root).as_posix(), "sha256": sha256_file(chapter)}
            ]
            write_json(manifest_path, manifest)
            inputs = build_step_inputs(root, 2)
            self.assertTrue(inputs)
            self.assertEqual({1}, {item["step"] for item in inputs})

    def test_publish_rejects_json_and_candidates_outside_run_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_control_fixture(root)
            run_dir = begin_step(root, 1, "RUN-20260804-002")
            with self.assertRaisesRegex(ValueError, "public outputs must be Markdown or TXT"):
                publish_markdown_outputs(root, 1, run_dir, {"01-source/leak.json": run_dir / "drafts/leak.json"})
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_pipeline_runtime -v
```

Expected: FAIL because no disk runtime exists.

- [ ] **Step 3: Implement deterministic run directories and routing**

`begin_step` creates this exact tree on disk and writes the active-run record:

```python
def begin_step(root: Path, step: int, run_id: str) -> Path:
    run_dir = internal_root(root) / "workspace" / run_id / f"STEP-{step:02d}"
    for name in ("drafts", "intermediate"):
        (run_dir / name).mkdir(parents=True, exist_ok=True)
    inputs = build_step_inputs(root, step)
    write_json(run_dir / "input-manifest.json", {"step": step, "inputs": inputs})
    write_json(internal_root(root) / "active-run.json", {"run_id": run_id, "step": step, "run_dir": run_dir.relative_to(root).as_posix()})
    return run_dir
```

`publish_markdown_outputs` verifies each source is inside `run_dir`, each target is a declared Step content directory, and each suffix is `.md` or `.txt`. Write each destination through a sibling temporary file followed by `Path.replace`; update the package manifest only after every destination succeeds.

`next_action` returns one of `run_step`, `await_review`, `blocked`, or `complete`. Steps 0/1/3 auto-advance; Steps 2/4/5/6 stop at `needs_review`.

- [ ] **Step 4: Verify focused behavior**

```powershell
python -B -m unittest tests.unit.test_pipeline_runtime tests.unit.test_workflow_state -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 4: Define parsable, self-contained Markdown contracts

**Files:**
- Create: `skills/ebook-adaptation/scripts/markdown_contract.py`
- Create: `skills/ebook-adaptation/references/self-contained-markdown-contract.md`
- Create: `tests/unit/test_markdown_contract.py`

**Interfaces:**
- Consumes: a Markdown path and document kind.
- Produces: `parse_sections(text) -> dict[str, str]`, `parse_stable_blocks(text) -> dict[str, dict]`, `render_required_sections(kind, sections) -> str`, and `validate_self_contained_document(path, kind, global_version=None) -> ValidationReport`.

- [ ] **Step 1: Write failing parser and completeness tests**

```python
class MarkdownContractTests(unittest.TestCase):
    def test_foundation_requires_all_local_semantic_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter-foundation.md"
            write_markdown(path, "# CH-0001\n\n## 完整节拍序列\n\n### BEAT-0001\n\n- 内容：抵达车站\n")
            report = validate_self_contained_document(path, "chapter_foundation")
            self.assertIn("missing section: 连续故事底稿", report.errors)
            self.assertIn("missing section: 向下一章的交接", report.errors)

    def test_stable_ids_have_readable_labels_and_meaning(self):
        text = "## 因果事件与故事原子\n\n### ATOM-SRC-0001\n\n- 事件：主角发现信件\n- 结果：决定离开\n"
        blocks = parse_stable_blocks(text)
        self.assertEqual("主角发现信件", blocks["ATOM-SRC-0001"]["事件"])

    def test_rejects_semantics_delegated_to_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chapter-foundation.md"
            write_complete_foundation(path, extra="\n节拍详情见 beats.json。\n")
            report = validate_self_contained_document(path, "chapter_foundation")
            self.assertIn("semantic content delegated to machine file", report.errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_markdown_contract -v
```

Expected: FAIL because the Markdown parser and contracts do not exist.

- [ ] **Step 3: Implement explicit required-section maps**

```python
REQUIRED_SECTIONS = {
    "chapter_source": ("原文版本", "章节范围", "完整章节文本", "提取风险", "前后章节"),
    "chapter_story": ("完整故事", "人物与关系", "事实与来源", "因果故事原子", "跨章故事线", "进入状态", "离开状态", "下一章交接"),
    "chapter_foundation": ("原文范围与版本", "适用的全局约束", "进入本章前的连续状态", "本章完整故事", "涉及人物与关系", "相关全局故事弧", "本章在故事弧中的位置", "原文事实与来源依据", "因果事件与故事原子", "改编取舍与理由", "完整节拍序列", "连续故事底稿", "伏笔、回收与未解决事项", "歧义与风险", "本章结束状态", "向下一章的交接"),
    "chapter_screenplay": ("适用底稿", "进入状态", "场景剧本", "对白与来源", "动作声明", "离开状态", "跨章交接"),
    "chapter_storyboard": ("剧本上下文", "适用实体与全局风格", "镜头顺序", "节点分组", "连续性"),
    "video_node_task": ("节点目标", "故事位置", "角色地点与道具", "首帧", "动作", "摄影机", "声音与对白", "全局画面约束", "进入状态", "离开状态", "相邻节点交接", "负面约束", "风险与降级方案"),
}


def render_required_sections(kind: str, sections: dict[str, str]) -> str:
    required = REQUIRED_SECTIONS[kind]
    missing = [heading for heading in required if not sections.get(heading, "").strip()]
    if missing:
        raise ValueError(f"missing required sections: {', '.join(missing)}")
    return "\n\n".join(f"## {heading}\n\n{sections[heading].strip()}" for heading in required) + "\n"
```

Parse level-2 headings and level-3 stable-ID blocks. Require a non-empty readable field for every referenced ID. Reject prose that delegates required sections to `.json` or `.jsonl`. Allow internal-file references only inside an explicitly machine-evidence section that is not needed for comprehension.

- [ ] **Step 4: Verify GREEN**

```powershell
python -B -m unittest tests.unit.test_markdown_contract tests.unit.test_validation_helpers -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 5: Implement v4 Step 0 and Step 1 with chapter-source Markdown

**Files:**
- Modify: `skills/ebook-adaptation/scripts/validators/step_00.py`
- Modify: `skills/ebook-adaptation/scripts/validators/step_01.py`
- Modify: `skills/ebook-adaptation/scripts/validate_step.py`
- Modify: `tests/helpers/v4_fixtures.py`
- Create: `tests/unit/test_step_00_v4.py`
- Create: `tests/unit/test_step_01_v4.py`

**Interfaces:**
- Consumes: internal v4 control files and public `project-brief.md`/`chapter-source.md` documents.
- Produces: Step 0/1 `ValidationReport` results, internal Step indexes registered in `package-manifest.json`, and fixture builders `build_v4_step_zero_fixture(root)`/`build_v4_step_one_fixture(root)`.

- [ ] **Step 1: Write failing Step 0/1 tests**

```python
class StepOneV4Tests(unittest.TestCase):
    def test_accepts_complete_chapter_source_markdown_and_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            self.assertEqual([], validate_step(root, 1).errors)

    def test_rejects_chapter_text_that_exists_only_in_internal_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            chapter = root / "01-source/chapters/CH-0001/chapter-source.md"
            chapter.write_text("# CH-0001\n\n## 原文版本\n\nSRC-001\n", encoding="utf-8")
            self.assertIn("missing section: 完整章节文本", validate_step(root, 1).errors)

    def test_rejects_public_json_anywhere_in_content_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_one_fixture(root)
            write_json(root / "01-source/chapters/CH-0001/manifest.json", {})
            self.assertIn("machine file outside internal root", validate_step(root, 1).errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_step_00_v4 tests.unit.test_step_01_v4 -v
```

Expected: FAIL because current validators require v3 root JSON and four split chapter files.

- [ ] **Step 3: Add a v4 validation branch without weakening v3 audit**

For layout 4, Step 0 requires:

```text
project-brief.md
00-control/internal/project-config.json
00-control/internal/workflow-state.json
00-control/internal/package-manifest.json
```

Step 1 requires one `chapter-source.md` per indexed chapter and internal `indices/step-01.json`. Validate exact chapter order, original-source hash, derived-cache hash, complete non-overlapping coverage, predecessor/successor links, and the chapter-source required sections. Do not require public `source.txt`, `structure.json`, `segments.jsonl`, or `manifest.json` in v4.

- [ ] **Step 4: Verify v4 and v3 behavior**

```powershell
python -B -m unittest tests.unit.test_step_00_v4 tests.unit.test_step_01_v4 tests.unit.test_validate_step_v3 tests.unit.test_step_01_source_preparation -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 6: Implement v4 Step 2 chapter stories and the global story canon

**Files:**
- Modify: `skills/ebook-adaptation/scripts/validators/step_02.py`
- Modify: `skills/ebook-adaptation/scripts/story_integrity.py`
- Modify: `tests/helpers/v4_fixtures.py`
- Create: `tests/unit/test_step_02_v4.py`

**Interfaces:**
- Consumes: validated Step 1 chapter-source Markdown and internal source anchors.
- Produces: per-chapter `chapter-story.md`, `02-story/global-story-canon.md`, `reviews/story-understanding-review.md`, internal `indices/step-02.json` plus freeze/approval evidence, and `build_v4_step_two_fixture(root)`.

- [ ] **Step 1: Write failing story-understanding tests**

```python
class StepTwoV4Tests(unittest.TestCase):
    def test_accepts_self_contained_chapter_stories_and_global_canon(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            self.assertEqual([], validate_step(root, 2).errors)

    def test_rejects_atom_present_only_in_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            story = root / "02-story/chapters/CH-0001/chapter-story.md"
            story.write_text(story.read_text(encoding="utf-8").replace("### ATOM-SRC-0001", "### 删除的原子"), encoding="utf-8")
            self.assertIn("indexed story atom missing from Markdown", validate_step(root, 2).errors)

    def test_rejects_global_arc_or_climax_not_explained_in_global_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_two_fixture(root)
            canon = root / "02-story/global-story-canon.md"
            canon.write_text("# 全局故事权威\n", encoding="utf-8")
            self.assertIn("global climax missing from Markdown", validate_step(root, 2).errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_step_02_v4 -v
```

Expected: FAIL because Step 2 currently depends on public facts/atoms JSONL and a JSON global register.

- [ ] **Step 3: Make Markdown the Step 2 semantic authority**

Validate fact/event/atom blocks parsed from each chapter story. Internal `indices/step-02.json` may contain only IDs, Markdown anchors, source anchor offsets, order, and hashes. Require `global-story-canon.md` sections for actors/aliases, relationships, timeline, story arcs, climax, setup/payoff, global continuity, and unresolved ambiguity.

Freeze `chapter-story.md`, `global-story-canon.md`, and the review Markdown by path/hash inside the internal freeze record. Keep the state at `needs_review`; create only one `story_understanding` decision.

- [ ] **Step 4: Verify v4 and retained source-integrity checks**

```powershell
python -B -m unittest tests.unit.test_step_02_v4 tests.unit.test_step_02_story_understanding tests.unit.test_decision_index -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 7: Implement v4 Step 3 self-contained chapter foundations

**Files:**
- Modify: `skills/ebook-adaptation/scripts/validators/step_03.py`
- Modify: `tests/helpers/v4_fixtures.py`
- Create: `tests/unit/test_step_03_v4.py`

**Interfaces:**
- Consumes: the approved Step 2 chapter stories, global story canon, freeze identity, and approval decision.
- Produces: one `03-foundation/chapters/CH-*/chapter-foundation.md` per source chapter, an internal pointer/hash index, and `build_v4_step_three_fixture(root, chapter_count=1)`.

- [ ] **Step 1: Write failing foundation tests**

```python
class StepThreeV4Tests(unittest.TestCase):
    def test_accepts_foundation_with_arc_atoms_decisions_beats_and_handoffs_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            self.assertEqual([], validate_step(root, 3).errors)

    def test_rejects_beats_that_exist_only_in_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root)
            foundation = root / "03-foundation/chapters/CH-0001/chapter-foundation.md"
            foundation.write_text(foundation.read_text(encoding="utf-8").replace("### BEAT-0001", "### 缺失节拍"), encoding="utf-8")
            self.assertIn("indexed beat missing from Markdown", validate_step(root, 3).errors)

    def test_rejects_cross_chapter_handoff_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_three_fixture(root, chapter_count=2)
            replace_section(root / "03-foundation/chapters/CH-0002/chapter-foundation.md", "进入本章前的连续状态", "地点：错误地点")
            self.assertIn("chapter handoff mismatch CH-0001 -> CH-0002", validate_step(root, 3).errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_step_03_v4 -v
```

Expected: FAIL because current Step 3 semantics are split among graph, disposition, beat, omission, bridge, and continuity JSON/JSONL files.

- [ ] **Step 3: Parse and validate the chapter foundation as authority**

Require the sixteen approved sections from the specification. Parse `ATOM-SRC-*`, `ATOM-ADP-*`, and `BEAT-*` blocks from Markdown. Prove every approved source atom has exactly one disposition, every retained/deferred atom maps to declared beats, bridge atoms are bounded, the approved climax has not moved, and adjacent chapter exit/entry states are identical.

Internal `indices/step-03.json` contains only ordered IDs, Markdown anchors, upstream hashes, and validation evidence. Step 3 ends at `completed` and does not create a review item.

- [ ] **Step 4: Verify focused and legacy validators**

```powershell
python -B -m unittest tests.unit.test_step_03_v4 tests.unit.test_step_03_adaptation_design -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 8: Implement v4 Step 4 self-contained chapter screenplays

**Files:**
- Modify: `skills/ebook-adaptation/scripts/validators/step_04.py`
- Modify: `tests/helpers/v4_fixtures.py`
- Create: `tests/unit/test_step_04_v4.py`

**Interfaces:**
- Consumes: all Step 3 chapter foundations and confirmed creative settings.
- Produces: one `chapter-screenplay.md` per chapter, `reviews/screenplay-review.md`, internal scene/dialogue/action indexes that point back into Markdown, and `build_v4_step_four_fixture(root)`.

- [ ] **Step 1: Write failing screenplay tests**

```python
class StepFourV4Tests(unittest.TestCase):
    def test_accepts_screenplay_with_context_scenes_dialogue_actions_and_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            self.assertEqual([], validate_step(root, 4).errors)

    def test_rejects_dialogue_only_present_in_internal_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            screenplay = root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md"
            screenplay.write_text(screenplay.read_text(encoding="utf-8").replace("### DIALOGUE-0001", "### 缺失对白"), encoding="utf-8")
            self.assertIn("indexed dialogue missing from Markdown", validate_step(root, 4).errors)

    def test_rejects_camera_or_prompt_fields_in_screenplay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_four_fixture(root)
            append_text(root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md", "\n镜头运动：推镜\n")
            self.assertIn("production field forbidden in screenplay", validate_step(root, 4).errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_step_04_v4 -v
```

Expected: FAIL because the current validator treats JSON scene/dialogue/action ledgers as semantic authority.

- [ ] **Step 3: Validate screenplay semantics directly from Markdown**

Parse `SCENE-*`, `DIALOGUE-*`, and `CLAIM-*` blocks from each screenplay. Require goal, conflict, one observable main action, dialogue provenance, start/end state, beat/source references, and chapter handoff. Retain the prohibition on camera, framing, lens, prompt, duration, aspect ratio, resolution, and platform fields.

The internal index stores only IDs, Markdown anchors, source anchors, order, and hashes. The Step ends at one `screenplay` review decision.

- [ ] **Step 4: Verify GREEN**

```powershell
python -B -m unittest tests.unit.test_step_04_v4 tests.unit.test_step_04_screenplay -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 9: Implement the global Markdown entity bible with a minimal internal registry

**Files:**
- Modify: `skills/ebook-adaptation/scripts/validators/step_05.py`
- Modify: `tests/helpers/v4_fixtures.py`
- Create: `tests/unit/test_step_05_v4.py`

**Interfaces:**
- Consumes: approved chapter screenplays and confirmed visual settings.
- Produces: public `entity-bible.md`/`entity-bible-review.md`, internal registry records containing ID, kind, Markdown anchor, approved hash, and appearances, and `build_v4_step_five_fixture(root, approved)`.

- [ ] **Step 1: Write failing entity-authority tests**

```python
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
            bible.write_text(bible.read_text(encoding="utf-8").replace("SCENE-0001", "SCENE-REMOVED"), encoding="utf-8")
            self.assertIn("entity appearance missing from Markdown", validate_step(root, 5).errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_step_05_v4 -v
```

Expected: FAIL because current candidate/cards/appearance semantics are split across public JSONL/JSON files.

- [ ] **Step 3: Make the entity bible the single global semantic source**

Parse candidate decisions, provisional cards, source-locked details, visualization inferences, stable entities, and scene appearances from Markdown. Before approval, forbid stable IDs in both Markdown and registry. After approval, permit an internal registry with this shape only:

```json
{
  "entity_id": "CHAR-001",
  "kind": "character",
  "markdown_path": "05-entity-bible/entity-bible.md",
  "markdown_anchor": "CHAR-001",
  "approved_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "scene_ids": ["SCENE-0001"]
}
```

Reject descriptive prose in the registry. Prove reciprocal appearances against screenplay scenes and the Markdown entity section. Stop at one `entity_bible` review.

- [ ] **Step 4: Verify GREEN**

```powershell
python -B -m unittest tests.unit.test_step_05_v4 tests.unit.test_step_05_entity_bible -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 10: Implement self-contained storyboards and standalone video-node tasks

**Files:**
- Modify: `skills/ebook-adaptation/scripts/compile_video_node.py`
- Modify: `skills/ebook-adaptation/scripts/validators/step_06.py`
- Modify: `tests/helpers/v4_fixtures.py`
- Create: `tests/unit/test_step_06_v4.py`
- Modify: `tests/unit/test_compile_video_node.py`

**Interfaces:**
- Consumes: approved screenplay Markdown, approved entity bible, global style/project settings, and exact internal indexes.
- Produces: `build_node_sections(node, shots, screenplay_blocks, entity_snapshots, project_view) -> dict[str, str]`, `render_video_node_task(node, shots, screenplay_blocks, entity_snapshots, project_view) -> str`, public chapter storyboards and node-task Markdown, internal deterministic compiled task JSON, and `build_v4_step_six_fixture(root)`.

- [ ] **Step 1: Write failing standalone-node tests**

```python
class StepSixV4Tests(unittest.TestCase):
    def test_video_node_markdown_is_standalone_and_matches_global_entities(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            self.assertEqual([], validate_step(root, 6).errors)

    def test_compiled_json_is_internal_and_public_node_remains_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            self.assertTrue((root / "00-control/internal/compiled-tasks/NODE-000001.json").exists())
            self.assertFalse((root / "06-video-package/nodes/NODE-000001/compiled-task.json").exists())
            node = (root / "06-video-package/nodes/NODE-000001/video-node-task.md").read_text(encoding="utf-8")
            self.assertIn("## 角色地点与道具", node)
            self.assertIn("## 全局画面约束", node)

    def test_rejects_node_entity_snapshot_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_v4_step_six_fixture(root)
            node_path = root / "06-video-package/nodes/NODE-000001/video-node-task.md"
            node_path.write_text(node_path.read_text(encoding="utf-8").replace("深色短发", "银色长发"), encoding="utf-8")
            self.assertIn("node global entity snapshot drift", validate_step(root, 6).errors)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_step_06_v4 tests.unit.test_compile_video_node -v
```

Expected: FAIL because compiled JSON currently lives beside the public node and the public task is derived from JSON rather than independently complete.

- [ ] **Step 3: Add deterministic Markdown rendering and internal compilation**

Keep `compile_video_node` deterministic. Add a renderer with explicit inputs:

```python
def build_node_sections(
    node: dict,
    shots: list[dict],
    screenplay_blocks: dict[str, dict],
    entity_snapshots: list[dict],
    project_view: dict,
) -> dict[str, str]:
    entity_text = "\n".join(
        f"- {item['entity_id']} | {item['name']} | {item['description']}"
        for item in entity_snapshots
    )
    action_text = "\n".join(f"- {shot['shot_id']}: {shot['action_predicate']}" for shot in shots)
    dialogue_text = "\n".join(
        f"- {block_id}: {block['text']}"
        for block_id, block in screenplay_blocks.items()
    ) or "- 无对白"
    return {
        "节点目标": node["goal"],
        "故事位置": node["story_position"],
        "角色地点与道具": entity_text,
        "首帧": node["static_first_frame"],
        "动作": action_text,
        "摄影机": node["camera"],
        "声音与对白": dialogue_text,
        "全局画面约束": project_view["visual_style"],
        "进入状态": node["start_state"],
        "离开状态": node["end_state"],
        "相邻节点交接": node["handoff"],
        "负面约束": node["negative_prompt"],
        "风险与降级方案": node["fallback"],
    }


def render_video_node_task(
    node: dict,
    shots: list[dict],
    screenplay_blocks: dict[str, dict],
    entity_snapshots: list[dict],
    project_view: dict,
) -> str:
    sections = build_node_sections(node, shots, screenplay_blocks, entity_snapshots, project_view)
    return render_required_sections("video_node_task", sections)
```

Write the compiled JSON only to `00-control/internal/compiled-tasks/NODE-*.json`. Validate that each public node expands all referenced global entities/styles exactly, covers its shots once, preserves action/dialogue/state, and has complete adjacency plus fallback. `chapter-storyboard.md` must contain the chapter's complete ordered shot/node plan.

- [ ] **Step 4: Verify GREEN**

```powershell
python -B -m unittest tests.unit.test_step_06_v4 tests.unit.test_step_06_video_package tests.unit.test_compile_video_node -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 11: Rewrite the controller and Worker contracts around v4 disk artifacts

**Files:**
- Modify: `skills/ebook-adaptation/SKILL.md`
- Modify: `skills/ebook-adaptation/references/common-contract.md`
- Modify: `skills/ebook-adaptation/references/project-intake.md`
- Modify: `skills/ebook-adaptation/references/artifact-layout.md`
- Modify: `skills/ebook-adaptation/references/subagent-protocol.md`
- Create: `skills/ebook-adaptation/references/user-response-contract.md`
- Modify: `skills/ebook-adaptation-prepare-source/SKILL.md`
- Modify: `skills/ebook-adaptation-prepare-source/references/source-preparation-contract.md`
- Modify: `skills/ebook-adaptation-understand-story/SKILL.md`
- Modify: `skills/ebook-adaptation-understand-story/references/story-understanding-contract.md`
- Modify: `skills/ebook-adaptation-design-story/SKILL.md`
- Modify: `skills/ebook-adaptation-design-story/references/adaptation-design-contract.md`
- Modify: `skills/ebook-adaptation-write-screenplay/SKILL.md`
- Modify: `skills/ebook-adaptation-write-screenplay/references/screenplay-contract.md`
- Modify: `skills/ebook-adaptation-build-entity-bible/SKILL.md`
- Modify: `skills/ebook-adaptation-build-entity-bible/references/entity-bible-contract.md`
- Modify: `skills/ebook-adaptation-build-video-package/SKILL.md`
- Modify: `skills/ebook-adaptation-build-video-package/references/video-package-contract.md`
- Modify: all seven `skills/*/agents/openai.yaml`
- Modify: `tests/unit/test_orchestration_contracts.py`
- Create: `tests/unit/test_user_response_contract.py`

**Interfaces:**
- Consumes: the deterministic runtime and document contracts from Tasks 1–10.
- Produces: discoverable Skill instructions that enforce one brief, disk handoffs, public Markdown-only responses, six Workers, and four gates.

- [ ] **Step 1: Write failing static contract tests**

```python
class UserResponseContractTests(unittest.TestCase):
    def test_controller_requires_one_consolidated_brief_and_auto_advance(self):
        text = controller_skill_text()
        self.assertIn("一次性项目简报", text)
        self.assertIn("自动推进到下一个审核点", text)
        self.assertNotIn("每轮只询问一个决策主题", text)

    def test_controller_loads_user_response_contract(self):
        self.assertIn("user-response-contract.md", controller_skill_text())

    def test_every_worker_declares_disk_input_and_self_contained_markdown_output(self):
        for path in worker_skill_paths():
            text = path.read_text(encoding="utf-8")
            self.assertIn("从磁盘读取", text, path.name)
            self.assertIn("自包含 Markdown", text, path.name)

    def test_public_layout_has_no_json_paths(self):
        layout = artifact_layout_text()
        public_part, internal_part = layout.split("00-control/internal/", 1)
        self.assertNotRegex(public_part, r"\.jsonl?\b")
        self.assertIn("workflow-state.json", internal_part)
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_user_response_contract tests.unit.test_orchestration_contracts -v
```

Expected: FAIL because current Skills require per-turn questions, layout v3, and split JSON semantic artifacts.

- [ ] **Step 3: Rewrite the controller contract**

The controller must explicitly say:

```text
1. Read project files and render one consolidated project brief.
2. After approval, execute automatic Steps continuously until the next review gate.
3. At each Step, build the assignment only from the immediate predecessor registered in package-manifest.json.
4. Keep drafts, handoffs, validations, JSON, hashes, and logs inside 00-control/internal/.
5. Publish only validated Markdown/TXT to user content directories.
6. In normal replies show concise progress or a Markdown review card; never dump machine records.
```

The new `user-response-contract.md` defines the exact progress, review, and blocker response shapes and forbids JSON/internal-path output in ordinary execution.

- [ ] **Step 4: Rewrite each Worker around one primary Markdown artifact type**

Each Worker contract names exact disk inputs, public Markdown outputs, internal workspace, validator, and stop condition. Remove instructions that make facts, atoms, beats, screenplay semantics, entity descriptions, or node prompts authoritative in public JSON/JSONL. Preserve the original source-lock, approval, stable-ID, and rollback safeguards.

Regenerate each `agents/openai.yaml` description/default prompt so the controller says layout v4 and Workers describe their self-contained Markdown responsibility.

- [ ] **Step 5: Verify static contracts and Skill metadata**

```powershell
python -B -m unittest tests.unit.test_user_response_contract tests.unit.test_orchestration_contracts -v
$validator = Join-Path $env:USERPROFILE '.codex\skills\.system\skill-creator\scripts\quick_validate.py'
Get-ChildItem .\skills -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } | ForEach-Object {
  python -B $validator $_.FullName
  if ($LASTEXITCODE -ne 0) { throw "Skill validation failed: $($_.FullName)" }
}
git diff --check
```

Expected: all contract and Skill validation checks PASS. Review the diff; do not commit.

---

### Task 12: Add explicit v3-to-v4 migration without source writes

**Files:**
- Create: `skills/ebook-adaptation/scripts/migrate_v3_to_v4.py`
- Create: `tests/unit/test_migrate_v3_to_v4.py`
- Modify: `skills/ebook-adaptation/scripts/layout_version.py`
- Modify: `skills/ebook-adaptation/SKILL.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: a validated read-only layout v3 package and a distinct empty destination.
- Produces: `build_migration_plan(v3_root, v4_root) -> dict` and `apply_migration(v3_root, v4_root) -> dict`.

- [ ] **Step 1: Write failing migration tests**

```python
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
            self.assertIn("03-foundation/chapters/CH-0001/chapter-foundation.md", plan["public_outputs"])

    def test_apply_never_changes_the_v3_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            v3 = base / "v3"
            v4 = base / "v4"
            build_v3_story_fixture(v3)
            before = tree_hashes(v3)
            apply_migration(v3, v4)
            self.assertEqual(before, tree_hashes(v3))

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
```

- [ ] **Step 2: Run and verify RED**

```powershell
python -B -m unittest tests.unit.test_migrate_v3_to_v4 -v
```

Expected: FAIL because no v3-to-v4 migration exists.

- [ ] **Step 3: Implement plan-first, destination-only migration**

Reuse the existing distinct/non-nested destination guard. Build all migrated files under a sibling staging directory. Aggregate v3 chapter source, story, foundation, screenplay, entity, and node records into the exact v4 Markdown templates; move all machine evidence under the v4 internal directory; preserve original paths/hashes, stable IDs, approvals, and old-to-new path mappings.

Only rename the staging directory to the requested destination after all v4 validators pass. If any required semantic field cannot be represented, raise before publishing the destination.

- [ ] **Step 4: Verify migration and legacy immutability**

```powershell
python -B -m unittest tests.unit.test_migrate_v3_to_v4 tests.unit.test_migrate_v2_to_v3 tests.unit.test_layout_version -v
git diff --check
```

Expected: PASS. Review the diff; do not commit.

---

### Task 13: Prove the complete v4 pipeline and forward-test the revised Skills

**Files:**
- Create: `tests/integration/validate_v4_full_pipeline.py`
- Create: `tests/pressure/v4/support.py`
- Create: `tests/pressure/v4/validate_markdown_self_containment.py`
- Create: `tests/pressure/v4/validate_internal_convergence.py`
- Create: `tests/pressure/v4/validate_resume_and_reviews.py`
- Modify: `README.md`
- Modify: `docs/superpowers/specs/2026-08-04-ebook-adaptation-v4-self-contained-pipeline-design.md` only if verified implementation details require a factual correction

**Interfaces:**
- Consumes: all v4 runtime, validators, Skills, and fixtures.
- Produces: a validated Step 0–6 fixture, pressure checks, user-facing documentation, and fresh-context behavioral evidence.

- [ ] **Step 1: Write the failing full-pipeline integration test**

```python
def assert_standalone_node(path: Path) -> None:
    report = validate_self_contained_document(path, "video_node_task")
    if report.errors:
        raise AssertionError(report.errors)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "adaptation-package"
        build_v4_step_six_fixture(root)
        for step in range(7):
            report = validate_step(root, step)
            if report.errors:
                raise AssertionError(f"step {step}: {report.errors}")
        violations = machine_file_violations(root)
        if violations:
            raise AssertionError(f"public machine files: {violations}")
        assert_standalone_node(root / "06-video-package/nodes/NODE-000001/video-node-task.md")
    return 0
```

- [ ] **Step 2: Run and verify RED before completing fixtures/integration glue**

```powershell
python -B .\tests\integration\validate_v4_full_pipeline.py
```

Expected: FAIL at the first missing v4 fixture, contract, or route.

- [ ] **Step 3: Complete the integration and pressure suite**

The three pressure scripts must assert:

```text
validate_markdown_self_containment.py
  Every indexed story atom, beat, dialogue, action, entity, shot, and node has readable Markdown ownership.

validate_internal_convergence.py
  Every JSON/JSONL file is below 00-control/internal/ and no public Markdown delegates required meaning to it.

validate_resume_and_reviews.py
  A stopped active run resumes from disk; Steps 0/1/3 auto-advance; only Steps 2/4/5/6 await approval.
```

Update README with the v4 user directory, one-brief interaction, four review gates, v3 read-only boundary, and v3-to-v4 migration command. Show only Markdown destinations in the normal usage section.

- [ ] **Step 4: Forward-test the revised Skill with fresh SubAgents**

Run the same three baseline prompts from Task 1 against the revised Skills using fresh SubAgents and disposable packages. Do not include the expected answers or design rationale. Verify directly from their replies and emitted files that:

- intake is consolidated;
- automatic Steps do not ask for “continue”;
- replies do not expose internal JSON/paths/hashes;
- chapter foundation content is together in one self-contained Markdown document;
- all temporary/machine files are on disk below one internal parent;
- the first pause is the correct review gate.

If a SubAgent finds a new loophole, add a focused failing static or pressure test, observe RED, make the smallest Skill change, and rerun that scenario.

- [ ] **Step 5: Run the complete fresh verification**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
python -B -m unittest discover -s .\tests\unit -p 'test_*.py'
python -B .\tests\integration\validate_full_pipeline.py
python -B .\tests\integration\validate_v3_full_pipeline.py
python -B .\tests\integration\validate_v4_full_pipeline.py
Get-ChildItem .\tests\pressure\validate_stage_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
  if ($LASTEXITCODE -ne 0) { throw "Pressure test failed: $($_.FullName)" }
}
Get-ChildItem .\tests\pressure\v3\validate_step_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
  if ($LASTEXITCODE -ne 0) { throw "v3 pressure test failed: $($_.FullName)" }
}
Get-ChildItem .\tests\pressure\v4\validate_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
  if ($LASTEXITCODE -ne 0) { throw "v4 pressure test failed: $($_.FullName)" }
}
git diff --check
git status --short
```

Expected: all commands exit 0, no warnings/errors are ignored, and the final status contains only intended v4 work plus the pre-existing user changes. Do not commit unless the user explicitly asks.

---

## Execution Notes

- Before Task 1, rerun `git status --short` and save the exact pre-existing dirty-file list in the task notes. Use it as a preservation checklist throughout execution.
- A task is complete only after its focused tests pass and `git diff --check` is clean.
- Keep v3 validators/tests operational for audit and migration evidence; new controller write paths must target only v4.
- Do not batch-edit multiple Worker Skills before the earlier Worker's tests pass. Each Worker should complete its RED-GREEN-REFACTOR cycle independently.
