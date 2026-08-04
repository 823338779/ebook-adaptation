from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3")
OUT = ROOT / "02-story-understanding"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj: object) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    write_text(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def anchor(chapter_id: str, excerpt: str, occurrence: int = 0) -> dict:
    rel = f"01-source-preparation/chapters/{chapter_id}/source.txt"
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    start = -1
    cursor = 0
    for _ in range(occurrence + 1):
        start = text.find(excerpt, cursor)
        if start < 0:
            raise ValueError(f"missing excerpt in {chapter_id}: {excerpt}")
        cursor = start + len(excerpt)
    return {
        "chapter_id": chapter_id,
        "path": rel,
        "sha256": sha(path),
        "start_offset": start,
        "end_offset": start + len(excerpt),
        "excerpt": excerpt,
    }


CLAIMS: dict[str, list[tuple[str, str, str, str, list[str]]]] = {
    "CH-0001": [],
    "CH-0002": [
        ("蛤蟆询问咨询师自己是否会好起来。", "蛤蟆对康复缺乏把握。", "蛤蟆询问自己能否好转。", "咨询师正面回应其改变可能。", ["你认为我会好起来吗？"]),
        ("咨询师相信每个人都有变好的能力。", "蛤蟆请求对预后的判断。", "咨询师说明其从业信念。", "改变能力被确立为咨询前提。", ["如果我不相信每个人都有能力变得更好"]),
    ],
    "CH-0003": [],
    "CH-0004": [],
    "CH-0005": [
        ("鼹鼠发现蛤蟆庄园无人打理、景象破落。", "鼹鼠前往蛤蟆庄园探访。", "他观察到庄园失修。", "外部环境显出蛤蟆生活失序。", ["四周是一派破落景象"]),
        ("鼹鼠在厨房发现躲在旧衣服下的蛤蟆。", "前门无人应答，厨房炉火仍燃。", "鼹鼠绕到后门查看。", "他找到蛤蟆。", ["旧衣服底下是……是蛤蟆"]),
        ("蛤蟆说自己很不好并放声大哭。", "蛤蟆憔悴、衣着污脏。", "蛤蟆承认状态不佳。", "压抑的悲伤当场爆发。", ["我现在整个人都不太好"]),
    ],
    "CH-0006": [
        ("鼹鼠把蛤蟆的情况告诉河鼠。", "鼹鼠探望蛤蟆归来。", "鼹鼠向河鼠讲述所见。", "两位朋友开始商议援助。", ["鼹鼠把蛤蟆的事情都告诉了河鼠"]),
        ("河鼠从报纸读到苍鹭小筑的咨询广告。", "朋友们不知怎样帮助蛤蟆。", "河鼠读出咨询师广告。", "心理咨询成为可执行选项。", ["资质合格的咨询师，诚接新来访者"]),
        ("鼹鼠、河鼠和獾一同前往蛤蟆庄园施援。", "獾在途中得知蛤蟆的状况。", "獾加入两位朋友。", "三人形成共同援助行动。", ["三个好友手挽着手"]),
    ],
    "CH-0007": [
        ("朋友们的照料、鼓励和训诫都未改善蛤蟆的抑郁。", "朋友们试图让蛤蟆振作。", "他们持续劝说蛤蟆。", "蛤蟆反而更加悲伤忧郁。", ["朋友们越是细致地劝说他该怎么做，他就越是悲伤忧郁"]),
        ("苍鹭指出咨询必须由蛤蟆自愿并为自己负责。", "蛤蟆是为取悦朋友而来。", "苍鹭拒绝代替蛤蟆承担咨询责任。", "蛤蟆开始理解自己必须主动参与。", ["为咨询负责的只能是你，而不是其他任何人"]),
        ("蛤蟆决定与苍鹭合作，寻找痛苦原因和改善办法。", "蛤蟆意识到咨询要求主动参与。", "蛤蟆作出经过思考的决定。", "双方建立每周面谈的合作。", ["我愿意与你合作，试着找找我感觉悲惨的原因"]),
    ],
    "CH-0008": [
        ("蛤蟆把当前情绪标在一到二之间。", "苍鹭请蛤蟆量化真实感受。", "蛤蟆在情绪温度计上作答。", "其严重低落获得明确基线。", ["蛤蟆毫不犹豫地在\n1\n和\n2\n中间做了记号"]),
        ("蛤蟆承认三个月前有过自杀念头，但鼹鼠来访后未再出现。", "蛤蟆曾觉得无路可走。", "他向苍鹭坦白风险历史。", "当前风险与既往高危状态被区分。", ["大约三个月前，一切显得那么黯淡，我找不到出路"]),
        ("蛤蟆把受训斥时的感受辨认为儿童自我状态。", "他回顾朋友责骂与父亲批评带来的感受。", "蛤蟆识别自己像小时候一样反应。", "咨询获得第一个可复用的自我状态概念。", ["我感觉自己像个孩子"]),
    ],
    "CH-0009": [
        ("苍鹭的倾听使蛤蟆开始探索和审视自己。", "蛤蟆得到持续、专注的关注。", "他尝试更准确表达所思所感。", "蛤蟆进入学习模式。", ["蛤蟆开启了学习模式"]),
        ("蛤蟆认识到自己经常处在儿童自我状态。", "苍鹭讲解自然型儿童的基本情感。", "蛤蟆把概念用于自身。", "抽象理论开始连接个人经验。", ["我觉得我经常处在儿童自我状态"]),
        ("作业一词触发蛤蟆过去在学校的恐惧和焦虑。", "苍鹭要求他回想童年。", "蛤蟆先以借口回避。", "他随后识别触发下的儿童状态。", ["过去所有的恐惧和焦虑全都涌上心头"]),
    ],
    "CH-0010": [
        ("老照片使蛤蟆为自己很少成为照片主角而悲伤。", "蛤蟆按要求回想童年。", "他翻看家庭相册。", "被忽视的童年感受浮现。", ["因为他极少是照片里的主角"]),
        ("蛤蟆描述父亲严厉批评、母亲受制于父亲。", "蛤蟆进入童年叙述。", "他讲出父母的具体对待方式。", "其顺从模式获得家庭来源。", ["他永远都是对的，而我永远是错的"]),
        ("蛤蟆识别同意、取悦、道歉和依赖等顺从行为延续至成年。", "蛤蟆回看自己如何应对父母权力。", "他参与列出顺从行为。", "过去与当前行为模式被连结。", ["这个列表描述的不仅是我的过去，也是我的现在"]),
    ],
    "CH-0011": [
        ("蛤蟆报告睡眠和兴趣改善，情绪升到五或六。", "此前基线在一与二之间。", "蛤蟆重新读报并自评情绪。", "康复出现可观察进展。", ["我觉得我在\n5\n或\n6\n的位置吧"]),
        ("苍鹭说明蛤蟆学会以非攻击方式释放愤怒。", "蛤蟆以为自己不会生气。", "双方分析撒泼、怄气等模式。", "被压抑的愤怒获得行为解释。", ["你得学习如何不带攻击性地发火"]),
        ("蛤蟆认识到许多行为来自适应型儿童。", "咨询梳理愤怒的稀释和防御机制。", "蛤蟆把理论映射到自身。", "他开始看到旧模式的代价。", ["他的许多行为都源自“适应型儿童”的自己"]),
    ],
    "CH-0012": [
        ("獾要求蛤蟆辞去学校董事职位，好让自己接任。", "蛤蟆因抑郁缺席董事会议。", "獾不请自来提出辞职方案。", "蛤蟆的自主权受到直接挑战。", ["同意由我来代替你做董事呀"]),
        ("蛤蟆虽愤怒，却又考虑獾也许是对的。", "獾要求蛤蟆立即写辞职信。", "蛤蟆在愤怒与顺从间摇摆。", "旧有适应模式再次启动。", ["可他转念一想，也许獾终究是对的"]),
        ("蛤蟆没有立即服从，而是争取到第二天再答复。", "獾要求当晚得到答复。", "蛤蟆请求更多时间。", "他为独立决定保留空间。", ["我明天晚上打电话给你"]),
    ],
    "CH-0013": [
        ("苍鹭把蛤蟆反复成为受害者的模式称为PLOM游戏。", "蛤蟆打算因獾施压而辞职。", "苍鹭提出心理游戏与共谋概念。", "蛤蟆强烈抵抗后开始探索该模式。", ["可怜弱小的我"]),
        ("苍鹭用父母自我状态解释獾的挑剔和权威行为。", "蛤蟆说獾让他想到父亲。", "双方识别挑剔型父母状态。", "蛤蟆获得预测和理解獾行为的框架。", ["獾处在 父母自我状态"]),
        ("蛤蟆发现自己的挑剔型父母主要审判自己。", "蛤蟆以为自己从不批评别人。", "苍鹭追问他在审判谁。", "蛤蟆识别自我谴责与自我惩罚。", ["你是说，我在审判我自己"]),
    ],
    "CH-0014": [
        ("蛤蟆重新划船并从中感到开心。", "他的精力和理性思考能力恢复。", "蛤蟆把旧赛艇划上河。", "停滞的生活重新出现主动活动。", ["开始轻缓地划向河的上游"]),
        ("蛤蟆决定不辞去校董职位，并给獾留便条说明决定。", "蛤蟆曾认为自己无法对抗獾。", "他按自己的想法拒绝辞职。", "蛤蟆第一次在具体事务中维护自主权。", ["我不会辞职"]),
        ("河鼠和鼹鼠观察到蛤蟆更会倾听且能反抗獾。", "三位朋友午餐重聚。", "朋友们在蛤蟆离开后讨论变化。", "蛤蟆的内在改变获得外部印证。", ["蛤蟆过去是绝不敢反抗老獾的"]),
    ],
    "CH-0015": [
        ("蛤蟆自行发现成人自我状态。", "他感到更有力量且不再被悲伤完全支配。", "蛤蟆推导出不同于父母和儿童的状态。", "成人状态成为新的行动框架。", ["还存在另一种自我状态"]),
        ("苍鹭指出蛤蟆要在责怪他人和承担责任之间选择。", "蛤蟆把不快乐归因于朋友和父母。", "苍鹭把他带到选择的十字路口。", "责任被提出为改变处境的前提。", ["你还要为自己的不快乐责怪别人多久"]),
        ("蛤蟆决定下一次讲出完整人生故事。", "苍鹭承认尚不了解其全部经历。", "蛤蟆主动请求一次完整叙述。", "下一阶段的自我整合由蛤蟆设定议题。", ["我想把我的整个人生经历说给你听"]),
    ],
    "CH-0016": [
        ("蛤蟆讲述童年在家庭中孤独、害怕且渴望父爱。", "蛤蟆首次向专注听众讲完整人生。", "他回顾祖父、父母和早期记忆。", "成年模式获得跨代与早期经验背景。", ["我一直都渴望他的爱与关注，却从没得到过"]),
        ("蛤蟆在大学逃避学业，并以特设课完成学业。", "他在大学享受社交却荒废功课。", "学院安排论文替代考试。", "蛤蟆避开公开失败但保留羞耻秘密。", ["我被安排修读一门'特设课’"]),
        ("父亲去世后蛤蟆继承庄园和财产，却感到孤独与不配。", "蛤蟆离开酿酒厂道路并短暂任教。", "父亲骤逝使他成为继承人。", "物质自主并未消除情感困境。", ["我非常不快乐，觉得自己配不上"]),
        ("蛤蟆把人生后来的冒险连接到寻求关注和逃避悲哀的模式。", "孤独感反复回归。", "他以划船、大篷车等新刺激应对。", "不断启动又放弃的追逐形成连续模式。", ["每次我都会找一件自己擅长的事情去做"]),
    ],
    "CH-0017": [
        ("讲述人生后，蛤蟆能把事件连成整体而不再谴责自己。", "人生故事已被完整叙述。", "蛤蟆反思事件之间的因果联系。", "他获得较客观的自我理解。", ["我现在可以把我的人生连成一个整体来看了"]),
        ("苍鹭提出四种人生坐标。", "蛤蟆追问人生剧本的来源。", "苍鹭用我好/不好与他人好/不好构成坐标。", "早年形成的底层态度得到结构化表达。", ["我好；你也好"]),
        ("苍鹭用心理游戏解释行为如何产生自证后果。", "蛤蟆不理解早年坐标如何影响未来。", "双方讨论必然后果与隐藏动机。", "人生剧本获得可观察的重复机制。", ["我们会控制事件的发生，从而确保预言会成真"]),
    ],
    "CH-0018": [
        ("蛤蟆识别自己曾在我不好、你好的人生坐标上玩受害者游戏。", "苍鹭逐一解释人生坐标对应的游戏。", "蛤蟆把PLOM与自身抑郁联系起来。", "他理解自怜模式的危险。", ["那时我确实感到抑郁，觉得自己不够好"]),
        ("蛤蟆向苍鹭直接表达持续已久的愤怒。", "他感觉苍鹭总要他承认失败。", "蛤蟆停止顺从并正面对峙。", "他在愤怒中保持控制并说出真实立场。", ["此时此刻，我对你很生气，而且已经有一阵了"]),
        ("蛤蟆拒绝以道歉撤回立场，并同意再作最后一次面谈。", "对峙改变了双方关系。", "蛤蟆澄清自己不求谅解。", "咨询以新关系进入收束阶段。", ["对不起，但我不是在道歉"]),
    ],
    "CH-0019": [
        ("蛤蟆恢复社交并开始规划自己的新企业。", "情绪和活动逐步改善。", "他会晤熟人和银行家并形成创业计划。", "生活从被动恢复转向未来行动。", ["他要自己创业"]),
        ("最后一次面谈中蛤蟆自评九分且明确没有自杀念头。", "初次基线为一到二分并有既往风险。", "蛤蟆报告睡眠、食欲、精力恢复。", "康复在风险和功能两方面得到确认。", ["完全没有了。我觉得我比过去更能顺应生活了"]),
        ("蛤蟆选择我好、你也好作为持续的人生坐标。", "他已能独立评价苍鹭的观点。", "蛤蟆作出面向终生的态度承诺。", "自我接纳与他人接纳成为行动方向。", ["我好；你也好"]),
        ("蛤蟆理解上次对峙是从依赖走向独立的转折。", "双方回顾咨询关系变化。", "苍鹭解释移情与情绪学习。", "蛤蟆把表达愤怒理解为成长里程碑。", ["在你宣告对自己拥有主权的那刻起"]),
    ],
    "CH-0020": [
        ("蛤蟆的四位朋友在康复午宴上分别宣布未来计划。", "四人都经历了变化并需要继续前行。", "鼹鼠、河鼠、獾和蛤蟆依次分享计划。", "友谊关系进入各自独立发展的新阶段。", ["每个人都做了计划"]),
        ("蛤蟆宣布自己已开始从事房地产工作。", "他不再用表演抢夺注意力。", "蛤蟆柔和而坚定地说明工作。", "新生活获得具体职业目标。", ["各位，我找了份工作"]),
        ("蛤蟆卖掉庄园、购置更易管理的住宅并准备进城工作。", "庄园维护成本成为负担。", "蛤蟆实施资产与生活方式调整。", "他以自主选择替代家族遗产的支配。", ["我把它卖了"]),
        ("蛤蟆加入业余戏剧社，把表演欲放在安全的舞台。", "他识别旧有虚幻角色的危险。", "蛤蟆为表演冲动选择新出口。", "活力被整合而非压抑。", ["我已经决定加入本地业余戏剧社"]),
    ],
    "CH-0021": [],
}


SUMMARIES = {
    "CH-0001": "作者、译者与制作人员信息；非叙事材料。",
    "CH-0002": "题记式咨询片段，提出康复可能与个人改变能力。",
    "CH-0003": "前情与导读；作为副文本保留，不替代正文证据。",
    "CH-0004": "目录；仅作结构信息。",
    "CH-0005": "鼹鼠因自身关系困扰出门，发现庄园失修与蛤蟆严重低落。",
    "CH-0006": "鼹鼠、河鼠与獾商议并实施帮助蛤蟆接受咨询的计划。",
    "CH-0007": "初次面谈从他人强迫转向蛤蟆自愿承担咨询责任。",
    "CH-0008": "蛤蟆披露严重抑郁、既往自杀念头和受责骂后的儿童状态。",
    "CH-0009": "咨询建立自然型/适应型儿童框架，蛤蟆开始学习识别触发。",
    "CH-0010": "童年家庭经验揭示顺从、取悦、道歉与依赖的来源。",
    "CH-0011": "蛤蟆理解愤怒被稀释为撒泼、怄气等适应型儿童行为。",
    "CH-0012": "獾要求蛤蟆辞去校董，触发愤怒、顺从与自主选择冲突。",
    "CH-0013": "PLOM、父母状态与自我审判揭示蛤蟆的自我惩罚机制。",
    "CH-0014": "蛤蟆恢复活动、拒绝辞职，朋友也观察到他的改变。",
    "CH-0015": "成人状态把责怪转为责任，蛤蟆主动要求讲述人生。",
    "CH-0016": "完整人生故事连接家庭、教育、继承、孤独与寻求关注的模式。",
    "CH-0017": "蛤蟆整合人生因果，学习人生坐标、自证预言和心理游戏。",
    "CH-0018": "蛤蟆理解游戏后向苍鹭可控地表达愤怒，关系发生关键转折。",
    "CH-0019": "最终面谈确认康复、自主、移情理解与我好你也好的承诺。",
    "CH-0020": "朋友们各自规划新生，蛤蟆用职业、居所和舞台整合活力。",
    "CH-0021": "版权、出版和电子书目录信息；非叙事材料。",
}


ACTOR_CHAPTERS = {
    "ACTOR-0001": ("蛤蟆先生", "蛤蟆", [f"CH-{i:04d}" for i in range(2, 21) if i not in (3, 4)]),
    "ACTOR-0002": ("苍鹭", "苍鹭", [f"CH-{i:04d}" for i in range(7, 20)]),
    "ACTOR-0003": ("鼹鼠", "鼹鼠", ["CH-0005", "CH-0006", "CH-0007", "CH-0008", "CH-0014", "CH-0020"]),
    "ACTOR-0004": ("河鼠", "河鼠", ["CH-0005", "CH-0006", "CH-0007", "CH-0008", "CH-0014", "CH-0020"]),
    "ACTOR-0005": ("獾", "獾", ["CH-0006", "CH-0007", "CH-0008", "CH-0011", "CH-0012", "CH-0013", "CH-0014", "CH-0020"]),
    "ACTOR-0006": ("蛤蟆的父亲", "父亲", ["CH-0008", "CH-0010", "CH-0011", "CH-0013", "CH-0016", "CH-0018"]),
    "ACTOR-0007": ("蛤蟆的母亲", "母亲", ["CH-0010", "CH-0016"]),
}


def actor_ids_for(chapter_id: str, statement: str) -> list[str]:
    ids = []
    if "蛤蟆" in statement:
        ids.append("ACTOR-0001")
    if "苍鹭" in statement or "咨询师" in statement:
        ids.append("ACTOR-0002")
    if "鼹鼠" in statement:
        ids.append("ACTOR-0003")
    if "河鼠" in statement:
        ids.append("ACTOR-0004")
    if "獾" in statement:
        ids.append("ACTOR-0005")
    if "父亲" in statement:
        ids.append("ACTOR-0006")
    if "母亲" in statement:
        ids.append("ACTOR-0007")
    return ids


def main() -> None:
    source_index = json.loads((ROOT / "01-source-preparation/book-index.json").read_text(encoding="utf-8"))
    chapter_ids = source_index["chapter_ids"]
    fact_num = 1
    atom_num = 1
    chapter_rows = []
    all_atoms: list[dict] = []
    audit_rows: list[dict] = []
    chapter_atom_ids: dict[str, list[str]] = {}

    for chapter_id in chapter_ids:
        chapter_out = OUT / "chapters" / chapter_id
        chapter_out.mkdir(parents=True, exist_ok=True)
        facts = []
        atoms = []
        for statement, precondition, action, result, excerpts in CLAIMS[chapter_id]:
            anchors = [anchor(chapter_id, excerpt) for excerpt in excerpts]
            finding_id = f"FACT-{fact_num:06d}"
            atom_id = f"ATOM-SRC-{atom_num:04d}"
            facts.append({
                "finding_id": finding_id,
                "chapter_id": chapter_id,
                "classification": "source_direct",
                "statement": statement,
                "actor_ids": actor_ids_for(chapter_id, statement),
                "raw_anchors": anchors,
            })
            atom = {
                "atom_id": atom_id,
                "chapter_id": chapter_id,
                "classification": "source_direct",
                "participant_actor_ids": actor_ids_for(chapter_id, statement),
                "precondition": precondition,
                "action_or_event": action,
                "result": result,
                "raw_anchors": anchors,
                "derived_from_finding_ids": [finding_id],
            }
            atoms.append(atom)
            all_atoms.append(atom)
            fact_num += 1
            atom_num += 1

        facts_path = chapter_out / "facts.jsonl"
        atoms_path = chapter_out / "story-atoms.jsonl"
        ambiguities_path = chapter_out / "ambiguities.json"
        analysis_path = chapter_out / "chapter-analysis.md"
        write_jsonl(facts_path, facts)
        write_jsonl(atoms_path, atoms)
        write_json(ambiguities_path, {"chapter_id": chapter_id, "regions": [], "note": "未发现必须保留为多解的叙事区域。"})

        lines = [f"# {chapter_id} 章节分析", "", f"摘要：{SUMMARIES[chapter_id]}", "", "## Pass A：事实发现", ""]
        if facts:
            lines.extend(f"- `{row['finding_id']}` {row['statement']}（{row['classification']}）" for row in facts)
        else:
            lines.append("- 无叙事事实；本单元为副文本/结构或版权信息。")
        lines.extend(["", "## Pass B：最小因果原子", ""])
        if atoms:
            lines.extend(f"- `{row['atom_id']}` {row['action_or_event']} → {row['result']}" for row in atoms)
        else:
            lines.append("- 无故事原子；不从非叙事材料制造事件。")
        lines.extend(["", "## 歧义", "", "- 无需登记的叙事歧义。", ""])
        write_text(analysis_path, "\n".join(lines))

        source_manifest_rel = f"01-source-preparation/chapters/{chapter_id}/manifest.json"
        source_segments_path = ROOT / "01-source-preparation" / "chapters" / chapter_id / "segments.jsonl"
        segment_rows = [json.loads(line) for line in source_segments_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        outcome = "atomized" if atoms else "context_only"
        manifest = {
            "chapter_id": chapter_id,
            "status": "completed",
            "source_manifest": {"path": source_manifest_rel, "sha256": sha(ROOT / source_manifest_rel)},
            "source_region_outcomes": [{"segment_id": row["segment_id"], "outcome": outcome} for row in segment_rows],
            "outputs": [
                {"path": f"02-story-understanding/chapters/{chapter_id}/{p.name}", "sha256": sha(p)}
                for p in (analysis_path, facts_path, atoms_path, ambiguities_path)
            ],
            "validation": {"pass_a": "passed", "pass_b": "passed", "source_read_directly": True},
            "parent_aggregation_status": "included",
        }
        manifest_path = chapter_out / "manifest.json"
        write_json(manifest_path, manifest)
        chapter_rows.append({
            "chapter_id": chapter_id,
            "manifest_path": f"02-story-understanding/chapters/{chapter_id}/manifest.json",
            "manifest_sha256": sha(manifest_path),
            "source_region_outcome": outcome,
            "fact_count": len(facts),
            "atom_count": len(atoms),
        })
        chapter_atom_ids[chapter_id] = [row["atom_id"] for row in atoms]

        for row in facts:
            audit_rows.append({
                "audit_version": 1,
                "claim_id": row["finding_id"],
                "claim_type": "finding",
                "chapter_id": chapter_id,
                "claim_record": {"path": f"02-story-understanding/chapters/{chapter_id}/facts.jsonl", "sha256": sha(facts_path)},
                "raw_anchors": [{k: a[k] for k in ("chapter_id", "path", "sha256", "start_offset", "end_offset")} for a in row["raw_anchors"]],
            })
        for row in atoms:
            audit_rows.append({
                "audit_version": 1,
                "claim_id": row["atom_id"],
                "claim_type": "story_atom",
                "chapter_id": chapter_id,
                "claim_record": {"path": f"02-story-understanding/chapters/{chapter_id}/story-atoms.jsonl", "sha256": sha(atoms_path)},
                "raw_anchors": [{k: a[k] for k in ("chapter_id", "path", "sha256", "start_offset", "end_offset")} for a in row["raw_anchors"]],
            })

    write_json(OUT / "chapter-index.json", {"layout_version": 3, "chapters": chapter_rows})
    audit_path = OUT / "data/claim-support-audit.jsonl"
    write_jsonl(audit_path, audit_rows)

    actors = []
    for actor_id, (canonical_name, alias_text, chapter_list) in ACTOR_CHAPTERS.items():
        raw = [anchor(ch, alias_text) for ch in chapter_list]
        actors.append({
            "actor_id": actor_id,
            "canonical_name": canonical_name,
            "aliases": [{"alias": alias_text, "chapter_ids": chapter_list, "raw_anchors": raw}],
        })

    climax = chapter_atom_ids["CH-0018"][1]
    chapter_manifest_inputs = [
        {
            "chapter_id": ch,
            "path": f"01-source-preparation/chapters/{ch}/manifest.json",
            "sha256": sha(ROOT / f"01-source-preparation/chapters/{ch}/manifest.json"),
        }
        for ch in chapter_ids
    ]
    registers = {
        "register_version": 1,
        "chapter_manifests": chapter_manifest_inputs,
        "actors": actors,
        "relationships": [
            {"relationship_id": "REL-000001", "actor_ids": ["ACTOR-0001", "ACTOR-0002"], "type": "来访者与咨询师", "evidence_atom_ids": [chapter_atom_ids["CH-0007"][1], climax, chapter_atom_ids["CH-0019"][3]]},
            {"relationship_id": "REL-000002", "actor_ids": ["ACTOR-0001", "ACTOR-0003", "ACTOR-0004", "ACTOR-0005"], "type": "朋友与援助网络", "evidence_atom_ids": [chapter_atom_ids["CH-0006"][2], chapter_atom_ids["CH-0014"][2], chapter_atom_ids["CH-0020"][0]]},
            {"relationship_id": "REL-000003", "actor_ids": ["ACTOR-0001", "ACTOR-0006", "ACTOR-0007"], "type": "亲子与内化影响", "evidence_atom_ids": [chapter_atom_ids["CH-0010"][1], chapter_atom_ids["CH-0016"][0]]},
        ],
        "timeline": [
            {"sequence": 1, "label": "危机被发现", "atom_ids": chapter_atom_ids["CH-0005"] + chapter_atom_ids["CH-0006"]},
            {"sequence": 2, "label": "建立自愿咨询", "atom_ids": chapter_atom_ids["CH-0007"]},
            {"sequence": 3, "label": "识别抑郁与儿童状态", "atom_ids": chapter_atom_ids["CH-0008"] + chapter_atom_ids["CH-0009"]},
            {"sequence": 4, "label": "追溯童年与防御", "atom_ids": chapter_atom_ids["CH-0010"] + chapter_atom_ids["CH-0011"]},
            {"sequence": 5, "label": "现实冲突检验自主", "atom_ids": chapter_atom_ids["CH-0012"] + chapter_atom_ids["CH-0013"] + chapter_atom_ids["CH-0014"]},
            {"sequence": 6, "label": "承担责任并整合人生", "atom_ids": chapter_atom_ids["CH-0015"] + chapter_atom_ids["CH-0016"] + chapter_atom_ids["CH-0017"]},
            {"sequence": 7, "label": "情感对峙与独立", "atom_ids": chapter_atom_ids["CH-0018"]},
            {"sequence": 8, "label": "康复确认与新生", "atom_ids": chapter_atom_ids["CH-0019"] + chapter_atom_ids["CH-0020"]},
        ],
        "plot_threads": [
            {"thread_id": "THREAD-001", "label": "从抑郁危机到恢复", "status": "resolved", "atom_ids": [chapter_atom_ids["CH-0005"][2], chapter_atom_ids["CH-0008"][1], chapter_atom_ids["CH-0019"][1]]},
            {"thread_id": "THREAD-002", "label": "从顺从依赖到自主负责", "status": "resolved", "atom_ids": [chapter_atom_ids["CH-0007"][1], chapter_atom_ids["CH-0012"][2], chapter_atom_ids["CH-0015"][1], climax]},
            {"thread_id": "THREAD-003", "label": "家庭内化与自我审判", "status": "integrated_not_erased", "atom_ids": [chapter_atom_ids["CH-0010"][1], chapter_atom_ids["CH-0013"][2], chapter_atom_ids["CH-0019"][3]]},
            {"thread_id": "THREAD-004", "label": "活力与表演欲的重新安置", "status": "resolved", "atom_ids": [chapter_atom_ids["CH-0016"][3], chapter_atom_ids["CH-0020"][3]]},
        ],
        "unresolved_ambiguities": [
            {"ambiguity_id": "AMB-GLOBAL-001", "description": "结尾显示显著康复，但文本没有承诺未来永不复发；只能确认当下面谈终止时的状态。", "chapter_ids": ["CH-0019", "CH-0020"]}
        ],
        "climax_atom_id": climax,
        "climax_rationale": "蛤蟆首次把长期压抑的愤怒直接表达给苍鹭，同时保持自控、拒绝撤回立场；该行动使咨询关系从依赖转向独立，并在最终面谈中被明确回认作成长转折。",
    }
    registers_path = OUT / "data/global-registers.json"
    write_json(registers_path, registers)

    review_lines = [
        "# 《蛤蟆先生去看心理医生》故事理解审核",
        "",
        "## 审核结论",
        "",
        "本候选按 21 个 Step 1 章节单元逐一读取原始 `source.txt`。作者信息、导读、目录与版权页仍有唯一 segment outcome，但未被当作叙事事实来源。正文章节按事实发现（Pass A）与最小因果原子（Pass B）完成原文锚定。",
        "",
        f"- `climax_atom_id`: `{climax}`",
        f"- 选择依据：{registers['climax_rationale']}",
        "",
        "## 章节覆盖",
        "",
        "| 章节 | outcome | 事实 | 原子 | 摘要 |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for row in chapter_rows:
        review_lines.append(f"| {row['chapter_id']} | {row['source_region_outcome']} | {row['fact_count']} | {row['atom_count']} | {SUMMARIES[row['chapter_id']]} |")
    review_lines.extend(["", "## 全书演员与别名", ""])
    review_lines.extend(f"- `{a['actor_id']}` {a['canonical_name']}；别名证据覆盖：{', '.join(a['aliases'][0]['chapter_ids'])}。" for a in actors)
    review_lines.extend(["", "## 有证据的关系", ""])
    review_lines.extend(f"- `{r['relationship_id']}` {r['type']}：{', '.join(r['actor_ids'])}；证据原子 {', '.join(r['evidence_atom_ids'])}。" for r in registers["relationships"])
    review_lines.extend(["", "## 有序时间线", ""])
    review_lines.extend(f"{t['sequence']}. {t['label']}：{', '.join(t['atom_ids'])}" for t in registers["timeline"])
    review_lines.extend(["", "## 跨章情节线", ""])
    review_lines.extend(f"- `{t['thread_id']}` {t['label']}（{t['status']}）：{', '.join(t['atom_ids'])}" for t in registers["plot_threads"])
    review_lines.extend(["", "## 歧义与边界", "", "- 结尾确认蛤蟆当下恢复、无自杀念头并形成未来计划，但不推断永久治愈。", "- 导读中的‘十次面谈’未替代正文证据；次数与疗程结论由 CH-0019 正文确认。", "- 本步骤只记录原文事实和必要推断，不加入改编桥接、诊断或平台化处理。", "", "## 事实与原子抽样导航", ""])
    for ch in chapter_ids:
        if chapter_atom_ids[ch]:
            review_lines.append(f"- `{ch}`：{', '.join(chapter_atom_ids[ch])}；完整事实与锚点见该章 `facts.jsonl` / `story-atoms.jsonl`。")
    review_lines.append("")
    review_path = OUT / "story-understanding-review.md"
    write_text(review_path, "\n".join(review_lines))

    frozen_paths = [
        "02-story-understanding/chapter-index.json",
        "02-story-understanding/data/global-registers.json",
        "02-story-understanding/data/claim-support-audit.jsonl",
        "02-story-understanding/story-understanding-review.md",
    ]
    for ch in chapter_ids:
        for filename in ("chapter-analysis.md", "facts.jsonl", "story-atoms.jsonl", "ambiguities.json", "manifest.json"):
            frozen_paths.append(f"02-story-understanding/chapters/{ch}/{filename}")
    frozen = [{"path": rel, "sha256": sha(ROOT / rel)} for rel in frozen_paths]
    freeze_obj = {"freeze_version": 1, "status": "frozen", "climax_atom_id": climax, "frozen_artifacts": frozen}
    freeze_bytes = (json.dumps(freeze_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    freeze_hash = hashlib.sha256(freeze_bytes).hexdigest()
    review_evidence = {
        "review_item": "story_understanding",
        "climax_atom_id": climax,
        "chapter_manifests": [
            {"chapter_id": ch, "path": f"02-story-understanding/chapters/{ch}/manifest.json", "sha256": sha(OUT / "chapters" / ch / "manifest.json")}
            for ch in chapter_ids
        ],
        "claim_support_audit": {"path": "02-story-understanding/data/claim-support-audit.jsonl", "sha256": sha(audit_path)},
        "freeze_manifest": {"path": "02-story-understanding/data/story-understanding-freeze.json", "sha256": freeze_hash},
        "review_markdown": {"path": "02-story-understanding/story-understanding-review.md", "sha256": sha(review_path)},
    }
    write_json(OUT / "data/story-understanding-review.json", review_evidence)

    # Phase B: this is deliberately the final write under 02-story-understanding.
    freeze_path = OUT / "data/story-understanding-freeze.json"
    freeze_path.write_bytes(freeze_bytes)


if __name__ == "__main__":
    main()
