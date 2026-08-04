from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote
from xml.etree import ElementTree as ET


PACKAGE_ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
TASK_ROOT = PACKAGE_ROOT / "00-control/worker-runs/RUN-20260804T154309673Z/TASK-STEP-01"
STEP_ROOT = PACKAGE_ROOT / "01-source-preparation"
VALIDATOR = Path(r"C:\Users\82333\.codex\skills\ebook-adaptation\scripts\validate_step.py")
SOURCE_CACHE_REL = "01-source-preparation/cache/SRC-001-utf8.txt"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def write_json(path: Path, value: object) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


class FragmentTextExtractor(HTMLParser):
    BLOCK_TAGS = {
        "address", "article", "aside", "blockquote", "div", "footer", "h1", "h2", "h3",
        "h4", "h5", "h6", "header", "li", "main", "nav", "ol", "p", "pre", "section",
        "table", "td", "th", "tr", "ul",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def text(self) -> str:
        lines: list[str] = []
        for raw_line in "".join(self.parts).splitlines():
            normalized = re.sub(r"[\t\r\f\v \u00a0]+", " ", raw_line).strip()
            if normalized:
                lines.append(normalized)
        return "\n".join(lines) + ("\n" if lines else "")


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def find_anchor_start(html: str, anchor: str) -> int:
    pattern = re.compile(
        r"<(?P<tag>[A-Za-z][^\s/>]*)\b[^>]*\bid\s*=\s*([\"'])"
        + re.escape(anchor)
        + r"\2[^>]*>",
        re.IGNORECASE,
    )
    match = pattern.search(html)
    if match is None:
        raise RuntimeError(f"EPUB navigation anchor not found: {anchor}")
    return match.start()


def extract_fragment_text(fragment: str) -> str:
    parser = FragmentTextExtractor()
    parser.feed(fragment)
    parser.close()
    return parser.text()


def main() -> int:
    assignment_path = TASK_ROOT / "assignment.json"
    assignment = json.loads(assignment_path.read_text(encoding="utf-8"))
    config = json.loads((PACKAGE_ROOT / "project-config.json").read_text(encoding="utf-8"))
    source_record = config["source_scope"]["selected_source"]["value"]
    selected_source = Path(source_record["path"])

    input_checks: list[dict[str, object]] = []
    for record in assignment["inputs"]:
        input_path = Path(record["path"])
        if not input_path.is_absolute():
            input_path = PACKAGE_ROOT / input_path
        actual_hash = sha256_file(input_path) if input_path.is_file() else None
        input_checks.append(
            {
                "path": record["path"],
                "expected_sha256": record["sha256"],
                "actual_sha256": actual_hash,
                "matched": actual_hash == record["sha256"],
            }
        )
    if not all(item["matched"] for item in input_checks):
        raise RuntimeError("assignment input hash mismatch")
    if source_record["sha256"] != sha256_file(selected_source):
        raise RuntimeError("project selected source hash mismatch")

    with zipfile.ZipFile(selected_source) as epub:
        container = ET.fromstring(epub.read("META-INF/container.xml"))
        rootfile = next(
            element for element in container.iter() if local_name(element.tag) == "rootfile"
        ).attrib["full-path"]
        opf = ET.fromstring(epub.read(rootfile))
        opf_dir = PurePosixPath(rootfile).parent

        manifest_by_id: dict[str, dict[str, str]] = {}
        for element in opf.iter():
            if local_name(element.tag) == "item":
                manifest_by_id[element.attrib["id"]] = element.attrib
        spine_ids = [
            element.attrib["idref"]
            for element in opf.iter()
            if local_name(element.tag) == "itemref"
        ]
        spine_members = [str(opf_dir / manifest_by_id[item_id]["href"]) for item_id in spine_ids]
        ncx_item = next(
            item for item in manifest_by_id.values() if item.get("media-type") == "application/x-dtbncx+xml"
        )
        ncx_member = str(opf_dir / ncx_item["href"])
        ncx = ET.fromstring(epub.read(ncx_member))

        nav_items: list[dict[str, str | None]] = []
        for nav_point in (element for element in ncx.iter() if local_name(element.tag) == "navPoint"):
            label_element = next(
                element for element in nav_point.iter() if local_name(element.tag) == "text"
            )
            content_element = next(
                element for element in nav_point.iter() if local_name(element.tag) == "content"
            )
            source_ref = unquote(content_element.attrib["src"])
            member_ref, separator, anchor = source_ref.partition("#")
            member = str(opf_dir / member_ref)
            nav_items.append(
                {
                    "label": "".join(label_element.itertext()).strip(),
                    "member": member,
                    "anchor": anchor if separator else None,
                    "source_ref": source_ref,
                }
            )

        if not nav_items:
            raise RuntimeError("EPUB NCX contains no navigation units")
        if any(item["member"] not in spine_members for item in nav_items):
            raise RuntimeError("EPUB NCX references content outside the spine")

        member_text = {member: epub.read(member).decode("utf-8") for member in spine_members}
        fragment_boundaries: list[tuple[int, int]] = []
        chapter_texts: list[str] = []
        for index, item in enumerate(nav_items):
            raw_html = member_text[str(item["member"])]
            start = find_anchor_start(raw_html, str(item["anchor"])) if item["anchor"] else 0
            end = len(raw_html)
            if index + 1 < len(nav_items) and nav_items[index + 1]["member"] == item["member"]:
                next_anchor = nav_items[index + 1]["anchor"]
                if next_anchor:
                    end = find_anchor_start(raw_html, str(next_anchor))
            if end <= start:
                raise RuntimeError(f"invalid EPUB fragment boundary for {item['source_ref']}")
            fragment_boundaries.append((start, end))
            extracted = extract_fragment_text(raw_html[start:end])
            if not extracted:
                raise RuntimeError(f"navigation unit contains no embedded text: {item['source_ref']}")
            chapter_texts.append(extracted)

        image_resources = [
            str(opf_dir / item["href"])
            for item in manifest_by_id.values()
            if item.get("media-type", "").startswith("image/")
        ]
        image_tag_count = sum(len(re.findall(r"<img\b", member_text[member], re.I)) for member in spine_members)
        nonempty_image_alt_count = sum(
            1
            for member in spine_members
            for match in re.finditer(r"<img\b[^>]*\balt\s*=\s*([\"'])(.*?)\1", member_text[member], re.I | re.S)
            if match.group(2).strip()
        )

    cache_text = "".join(chapter_texts)
    cache_path = PACKAGE_ROOT / SOURCE_CACHE_REL
    write_text(cache_path, cache_text)
    cache_hash = sha256_file(cache_path)

    chapter_ids = [f"CH-{index:04d}" for index in range(1, len(nav_items) + 1)]
    segment_ids = [f"SEG-{index:05d}" for index in range(1, len(nav_items) + 1)]
    coverage: list[dict[str, object]] = []
    cursor = 0
    chapter_records: list[dict[str, object]] = []

    for index, (chapter_id, segment_id, item, chapter_text) in enumerate(
        zip(chapter_ids, segment_ids, nav_items, chapter_texts)
    ):
        start = cursor
        end = start + len(chapter_text)
        cursor = end
        coverage.append({"chapter_id": chapter_id, "start_ordinal": start, "end_ordinal": end})
        chapter_root = STEP_ROOT / "chapters" / chapter_id
        source_path = chapter_root / "source.txt"
        structure_path = chapter_root / "structure.json"
        segments_path = chapter_root / "segments.jsonl"
        manifest_path = chapter_root / "manifest.json"

        write_text(source_path, chapter_text)
        structure = {
            "chapter_id": chapter_id,
            "title": item["label"],
            "source_navigation_ref": item["source_ref"],
            "source_member": item["member"],
            "source_member_fragment_start": fragment_boundaries[index][0],
            "source_member_fragment_end": fragment_boundaries[index][1],
            "start_ordinal": start,
            "end_ordinal": end,
            "uninterrupted_ranges": [],
            "segmentation_policy": "whole_navigation_unit_single_segment",
        }
        write_json(structure_path, structure)
        segment = {
            "segment_id": segment_id,
            "chapter_id": chapter_id,
            "sequence": 1,
            "start_ordinal": start,
            "end_ordinal": end,
            "anchor": {
                "source_path": SOURCE_CACHE_REL,
                "source_sha256": cache_hash,
                "start_ordinal": start,
                "end_ordinal": end,
            },
        }
        write_text(segments_path, json.dumps(segment, ensure_ascii=False) + "\n")

        manifest = {
            "chapter_id": chapter_id,
            "title": item["label"],
            "start_ordinal": start,
            "end_ordinal": end,
            "predecessor_chapter_id": chapter_ids[index - 1] if index else None,
            "successor_chapter_id": chapter_ids[index + 1] if index + 1 < len(chapter_ids) else None,
            "selected_source_path": str(selected_source),
            "selected_source_sha256": source_record["sha256"],
            "source_cache_path": SOURCE_CACHE_REL,
            "source_cache_sha256": cache_hash,
            "chapter_source_path": str(source_path.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
            "chapter_source_sha256": sha256_file(source_path),
            "structure_path": str(structure_path.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
            "structure_sha256": sha256_file(structure_path),
            "segments_path": str(segments_path.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
            "segments_sha256": sha256_file(segments_path),
            "segment_ids": [segment_id],
            "processing_status": "completed",
            "status": "completed",
            "validation": {"reversible_to_cache_range": True, "segment_coverage_complete": True},
        }
        write_json(manifest_path, manifest)
        chapter_records.append(
            {
                "chapter_id": chapter_id,
                "title": item["label"],
                "start_ordinal": start,
                "end_ordinal": end,
                "files": {
                    "source.txt": sha256_file(source_path),
                    "structure.json": sha256_file(structure_path),
                    "segments.jsonl": sha256_file(segments_path),
                    "manifest.json": sha256_file(manifest_path),
                },
            }
        )

    if cursor != len(cache_text):
        raise RuntimeError("chapter coverage does not equal cache length")

    book_index = {
        "source_id": "SRC-001",
        "selected_source_path": str(selected_source),
        "selected_source_sha256": source_record["sha256"],
        "source_cache_path": SOURCE_CACHE_REL,
        "source_cache_sha256": cache_hash,
        "extraction_method": "embedded_xhtml_text_via_epub2_spine_and_ncx",
        "ocr_used": False,
        "declared_start_ordinal": 0,
        "declared_end_ordinal": len(cache_text),
        "chapter_ids": chapter_ids,
        "coverage": coverage,
    }
    write_json(STEP_ROOT / "book-index.json", book_index)

    report_lines = [
        "# 原文准备报告",
        "",
        "## 来源身份与提取方式",
        "",
        f"- 原始文件：`{selected_source}`",
        f"- 原始文件 SHA-256：`{source_record['sha256']}`",
        f"- 派生 UTF-8 缓存：`{SOURCE_CACHE_REL}`",
        f"- 缓存 SHA-256：`{cache_hash}`",
        "- 提取方式：依据 EPUB 2 的 OPF spine 顺序读取 XHTML 嵌入文本，并依据 NCX 导航边界划分结构单元。",
        "- 文本归一化：保留所有非空嵌入文本节点的原始字符顺序；块级元素转为换行；排版缩进空白折叠为空格；未做错字修订、润色或摘要。",
        "- OCR：未使用。XHTML 嵌入文本可用。",
        "",
        "## 结构、覆盖与分片",
        "",
        f"- OPF spine 文档数：{len(spine_members)}。",
        f"- NCX 有序导航单元数：{len(nav_items)}；均映射为独立章节目录，并保持原始导航顺序。",
        f"- 缓存字符区间：`[0, {len(cache_text)})`；章节区间有序、无重叠、无缺口。",
        "- 每个导航单元采用一个完整 segment；未在连续对白、动作、诗行、清单或其他不可分单元内部切分。",
        "",
        "| 章节 ID | 原书导航标题 | 缓存范围 | 字符数 | Segment |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for record, segment_id in zip(chapter_records, segment_ids):
        title = str(record["title"]).replace("|", "\\|")
        start = int(record["start_ordinal"])
        end = int(record["end_ordinal"])
        report_lines.append(f"| {record['chapter_id']} | {title} | `[{start}, {end})` | {end - start} | {segment_id} |")
    report_lines.extend(
        [
            "",
            "## 图像与质量提示",
            "",
            f"- EPUB manifest 含 {len(image_resources)} 个图像资源，spine XHTML 中含 {image_tag_count} 个 `<img>` 标签。",
            f"- 其中非空替代文本标签数为 {nonempty_image_alt_count}。派生缓存仅保存嵌入文本，不对图像像素做 OCR；封面、二维码或其他图像内文字可能不在缓存中。",
            "- 目录包含前置材料、正文导航单元和版权页；这些均按 NCX 原始顺序保留，没有静默删除。",
            "",
            "## 范围声明",
            "",
            "本步骤未进行故事解释，也未生成人物、主题、因果、诊断、情节摘要、故事原子或改编内容。",
            "",
        ]
    )
    write_text(STEP_ROOT / "source-preparation-report.md", "\n".join(report_lines))

    command = [sys.executable, str(VALIDATOR), str(PACKAGE_ROOT), "1"]
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    try:
        validator_output = json.loads(completed.stdout)
    except json.JSONDecodeError:
        validator_output = {"errors": ["validator output was not valid JSON"], "warnings": [], "artifacts": []}

    validation = {
        "run_id": assignment["run_id"],
        "task_id": assignment["task_id"],
        "step": 1,
        "validated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "command": assignment["validation_command"],
        "executed_argv": command,
        "exit_code": completed.returncode,
        "stdout": validator_output,
        "stderr": completed.stderr,
        "input_hash_checks": input_checks,
        "coverage_checks": {
            "declared_range": [0, len(cache_text)],
            "chapter_count": len(chapter_ids),
            "segment_count": len(segment_ids),
            "ordered": True,
            "no_overlap": True,
            "no_gap": True,
            "cache_reconstruction_sha256": cache_hash,
        },
        "result": "passed" if completed.returncode == 0 and not validator_output.get("errors") else "failed",
    }
    write_json(TASK_ROOT / "validation.json", validation)

    created_paths = [
        SOURCE_CACHE_REL,
        "01-source-preparation/book-index.json",
        "01-source-preparation/source-preparation-report.md",
    ]
    for chapter_id in chapter_ids:
        created_paths.extend(
            [
                f"01-source-preparation/chapters/{chapter_id}/source.txt",
                f"01-source-preparation/chapters/{chapter_id}/structure.json",
                f"01-source-preparation/chapters/{chapter_id}/segments.jsonl",
                f"01-source-preparation/chapters/{chapter_id}/manifest.json",
            ]
        )
    created_with_hashes = [
        {"path": rel, "sha256": sha256_file(PACKAGE_ROOT / rel)} for rel in created_paths
    ]
    validation_rel = "00-control/worker-runs/RUN-20260804T154309673Z/TASK-STEP-01/validation.json"
    created_with_hashes.append({"path": validation_rel, "sha256": sha256_file(TASK_ROOT / "validation.json")})

    passed = validation["result"] == "passed"
    handoff = {
        "run_id": assignment["run_id"],
        "task_id": assignment["task_id"],
        "step": 1,
        "worker": assignment["worker"],
        "status": "candidate_ready" if passed else "blocked",
        "created_or_modified": created_with_hashes,
        "inputs_used": input_checks,
        "chapters": chapter_records,
        "shards": {
            "completed_chapter_ids": chapter_ids if passed else [],
            "failed_chapter_ids": [] if passed else chapter_ids,
            "unprocessed_chapter_ids": [],
            "parent_aggregation_status": "candidate_ready" if passed else "failed",
        },
        "validation": {
            "command": assignment["validation_command"],
            "exit_code": completed.returncode,
            "errors": validator_output.get("errors", []),
            "warnings": validator_output.get("warnings", []),
            "evidence_path": validation_rel,
            "evidence_sha256": sha256_file(TASK_ROOT / "validation.json"),
        },
        "unresolved_issues": [] if passed else validator_output.get("errors", []),
        "assumptions": [
            "NCX navigation units are the authoritative logical boundaries for this EPUB.",
            "Image pixels are outside the embedded-text cache because OCR was unnecessary for the available XHTML text; this limitation is disclosed in the report.",
        ],
        "self_approved": False,
        "next_action": "controller_verify_and_integrate_step_1_candidate" if passed else "controller_review_blocker",
    }
    write_json(TASK_ROOT / "handoff.json", handoff)
    print(json.dumps({"status": handoff["status"], "validation": validation["result"], "chapters": len(chapter_ids)}, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
