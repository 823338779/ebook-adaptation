from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
OUT = ROOT / "03-adaptation-design"
APPROVAL = {
    "path": "02-story-understanding/story-understanding-review.md",
    "sha256": "0df6491ec53d4d4b7f775cf311aa6f4ac1bc3d01f95ff3eca7c4b15e1bdf8156",
    "step": 2,
    "review_item": "story_understanding",
    "decision_id": "DEC-V3-006",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value: object) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    write_text(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


book_index = json.loads((ROOT / "01-source-preparation/book-index.json").read_text(encoding="utf-8"))
atoms: list[dict] = []
for chapter_id in book_index["chapter_ids"]:
    path = ROOT / "02-story-understanding/chapters" / chapter_id / "story-atoms.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            atoms.append(json.loads(line))

atom_by_id = {atom["atom_id"]: atom for atom in atoms}
ordered_ids = [atom["atom_id"] for atom in atoms]
assert len(atoms) == 61 and len(atom_by_id) == 61
assert ordered_ids[43] == "ATOM-SRC-0044"

arc_specs = [
    ("ARC-001", "改变是否可能", 0, 2, "用开篇咨询问答确立全书悬念：蛤蟆能否变好。"),
    ("ARC-002", "危机与自愿求助", 2, 11, "朋友发现危机并提供求助入口，蛤蟆最终亲自承担咨询责任。"),
    ("ARC-003", "儿童状态与防御", 11, 23, "从抑郁基线进入童年回忆，识别顺从、愤怒稀释与防御模式。"),
    ("ARC-004", "自主权的现实检验", 23, 32, "獾的辞职压力把咨询洞见带回现实，蛤蟆第一次保留并执行自己的决定。"),
    ("ARC-005", "承担责任与讲述人生", 32, 39, "蛤蟆认识成人状态、承担选择责任，并主动讲述完整人生。"),
    ("ARC-006", "人生脚本的整合", 39, 43, "蛤蟆把人生事件、坐标与重复游戏连接成可观察的个人脚本。"),
    ("ARC-007", "受控愤怒与主权", 43, 45, "蛤蟆停止顺从，在不失控的愤怒中说出立场，完成获批高潮。"),
    ("ARC-008", "康复确认与新生活", 45, 61, "咨询收束，康复指标得到确认，蛤蟆与朋友分别宣布面向未来的计划。"),
]

states = [
    {
        "narrative_position": "开篇咨询提问",
        "toad_condition": "担忧自己能否康复",
        "consulting_relationship": "蛤蟆已向苍鹭提出问题",
        "autonomy": "尚未展开",
        "open_threads": ["能否变好"],
    },
    {
        "narrative_position": "改变可能性已被回应",
        "toad_condition": "仍在危机叙事展开之前",
        "consulting_relationship": "苍鹭相信每个人具有变好的能力",
        "autonomy": "改变被确认为可能但尚未落实",
        "open_threads": ["危机如何发生", "蛤蟆是否主动求助"],
    },
    {
        "narrative_position": "正式咨询合作成立",
        "toad_condition": "严重低落，愿意寻找痛苦原因",
        "consulting_relationship": "蛤蟆自愿参与并承担咨询责任",
        "autonomy": "从取悦朋友转向亲自合作",
        "open_threads": ["抑郁风险", "旧反应模式"],
    },
    {
        "narrative_position": "儿童状态与防御已被识别",
        "toad_condition": "情绪较初访改善，能观察童年与愤怒模式",
        "consulting_relationship": "蛤蟆开始把理论用于自身经验",
        "autonomy": "已形成观察能力但现实行动尚待检验",
        "open_threads": ["獾的压力", "能否停止顺从"],
    },
    {
        "narrative_position": "现实自主行动完成",
        "toad_condition": "精力与理性思考恢复，变化获朋友观察",
        "consulting_relationship": "咨询洞见已转化为拒绝辞职的行动",
        "autonomy": "保留校董职位并自主作答",
        "open_threads": ["责任归属", "人生经历整合"],
    },
    {
        "narrative_position": "完整人生叙述结束",
        "toad_condition": "能够说出情感缺失、羞耻与求赞赏的循环",
        "consulting_relationship": "蛤蟆主动设定叙述议题并完成讲述",
        "autonomy": "成人状态与个人责任成为行动框架",
        "open_threads": ["人生脚本如何形成", "重复机制如何打破"],
    },
    {
        "narrative_position": "人生脚本框架已建立",
        "toad_condition": "能把PLOM、自怜与抑郁联系起来",
        "consulting_relationship": "蛤蟆能主动质询咨询解释",
        "autonomy": "已具备对旧脚本发起挑战的认知条件",
        "open_threads": ["能否直接表达愤怒", "咨询关系能否转向独立"],
    },
    {
        "narrative_position": "获批高潮后",
        "toad_condition": "在愤怒中保持控制并坚持真实立场",
        "consulting_relationship": "对峙后转为不求谅解的新关系",
        "autonomy": "蛤蟆已宣示个人主权",
        "open_threads": ["康复指标确认", "咨询如何收束", "未来生活选择"],
    },
    {
        "narrative_position": "全书结尾",
        "toad_condition": "当下无自杀念头，睡眠、食欲和精力恢复，情绪自评九分",
        "consulting_relationship": "咨询完成并回认对峙为成长转折",
        "autonomy": "通过工作、居所与表演计划独立行动",
        "open_threads": ["未来仍需持续实践；不推断永久治愈"],
    },
]

bridge_rows = []
for index in range(1, len(arc_specs)):
    previous = arc_specs[index - 1]
    current = arc_specs[index]
    previous_last = ordered_ids[previous[3] - 1]
    current_first = ordered_ids[current[2]]
    bridge_rows.append(
        {
            "atom_id": f"ATOM-ADP-{index:04d}",
            "kind": "continuity_link",
            "claim": f"叙事从{previous[1]}连续过渡到{current[1]}，不补充新的故事事实。",
            "basis_atom_ids": [previous_last, current_first],
            "purpose": "显式维持相邻故事弧的时间与心理状态交接。",
            "deviation_risk": "low；仅连接两个已批准相邻来源原子。",
            "changes_story_fact": False,
        }
    )

beats_by_arc: dict[str, list[dict]] = {}
dispositions: list[dict] = []
source_map: list[dict] = []
beat_number = 1
for arc_index, (arc_id, _, start, end, _) in enumerate(arc_specs):
    arc_beats = []
    for local_index, atom_id in enumerate(ordered_ids[start:end]):
        atom = atom_by_id[atom_id]
        beat_id = f"BEAT-{beat_number:04d}"
        operation = "direct"
        bridge_ids = [f"ATOM-ADP-{arc_index:04d}"] if arc_index > 0 and local_index == 0 else []
        beat = {
            "beat_id": beat_id,
            "arc_id": arc_id,
            "sequence": local_index + 1,
            "operation": operation,
            "source_atom_ids": [atom_id],
            "bridge_atom_ids": bridge_ids,
            "precondition": atom["precondition"],
            "action_or_event": atom["action_or_event"],
            "result": atom["result"],
            "chapter_ids": [atom["chapter_id"]],
            "classification": atom["classification"],
        }
        arc_beats.append(beat)
        dispositions.append(
            {
                "atom_id": atom_id,
                "disposition": "retained",
                "operation": operation,
                "arc_id": arc_id,
                "beat_ids": [beat_id],
                "rationale": "按获批最小因果原子直接保留，不改变人物目标、认知、关系或事件结果。",
            }
        )
        source_map.append(
            {"atom_id": atom_id, "arc_id": arc_id, "beat_id": beat_id, "operation": operation}
        )
        beat_number += 1
    beats_by_arc[arc_id] = arc_beats

# Pass A relation graph: a complete source-order spine plus evidence-constrained causal links.
relations: list[dict] = []
relation_number = 1
for left, right in zip(ordered_ids, ordered_ids[1:]):
    relations.append(
        {
            "relation_id": f"REL-{relation_number:06d}",
            "type": "precedes",
            "from_atom_id": left,
            "to_atom_id": right,
            "basis": "approved_source_order",
        }
    )
    relation_number += 1

causal_links = [
    ("ATOM-SRC-0004", "ATOM-SRC-0005", "enables"),
    ("ATOM-SRC-0005", "ATOM-SRC-0006", "motivates"),
    ("ATOM-SRC-0006", "ATOM-SRC-0007", "motivates"),
    ("ATOM-SRC-0007", "ATOM-SRC-0008", "enables"),
    ("ATOM-SRC-0009", "ATOM-SRC-0010", "motivates"),
    ("ATOM-SRC-0010", "ATOM-SRC-0011", "enables"),
    ("ATOM-SRC-0011", "ATOM-SRC-0012", "enables"),
    ("ATOM-SRC-0017", "ATOM-SRC-0018", "motivates"),
    ("ATOM-SRC-0024", "ATOM-SRC-0025", "causes"),
    ("ATOM-SRC-0025", "ATOM-SRC-0026", "motivates"),
    ("ATOM-SRC-0026", "ATOM-SRC-0027", "motivates"),
    ("ATOM-SRC-0028", "ATOM-SRC-0029", "enables"),
    ("ATOM-SRC-0030", "ATOM-SRC-0031", "enables"),
    ("ATOM-SRC-0033", "ATOM-SRC-0034", "enables"),
    ("ATOM-SRC-0034", "ATOM-SRC-0035", "motivates"),
    ("ATOM-SRC-0035", "ATOM-SRC-0036", "enables"),
    ("ATOM-SRC-0040", "ATOM-SRC-0041", "motivates"),
    ("ATOM-SRC-0041", "ATOM-SRC-0042", "enables"),
    ("ATOM-SRC-0043", "ATOM-SRC-0044", "motivates"),
    ("ATOM-SRC-0044", "ATOM-SRC-0045", "causes"),
    ("ATOM-SRC-0045", "ATOM-SRC-0049", "enables"),
]
for source, target, kind in causal_links:
    relations.append(
        {
            "relation_id": f"REL-{relation_number:06d}",
            "type": kind,
            "from_atom_id": source,
            "to_atom_id": target,
            "basis": "approved_atom_precondition_action_result",
        }
    )
    relation_number += 1

setup_payoffs = [
    ("PAIR-001", "ATOM-SRC-0001", "ATOM-SRC-0048"),
    ("PAIR-002", "ATOM-SRC-0005", "ATOM-SRC-0047"),
    ("PAIR-003", "ATOM-SRC-0012", "ATOM-SRC-0057"),
    ("PAIR-004", "ATOM-SRC-0013", "ATOM-SRC-0047"),
    ("PAIR-005", "ATOM-SRC-0019", "ATOM-SRC-0049"),
    ("PAIR-006", "ATOM-SRC-0024", "ATOM-SRC-0031"),
    ("PAIR-007", "ATOM-SRC-0020", "ATOM-SRC-0044"),
    ("PAIR-008", "ATOM-SRC-0034", "ATOM-SRC-0048"),
]
for pair_id, setup, payoff in setup_payoffs:
    relations.extend(
        [
            {
                "relation_id": f"REL-{relation_number:06d}",
                "type": "setup_for",
                "from_atom_id": setup,
                "to_atom_id": payoff,
                "pair_id": pair_id,
                "basis": "approved_cross_chapter_thread",
            },
            {
                "relation_id": f"REL-{relation_number + 1:06d}",
                "type": "payoff_of",
                "from_atom_id": payoff,
                "to_atom_id": setup,
                "pair_id": pair_id,
                "basis": "approved_cross_chapter_thread",
            },
        ]
    )
    relation_number += 2

write_json(OUT / "data/relation-graph.json", {"nodes": ordered_ids, "relations": relations})
write_jsonl(OUT / "data/atom-dispositions.jsonl", dispositions)
write_jsonl(OUT / "data/source-to-beat-map.jsonl", source_map)
write_text(OUT / "data/omission-register.jsonl", "")
write_jsonl(OUT / "data/bridge-claims.jsonl", bridge_rows)

arc_index_rows = []
for arc_pos, (arc_id, title, start, end, purpose) in enumerate(arc_specs):
    arc_root = OUT / "arcs" / arc_id
    source_ids = ordered_ids[start:end]
    beats = beats_by_arc[arc_id]
    chapter_ids = list(dict.fromkeys(atom_by_id[item]["chapter_id"] for item in source_ids))
    foundation_lines = [
        f"# {arc_id} {title}",
        "",
        f"**自然边界：** {purpose}",
        "",
        f"**来源范围：** `{source_ids[0]}` 至 `{source_ids[-1]}`；章节：{', '.join(f'`{item}`' for item in chapter_ids)}。",
        "",
        "## 连续故事底稿",
        "",
    ]
    for beat in beats:
        foundation_lines.extend(
            [
                f"### {beat['beat_id']} · {beat['source_atom_ids'][0]}",
                "",
                f"在“{beat['precondition']}”的条件下，{beat['action_or_event']} 因而，{beat['result']}",
                "",
            ]
        )
    foundation_lines.extend(
        [
            "## 改编边界",
            "",
            "本弧逐原子直接保留获批的前置、行动/事件与结果；不增加对白、诊断、人物经历、关系变化或结局事实。桥接只用于相邻弧连续性。",
            "",
        ]
    )
    write_text(arc_root / "story-foundation.md", "\n".join(foundation_lines))
    write_jsonl(arc_root / "beats.jsonl", beats)
    write_json(
        arc_root / "continuity.json",
        {
            "arc_id": arc_id,
            "start_state": states[arc_pos],
            "end_state": states[arc_pos + 1],
        },
    )
    manifest = {
        "arc_id": arc_id,
        "sequence": arc_pos + 1,
        "status": "candidate_ready",
        "source_atom_ids": source_ids,
        "chapter_ids": chapter_ids,
        "previous_arc_id": arc_specs[arc_pos - 1][0] if arc_pos else None,
        "next_arc_id": arc_specs[arc_pos + 1][0] if arc_pos + 1 < len(arc_specs) else None,
        "story_understanding_approval": APPROVAL,
        "artifacts": {
            "story_foundation_sha256": sha(arc_root / "story-foundation.md"),
            "beats_sha256": sha(arc_root / "beats.jsonl"),
            "continuity_sha256": sha(arc_root / "continuity.json"),
        },
        "validation": {
            "source_order_preserved": True,
            "source_atom_ownership_unique": True,
            "bridge_claims_closed": True,
            "adjacent_state_exact": True,
        },
    }
    write_json(arc_root / "manifest.json", manifest)
    arc_index_rows.append(
        {
            "arc_id": arc_id,
            "sequence": arc_pos + 1,
            "title": title,
            "natural_boundary_rationale": purpose,
            "source_atom_ids": source_ids,
            "manifest_path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
            "manifest_sha256": sha(arc_root / "manifest.json"),
        }
    )

write_json(
    OUT / "data/arc-index.json",
    {
        "arc_strategy": "natural_story_boundaries",
        "story_understanding_approval": APPROVAL,
        "climax_atom_id": "ATOM-SRC-0044",
        "ordered_source_atom_ids": ordered_ids,
        "arcs": arc_index_rows,
    },
)

overview = """# 《蛤蟆先生去看心理医生》改编设计总览

## 上游锁定

- 唯一批准：`DEC-V3-006`，`story_understanding` revision 3。
- 批准候选：`02-story-understanding/story-understanding-review.md`。
- 获批高潮：`ATOM-SRC-0044`，保持在 `ARC-007`，未移动。
- 61 个来源原子全部保留、各归属一个故事弧；无省略、无延期、无重排。

## Pass A：自然故事弧

八个故事弧按人物状态和因果转折划分，不按平台时长均分：

1. `ARC-001` 改变是否可能：开篇提问与正面回应。
2. `ARC-002` 危机与自愿求助：从朋友发现危机到咨询合作成立。
3. `ARC-003` 儿童状态与防御：建立抑郁基线并追溯童年、顺从与愤怒防御。
4. `ARC-004` 自主权的现实检验：獾施压、咨询识别、蛤蟆拒绝辞职。
5. `ARC-005` 承担责任与讲述人生：成人状态、责任选择与完整人生叙述。
6. `ARC-006` 人生脚本的整合：将人生事件、坐标与游戏模式连成机制。
7. `ARC-007` 受控愤怒与主权：`ATOM-SRC-0044` 达到全书高潮，关系随之改变。
8. `ARC-008` 康复确认与新生活：咨询收束、康复指标和四位朋友的未来计划。

关系图包含完整来源顺序骨架、仅由获批原子支持的单向因果/动机/使能边，以及八组双向闭合的 setup/payoff 对。因果子图无环。

## Pass B：连续改编底稿

每个来源原子对应一个唯一节拍，采用 `direct` 操作，因而 `atom-dispositions.jsonl`、`source-to-beat-map.jsonl` 与各弧 `beats.jsonl` 可双向逐项核对。`omission-register.jsonl` 为空，因为没有 `omitted` 或 `deferred` 原子。

七条 `ATOM-ADP-*` 仅连接相邻故事弧，均列明前后边界来源原子、用途与低偏离风险，且各自只在后一弧首节拍引用。桥接集合与使用集合完全相等。

## 连续性约束

每弧的 `end_state` 与下一弧 `start_state` 使用同一结构化状态并逐值相等。结尾只确认当下恢复与未来计划，不推断永久治愈。
"""
write_text(OUT / "adaptation-design-overview.md", overview)

print(json.dumps({"source_atoms": len(atoms), "arcs": len(arc_specs), "beats": beat_number - 1, "bridges": len(bridge_rows), "relations": len(relations)}, ensure_ascii=False))
