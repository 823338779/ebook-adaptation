"""Shared test fixtures for layout-v4 packages."""

from __future__ import annotations

import json
import hashlib
import re
import struct
import zlib
from pathlib import Path


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def write_markdown(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def write_png(path: Path, width: int = 1280, height: int = 720) -> Path:
    """Write a small valid RGB PNG without external test dependencies."""
    path.parent.mkdir(parents=True, exist_ok=True)

    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))

    rows = b"".join(b"\x00" + b"\x80\x80\x80" * width for _ in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, 1))
        + chunk(b"IEND", b"")
    )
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
        "原文范围与版本",
        "适用的全局约束",
        "进入本章前的连续状态",
        "本章完整故事",
        "涉及人物与关系",
        "相关全局故事弧",
        "本章在故事弧中的位置",
        "原文事实与来源依据",
        "因果事件与故事原子",
        "改编取舍与理由",
        "完整节拍序列",
        "连续故事底稿",
        "伏笔、回收与未解决事项",
        "歧义与风险",
        "本章结束状态",
        "向下一章的交接",
    )
    body = "# CH-0001 章节故事底稿\n\n" + "\n\n".join(
        f"## {heading}\n\n已验证内容" for heading in headings
    )
    write_markdown(path, body + extra + "\n")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_v4_control_fixture(root: Path) -> None:
    internal = root / "00-control" / "internal"
    write_markdown(
        root / "project-brief.md",
        "# 项目简报\n\n## 已识别\n\n原文与输出目录已确认。\n",
    )
    write_json(
        internal / "project-config.json",
        {"layout_version": 4, "project_id": "BOOK-V4-001"},
    )
    write_json(
        internal / "workflow-state.json",
        {
            "project_id": "BOOK-V4-001",
            "layout_version": 4,
            "current_step": 0,
            "steps": {
                f"step_{step:02d}": {"status": "pending"}
                for step in range(7)
            },
            "approved_artifacts": [],
            "pending_decisions": [],
            "revision_history": [],
        },
    )
    write_json(
        internal / "package-manifest.json",
        {
            "layout_version": 4,
            "step_outputs": {
                "step_00": [
                    {
                        "step": 0,
                        "path": "project-brief.md",
                        "sha256": sha256_file(root / "project-brief.md"),
                    }
                ]
            },
        },
    )


def build_v4_step_zero_fixture(root: Path) -> None:
    build_v4_control_fixture(root)
    write_markdown(
        root / "project-brief.md",
        "# 项目简报\n\n"
        "## 已识别\n\n原文、语言和输出目标已识别。\n\n"
        "## 建议采用\n\n采用连续短视频改编。\n\n"
        "## 必须确认\n\n已全部确认。\n\n"
        "## 主动延后\n\n无。\n",
    )
    manifest_path = root / "00-control/internal/package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_00"][0]["sha256"] = sha256_file(
        root / "project-brief.md"
    )
    write_json(manifest_path, manifest)


def build_v4_step_one_fixture(root: Path, chapter_count: int = 1) -> None:
    build_v4_step_zero_fixture(root)
    internal = root / "00-control/internal"
    available_chapters = (
        "第一章\n主角在雨夜抵达车站，发现一封没有署名的信。",
        "第二章\n主角离开车站，在旧仓库找到写信人的徽记。",
    )
    if chapter_count not in {1, 2}:
        raise ValueError("v4 fixture supports one or two chapters")
    chapter_texts = available_chapters[:chapter_count]
    source_text = "\n\n".join(chapter_texts)
    original = write_markdown(internal / "source/original.txt", source_text)
    cache = write_markdown(internal / "source/source-cache.txt", source_text)
    chapter_ids = [f"CH-{position:04d}" for position in range(1, chapter_count + 1)]
    chapters: list[Path] = []
    coverage: list[dict[str, object]] = []
    cursor = 0
    for position, (chapter_id, chapter_text) in enumerate(zip(chapter_ids, chapter_texts)):
        end = cursor + len(chapter_text)
        predecessor = chapter_ids[position - 1] if position else None
        successor = chapter_ids[position + 1] if position + 1 < chapter_count else None
        chapter = write_markdown(
            root / f"01-source/chapters/{chapter_id}/chapter-source.md",
            f"# {chapter_id} 章节原文\n\n"
            "## 原文版本\n\nSRC-v1\n\n"
            f"## 章节范围\n\n第 {cursor} 至 {end} 字符。\n\n"
            f"## 完整章节文本\n\n{chapter_text}\n\n"
            "## 提取风险\n\n无不可逆转换。\n\n"
            f"## 前后章节\n\n前章：{predecessor or '无'}；后章：{successor or '无'}。\n",
        )
        chapters.append(chapter)
        coverage.append(
            {
                "chapter_id": chapter_id,
                "start_ordinal": cursor,
                "end_ordinal": end,
                "chapter_path": chapter.relative_to(root).as_posix(),
                "chapter_sha256": sha256_file(chapter),
                "predecessor_chapter_id": predecessor,
                "successor_chapter_id": successor,
            }
        )
        cursor = end + (2 if position + 1 < chapter_count else 0)
    write_json(
        internal / "indices/step-01.json",
        {
            "selected_source_path": original.relative_to(root).as_posix(),
            "selected_source_sha256": sha256_file(original),
            "source_cache_path": cache.relative_to(root).as_posix(),
            "source_cache_sha256": sha256_file(cache),
            "declared_start_ordinal": 0,
            "declared_end_ordinal": len(source_text),
            "chapter_ids": chapter_ids,
            "coverage": coverage,
        },
    )
    state_path = internal / "workflow-state.json"
    state = read_json(state_path)
    state["current_step"] = 1
    state["steps"]["step_00"]["status"] = "completed"
    state["steps"]["step_01"]["status"] = "completed"
    write_json(state_path, state)
    manifest_path = internal / "package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_01"] = [
        {
            "step": 1,
            "path": chapter.relative_to(root).as_posix(),
            "sha256": sha256_file(chapter),
        }
        for chapter in chapters
    ]
    write_json(manifest_path, manifest)


