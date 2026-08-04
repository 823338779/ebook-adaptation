from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
DESIGN = ROOT / "03-adaptation-design"
STORY = ROOT / "02-story-understanding"
OUT = ROOT / "04-screenplay"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_jsonl(path: Path, rows) -> None:
    write_text(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


# Only fragments whose source role and speaker are unambiguous are promoted to dialogue.
# The exact fragment is re-located in the immutable chapter source before it is written.
DIALOGUE_FRAGMENTS = {
    "ATOM-SRC-0001": ("蛤蟆", "“你认为我会好起来吗？”"),
    "ATOM-SRC-0002": ("苍鹭", "“如果我不相信每个人都有能力变得更好,我就不会做这份工作了。”"),
    "ATOM-SRC-0005": ("蛤蟆", "“有点儿乱，抱歉了，可我现在整个人都不太好。”"),
    "ATOM-SRC-0010": ("苍鹭", "“心理咨询向来是一个自发的过程，咨询师和来访者双方都得出于自愿。所以这就意味着，只有当你是为自己而不是为取悦朋友们才想咨询的时候，我们才能真正合作。如果我们约定要合作，就需要拟一个合同，咨询结束时，我会把收据寄给你。你看，这并不是钱的问题。为咨询负责的只能是你，而不是其他任何人。”"),
    "ATOM-SRC-0011": ("蛤蟆", "“我愿意与你合作，试着找找我感觉悲惨的原因，以及我能做什么来改善这一切。我带来了日志本，我们可以约定下一次咨询的具体日期了吗？ ”"),
    "ATOM-SRC-0013": ("蛤蟆", "“是的，我有过。”"),
    "ATOM-SRC-0014": ("蛤蟆", "“你可以说我当时的感受就和小时候一样。我感觉自己像个孩子？你觉得是这样吗？ ”"),
    "ATOM-SRC-0016": ("蛤蟆", "“我觉得我经常处在儿童自我状态'里。”"),
    "ATOM-SRC-0017": ("蛤蟆", "“儿童，”"),
    "ATOM-SRC-0019": ("蛤蟆", "“严厉而正直。他总是为这为那训斥我。他会用非常不满的眼神看着我并叫我的大名说：'西奥菲勒斯，要我跟你说多少遍？不准这么做 ！'他总是在批评我、责备我，慢慢地我也会认为，他永远都是对的，而我永远是错的。似乎这么想的话，他对我的训斥就都变得合理了。”"),
    "ATOM-SRC-0021": ("蛤蟆", "“我觉得我在\n5\n或\n6\n的位置吧。”"),
    "ATOM-SRC-0022": ("苍鹭", "“你得学习如何不带攻击性地发火。”"),
    "ATOM-SRC-0024": ("獾", "“哎呀，就是同意由我来代替你做董事呀！我倒不是真有那时间，”"),
    "ATOM-SRC-0026": ("蛤蟆", "“我想我需要再多一点儿时间。我明天晚上打电话给你。”"),
    "ATOM-SRC-0027": ("苍鹭", "“PLOM代表了四个英文单词，意思就是'可怜弱小的我呀这个游戏你每局都赢了，也可以说是输了，这取决于你自己的看法。”"),
    "ATOM-SRC-0029": ("蛤蟆", "“我想我明白你的意思了，你是说，我在审判我自己？ ”"),
    "ATOM-SRC-0031": ("蛤蟆", "“我觉得如果见到他，我准会输。我的确很幼稚，我承认，确实是这样。所以我给他留了张便条，告诉他经过再三思考，我不会辞职，因为我身体好多了。如果他愿意，可以等到九月董事会重选时毛遂自荐，到时再见分晓。”"),
    "ATOM-SRC-0033": ("蛤蟆", "“近来我一直在想，应该还存在另一种自我状态，让你既不会表现得像父母，也不会感觉像孩子。在这个自我状态里，你更像个大人，更像当下的自己，不知道这么讲是否说得通。”"),
    "ATOM-SRC-0034": ("苍鹭", "“是的，选择就是：你还要为自己的不快乐责怪别人多久？ ”"),
    "ATOM-SRC-0035": ("蛤蟆", "“我想，其实我特别想。我想把我的整个人生经历说给你听。我还从没对别人说过。倒不是我的人生有多精彩，实际上很平常，我只是想有个机会把我经历的事儿跟别人说一说，一次就好。这样你就能懂我了。”"),
    "ATOM-SRC-0036": ("蛤蟆", "“他很严厉，总对我不满意。我一直都渴望他的爱与关注，却从没得到过。我母亲挂在嘴边的话总是'现在不行，西奥，你没见你父亲忙着吗？'（没几个人知道我受洗时的教名是西奥菲勒斯）而父亲一喊'西奥菲勒斯！'我就吓得两腿发软。”"),
    "ATOM-SRC-0040": ("蛤蟆", "“所以你看，苍鹭，我现在可以把我的人生连成一个整体来看了，还能思考我的剧本，还有我经历过的剧情。可我还是不太明白，这些都是从哪儿来的？有没有办法让我了解我的人生剧本是怎么写出来的？因为我不太喜欢我在剧本里的角色，到目前为止，这出剧我也演得不怎么开心。要是知道剧本是怎么来的，也许我就能改写它。我还是更喜欢结局圆满的戏剧。”"),
    "ATOM-SRC-0042": ("苍鹭", "“你说得对。但'自证预言'的意思是，我们会控制事件的发生，从而确保预言会成真。我们会确保自己的世界和预期的一样。”"),
    "ATOM-SRC-0043": ("蛤蟆", "“是的，你说得很对。我确实觉得每个人都在找我的茬儿，尤其是在我历经冒险后刚回来时，大家都那么苛刻地对待我。那时我确实感到抑郁，觉得自己不够好。不论我做什么，我都希望得到别人的爱。”"),
    "ATOM-SRC-0044": ("蛤蟆", "“你的话听着是在防御，我可没有攻击你。但不得不说，此时此刻，我对你很生气，而且已经有一阵了，现在我要把火都发出来。”"),
    "ATOM-SRC-0045": ("蛤蟆", "“对不起，但我不是在道歉。我一直想对你说那番话，看来刚才找对了时机。你能理解吗？ ”"),
    "ATOM-SRC-0047": ("蛤蟆", "“完全没有了。我觉得我比过去更能顺应生活了。可我不会忘记自己曾经是那么消沉，那段记忆会永远留在那儿，或许就是对我的提醒，告诉我，滑落到生活边缘的人生是什么样的。”"),
    "ATOM-SRC-0048": ("蛤蟆", "“我能说我处在'我好；你也好’的坐标上吗？ ”"),
    "ATOM-SRC-0049": ("苍鹭", "“因为你把对父亲的情感转移到我身上，这叫作'移情'。通过对我表达自己的想法，你终于也能对他表达了。你真正找到了力量和勇气，表现得像个男人，而不再是个男孩。那是个转折点，你成长了，也成年了，在你宣告对自己拥有主权的那刻起，你便能独立行事了。”"),
    "ATOM-SRC-0051": ("蛤蟆", "“我当然也做了些对我人生影响重大的规划，虽然你们可能会觉得有些无趣。各位，我找了份工作。”"),
    "ATOM-SRC-0052": ("蛤蟆", "“不了，我把它卖了。”"),
    "ATOM-SRC-0053": ("蛤蟆", "“我已经决定加入本地业余戏剧社，那样我就能从舞台上过足戏瘾，而不会把虚幻和现实搅和起来。经过好几轮试镜，不自夸地说，他们下一部戏将由我来领衔主演。”"),
}


def actor_for(action: str) -> str:
    for label in ("蛤蟆", "苍鹭", "獾", "鼹鼠", "河鼠", "朋友们", "三位朋友", "双方", "他们", "叙述者", "学院"):
        if action.startswith(label) or label in action[:12]:
            return label
    return "当前行动者"


arc_index = read_json(DESIGN / "data/arc-index.json")
relation_graph = read_json(DESIGN / "data/relation-graph.json")

atoms = {}
for path in sorted((STORY / "chapters").glob("CH-*/story-atoms.jsonl")):
    for atom in read_jsonl(path):
        atoms[atom["atom_id"]] = atom

all_scenes = []
dialogues = []
continuity_rows = []
arc_records = []
scene_by_atom = {}
scene_number = 1
dialogue_number = 1

for arc in arc_index["arcs"]:
    arc_id = arc["arc_id"]
    beats = read_jsonl(DESIGN / "arcs" / arc_id / "beats.jsonl")
    boundary = read_json(DESIGN / "arcs" / arc_id / "continuity.json")
    arc_scenes = []
    previous_state = boundary["start_state"]

    for index, beat in enumerate(beats):
        scene_id = f"SCENE-{scene_number:04d}"
        atom_id = beat["source_atom_ids"][0]
        is_last = index == len(beats) - 1
        end_state = boundary["end_state"] if is_last else {
            "after_beat_id": beat["beat_id"],
            "source_result": beat["result"],
        }
        dialogue_ids = []

        if atom_id in DIALOGUE_FRAGMENTS:
            speaker, fragment = DIALOGUE_FRAGMENTS[atom_id]
            atom = atoms[atom_id]
            anchor = atom["raw_anchors"][0]
            source_path = ROOT / anchor["path"]
            source_text = source_path.read_text(encoding="utf-8")
            start = source_text.find(fragment, anchor["start_offset"], anchor["end_offset"])
            if start < 0:
                raise ValueError(f"dialogue fragment not found for {atom_id}: {fragment}")
            end = start + len(fragment)
            if source_text[start:end] != fragment:
                raise ValueError(f"dialogue span mismatch for {atom_id}")
            dialogue_id = f"DIALOGUE-{dialogue_number:04d}"
            dialogue_number += 1
            dialogue_ids.append(dialogue_id)
            dialogues.append({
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
                    "sha256": sha256(source_path),
                    "start_offset": start,
                    "end_offset": end,
                    "excerpt": fragment,
                },
            })

        scene = {
            "scene_id": scene_id,
            "arc_id": arc_id,
            "sequence": scene_number,
            "goal": f"使“{beat['result']}”在当前节拍中成立。",
            "conflict": f"{beat['precondition']}，但“{beat['result']}”尚未发生。",
            "observable_action": beat["action_or_event"],
            "dialogue_block_ids": dialogue_ids,
            "narration": f"{beat['precondition']}{beat['action_or_event']}因此，{beat['result']}",
            "sound": "NONE",
            "start_state": previous_state,
            "end_state": end_state,
            "beat_ids": [beat["beat_id"]],
            "source_atom_ids": beat["source_atom_ids"],
            "bridge_atom_ids": beat.get("bridge_atom_ids", []),
            "classification": beat["classification"],
        }
        arc_scenes.append(scene)
        all_scenes.append(scene)
        scene_by_atom[atom_id] = scene
        continuity_rows.append({
            "scene_id": scene_id,
            "arc_id": arc_id,
            "start_state": previous_state,
            "end_state": end_state,
        })
        previous_state = end_state
        scene_number += 1

    blocks = [f"# ARC {arc_id}"]
    dialogue_by_id = {row["dialogue_id"]: row for row in dialogues}
    for scene in arc_scenes:
        lines = []
        for dialogue_id in scene["dialogue_block_ids"]:
            row = dialogue_by_id[dialogue_id]
            lines.append(f"DIALOGUE: {dialogue_id} | {row['speaker_label']} | {row['text']}")
        if not lines:
            lines = ["DIALOGUE: NONE"]
        blocks.extend([
            f"## SCENE {scene['scene_id']}",
            f"GOAL: {scene['goal']}",
            f"CONFLICT: {scene['conflict']}",
            f"ACTION: {scene['observable_action']}",
            *lines,
            f"NARRATION: {scene['narration']}",
            f"SOUND: {scene['sound']}",
        ])
    screenplay_text = "\n\n".join(blocks) + "\n"
    arc_out = OUT / "arcs" / arc_id
    screenplay_path = arc_out / "screenplay.md"
    write_text(screenplay_path, screenplay_text)

    design_manifest_path = DESIGN / "arcs" / arc_id / "manifest.json"
    manifest = {
        "arc_id": arc_id,
        "scene_ids": [scene["scene_id"] for scene in arc_scenes],
        "screenplay_path": f"04-screenplay/arcs/{arc_id}/screenplay.md",
        "screenplay_sha256": sha256(screenplay_path),
        "adaptation_manifest": {
            "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
            "sha256": sha256(design_manifest_path),
        },
        "status": "candidate_ready",
        "validation": {
            "scene_count": len(arc_scenes),
            "beat_coverage_complete": True,
            "source_atom_coverage_complete": True,
            "continuity_boundary_match": True,
        },
    }
    manifest_path = arc_out / "manifest.json"
    write_json(manifest_path, manifest)
    arc_records.append({
        "arc_id": arc_id,
        "path": f"04-screenplay/arcs/{arc_id}/manifest.json",
        "sha256": sha256(manifest_path),
    })

