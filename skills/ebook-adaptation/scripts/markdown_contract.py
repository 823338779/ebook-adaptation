"""Parsable contracts for layout-v4 public Markdown artifacts."""

from __future__ import annotations

import re
from pathlib import Path

from validation import ValidationReport


REQUIRED_SECTIONS: dict[str, tuple[str, ...]] = {
    "chapter_source": (
        "原文版本",
        "章节范围",
        "完整章节文本",
        "提取风险",
        "前后章节",
    ),
    "chapter_story": (
        "完整故事",
        "人物与关系",
        "事实与来源",
        "因果故事原子",
        "原文区域处置",
        "跨章故事线",
        "进入状态",
        "离开状态",
        "下一章交接",
    ),
    "global_story_canon": (
        "人物与别名",
        "人物关系",
        "时间线",
        "故事弧",
        "高潮",
        "伏笔与回收",
        "全局连续性",
        "未解决歧义",
    ),
    "chapter_foundation": (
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
    ),
    "chapter_screenplay": (
        "适用底稿",
        "进入状态",
        "场景剧本",
        "对白与来源",
        "动作声明",
        "离开状态",
        "跨章交接",
    ),
    "entity_bible": (
        "全局画面风格",
        "候选与取舍",
        "角色",
        "地点",
        "道具",
        "服装",
        "来源与推断",
        "场景出现",
        "连续性规则",
    ),
    "chapter_storyboard": (
        "剧本上下文",
        "适用实体与全局风格",
        "镜头顺序",
        "声音与对白",
        "连续性",
    ),
    "video_node_task": (
        "节点目标",
        "故事位置",
        "角色地点与道具",
        "首帧",
        "动作",
        "摄影机",
        "声音与对白",
        "全局画面约束",
        "进入状态",
        "离开状态",
        "相邻节点交接",
        "负面约束",
        "风险与降级方案",
    ),
}

SECTION_PATTERN = re.compile(
    r"(?ms)^##[ \t]+([^\n]+?)[ \t]*\n(.*?)(?=^##[ \t]+|\Z)"
)
BLOCK_PATTERN = re.compile(
    r"(?ms)^###[ \t]+([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)[ \t]*\n(.*?)(?=^###[ \t]+|^##[ \t]+|\Z)"
)
FIELD_PATTERN = re.compile(r"(?m)^[-*][ \t]+([^：:\n]+)[：:][ \t]*(.+?)[ \t]*$")
MACHINE_REFERENCE_PATTERN = re.compile(r"(?i)(?:^|[\s`'\"（(])[^\s`'\"）)]*\.jsonl?\b")


def parse_sections(text: str) -> dict[str, str]:
    """Return level-2 sections in document order as a heading-to-body map."""
    return {
        match.group(1).strip(): match.group(2).strip()
        for match in SECTION_PATTERN.finditer(text)
    }


def parse_stable_blocks(text: str) -> dict[str, dict[str, str]]:
    """Parse readable fields from level-3 blocks headed by stable IDs."""
    blocks: dict[str, dict[str, str]] = {}
    for match in BLOCK_PATTERN.finditer(text):
        identifier = match.group(1).strip()
        fields = {
            field.group(1).strip(): field.group(2).strip()
            for field in FIELD_PATTERN.finditer(match.group(2))
        }
        blocks[identifier] = fields
    return blocks


def render_required_sections(kind: str, sections: dict[str, str]) -> str:
    """Render every required section for a known public document kind."""
    if kind not in REQUIRED_SECTIONS:
        raise ValueError(f"unknown document kind: {kind}")
    required = REQUIRED_SECTIONS[kind]
    missing = [heading for heading in required if not sections.get(heading, "").strip()]
    if missing:
        raise ValueError(f"missing required sections: {', '.join(missing)}")
    return "\n\n".join(
        f"## {heading}\n\n{sections[heading].strip()}" for heading in required
    ) + "\n"


def _duplicate_sections(text: str) -> list[str]:
    headings = [match.group(1).strip() for match in SECTION_PATTERN.finditer(text)]
    return sorted({heading for heading in headings if headings.count(heading) > 1})


def validate_self_contained_document(
    path: Path,
    kind: str,
    global_version: str | None = None,
) -> ValidationReport:
    """Validate that a public Markdown document is complete without machine files."""
    report = ValidationReport(artifacts=[path.as_posix()])
    if kind not in REQUIRED_SECTIONS:
        report.errors.append(f"unknown document kind: {kind}")
        return report
    if path.suffix.lower() not in {".md", ".txt"}:
        report.errors.append("public document must be Markdown or TXT")
        return report
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        report.errors.append(f"cannot read document: {exc}")
        return report

    sections = parse_sections(text)
    for heading in REQUIRED_SECTIONS[kind]:
        if not sections.get(heading, "").strip():
            report.errors.append(f"missing section: {heading}")
    for heading in _duplicate_sections(text):
        report.errors.append(f"duplicate section: {heading}")

    semantic_text = "\n".join(
        body for heading, body in sections.items() if heading != "机器证据"
    )
    if MACHINE_REFERENCE_PATTERN.search(semantic_text):
        report.errors.append("semantic content delegated to machine file")

    for identifier, fields in parse_stable_blocks(text).items():
        if not fields or not any(value.strip() for value in fields.values()):
            report.errors.append(f"stable block lacks readable meaning: {identifier}")

    if global_version and global_version not in text:
        report.errors.append(f"missing global version: {global_version}")
    return report