def build_v4_step_two_fixture(root: Path, chapter_count: int = 1) -> None:
    build_v4_step_one_fixture(root, chapter_count=chapter_count)
    internal = root / "00-control/internal"
    source_path = internal / "source/source-cache.txt"
    source_text = source_path.read_text(encoding="utf-8")
    source_index = read_json(internal / "indices/step-01.json")
    source_coverage = {
        row["chapter_id"]: row for row in source_index["coverage"]
    }
    story_specs = (
        {
            "full": "主角雨夜抵达车站并发现无署名信件。",
            "fact": "主角在雨夜抵达车站",
            "event": "主角发现无署名信件",
            "cause": "主角抵达车站",
            "result": "主角决定调查写信人",
            "arc_progress": "谜题建立",
            "entry": "主角尚未到达车站。",
            "exit": "主角持有信件并决定调查。",
            "handoff": "下一章从调查信件来源开始。",
        },
        {
            "full": "主角循线抵达旧仓库并找到写信人的徽记。",
            "fact": "主角在旧仓库找到徽记",
            "event": "主角找到写信人的徽记",
            "cause": "主角调查信件来源",
            "result": "主角获得写信人身份线索",
            "arc_progress": "身份线索出现",
            "entry": "主角持有信件并决定调查。",
            "exit": "主角持有信件与徽记。",
            "handoff": "下一章可从核验徽记来源开始。",
        },
    )
    chapter_ids = [f"CH-{position:04d}" for position in range(1, chapter_count + 1)]
    stories: list[Path] = []
    story_records: list[dict[str, object]] = []
    for position, (chapter_id, spec) in enumerate(zip(chapter_ids, story_specs), start=1):
        fact_id = f"FACT-{position:06d}"
        atom_id = f"ATOM-SRC-{position:04d}"
        region_id = f"REGION-{chapter_id}-{1:04d}"
        story = write_markdown(
            root / f"02-story/chapters/{chapter_id}/chapter-story.md",
            f"# {chapter_id} 章节故事\n\n"
            f"## 完整故事\n\n{spec['full']}\n\n"
            "## 人物与关系\n\n主角独自行动；写信人身份未知。\n\n"
            f"## 事实与来源\n\n### {fact_id}\n\n- 事实：{spec['fact']}\n- 来源：本章原文\n\n"
            f"## 因果故事原子\n\n### {atom_id}\n\n- 事件：{spec['event']}\n- 原因：{spec['cause']}\n- 结果：{spec['result']}\n\n"
            f"## 原文区域处置\n\n### {region_id}\n\n- 处置：story_bearing\n- 去向：{fact_id}、{atom_id}\n- 理由：本区域包含推动本章因果变化的主要事件。\n\n"
            f"## 跨章故事线\n\n### ARC-001\n\n- 名称：无署名信之谜\n- 进展：{spec['arc_progress']}\n\n"
            f"## 进入状态\n\n{spec['entry']}\n\n"
            f"## 离开状态\n\n{spec['exit']}\n\n"
            f"## 下一章交接\n\n{spec['handoff']}\n",
        )
        stories.append(story)
        raw_excerpt = "主角"
        source_chapter_index = source_text.index(
            "第一章" if position == 1 else "第二章"
        )
        start = source_text.index(raw_excerpt, source_chapter_index)
        end = start + len(raw_excerpt)
        anchor = {
            "path": source_path.relative_to(root).as_posix(),
            "sha256": sha256_file(source_path),
            "start_offset": start,
            "end_offset": end,
        }
        chapter_span = source_coverage[chapter_id]
        region_anchor = {
            "path": source_path.relative_to(root).as_posix(),
            "sha256": sha256_file(source_path),
            "start_offset": chapter_span["start_ordinal"],
            "end_offset": chapter_span["end_ordinal"],
        }
        story_records.append(
            {
                "chapter_id": chapter_id,
                "path": story.relative_to(root).as_posix(),
                "sha256": sha256_file(story),
                "facts": [{"id": fact_id, "markdown_anchor": fact_id, "source_anchor": anchor}],
                "atoms": [{"id": atom_id, "markdown_anchor": atom_id, "source_anchor": anchor}],
                "source_regions": [
                    {
                        "id": region_id,
                        "markdown_anchor": region_id,
                        "source_anchor": region_anchor,
                        "disposition": "story_bearing",
                        "target_ids": [fact_id, atom_id],
                    }
                ],
            }
        )
    climax_atom_id = f"ATOM-SRC-{chapter_count:04d}"
    canon = write_markdown(
        root / "02-story/global-story-canon.md",
        "# 全局故事权威 CANON-v1\n\n"
        "## 人物与别名\n\n主角：当前唯一确认身份；无别名。\n\n"
        "## 人物关系\n\n主角与写信人：身份未明的线索关系。\n\n"
        f"## 时间线\n\n{'，'.join(f'ATOM-SRC-{number:04d}' for number in range(1, chapter_count + 1))} 按章节顺序发生。\n\n"
        "## 故事弧\n\n### ARC-001\n\n- 名称：无署名信之谜\n- 范围：CH-0001 起\n\n"
        f"## 高潮\n\n全局高潮锚定 {climax_atom_id}，后续获批章节可修订。\n\n"
        "## 伏笔与回收\n\n无署名信是待回收伏笔。\n\n"
        "## 全局连续性\n\n信件自 CH-0001 起由主角持有。\n\n"
        "## 未解决歧义\n\n写信人身份未知。\n",
    )
    review = write_markdown(
        root / "reviews/story-understanding-review.md",
        "# 故事理解审核\n\n"
        f"请审核章节事实、{climax_atom_id}、ARC-001 与全局高潮。原文区域 {chapter_count}，事实 {chapter_count}，原子 {chapter_count}。\n",
    )
    index = {
        "chapter_ids": chapter_ids,
        "chapters": story_records,
        "global_canon": {
            "path": canon.relative_to(root).as_posix(),
            "sha256": sha256_file(canon),
            "version": "CANON-v1",
            "arc_ids": ["ARC-001"],
            "climax_atom_id": climax_atom_id,
        },
        "review": {
            "path": review.relative_to(root).as_posix(),
            "sha256": sha256_file(review),
        },
    }
    write_json(internal / "indices/step-02.json", index)
    frozen_paths = (*stories, canon, review)
    freeze_path = internal / "freezes/story-understanding-freeze.json"
    write_json(
        freeze_path,
        {
            "freeze_version": 1,
            "status": "frozen",
            "climax_atom_id": climax_atom_id,
            "artifacts": [
                {"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}
                for path in frozen_paths
            ],
        },
    )
    state_path = internal / "workflow-state.json"
    state = read_json(state_path)
    state["current_step"] = 2
    state["steps"]["step_02"]["status"] = "needs_review"
    state["pending_decisions"] = [
        {
            "decision_id": "DEC-STORY-UNDERSTANDING",
            "review_item": "story_understanding",
            "status": "pending",
            "artifact": index["review"],
            "freeze_manifest": {
                "path": freeze_path.relative_to(root).as_posix(),
                "sha256": sha256_file(freeze_path),
            },
        }
    ]
    write_json(state_path, state)
    manifest_path = internal / "package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_02"] = [
        {"step": 2, "path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}
        for path in frozen_paths
    ]
    write_json(manifest_path, manifest)


def build_v4_step_three_fixture(root: Path, chapter_count: int = 1) -> None:
    build_v4_step_two_fixture(root, chapter_count=chapter_count)
    internal = root / "00-control/internal"
    state_path = internal / "workflow-state.json"
    state = read_json(state_path)
    decision = state["pending_decisions"][0]
    decision["status"] = "approved"
    state["approved_artifacts"] = [
        {**decision["artifact"], "decision_id": decision["decision_id"]}
    ]
    state["current_step"] = 3
    state["steps"]["step_02"]["status"] = "approved"
    state["steps"]["step_03"]["status"] = "completed"
    write_json(state_path, state)

    entry_states = (
        "地点：车站外；物品：无。",
        "地点：车站；物品：无署名信。",
    )
    exit_states = (
        "地点：车站；物品：无署名信。",
        "地点：旧仓库；物品：无署名信与徽记。",
    )
    chapter_ids = [f"CH-{position:04d}" for position in range(1, chapter_count + 1)]
    foundations: list[Path] = []
    records: list[dict[str, object]] = []
    for position, chapter_id in enumerate(chapter_ids, start=1):
        atom_id = f"ATOM-SRC-{position:04d}"
        beat_id = f"BEAT-{position:04d}"
        event = "主角发现无署名信件" if position == 1 else "主角找到写信人的徽记"
        foundation = write_markdown(
            root / f"03-foundation/chapters/{chapter_id}/chapter-foundation.md",
            f"# {chapter_id} 章节故事底稿\n\n"
            f"## 原文范围与版本\n\n{chapter_id}，SRC-v1。\n\n"
            "## 适用的全局约束\n\nCANON-v1；信件由主角持有，写信人身份未知。\n\n"
            f"## 进入本章前的连续状态\n\n{entry_states[position - 1]}\n\n"
            f"## 本章完整故事\n\n{event}，并据此继续调查。\n\n"
            "## 涉及人物与关系\n\n主角与未知写信人之间形成线索关系。\n\n"
            "## 相关全局故事弧\n\n### ARC-001\n\n- 名称：无署名信之谜\n- 本章进展：线索推进\n\n"
            "## 本章在故事弧中的位置\n\n谜题建立或推进节点。\n\n"
            "## 原文事实与来源依据\n\n本章动作与物件均来自获批章节故事。\n\n"
            f"## 因果事件与故事原子\n\n### {atom_id}\n\n- 事件：{event}\n- 处置：保留\n- 节拍：{beat_id}\n\n"
            f"## 改编取舍与理由\n\n### ADAPT-DEC-{position:04d}\n\n- 决定：直接呈现关键线索\n- 理由：保留因果链\n\n"
            f"## 完整节拍序列\n\n### {beat_id}\n\n- 内容：{event}\n- 来源原子：{atom_id}\n- 桥接原子：无\n\n"
            f"## 连续故事底稿\n\n主角进入场景，{event}，带着新增线索离开。\n\n"
            "## 伏笔、回收与未解决事项\n\n写信人身份仍未解决。\n\n"
            "## 歧义与风险\n\n不补写写信人的身份。\n\n"
            f"## 本章结束状态\n\n{exit_states[position - 1]}\n\n"
            f"## 向下一章的交接\n\n{exit_states[position - 1]}\n",
        )
        foundations.append(foundation)
        records.append(
            {
                "chapter_id": chapter_id,
                "path": foundation.relative_to(root).as_posix(),
                "sha256": sha256_file(foundation),
                "source_atom_ids": [atom_id],
                "dispositions": [
                    {
                        "id": atom_id,
                        "markdown_anchor": atom_id,
                        "status": "retained",
                        "beat_ids": [beat_id],
                    }
                ],
                "beats": [
                    {
                        "id": beat_id,
                        "markdown_anchor": beat_id,
                        "source_atom_ids": [atom_id],
                        "bridge_atom_ids": [],
                    }
                ],
                "entry_state_sha256": hashlib.sha256(
                    entry_states[position - 1].encode("utf-8")
                ).hexdigest(),
                "exit_state_sha256": hashlib.sha256(
                    exit_states[position - 1].encode("utf-8")
                ).hexdigest(),
            }
        )
    story_index = read_json(internal / "indices/step-02.json")
    freeze_path = internal / "freezes/story-understanding-freeze.json"
    write_json(
        internal / "indices/step-03.json",
        {
            "chapter_ids": chapter_ids,
            "chapters": records,
            "upstream": {
                "story_freeze": {
                    "path": freeze_path.relative_to(root).as_posix(),
                    "sha256": sha256_file(freeze_path),
                },
                "global_canon": story_index["global_canon"],
                "approval_decision_id": decision["decision_id"],
            },
            "climax_atom_id": story_index["global_canon"]["climax_atom_id"],
        },
    )
    manifest_path = internal / "package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_03"] = [
        {"step": 3, "path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}
        for path in foundations
    ]
    write_json(manifest_path, manifest)


def build_v4_step_four_fixture(root: Path) -> None:
    build_v4_step_three_fixture(root)
    internal = root / "00-control/internal"
    foundation = root / "03-foundation/chapters/CH-0001/chapter-foundation.md"
    source_path = internal / "source/source-cache.txt"
    source_text = source_path.read_text(encoding="utf-8")
    dialogue_text = "主角在雨夜抵达车站"
    start = source_text.index(dialogue_text)
    end = start + len(dialogue_text)
    entry_state = "地点：车站外；物品：无。"
    exit_state = "地点：车站；物品：无署名信。"
    screenplay = write_markdown(
        root / "04-screenplay/chapters/CH-0001/chapter-screenplay.md",
        "# CH-0001 章节剧本\n\n"
        "## 适用底稿\n\nCH-0001 章节故事底稿，含 BEAT-0001。\n\n"
        f"## 进入状态\n\n{entry_state}\n\n"
        "## 场景剧本\n\n"
        "### SCENE-0001\n\n"
        "- 目标：让主角取得无署名信\n"
        "- 冲突：写信人身份未知\n"
        "- 主动作：主角拾起无署名信\n"
        "- 节拍：BEAT-0001\n"
        "- 来源原子：ATOM-SRC-0001\n"
        f"- 开始状态：{entry_state}\n"
        f"- 结束状态：{exit_state}\n\n"
        "## 对白与来源\n\n"
        "### DIALOGUE-0001\n\n"
        "- 说话人：旁白\n"
        f"- 文本：{dialogue_text}\n"
        "- 来源：原文直接\n"
        "- 所属场景：SCENE-0001\n\n"
        "## 动作声明\n\n"
        "### CLAIM-0001\n\n"
        "- 所属场景：SCENE-0001\n"
        "- 主动作：主角拾起无署名信\n"
        "- 动作数量：1\n"
        "- 节拍：BEAT-0001\n"
        "- 来源原子：ATOM-SRC-0001\n\n"
        f"## 离开状态\n\n{exit_state}\n\n"
        f"## 跨章交接\n\n{exit_state}\n",
    )
    review = write_markdown(
        root / "reviews/screenplay-review.md",
        "# 剧本审核\n\n请审核 SCENE-0001、DIALOGUE-0001、CLAIM-0001 与章节交接。\n",
    )
    index = {
        "chapter_ids": ["CH-0001"],
        "chapters": [
            {
                "chapter_id": "CH-0001",
                "path": screenplay.relative_to(root).as_posix(),
                "sha256": sha256_file(screenplay),
                "foundation": {
                    "path": foundation.relative_to(root).as_posix(),
                    "sha256": sha256_file(foundation),
                },
                "scenes": [
                    {
                        "id": "SCENE-0001",
                        "markdown_anchor": "SCENE-0001",
                        "beat_ids": ["BEAT-0001"],
                        "source_atom_ids": ["ATOM-SRC-0001"],
                    }
                ],
                "dialogues": [
                    {
                        "id": "DIALOGUE-0001",
                        "markdown_anchor": "DIALOGUE-0001",
                        "scene_id": "SCENE-0001",
                        "source_anchor": {
                            "path": source_path.relative_to(root).as_posix(),
                            "sha256": sha256_file(source_path),
                            "start_offset": start,
                            "end_offset": end,
                        },
                    }
                ],
                "claims": [
                    {
                        "id": "CLAIM-0001",
                        "markdown_anchor": "CLAIM-0001",
                        "scene_id": "SCENE-0001",
                        "beat_id": "BEAT-0001",
                        "source_atom_ids": ["ATOM-SRC-0001"],
                    }
                ],
                "entry_state_sha256": hashlib.sha256(entry_state.encode("utf-8")).hexdigest(),
                "exit_state_sha256": hashlib.sha256(exit_state.encode("utf-8")).hexdigest(),
            }
        ],
        "review": {
            "path": review.relative_to(root).as_posix(),
            "sha256": sha256_file(review),
        },
    }
    write_json(internal / "indices/step-04.json", index)
    state_path = internal / "workflow-state.json"
    state = read_json(state_path)
    state["current_step"] = 4
    state["steps"]["step_04"]["status"] = "needs_review"
    state["pending_decisions"].append(
        {
            "decision_id": "DEC-SCREENPLAY",
            "review_item": "screenplay",
            "status": "pending",
            "artifact": index["review"],
        }
    )
    write_json(state_path, state)
    manifest_path = internal / "package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_04"] = [
        {"step": 4, "path": screenplay.relative_to(root).as_posix(), "sha256": sha256_file(screenplay)},
        {"step": 4, "path": review.relative_to(root).as_posix(), "sha256": sha256_file(review)},
    ]
    write_json(manifest_path, manifest)


