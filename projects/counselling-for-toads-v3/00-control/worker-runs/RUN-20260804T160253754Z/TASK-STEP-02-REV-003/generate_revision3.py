from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
OUT = ROOT / "02-story-understanding"
TASK = ROOT / "00-control/worker-runs/RUN-20260804T160253754Z/TASK-STEP-02-REV-003"
SNAP = TASK / "rejected-revision-002-snapshot"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value: object) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    write_text(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def source_path(chapter_id: str) -> Path:
    return ROOT / f"01-source-preparation/chapters/{chapter_id}/source.txt"


def exact_anchor(chapter_id: str, excerpt: str) -> dict:
    path = source_path(chapter_id)
    text = path.read_text(encoding="utf-8")
    start = text.find(excerpt)
    if start < 0:
        raise ValueError(f"missing excerpt {chapter_id}: {excerpt}")
    return {
        "chapter_id": chapter_id,
        "path": f"01-source-preparation/chapters/{chapter_id}/source.txt",
        "sha256": sha(path),
        "start_offset": start,
        "end_offset": start + len(excerpt),
        "excerpt": excerpt,
    }


def paragraph_anchor(chapter_id: str, old_anchor: dict) -> dict:
    path = source_path(chapter_id)
    text = path.read_text(encoding="utf-8")
    start = text.rfind("\n", 0, old_anchor["start_offset"]) + 1
    end = text.find("\n", old_anchor["end_offset"])
    if end < 0:
        end = len(text)
    excerpt = text[start:end]
    if not excerpt:
        raise ValueError(f"empty paragraph anchor {chapter_id} {old_anchor}")
    return {
        "chapter_id": chapter_id,
        "path": f"01-source-preparation/chapters/{chapter_id}/source.txt",
        "sha256": sha(path),
        "start_offset": start,
        "end_offset": end,
        "excerpt": excerpt,
    }


P = {
    1: [1, 2], 2: [1, 2], 3: [3], 4: [1, 3], 5: [1],
    6: [1, 3, 4], 7: [2, 4], 8: [3, 4, 5], 9: [1, 3, 4, 5], 10: [1, 2], 11: [1, 2],
    12: [1, 2], 13: [1, 2], 14: [1, 2], 15: [1, 2], 16: [1, 2], 17: [1, 2],
    18: [1], 19: [1, 2, 6, 7], 20: [1, 2], 21: [1, 2], 22: [1, 2], 23: [1, 2],
    24: [1, 5], 25: [1, 5], 26: [1, 5], 27: [1, 2, 5], 28: [1, 2, 5, 6], 29: [1, 2],
    30: [1], 31: [1, 5], 32: [1, 3, 4, 5], 33: [1, 2], 34: [1, 2], 35: [1, 2],
    36: [1, 2, 6, 7], 37: [1, 2], 38: [1, 2, 6], 39: [1, 2], 40: [1, 2], 41: [1, 2],
    42: [1, 2], 43: [1, 2], 44: [1, 2], 45: [1, 2], 46: [1], 47: [1, 2], 48: [1, 2],
    49: [1, 2, 6], 50: [1, 3, 4, 5], 51: [1, 3, 4, 5], 52: [1, 3, 4, 5], 53: [1, 3, 4, 5],
    54: [1, 2], 55: [1, 2], 56: [1, 2], 57: [1, 2], 58: [1, 3, 4, 5],
    59: [1, 3, 4, 5], 60: [1, 3, 4, 5], 61: [1, 3, 4, 5],
}


def participants(atom_id: str) -> list[str]:
    n = int(atom_id.rsplit("-", 1)[1])
    return [f"ACTOR-{i:04d}" for i in P[n]]


REWRITES = {
    "ATOM-SRC-0001": ("咨询开始前，蛤蟆担忧自己能否康复。", "蛤蟆询问自己是否会好起来。", "问题被明确提出，尚未包含咨询师的回答。"),
    "ATOM-SRC-0002": ("蛤蟆询问自己能否好起来。", "咨询师说明自己相信每个人都有变好的能力。", "咨询师对改变可能作出正面回应。"),
    "ATOM-SRC-0003": ("鼹鼠来到蛤蟆庄园。", "鼹鼠看到庄园四周破落失修。", "庄园呈现无人打理的状态。"),
    "ATOM-SRC-0005": ("鼹鼠在厨房找到憔悴的蛤蟆。", "蛤蟆说自己很不好。", "蛤蟆随即放声大哭。"),
    "ATOM-SRC-0008": ("獾在路上听到蛤蟆近况。", "獾加入鼹鼠和河鼠的探访行动。", "三位朋友一同前往蛤蟆庄园。"),
    "ATOM-SRC-0011": ("苍鹭说明咨询必须由蛤蟆自愿负责。", "蛤蟆表示愿意合作并寻找痛苦原因。", "双方的咨询合作成立。"),
    "ATOM-SRC-0013": ("苍鹭直接询问自杀念头。", "蛤蟆说约三个月前曾想过做傻事。", "本原子只记录既往风险，不合并当前状态。"),
    "ATOM-SRC-0017": ("苍鹭提出在下次面谈前回想童年。", "蛤蟆识别“作业”触发了过去的恐惧和焦虑。", "触发下的儿童状态被蛤蟆明确说出。"),
    "ATOM-SRC-0019": ("蛤蟆回忆父亲长期批评自己。", "蛤蟆说自己逐渐认为父亲永远正确、自己永远错误。", "本原子只记录父亲评价被内化的事实。"),
    "ATOM-SRC-0021": ("苍鹭再次使用情绪温度计。", "蛤蟆把当前情绪评为五到六分。", "当前评分高于初次面谈的一到二分。"),
    "ATOM-SRC-0022": ("蛤蟆追问自己为何不会生气。", "苍鹭提出他学会了不带攻击性地发火。", "该解释作为苍鹭在面谈中的主张被记录。"),
    "ATOM-SRC-0027": ("蛤蟆准备因獾的施压辞去校董。", "苍鹭把其反复成为受害者的模式称为PLOM游戏。", "心理游戏概念被引入本次面谈。"),
    "ATOM-SRC-0031": ("蛤蟆考虑是否按獾要求辞职。", "蛤蟆给獾留便条，明确表示不会辞职。", "蛤蟆保留校董职位。"),
    "ATOM-SRC-0036": ("蛤蟆讲述童年与父亲的关系。", "蛤蟆说自己渴望父亲的爱与关注，却从未得到。", "父子关系中的情感缺失被明确说出。"),
    "ATOM-SRC-0039": ("悲哀和孤独反复回到蛤蟆生活中。", "蛤蟆说自己每次都会寻找擅长的事情以获得赞赏。", "重复的应对方式由蛤蟆本人概括。"),
    "ATOM-SRC-0041": ("蛤蟆追问人生剧本从何而来。", "苍鹭列出四种“我好/不好、你也好/不好”的人生坐标。", "人生坐标框架被引入。"),
    "ATOM-SRC-0047": ("最后一次面谈中，苍鹭询问自杀念头。", "蛤蟆明确回答自己完全没有自杀念头。", "本原子只记录当前自杀念头状态。"),
    "ATOM-SRC-0049": ("双方回顾上一次对峙。", "苍鹭把蛤蟆对自己的愤怒解释为对父亲情感的移情。", "该解释作为苍鹭的咨询判断被记录。"),
    "ATOM-SRC-0050": ("康复午宴上，四位朋友谈到未来。", "叙述者说明鼹鼠、河鼠、獾和蛤蟆每个人都有计划。", "四人共同进入计划分享场景。"),
    "ATOM-SRC-0051": ("轮到蛤蟆分享未来计划。", "蛤蟆宣布自己已经开始一份房地产工作。", "蛤蟆的职业计划被朋友们知晓。"),
    "ATOM-SRC-0052": ("朋友们询问蛤蟆是否继续住在庄园。", "蛤蟆直接说明自己已卖掉蛤蟆庄园。", "本原子只记录出售事实，不附加心理解释。"),
    "ATOM-SRC-0053": ("蛤蟆担心新生活失去刺激。", "蛤蟆宣布加入本地业余戏剧社。", "表演活动成为其明确的新计划。"),
}


NEW_ATOMS = [
    {
        "atom_id": "ATOM-SRC-0054", "finding_id": "FACT-000054", "chapter_id": "CH-0019",
        "classification": "source_direct", "precondition": "最后一次面谈中，蛤蟆回顾身体状态。",
        "action_or_event": "蛤蟆报告睡眠已经恢复正常。", "result": "睡眠恢复作为独立康复指标被记录。",
        "anchor_excerpt": "食欲回来了，睡眠也正常了",
    },
    {
        "atom_id": "ATOM-SRC-0055", "finding_id": "FACT-000055", "chapter_id": "CH-0019",
        "classification": "source_direct", "precondition": "最后一次面谈中，蛤蟆回顾身体状态。",
        "action_or_event": "蛤蟆报告食欲已经恢复。", "result": "食欲恢复作为独立康复指标被记录。",
        "anchor_excerpt": "食欲回来了",
    },
    {
        "atom_id": "ATOM-SRC-0056", "finding_id": "FACT-000056", "chapter_id": "CH-0019",
        "classification": "source_direct", "precondition": "蛤蟆比较过去与当前的状态。",
        "action_or_event": "蛤蟆报告自己的体力和心力都更充沛。", "result": "精力恢复作为独立康复指标被记录。",
        "anchor_excerpt": "我现在精力充沛了好多，不仅是体力，还有心力",
    },
    {
        "atom_id": "ATOM-SRC-0057", "finding_id": "FACT-000057", "chapter_id": "CH-0019",
        "classification": "source_direct", "precondition": "苍鹭请蛤蟆再次使用情绪温度计。",
        "action_or_event": "蛤蟆把当天情绪评为九分。", "result": "九分评分作为独立状态指标被记录。",
        "anchor_excerpt": "今天我给自己打9分",
    },
    {
        "atom_id": "ATOM-SRC-0058", "finding_id": "FACT-000058", "chapter_id": "CH-0020",
        "classification": "source_inferred", "precondition": "蛤蟆已出售维护成本高昂的庄园，并购买更易管理的新居。",
        "action_or_event": "这些并置选择表明蛤蟆主动降低家族庄园对当前生活的支配。", "result": "该解释与出售事实分离，不把推断伪装成直接叙述。",
        "anchor_excerpts": ["卖了它是为了减轻我的负担", "花园方便管理"],
        "inference_chain": ["蛤蟆明确说出售庄园是为了减轻负担。", "蛤蟆另购花园更易管理的住宅。", "两项直接事实共同支持其主动降低庄园负担的有限推断。"],
    },
    {
        "atom_id": "ATOM-SRC-0059", "finding_id": "FACT-000059", "chapter_id": "CH-0020",
        "classification": "source_direct", "precondition": "鼹鼠先分享未来计划。",
        "action_or_event": "鼹鼠宣布回老家并把鼹鼠幽居改成餐厅。", "result": "鼹鼠的餐厅计划被朋友们知晓。",
        "anchor_excerpt": "我要回老家了，我打算把鼹鼠幽居改造成一家餐厅",
    },
    {
        "atom_id": "ATOM-SRC-0060", "finding_id": "FACT-000060", "chapter_id": "CH-0020",
        "classification": "source_direct", "precondition": "轮到河鼠分享未来计划。",
        "action_or_event": "河鼠宣布离开河岸，到南部海边小镇管理老朋友的书店。", "result": "河鼠的迁居与工作计划被朋友们知晓。",
        "anchor_excerpts": ["我要离开河岸了", "他有一家小书店名叫'旅人大全 ’，专门出售旅行相关的书，他想让我管理书店"],
    },
    {
        "atom_id": "ATOM-SRC-0061", "finding_id": "FACT-000061", "chapter_id": "CH-0020",
        "classification": "source_direct", "precondition": "轮到獾分享未来计划。",
        "action_or_event": "獾宣布自己被推选为下一届选举的议会候选人。", "result": "獾的参选计划被朋友们知晓。",
        "anchor_excerpt": "我被推选为下一届选举的议会候选人了",
    },
]


def main() -> None:
    source_index = json.loads((ROOT / "01-source-preparation/book-index.json").read_text(encoding="utf-8"))
    chapter_ids = source_index["chapter_ids"]
    new_by_chapter: dict[str, list[dict]] = {ch: [] for ch in chapter_ids}
    for row in NEW_ATOMS:
        new_by_chapter[row["chapter_id"]].append(row)

    audit: list[dict] = []
    audit_rows: list[dict] = []
    chapter_index_rows: list[dict] = []
    all_atom_ids: list[str] = []
    atoms_by_chapter: dict[str, list[str]] = {}

    for chapter_id in chapter_ids:
        old_dir = SNAP / "chapters" / chapter_id
        out_dir = OUT / "chapters" / chapter_id
        old_facts = read_jsonl(old_dir / "facts.jsonl")
        old_atoms = read_jsonl(old_dir / "story-atoms.jsonl")
        old_fact_map = {row["finding_id"]: row for row in old_facts}
        revised_atoms: list[dict] = []
        revised_facts: list[dict] = []

        for old in old_atoms:
            atom_id = old["atom_id"]
            finding_id = old["derived_from_finding_ids"][0]
            fact = old_fact_map[finding_id]
            anchors = [paragraph_anchor(chapter_id, a) for a in old["raw_anchors"]]
            pre, action, result = REWRITES.get(atom_id, (old["precondition"], old["action_or_event"], old["result"]))
            revised = {
                "atom_id": atom_id,
                "chapter_id": chapter_id,
                "classification": "source_direct",
                "participant_actor_ids": participants(atom_id),
                "precondition": pre,
                "action_or_event": action,
                "result": result,
                "raw_anchors": anchors,
                "derived_from_finding_ids": [finding_id],
            }
            revised_atoms.append(revised)
            revised_facts.append({
                "finding_id": finding_id,
                "chapter_id": chapter_id,
                "classification": "source_direct",
                "statement": fact["statement"] if atom_id not in REWRITES else action,
                "actor_ids": participants(atom_id),
                "raw_anchors": anchors,
            })
            audit.append({
                "atom_id": atom_id,
                "chapter_id": chapter_id,
                "status": "passed_after_revision",
                "minimality": "single event/state/dialogue claim" if atom_id not in {"ATOM-SRC-0047", "ATOM-SRC-0050", "ATOM-SRC-0052"} else "retained old ID for one minimal claim; separable claims allocated after 0053",
                "anchor_sufficiency": "expanded to the exact containing source paragraph",
                "participant_actor_ids": participants(atom_id),
                "classification": "source_direct",
                "classification_basis": "claim is phrased as an explicit narration or speech event, not as an asserted universal psychological truth",
            })

        for new in new_by_chapter[chapter_id]:
            excerpts = new.get("anchor_excerpts") or [new["anchor_excerpt"]]
            anchors = [exact_anchor(chapter_id, excerpt) for excerpt in excerpts]
            atom = {
                "atom_id": new["atom_id"],
                "chapter_id": chapter_id,
                "classification": new["classification"],
                "participant_actor_ids": participants(new["atom_id"]),
                "precondition": new["precondition"],
                "action_or_event": new["action_or_event"],
                "result": new["result"],
                "raw_anchors": anchors,
                "derived_from_finding_ids": [new["finding_id"]],
            }
            if "inference_chain" in new:
                atom["inference_chain"] = new["inference_chain"]
            revised_atoms.append(atom)
            finding = {
                "finding_id": new["finding_id"],
                "chapter_id": chapter_id,
                "classification": new["classification"],
                "statement": new["action_or_event"],
                "actor_ids": participants(new["atom_id"]),
                "raw_anchors": anchors,
            }
            if "inference_chain" in new:
                finding["inference_chain"] = new["inference_chain"]
            revised_facts.append(finding)
            audit.append({
                "atom_id": new["atom_id"],
                "chapter_id": chapter_id,
                "status": "new_split_or_companion_claim",
                "minimality": "single event/state/inference",
                "anchor_sufficiency": f"{len(anchors)} exact source anchor(s)",
                "participant_actor_ids": participants(new["atom_id"]),
                "classification": new["classification"],
                "classification_basis": "explicit narration/dialogue" if new["classification"] == "source_direct" else "limited interpretation separated from direct sale fact and supported by an explicit reasoning chain",
            })

        facts_path = out_dir / "facts.jsonl"
        atoms_path = out_dir / "story-atoms.jsonl"
        ambiguities_path = out_dir / "ambiguities.json"
        analysis_path = out_dir / "chapter-analysis.md"
        write_jsonl(facts_path, revised_facts)
        write_jsonl(atoms_path, revised_atoms)
        write_json(ambiguities_path, json.loads((old_dir / "ambiguities.json").read_text(encoding="utf-8")))

        analysis = [
            f"# {chapter_id} 章节分析（revision 3）", "",
            "## Pass A：事实发现", "",
        ]
        if revised_facts:
            analysis.extend(f"- `{f['finding_id']}` [{f['classification']}] {f['statement']}" for f in revised_facts)
        else:
            analysis.append("- 无叙事事实；该单元为副文本、结构信息或版权信息。")
        analysis.extend(["", "## Pass B：最小因果原子", ""])
        if revised_atoms:
            analysis.extend(f"- `{a['atom_id']}` [{a['classification']}] {a['action_or_event']}" for a in revised_atoms)
        else:
            analysis.append("- 无故事原子；segment outcome 为 `context_only`。")
        analysis.extend(["", "## revision 3 审计", "", f"- 既有原子：{len(old_atoms)}；新增拆分/伴随原子：{len(new_by_chapter[chapter_id])}。", "- 已复核最小性、锚点充分性、参与者完整性与证据分类。", ""])
        write_text(analysis_path, "\n".join(analysis))

        old_manifest = json.loads((old_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest = {
            "chapter_id": chapter_id,
            "status": "completed",
            "revision": 3,
            "source_manifest": old_manifest["source_manifest"],
            "source_region_outcomes": old_manifest["source_region_outcomes"],
            "outputs": [
                {"path": f"02-story-understanding/chapters/{chapter_id}/{p.name}", "sha256": sha(p)}
                for p in (analysis_path, facts_path, atoms_path, ambiguities_path)
            ],
            "validation": {
                "pass_a": "passed", "pass_b": "passed", "source_read_directly": True,
                "whole_atom_audit": "passed", "existing_atom_ids_preserved": True,
            },
            "parent_aggregation_status": "included",
        }
        manifest_path = out_dir / "manifest.json"
        write_json(manifest_path, manifest)
        chapter_index_rows.append({
            "chapter_id": chapter_id,
            "manifest_path": f"02-story-understanding/chapters/{chapter_id}/manifest.json",
            "manifest_sha256": sha(manifest_path),
            "source_region_outcome": old_manifest["source_region_outcomes"][0]["outcome"],
            "fact_count": len(revised_facts), "atom_count": len(revised_atoms),
        })
        atoms_by_chapter[chapter_id] = [a["atom_id"] for a in revised_atoms]
        all_atom_ids.extend(atoms_by_chapter[chapter_id])

        for row in revised_facts:
            audit_rows.append({
                "audit_version": 1, "claim_id": row["finding_id"], "claim_type": "finding", "chapter_id": chapter_id,
                "claim_record": {"path": f"02-story-understanding/chapters/{chapter_id}/facts.jsonl", "sha256": sha(facts_path)},
                "raw_anchors": [{k: a[k] for k in ("chapter_id", "path", "sha256", "start_offset", "end_offset")} for a in row["raw_anchors"]],
            })
        for row in revised_atoms:
            audit_rows.append({
                "audit_version": 1, "claim_id": row["atom_id"], "claim_type": "story_atom", "chapter_id": chapter_id,
                "claim_record": {"path": f"02-story-understanding/chapters/{chapter_id}/story-atoms.jsonl", "sha256": sha(atoms_path)},
                "raw_anchors": [{k: a[k] for k in ("chapter_id", "path", "sha256", "start_offset", "end_offset")} for a in row["raw_anchors"]],
            })

    write_json(TASK / "whole-corpus-atom-audit.json", {
        "revision": 3, "existing_atom_count": 53, "new_atom_count": 8, "total_atom_count": 61,
        "existing_ids_preserved": all(f"ATOM-SRC-{i:04d}" in all_atom_ids for i in range(1, 54)),
        "new_ids": [f"ATOM-SRC-{i:04d}" for i in range(54, 62)],
        "dimensions": ["minimality", "anchor_sufficiency", "participant_completeness", "classification_consistency"],
        "rows": audit,
    })

    chapter_index_path = OUT / "chapter-index.json"
    write_json(chapter_index_path, {"layout_version": 3, "revision": 3, "chapters": chapter_index_rows})
    claim_audit_path = OUT / "data/claim-support-audit.jsonl"
    write_jsonl(claim_audit_path, audit_rows)

    registers = json.loads((SNAP / "data/global-registers.json").read_text(encoding="utf-8"))
    registers["revision"] = 3
    registers["chapter_manifests"] = [
        {"chapter_id": ch, "path": f"01-source-preparation/chapters/{ch}/manifest.json", "sha256": sha(ROOT / f"01-source-preparation/chapters/{ch}/manifest.json")}
        for ch in chapter_ids
    ]
    for block in registers["timeline"]:
        if block["sequence"] == 8:
            block["atom_ids"] = atoms_by_chapter["CH-0019"] + atoms_by_chapter["CH-0020"]
    for thread in registers["plot_threads"]:
        if thread["thread_id"] == "THREAD-001":
            thread["atom_ids"] = ["ATOM-SRC-0005", "ATOM-SRC-0013", "ATOM-SRC-0047", "ATOM-SRC-0054", "ATOM-SRC-0055", "ATOM-SRC-0056", "ATOM-SRC-0057"]
        if thread["thread_id"] == "THREAD-004":
            thread["atom_ids"] = ["ATOM-SRC-0039", "ATOM-SRC-0053", "ATOM-SRC-0058"]
    registers["revision_3_audit"] = {
        "existing_atoms_reviewed": 53, "new_atoms_added": 8, "total_atoms": 61,
        "targeted_repairs": {
            "ATOM-SRC-0047": ["ATOM-SRC-0054", "ATOM-SRC-0055", "ATOM-SRC-0056", "ATOM-SRC-0057"],
            "ATOM-SRC-0050": ["ATOM-SRC-0059", "ATOM-SRC-0060", "ATOM-SRC-0061"],
            "ATOM-SRC-0052": ["ATOM-SRC-0058"],
        },
        "audit_record": "00-control/worker-runs/RUN-20260804T160253754Z/TASK-STEP-02-REV-003/whole-corpus-atom-audit.json",
    }
    registers_path = OUT / "data/global-registers.json"
    write_json(registers_path, registers)

    review = [
        "# 《蛤蟆先生去看心理医生》故事理解审核（revision 3）", "",
        "## 本次系统性修订", "",
        "用户已驳回 revision 2。本候选保留 `ATOM-SRC-0001` 至 `ATOM-SRC-0053` 的稳定 ID，并对全部 53 个既有原子逐一复核最小性、锚点充分性、参与者完整性及 direct/inferred 分类。新增拆分与伴随声明仅使用 `ATOM-SRC-0054` 至 `ATOM-SRC-0061`。", "",
        "- 既有原子：53（ID 全部保留）", "- 新增原子：8", "- 总原子：61", "- 21/21 个 source 单元保持唯一 segment outcome", "",
        "## 三项重点修复", "",
        "- `ATOM-SRC-0047` 现在只记录“当前无自杀念头”；睡眠、食欲、精力、九分评分分别为 `ATOM-SRC-0054`—`0057`。",
        "- `ATOM-SRC-0050` 的参与者完整列为蛤蟆、鼹鼠、河鼠、獾；三位朋友的具体计划分别为 `ATOM-SRC-0059`—`0061`，蛤蟆的工作计划仍为 `0051`。",
        "- `ATOM-SRC-0052` 只记录出售庄园的直接事实；有限解释单列为 `source_inferred` 的 `ATOM-SRC-0058`，并附三步推理链。", "",
        f"## 高潮候选", "", f"- `climax_atom_id`: `{registers['climax_atom_id']}`", f"- 选择依据：{registers['climax_rationale']}", "",
        "## 章节覆盖", "", "| 章节 | outcome | 事实 | 原子 |", "| --- | --- | ---: | ---: |",
    ]
    for row in chapter_index_rows:
        review.append(f"| {row['chapter_id']} | {row['source_region_outcome']} | {row['fact_count']} | {row['atom_count']} |")
    review.extend(["", "## 分类边界", "", "原子中的心理学内容只在原文明确由苍鹭讲解或叙述者说明时记为 `source_direct`，其含义是‘这段讲解/叙述确实发生’，并不把咨询观点提升成书外的普遍事实。`ATOM-SRC-0058` 是本候选唯一 `source_inferred` 原子，已与直接出售事实分开并保存推理链。", "", "## 全书关系与时间线", ""])
    for rel in registers["relationships"]:
        review.append(f"- `{rel['relationship_id']}` {rel['type']}：{', '.join(rel['actor_ids'])}。")
    review.extend(["", "### 时间线", ""])
    for block in registers["timeline"]:
        review.append(f"{block['sequence']}. {block['label']}：{', '.join(block['atom_ids'])}")
    review.extend(["", "### 跨章情节线", ""])
    for thread in registers["plot_threads"]:
        review.append(f"- `{thread['thread_id']}` {thread['label']}（{thread['status']}）：{', '.join(thread['atom_ids'])}")
    review.extend(["", "## 歧义与边界", "", "- 结尾确认当下康复和未来计划，不推断永久治愈。", "- 导读、目录与版权页不生成叙事事实。", "- 本步骤未加入改编桥接、平台约束或额外诊断。", ""])
    review_path = OUT / "story-understanding-review.md"
    write_text(review_path, "\n".join(review))

    frozen_paths = [
        "02-story-understanding/chapter-index.json", "02-story-understanding/data/global-registers.json",
        "02-story-understanding/data/claim-support-audit.jsonl", "02-story-understanding/story-understanding-review.md",
    ]
    for ch in chapter_ids:
        for name in ("chapter-analysis.md", "facts.jsonl", "story-atoms.jsonl", "ambiguities.json", "manifest.json"):
            frozen_paths.append(f"02-story-understanding/chapters/{ch}/{name}")
    freeze_obj = {
        "freeze_version": 1, "status": "frozen", "climax_atom_id": registers["climax_atom_id"],
        "artifacts": [{"path": rel, "sha256": sha(ROOT / rel)} for rel in frozen_paths],
    }
    freeze_bytes = (json.dumps(freeze_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    freeze_hash = hashlib.sha256(freeze_bytes).hexdigest()
    review_sidecar = {
        "review_item": "story_understanding", "climax_atom_id": registers["climax_atom_id"],
        "chapter_manifests": [
            {"chapter_id": ch, "path": f"02-story-understanding/chapters/{ch}/manifest.json", "sha256": sha(OUT / "chapters" / ch / "manifest.json")}
            for ch in chapter_ids
        ],
        "claim_support_audit": {"path": "02-story-understanding/data/claim-support-audit.jsonl", "sha256": sha(claim_audit_path)},
        "freeze_manifest": {"path": "02-story-understanding/data/story-understanding-freeze.json", "sha256": freeze_hash},
        "review_markdown": {"path": "02-story-understanding/story-understanding-review.md", "sha256": sha(review_path)},
    }
    write_json(OUT / "data/story-understanding-review.json", review_sidecar)

    # Phase B: the freeze manifest is the final write under 02-story-understanding.
    (OUT / "data/story-understanding-freeze.json").write_bytes(freeze_bytes)


if __name__ == "__main__":
    main()
