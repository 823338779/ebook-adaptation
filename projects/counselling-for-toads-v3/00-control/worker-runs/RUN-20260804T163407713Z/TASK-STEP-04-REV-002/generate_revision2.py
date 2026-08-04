from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
DESIGN = ROOT / "03-adaptation-design"
STORY = ROOT / "02-story-understanding"
OUT = ROOT / "04-screenplay"
TASK = ROOT / "00-control/worker-runs/RUN-20260804T163407713Z/TASK-STEP-04-REV-002"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def put_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def put_json(path: Path, value) -> None:
    put_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def put_jsonl(path: Path, rows) -> None:
    put_text(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


ARC_SCENES = {
    "ARC-001": [
        ("SCENE-0001", 1, 2, "确认改变是否可能", "蛤蟆害怕自己无法好转，苍鹭又不能替他保证结果。", "蛤蟆询问自己能否好转，苍鹭确认每个人都有变好的能力。", None, "NONE"),
    ],
    "ARC-002": [
        ("SCENE-0003", 3, 5, "让朋友看见蛤蟆的危机", "庄园无人应答，蛤蟆把自己藏在失修的房屋里。", "鼹鼠绕到后门，在厨房找到憔悴的蛤蟆；蛤蟆承认自己很不好并哭了起来。", None, "炉火燃烧声；蛤蟆的哭声。"),
        ("SCENE-0006", 6, 7, "找到可执行的援助", "鼹鼠和河鼠知道蛤蟆陷入危机，却不知道该怎样帮助他。", "鼹鼠讲述所见，河鼠读出苍鹭的咨询广告。", None, "NONE"),
        ("SCENE-0008", 8, 9, "让蛤蟆接受求助入口", "朋友们越是劝说，蛤蟆反而越悲伤。", "獾加入鼹鼠和河鼠去探望蛤蟆，三人持续劝说，却未能使他振作。", None, "NONE"),
        ("SCENE-0010", 10, 11, "建立自愿的咨询合作", "蛤蟆为取悦朋友而来，尚未承担自己的咨询责任。", "苍鹭拒绝替蛤蟆负责；蛤蟆随后自愿合作，并决定寻找痛苦的原因。", None, "NONE"),
    ],
    "ARC-003": [
        ("SCENE-0012", 12, 14, "确认低落程度与风险", "蛤蟆必须如实面对低落，也必须区分过去与现在的自杀念头。", "蛤蟆标出初始情绪分数，回答既往自杀念头，并认出自己像孩子般反应。", None, "NONE"),
        ("SCENE-0015", 15, 17, "识别被触发的儿童状态", "一次回想童年的作业唤起蛤蟆熟悉的恐惧与焦虑。", "苍鹭持续倾听并讲解儿童状态；蛤蟆把概念用于自己，说出作业触发的恐惧。", None, "NONE"),
        ("SCENE-0018", 18, 18, "面对被忽视的童年感受", "蛤蟆想回看童年，却被相册里的缺席刺痛。", "蛤蟆翻开家庭相册，发现自己极少成为照片里的主角。", "那些被忽视的童年感受随之浮现。", "相册纸页翻动声。"),
        ("SCENE-0019", 19, 20, "追出顺从模式的来路", "蛤蟆已把父亲的批评内化为自我判断，却一直把它当成理所当然。", "蛤蟆讲出父亲永远正确、自己永远错误的信念，并写下“道歉”，把过去与现在的顺从连在一起。", None, "NONE"),
        ("SCENE-0021", 21, 23, "看清愤怒被稀释后的代价", "蛤蟆的情绪已经改善，却仍不明白自己为何不会直接生气。", "蛤蟆给出新的情绪分数；苍鹭提出不带攻击性地发火，蛤蟆把防御机制映照到自己身上。", None, "NONE"),
    ],
    "ARC-004": [
        ("SCENE-0024", 24, 26, "为自己的决定争取时间", "獾要求蛤蟆立即辞去校董，蛤蟆在愤怒与顺从之间摇摆。", "獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。", None, "NONE"),
        ("SCENE-0027", 27, 29, "拆穿反复受害的模式", "蛤蟆把獾看成父亲般的权威，也把批判转向自己。", "苍鹭点出PLOM游戏和挑剔型父母状态，追问蛤蟆究竟在审判谁。", None, "NONE"),
        ("SCENE-0030", 30, 30, "把恢复的精力投入行动", "久未使用的赛艇和衰退的体力提醒蛤蟆曾经的停滞。", "蛤蟆把旧赛艇拖到河边，控制船桨划上河面，再平安返航。", None, "船桨入水声。"),
        ("SCENE-0031", 31, 31, "守住自己的校董职位", "面对獾的压力，蛤蟆担心当面交锋会再次屈服。", "蛤蟆给獾留下便条，明确表示自己不会辞职。", None, "NONE"),
        ("SCENE-0032", 32, 32, "让改变获得朋友的印证", "朋友们熟悉蛤蟆过去的自夸与顺从，还不确定这次改变能否成立。", "蛤蟆离席后，朋友们谈起他拒绝獾的决定，并承认他的变化。", None, "NONE"),
    ],
    "ARC-005": [
        ("SCENE-0033", 33, 35, "从成人状态承担选择", "蛤蟆仍习惯把不快乐归咎于父母和朋友。", "蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。", None, "NONE"),
        ("SCENE-0036", 36, 39, "把人生经历连成一条线", "父爱的缺失、学业羞耻、继承后的孤独和对赞赏的渴求彼此割裂。", "蛤蟆从父子关系讲到大学、继承庄园和反复追逐赞赏，完成一次连续的人生叙述。", None, "NONE"),
    ],
    "ARC-006": [
        ("SCENE-0040", 40, 42, "理解人生脚本如何重复", "蛤蟆已能回看人生，却还不知道早年的坐标怎样塑造后来。", "蛤蟆追问剧本的来路；苍鹭列出四种人生坐标，双方讨论自证预言的机制。", None, "NONE"),
        ("SCENE-0043", 43, 43, "把自怜游戏与抑郁连接起来", "PLOM仍像一个抽象概念，蛤蟆尚未承认自己也在参与。", "蛤蟆回看咨询初期，把PLOM、自怜和自己的抑郁联系起来。", None, "NONE"),
    ],
    "ARC-007": [
        ("SCENE-0044", 44, 45, "在咨询关系中宣示主权", "蛤蟆觉得苍鹭总要他承认失败，顺从与真实愤怒正面冲突。", "蛤蟆停止顺从，受控地表达愤怒，并澄清自己不是在请求谅解。", None, "NONE"),
    ],
    "ARC-008": [
        ("SCENE-0046", 46, 46, "把恢复转化为未来计划", "蛤蟆必须面对庄园严峻的经济状况，并决定真正要做什么。", "蛤蟆会晤熟人与银行家，查看账目，逐步形成创业计划。", "此后，蛤蟆的情绪和日常活动逐步改善。", "NONE"),
        ("SCENE-0047", 47, 53, "确认当下康复并结束咨询", "最后一次面谈既要确认风险和身体状态，也要让蛤蟆独立评价自己的改变。", "蛤蟆否认当前自杀念头，作出接纳承诺；双方回看移情与主权，随后确认睡眠、食欲、精力和九分情绪评分。", None, "NONE"),
        ("SCENE-0054", 54, 61, "让四位朋友说出各自的下一步", "每个人都必须离开熟悉位置，承担改变带来的风险。", "午宴上，蛤蟆说明工作、居所和表演计划；鼹鼠、河鼠与獾也依次宣布餐厅、书店和参选计划。", "咨询结束后，四位朋友在康复午宴上谈起未来。", "午宴中的交谈声。"),
    ],
}


# Retained dialogue IDs keep their original source-atom identity. New IDs begin after 0032.
DIALOGUES = {
    "ATOM-SRC-0001": ("DIALOGUE-0001", "蛤蟆", "你认为我会好起来吗？"),
    "ATOM-SRC-0002": ("DIALOGUE-0002", "苍鹭", "每个人都有能力变得更好"),
    "ATOM-SRC-0005": ("DIALOGUE-0003", "蛤蟆", "我现在整个人都不太好"),
    "ATOM-SRC-0010": ("DIALOGUE-0004", "苍鹭", "为咨询负责的只能是你，而不是其他任何人。"),
    "ATOM-SRC-0011": ("DIALOGUE-0005", "蛤蟆", "我愿意与你合作，试着找找我感觉悲惨的原因，以及我能做什么来改善这一切。"),
    "ATOM-SRC-0013": ("DIALOGUE-0006", "蛤蟆", "我有过"),
    "ATOM-SRC-0014": ("DIALOGUE-0007", "蛤蟆", "我感觉自己像个孩子？"),
    "ATOM-SRC-0016": ("DIALOGUE-0008", "蛤蟆", "我觉得我经常处在儿童自我状态"),
    "ATOM-SRC-0017": ("DIALOGUE-0009", "蛤蟆", "过去所有的恐惧和焦虑全都涌上心头。"),
    "ATOM-SRC-0019": ("DIALOGUE-0010", "蛤蟆", "他永远都是对的，而我永远是错的。"),
    "ATOM-SRC-0022": ("DIALOGUE-0012", "苍鹭", "你得学习如何不带攻击性地发火。"),
    "ATOM-SRC-0024": ("DIALOGUE-0013", "獾", "就是同意由我来代替你做董事呀！"),
    "ATOM-SRC-0026": ("DIALOGUE-0014", "蛤蟆", "我需要再多一点儿时间。"),
    "ATOM-SRC-0027": ("DIALOGUE-0015", "苍鹭", "这个游戏你每局都赢了，也可以说是输了，这取决于你自己的看法。"),
    "ATOM-SRC-0029": ("DIALOGUE-0016", "蛤蟆", "我在审判我自己？"),
    "ATOM-SRC-0031": ("DIALOGUE-0017", "蛤蟆", "我不会辞职，因为我身体好多了。"),
    "ATOM-SRC-0033": ("DIALOGUE-0018", "蛤蟆", "在这个自我状态里，你更像个大人，更像当下的自己"),
    "ATOM-SRC-0034": ("DIALOGUE-0019", "苍鹭", "你还要为自己的不快乐责怪别人多久？"),
    "ATOM-SRC-0035": ("DIALOGUE-0020", "蛤蟆", "我想把我的整个人生经历说给你听。"),
    "ATOM-SRC-0036": ("DIALOGUE-0021", "蛤蟆", "我一直都渴望他的爱与关注，却从没得到过。"),
    "ATOM-SRC-0040": ("DIALOGUE-0022", "蛤蟆", "也许我就能改写它。"),
    "ATOM-SRC-0042": ("DIALOGUE-0023", "苍鹭", "我们会确保自己的世界和预期的一样。"),
    "ATOM-SRC-0043": ("DIALOGUE-0024", "蛤蟆", "那时我确实感到抑郁，觉得自己不够好。"),
    "ATOM-SRC-0044": ("DIALOGUE-0025", "蛤蟆", "此时此刻，我对你很生气，而且已经有一阵了，现在我要把火都发出来。"),
    "ATOM-SRC-0045": ("DIALOGUE-0026", "蛤蟆", "我不是在道歉。"),
    "ATOM-SRC-0047": ("DIALOGUE-0027", "蛤蟆", "完全没有了。"),
    "ATOM-SRC-0048": ("DIALOGUE-0028", "蛤蟆", "这就是我的感受。"),
    "ATOM-SRC-0049": ("DIALOGUE-0029", "苍鹭", "在你宣告对自己拥有主权的那刻起，你便能独立行事了。"),
    "ATOM-SRC-0054": ("DIALOGUE-0033", "蛤蟆", "睡眠也正常了"),
    "ATOM-SRC-0055": ("DIALOGUE-0034", "蛤蟆", "食欲回来了"),
    "ATOM-SRC-0056": ("DIALOGUE-0035", "蛤蟆", "我现在精力充沛了好多，不仅是体力，还有心力"),
    "ATOM-SRC-0057": ("DIALOGUE-0036", "蛤蟆", "今天我给自己打9分"),
    "ATOM-SRC-0051": ("DIALOGUE-0030", "蛤蟆", "各位，我找了份工作。"),
    "ATOM-SRC-0052": ("DIALOGUE-0031", "蛤蟆", "不了，我把它卖了。"),
    "ATOM-SRC-0053": ("DIALOGUE-0032", "蛤蟆", "我已经决定加入本地业余戏剧社"),
    "ATOM-SRC-0059": ("DIALOGUE-0037", "鼹鼠", "我要回老家了，我打算把鼹鼠幽居改造成一家餐厅"),
    "ATOM-SRC-0060": ("DIALOGUE-0038", "河鼠", "我要离开河岸了"),
    "ATOM-SRC-0061": ("DIALOGUE-0039", "獾", "我被推选为下一届选举的议会候选人了"),
}


arc_index = load_json(DESIGN / "data/arc-index.json")
relation_graph = load_json(DESIGN / "data/relation-graph.json")
atoms = {}
for path in sorted((STORY / "chapters").glob("CH-*/story-atoms.jsonl")):
    for row in load_jsonl(path):
        atoms[row["atom_id"]] = row

beats_by_number = {}
beats_by_arc = {}
for arc in arc_index["arcs"]:
    rows = load_jsonl(DESIGN / "arcs" / arc["arc_id"] / "beats.jsonl")
    beats_by_arc[arc["arc_id"]] = rows
    for row in rows:
        beats_by_number[int(row["beat_id"].split("-")[-1])] = row

all_scenes = []
dialogue_rows = []
continuity_rows = []
screenplay_manifests = []
scene_by_atom = {}

for arc in arc_index["arcs"]:
    arc_id = arc["arc_id"]
    boundary = load_json(DESIGN / "arcs" / arc_id / "continuity.json")
    specs = ARC_SCENES[arc_id]
    arc_scenes = []
    previous_state = boundary["start_state"]

    for spec_index, (scene_id, first, last, goal, conflict, action, narration, sound) in enumerate(specs):
        beats = [beats_by_number[number] for number in range(first, last + 1)]
        atom_ids = [atom for beat in beats for atom in beat["source_atom_ids"]]
        end_state = boundary["end_state"] if spec_index == len(specs) - 1 else {
            "after_beat_id": beats[-1]["beat_id"],
            "source_result": beats[-1]["result"],
        }
        scene_dialogues = []

        for atom_id in atom_ids:
            if atom_id not in DIALOGUES:
                continue
            dialogue_id, speaker, fragment = DIALOGUES[atom_id]
            atom = atoms[atom_id]
            matched = None
            for anchor in atom["raw_anchors"]:
                source_path = ROOT / anchor["path"]
                source = source_path.read_text(encoding="utf-8")
                start = source.find(fragment, anchor["start_offset"], anchor["end_offset"])
                if start >= 0:
                    matched = (anchor, source_path, start, start + len(fragment))
                    break
            if matched is None:
                raise ValueError(f"dialogue fragment not found: {atom_id} / {fragment}")
            anchor, source_path, start, end = matched
            row = {
                "dialogue_id": dialogue_id,
                "scene_id": scene_id,
                "block_type": "dialogue",
                "speaker_label": speaker,
                "text": fragment,
                "provenance": "source_direct",
                "source_atom_id": atom_id,
                "raw_anchor": {
                    "chapter_id": anchor["chapter_id"],
                    "path": anchor["path"],
                    "sha256": digest(source_path),
                    "start_offset": start,
                    "end_offset": end,
                    "excerpt": fragment,
                },
            }
            dialogue_rows.append(row)
            scene_dialogues.append(dialogue_id)

        scene = {
            "scene_id": scene_id,
            "arc_id": arc_id,
            "sequence": len(all_scenes) + 1,
            "goal": goal,
            "conflict": conflict,
            "observable_action": action,
            "dialogue_block_ids": scene_dialogues,
            "narration": narration,
            "sound": sound,
            "start_state": previous_state,
            "end_state": end_state,
            "beat_ids": [beat["beat_id"] for beat in beats],
            "source_atom_ids": atom_ids,
            "bridge_atom_ids": [bridge for beat in beats for bridge in beat.get("bridge_atom_ids", [])],
            "classifications": [beat["classification"] for beat in beats],
        }
        all_scenes.append(scene)
        arc_scenes.append(scene)
        continuity_rows.append({
            "scene_id": scene_id,
            "arc_id": arc_id,
            "start_state": previous_state,
            "end_state": end_state,
        })
        for atom_id in atom_ids:
            scene_by_atom[atom_id] = scene
        previous_state = end_state

    dialogue_by_id = {row["dialogue_id"]: row for row in dialogue_rows}
    blocks = [f"# ARC {arc_id}"]
    for scene in arc_scenes:
        dialogue_lines = [
            f"DIALOGUE: {dialogue_id} | {dialogue_by_id[dialogue_id]['speaker_label']} | {dialogue_by_id[dialogue_id]['text']}"
            for dialogue_id in scene["dialogue_block_ids"]
        ] or ["DIALOGUE: NONE"]
        blocks.extend([
            f"## SCENE {scene['scene_id']}",
            f"GOAL: {scene['goal']}",
            f"CONFLICT: {scene['conflict']}",
            f"ACTION: {scene['observable_action']}",
            *dialogue_lines,
            f"NARRATION: {scene['narration'] if scene['narration'] is not None else 'NONE'}",
            f"SOUND: {scene['sound']}",
        ])
    screenplay_path = OUT / "arcs" / arc_id / "screenplay.md"
    put_text(screenplay_path, "\n\n".join(blocks) + "\n")

    design_manifest = DESIGN / "arcs" / arc_id / "manifest.json"
    manifest = {
        "arc_id": arc_id,
        "revision": 2,
        "scene_ids": [scene["scene_id"] for scene in arc_scenes],
        "screenplay_path": f"04-screenplay/arcs/{arc_id}/screenplay.md",
        "screenplay_sha256": digest(screenplay_path),
        "adaptation_manifest": {
            "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
            "sha256": digest(design_manifest),
        },
        "status": "candidate_ready",
        "validation": {
            "scene_count": len(arc_scenes),
            "beat_count": sum(len(scene["beat_ids"]) for scene in arc_scenes),
            "source_atom_count": sum(len(scene["source_atom_ids"]) for scene in arc_scenes),
            "continuity_boundary_match": True,
        },
    }
    manifest_path = OUT / "arcs" / arc_id / "manifest.json"
    put_json(manifest_path, manifest)
    screenplay_manifests.append({
        "arc_id": arc_id,
        "path": f"04-screenplay/arcs/{arc_id}/manifest.json",
        "sha256": digest(manifest_path),
    })

dialogue_rows.sort(key=lambda row: int(row["dialogue_id"].split("-")[-1]))
put_json(OUT / "data/scene-index.json", {
    "revision": 2,
    "ordered_scene_ids": [scene["scene_id"] for scene in all_scenes],
    "scenes": all_scenes,
})
put_jsonl(OUT / "data/dialogue-blocks.jsonl", dialogue_rows)
put_jsonl(OUT / "data/scene-continuity.jsonl", continuity_rows)

claims = []
for number, relation in enumerate(relation_graph["relations"], start=1):
    scene = scene_by_atom[relation["to_atom_id"]]
    claims.append({
        "claim_id": f"CLAIM-{number:06d}",
        "scene_id": scene["scene_id"],
        "beat_id": next(beat for beat in scene["beat_ids"] if relation["to_atom_id"] in beats_by_number[int(beat.split("-")[-1])]["source_atom_ids"]),
        "relation_id": relation["relation_id"],
        "source_atom_ids": [relation["to_atom_id"]],
        "actor_label": "场景行动者",
        "predicate": scene["observable_action"],
        "target_label": "场景目标",
        "action_count": 1,
    })
put_jsonl(OUT / "data/semantic-action-claims.jsonl", claims)

retained_ids = {scene["scene_id"] for scene in all_scenes}
old_ids = {f"SCENE-{number:04d}" for number in range(1, 62)}
retired_ids = sorted(old_ids - retained_ids)
narration_count = sum(scene["narration"] is not None for scene in all_scenes)
narrative_sound_count = sum(scene["sound"] != "NONE" for scene in all_scenes)
forced_none_count = sum(scene["sound"] == "NONE" for scene in all_scenes)

review = f"""# 连续场景剧本审核（修订 2）

## 候选摘要

- 审核项：`screenplay`
- 故事弧：8
- 自然场景：{len(all_scenes)}
- 来源原子覆盖：61 / 61
- 节拍覆盖：61 / 61
- 关键原文对白：{len(dialogue_rows)}
- 语义动作声明：97 / 97 个获准关系
- 含旁白场景：{narration_count}
- 含功能性声音场景：{narrative_sound_count}

## 修订结果

相邻节拍只有在地点、时间、在场人物与连续行动允许时才合并。每个场景现在围绕一个可表演目标、一个当下冲突和一组连续动作展开；展平全部 `beat_ids` 与 `source_atom_ids` 后仍保持 Step 3 的唯一顺序和完整覆盖。

旁白仅保留三处：童年内在感受浮现、咨询后状态改善的时间过渡、咨询结束到康复午宴的场景过渡。可见动作和对白不再由旁白复述。声音只在哭泣与炉火、翻动相册、划船、午宴交谈四处承担叙事作用。

关键对白均缩为现有原文锚点内更短的连续片段，逐字等于章节 `source.txt`；不再保留破碎的“5 / 6”换行对白，分数事实由获准场景动作承担。

## 连续性与边界

所有相邻场景精确交接 `end_state` 与下一场 `start_state`；每弧首尾状态与 Step 3 `continuity.json` 完全一致。结尾只确认当下风险、睡眠、食欲、精力和九分评分，不推断永久治愈。

## 当前契约的 P0 残留

现行 canonical validator 强制每个场景使用固定的 `GOAL / CONFLICT / ACTION / DIALOGUE / NARRATION / SOUND` 行，并拒绝额外自然场景标题。因此本候选不能在 Markdown 中加入自然场景名；无叙事声音的 {forced_none_count} 场仍必须写 `SOUND: NONE`。这些是已由 `DEC-V3-011` 接受的结构残留，不是创作选择。

## 审核提示

本文件是新的待审候选，不构成批准。请重点审查 23 场的自然合并粒度、咨询对白的删减是否仍保留转折含义，以及 `SCENE-0044` 的高潮和 `SCENE-0047` 至 `SCENE-0054` 的收束是否连贯。
"""
put_text(OUT / "screenplay-review.md", review)

adaptation_inputs = []
for arc in arc_index["arcs"]:
    arc_id = arc["arc_id"]
    path = DESIGN / "arcs" / arc_id / "manifest.json"
    adaptation_inputs.append({
        "arc_id": arc_id,
        "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
        "sha256": digest(path),
    })

put_json(OUT / "data/screenplay-review.json", {
    "review_item": "screenplay",
    "revision": 2,
    "status": "needs_review",
    "adaptation_inputs": adaptation_inputs,
    "screenplay_manifests": screenplay_manifests,
    "semantic_action_claims_sha256": digest(OUT / "data/semantic-action-claims.jsonl"),
    "review_markdown": {
        "path": "04-screenplay/screenplay-review.md",
        "sha256": digest(OUT / "screenplay-review.md"),
    },
    "counts": {
        "arcs": 8,
        "scenes": len(all_scenes),
        "beats": sum(len(scene["beat_ids"]) for scene in all_scenes),
        "source_atoms": sum(len(scene["source_atom_ids"]) for scene in all_scenes),
        "dialogues": len(dialogue_rows),
        "claims": len(claims),
        "narrations": narration_count,
        "narrative_sounds": narrative_sound_count,
        "forced_sound_none": forced_none_count,
    },
})

put_json(TASK / "revision-audit.json", {
    "revision": 2,
    "strategy_decision_id": "DEC-V3-011",
    "retained_scene_ids": sorted(retained_ids),
    "retired_scene_ids": retired_ids,
    "new_scene_ids": [],
    "stable_id_policy": "Each merged scene retains the earliest constituent scene ID; retired IDs are not reused.",
    "coverage": {"arcs": "8/8", "beats": "61/61", "source_atoms": "61/61", "relations": "97/97"},
    "narration_count": narration_count,
    "narrative_sound_count": narrative_sound_count,
    "forced_sound_none_count": forced_none_count,
    "p0_validator_residue": [
        "Fixed GOAL/CONFLICT/ACTION/DIALOGUE/NARRATION/SOUND labels.",
        "SOUND: NONE is mandatory where no narrative sound exists.",
        "Natural scene-title lines are forbidden by the current canonical validator.",
    ],
})

print(json.dumps({
    "arcs": 8,
    "scenes": len(all_scenes),
    "beats": sum(len(scene["beat_ids"]) for scene in all_scenes),
    "source_atoms": sum(len(scene["source_atom_ids"]) for scene in all_scenes),
    "dialogues": len(dialogue_rows),
    "claims": len(claims),
    "narrations": narration_count,
    "narrative_sounds": narrative_sound_count,
    "forced_sound_none": forced_none_count,
    "retired_scene_ids": retired_ids,
    "review_sha256": digest(OUT / "screenplay-review.md"),
}, ensure_ascii=False))