def build_v4_step_five_fixture(root: Path, approved: bool) -> None:
    build_v4_step_four_fixture(root)
    internal = root / "00-control/internal"
    state_path = internal / "workflow-state.json"
    state = read_json(state_path)
    screenplay_decision = next(
        item for item in state["pending_decisions"] if item["review_item"] == "screenplay"
    )
    screenplay_decision["status"] = "approved"
    state["approved_artifacts"].append(
        {**screenplay_decision["artifact"], "decision_id": screenplay_decision["decision_id"]}
    )
    state["steps"]["step_04"]["status"] = "approved"

    refs = {
        "character": "CHAR-001" if approved else "PROV-CHAR-001",
        "location": "LOC-001" if approved else "PROV-LOC-001",
        "prop": "PROP-001" if approved else "PROV-PROP-001",
    }
    role_specs = {
        "character": ("character_sheet",),
        "location": (
            "master_ultrawide",
            "reverse_ultrawide",
            "left_oblique",
            "right_oblique",
        ),
        "prop": ("turnaround",),
    }
    reference_images = []
    paths_by_ref: dict[str, list[str]] = {entity_ref: [] for entity_ref in refs.values()}
    for kind, roles in role_specs.items():
        entity_ref = refs[kind]
        for role in roles:
            image = write_png(
                root / f"05-entity-bible/reference-images/{entity_ref}/{role}.png"
            )
            relative = image.relative_to(root).as_posix()
            paths_by_ref[entity_ref].append(relative)
            reference_images.append(
                {
                    "entity_ref": entity_ref,
                    "kind": kind,
                    "role": role,
                    "path": relative,
                    "sha256": sha256_file(image),
                    "width": 1280,
                    "height": 720,
                }
            )

    def entity_card(entity_ref: str, name: str, kind: str, description: str) -> str:
        images = "；".join(paths_by_ref[entity_ref])
        return (
            f"### {entity_ref}\n\n"
            f"- 名称：{name}\n"
            f"- 类型：{kind}\n"
            f"- 描述：{description}\n"
            "- 出现场景：SCENE-0001\n"
            f"- 参考图提示词：严格依据本卡生成{name}，保持材质、比例、身份和连续性。\n"
            "- 参考图负面约束：不得新增身份特征、故事事实、文字、水印或遮挡。\n"
            "- 参考图规格：PNG，横向 1280×720。\n"
            f"- 参考图版式：{('全身正侧背转面表与 8–12 种表情表' if kind == '角色' else '无遮挡多视角或转面表')}。\n"
            f"- 参考图：{images}\n"
            "- 参考图验收标准：身份稳定、结构完整、视角齐全、无遮挡、尺寸正确。\n\n"
        )

    entity_sections = (
        "## 全局画面风格\n\n写实世界比例的羊毛毡纤维动画；低饱和冷蓝雨夜，暖黄车站灯光强调线索。\n\n"
        "## 候选与取舍\n\n保留主角、旧车站与无署名信；普通背景人群不建立实体。\n\n"
        "## 角色\n\n"
        + entity_card(refs["character"], "主角", "角色", "深色短发，深灰风衣，神情警觉")
        + "## 地点\n\n"
        + entity_card(refs["location"], "旧车站", "地点", "雨夜月台，暖黄顶灯，湿润地面")
        + "## 道具\n\n"
        + entity_card(refs["prop"], "无署名信", "道具", "略微受潮的米白信封，没有署名")
        + "## 服装\n\n主角风衣并入角色连续性描述，不另建实体。\n\n"
        + "## 来源与推断\n\n信件与车站来自原文；发型、风衣颜色、材质和灯光是可撤销的可视化推断。\n\n"
        + "## 场景出现\n\nSCENE-0001：主角、旧车站、无署名信同时出现。\n\n"
        + "## 连续性规则\n\n三项实体的身份、结构、材质、颜色与磨损状态跨节点保持一致。\n"
    )
    bible = write_markdown(
        root / "05-entity-bible/entity-bible.md",
        "# 全局实体圣经 ENTITY-v1\n\n" + entity_sections,
    )
    review_lines = "\n".join(f"- `{item['path']}`" for item in reference_images)
    review = write_markdown(
        root / "reviews/entity-bible-review.md",
        "# 实体圣经审核\n\n请同时审核最小视觉卡、提示词和以下 720P 候选参考图：\n\n"
        + review_lines
        + "\n",
    )
    index = {
        "screenplay_approval": {
            **screenplay_decision["artifact"],
            "decision_id": screenplay_decision["decision_id"],
        },
        "entity_bible": {
            "path": bible.relative_to(root).as_posix(),
            "sha256": sha256_file(bible),
            "version": "ENTITY-v1",
        },
        "review": {
            "path": review.relative_to(root).as_posix(),
            "sha256": sha256_file(review),
        },
        "reference_images": reference_images,
        "phase": "approved" if approved else "needs_review",
        "entity_ids": list(refs.values()) if approved else [],
    }
    write_json(internal / "indices/step-05.json", index)
    entity_decision = {
        "decision_id": "DEC-ENTITY-BIBLE",
        "review_item": "entity_bible",
        "status": "approved" if approved else "pending",
        "artifact": index["review"],
    }
    state["pending_decisions"].append(entity_decision)
    state["current_step"] = 5
    state["steps"]["step_05"]["status"] = "approved" if approved else "needs_review"
    if approved:
        approved_items = [
            index["review"],
            {"path": index["entity_bible"]["path"], "sha256": index["entity_bible"]["sha256"]},
            *({"path": item["path"], "sha256": item["sha256"]} for item in reference_images),
        ]
        state["approved_artifacts"].extend(
            {**item, "decision_id": entity_decision["decision_id"]}
            for item in approved_items
        )
        write_json(
            internal / "entity-registry/entities.json",
            {
                "entities": [
                    {
                        "entity_id": entity_id,
                        "kind": kind,
                        "markdown_path": "05-entity-bible/entity-bible.md",
                        "markdown_anchor": entity_id,
                        "approved_sha256": sha256_file(bible),
                        "scene_ids": ["SCENE-0001"],
                    }
                    for kind, entity_id in refs.items()
                ]
            },
        )
    write_json(state_path, state)
    manifest_path = internal / "package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_05"] = [
        {"step": 5, "path": bible.relative_to(root).as_posix(), "sha256": sha256_file(bible)},
        {"step": 5, "path": review.relative_to(root).as_posix(), "sha256": sha256_file(review)},
        *(
            {"step": 5, "path": item["path"], "sha256": item["sha256"]}
            for item in reference_images
        ),
    ]
    write_json(manifest_path, manifest)