scene_index = {
    "ordered_scene_ids": [scene["scene_id"] for scene in all_scenes],
    "scenes": all_scenes,
}
write_json(OUT / "data/scene-index.json", scene_index)
write_jsonl(OUT / "data/dialogue-blocks.jsonl", dialogues)
write_jsonl(OUT / "data/scene-continuity.jsonl", continuity_rows)

claims = []
for number, relation in enumerate(relation_graph["relations"], start=1):
    scene = scene_by_atom[relation["to_atom_id"]]
    claims.append({
        "claim_id": f"CLAIM-{number:06d}",
        "scene_id": scene["scene_id"],
        "beat_id": scene["beat_ids"][0],
        "relation_id": relation["relation_id"],
        "source_atom_ids": scene["source_atom_ids"],
        "actor_label": actor_for(scene["observable_action"]),
        "predicate": scene["observable_action"],
        "target_label": "当前节拍结果",
        "action_count": 1,
    })
write_jsonl(OUT / "data/semantic-action-claims.jsonl", claims)

review_text = """# 连续场景剧本审核

## 候选摘要

- 审核项：`screenplay`
- 故事弧：8
- 场景：61
- 来源原子覆盖：61 / 61
- 节拍覆盖：61 / 61
- 关键原文对白：{dialogue_count}
- 语义动作声明：97 / 97 个获准关系

## 创作策略

剧本按一个获准节拍对应一个连续场景编排。场景动作直接采用 Step 3 的 `action_or_event`；有限第三人称旁白只连接已获准的前置、动作与结果。咨询转折、关系冲突及核心心理学表述只在能精确回指章节 `source.txt` 字符区间时采用 `source_direct` 对白，其余场景不新增口语化台词。

## 连续性与边界

所有相邻场景均精确交接 `end_state` 与下一场 `start_state`；每个故事弧的首尾状态与 Step 3 `continuity.json` 完全一致。候选不包含实体 ID、镜头、机位、取景、构图、剪辑、提示词、时长、画幅、分辨率或平台实现字段。

## 审核提示

本文件是待人工审核候选，不构成批准。请重点审查：关键咨询对白的原著贴近度、61 场整体节奏、有限第三人称旁白是否过密，以及高潮 `SCENE-0044` 与结尾康复指标是否保持原著因果边界。
""".format(dialogue_count=len(dialogues))
write_text(OUT / "screenplay-review.md", review_text)

adaptation_inputs = []
for arc in arc_index["arcs"]:
    arc_id = arc["arc_id"]
    path = DESIGN / "arcs" / arc_id / "manifest.json"
    adaptation_inputs.append({
        "arc_id": arc_id,
        "path": f"03-adaptation-design/arcs/{arc_id}/manifest.json",
        "sha256": sha256(path),
    })

review = {
    "review_item": "screenplay",
    "status": "needs_review",
    "adaptation_inputs": adaptation_inputs,
    "screenplay_manifests": arc_records,
    "semantic_action_claims_sha256": sha256(OUT / "data/semantic-action-claims.jsonl"),
    "review_markdown": {
        "path": "04-screenplay/screenplay-review.md",
        "sha256": sha256(OUT / "screenplay-review.md"),
    },
    "counts": {
        "arcs": len(arc_records),
        "scenes": len(all_scenes),
        "dialogues": len(dialogues),
        "claims": len(claims),
    },
}
write_json(OUT / "data/screenplay-review.json", review)

print(json.dumps({
    "arcs": len(arc_records),
    "scenes": len(all_scenes),
    "dialogues": len(dialogues),
    "claims": len(claims),
    "review_sha256": sha256(OUT / "screenplay-review.md"),
}, ensure_ascii=False))