def build_v4_step_six_fixture(root: Path) -> None:
    from compile_video_node import compile_video_node, render_video_node_task

    build_v4_step_five_fixture(root, approved=True)
    internal = root / "00-control/internal"
    config_path = internal / "project-config.json"
    config = read_json(config_path)
    config.update(
        {
            "release_brief": {"platforms": ["抖音"]},
            "visual_brief": {
                "aspect_ratio": "9:16",
                "resolution": "1080x1920",
                "visual_style": "写实二维动画；低饱和冷蓝雨夜，暖黄车站灯光",
            },
            "production_brief": {"generation_method": "Seedance 2.0"},
        }
    )
    write_json(config_path, config)

    entry_state = "地点：车站外；物品：无。"
    exit_state = "地点：车站；物品：无署名信。"
    entity_ids = ["CHAR-001", "LOC-001", "PROP-001"]
    descriptions = {
        "CHAR-001": ("主角", "深色短发，深灰风衣，神情警觉"),
        "LOC-001": ("旧车站", "雨夜月台，暖黄顶灯，湿润地面"),
        "PROP-001": ("无署名信", "略微受潮的米白信封，没有署名"),
    }
    shot = {
        "shot_id": "SHOT-000001",
        "scene_id": "SCENE-0001",
        "action_predicate": "主角拾起无署名信",
        "camera": "固定中景，保持单人构图",
        "static_composition": ["主角站在雨夜月台，信封位于脚边"],
        "entity_ids": entity_ids,
        "negative_constraints": ["不新增人物或道具"],
    }
    node_for_compile = {
        "node_id": "NODE-000001",
        "dialogue_block_ids": ["DIALOGUE-0001"],
        "narration": None,
        "music": "低沉悬疑氛围",
        "sfx": ["雨声", "纸张摩擦声"],
        "start_state": entry_state,
        "end_state": exit_state,
        "negative_constraints": ["不改变实体外观"],
        "fallback": "保持主动作、实体与首尾状态，降低雨滴细节",
    }
    compiler_entities = {
        entity_id: {"description": description, "negative_constraints": []}
        for entity_id, (_name, description) in descriptions.items()
    }
    project = {
        "platform": "抖音",
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "generation_method": "Seedance 2.0",
        "negative_constraints": ["不得新增动作、对白或道具"],
    }
    compiled = compile_video_node(node_for_compile, shot, {"scene_id": "SCENE-0001"}, compiler_entities, project)
    compiled_path = internal / "compiled-tasks/NODE-000001.json"
    write_json(compiled_path, compiled)

    storyboard = write_markdown(
        root / "06-video-package/chapters/CH-0001/chapter-storyboard.md",
        "# CH-0001 章节分镜\n\n"
        "## 剧本上下文\n\nSCENE-0001：主角在车站取得无署名信；DIALOGUE-0001 保持原文。\n\n"
        "## 适用实体与全局风格\n\n"
        "CHAR-001 主角：深色短发，深灰风衣，神情警觉。\n"
        "LOC-001 旧车站：雨夜月台，暖黄顶灯，湿润地面。\n"
        "PROP-001 无署名信：略微受潮的米白信封，没有署名。\n"
        "全局风格：写实二维动画；低饱和冷蓝雨夜，暖黄车站灯光。\n\n"
        "## 镜头顺序\n\n"
        "### SHOT-000001\n\n"
        "- 场景：SCENE-0001\n"
        "- 主动作：主角拾起无署名信\n"
        "- 静态构图：主角站在雨夜月台，信封位于脚边\n"
        "- 摄影机：固定中景，保持单人构图\n"
        "- 实体：CHAR-001、LOC-001、PROP-001\n\n"
        "## 节点分组\n\n"
        "### NODE-000001\n\n"
        "- 镜头：SHOT-000001\n"
        "- 场景：SCENE-0001\n"
        "- 目标：主角取得推动调查的关键线索\n\n"
        "## 连续性\n\n"
        f"进入：{entry_state}\n\n离开：{exit_state}\n",
    )
    entity_snapshots = [
        {"entity_id": entity_id, "name": name, "description": description}
        for entity_id, (name, description) in descriptions.items()
    ]
    render_node = {
        **node_for_compile,
        "goal": "主角取得推动调查的关键线索",
        "story_position": "CH-0001 / SCENE-0001 / BEAT-0001",
        "static_first_frame": compiled["static_first_frame"],
        "camera": shot["camera"],
        "handoff": "无署名信由主角持有，下一节点从调查信件来源开始",
        "negative_prompt": compiled["negative_prompt"],
    }
    node_path = write_markdown(
        root / "06-video-package/nodes/NODE-000001/video-node-task.md",
        render_video_node_task(
            render_node,
            [shot],
            {"DIALOGUE-0001": {"text": "主角在雨夜抵达车站"}},
            entity_snapshots,
            {"visual_style": config["visual_brief"]["visual_style"]},
        ),
    )
    review = write_markdown(
        root / "reviews/video-package-review.md",
        "# 视频任务包审核\n\n请审核 CH-0001 分镜与 NODE-000001 独立任务。\n",
    )
    index = {
        "chapter_ids": ["CH-0001"],
        "chapters": [
            {
                "chapter_id": "CH-0001",
                "storyboard_path": storyboard.relative_to(root).as_posix(),
                "storyboard_sha256": sha256_file(storyboard),
                "shot_ids": ["SHOT-000001"],
                "node_ids": ["NODE-000001"],
            }
        ],
        "shots": [
            {
                "id": "SHOT-000001",
                "markdown_anchor": "SHOT-000001",
                "scene_id": "SCENE-0001",
                "claim_id": "CLAIM-0001",
            }
        ],
        "nodes": [
            {
                "id": "NODE-000001",
                "path": node_path.relative_to(root).as_posix(),
                "sha256": sha256_file(node_path),
                "shot_ids": ["SHOT-000001"],
                "compiled_path": compiled_path.relative_to(root).as_posix(),
                "compiled_sha256": sha256_file(compiled_path),
            }
        ],
        "review": {"path": review.relative_to(root).as_posix(), "sha256": sha256_file(review)},
    }
    write_json(internal / "indices/step-06.json", index)
    state_path = internal / "workflow-state.json"
    state = read_json(state_path)
    state["current_step"] = 6
    state["steps"]["step_06"]["status"] = "needs_review"
    state["pending_decisions"].append(
        {
            "decision_id": "DEC-VIDEO-PACKAGE",
            "review_item": "video_task_package",
            "status": "pending",
            "artifact": index["review"],
        }
    )
    write_json(state_path, state)
    manifest_path = internal / "package-manifest.json"
    manifest = read_json(manifest_path)
    manifest["step_outputs"]["step_06"] = [
        {"step": 6, "path": storyboard.relative_to(root).as_posix(), "sha256": sha256_file(storyboard)},
        {"step": 6, "path": node_path.relative_to(root).as_posix(), "sha256": sha256_file(node_path)},
        {"step": 6, "path": review.relative_to(root).as_posix(), "sha256": sha256_file(review)},
    ]
    write_json(manifest_path, manifest)
