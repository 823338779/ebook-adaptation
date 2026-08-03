---
name: ebook-adaptation-atomize-story
description: 用于把已批准的故事分析转成原文锁定的因果故事原子，供后续构建故事图。
---

# 原子化原文故事

创建后续阶段可以建立因果连接的最小原文依据单元。一个原子是**一个具有因果意义的主要状态变化**。本阶段只产生原文原子；绝不创建 `ATOM-ADP-*`，也不创建任何改编、视觉、场景、节拍、镜头、角色资产或对白内容。

作为阶段 4 负责人子 Agent 运行。只能写入分配的任务工作区和 `03-story-atoms/`；不得修改总控拥有的状态或清单。只有负责人预分配 ID 范围后，分片执行者才能针对互不重叠的原文区域提出候选；最终的原文顺序、覆盖和唯一性检查由单写入者完成。

## 前置条件

1. 读取 `workflow-state.json`、`project-config.json`、`package-manifest.json`、完整的阶段 2 原文索引/片段，以及完整且已批准的 `02-story-analysis/` 产物集。
2. 只有阶段 1 和 2 为 `completed` 或 `approved`、阶段 3 明确为 `approved`，且阶段 4 为 `pending`、`in_progress` 或明确授权的 `revision_required` 时才继续。阶段 3 的 `needs_review` 状态不等于批准。从 `package-manifest.json` 解析阶段 2 路径；布局 v2 包中不得假定文件位于根目录。
3. 按原文顺序解析并读取 `source-segments.jsonl` 指定的每个原始缓存文件。确认每个阶段 3 锚点仍能解析到其缓存文件中的精确文本和匹配的原文元数据。
4. 如果输入、批准、原文片段、缓存路径、锚点或原文覆盖记录缺失或无效，以 `blocked` 停止。不得写入不完整的原子集。

## 原子化前先分类原文区域

把每个原文片段划分为有序、互不重叠的原文区域，每个区域足够小，恰好具有一个覆盖结果。为每个区域分配稳定的 `REG-*` ID 和直接原始锚点。一个区域必须恰好属于以下一类：

- `atom_link`：恰好一个 `ATOM-SRC-*` ID；
- `static_atmosphere`：环境、感官描写或未变化的静态场面；
- `repeated_information`：此前已由更早区域表达的信息；
- `consequence_free_action`：不改变任何相关状态的动作；
- `non_dramatic_transition`：有原文依据、但没有因果状态变化的连接内容；
- `unresolved`：证据不足或相互竞争；同时把它保留在歧义登记表中。

不得为了方便而分类。非原子区域仍然保持覆盖和可追溯；不得静默丢弃，也不得变成装饰性原子。区域只是重复此前已覆盖的信息时，即使文字具有视觉描写，也应归类为 `repeated_information`。如果它新增的是不发生变化的视觉、环境或地点细节，则归类为 `static_atmosphere`；`repeated_information` 仅用于真正的重复陈述。

## 构建原子

对每个 `atom_link` 创建一条 JSONL 记录，使用唯一且永不重复的 `ATOM-SRC-####` ID。每条记录至少包含：

```json
{
  "atom_id": "ATOM-SRC-0001",
  "classification": "source_direct",
  "pre_state": "Mira does not know a river seal is in the manifest.",
  "trigger": "She opens the torn manifest.",
  "event": "Mira finds the river seal.",
  "post_state": "Mira knows the manifest contains the river seal.",
  "primary_state_change": "Mira's knowledge changes from unaware to aware of the seal.",
  "goal": "Verify the manifest's significance.",
  "resistance": "The manifest is torn and its meaning is disputed.",
  "stakes": "The seal may determine whether the council accepts the evidence.",
  "participants": ["ACTOR-001"],
  "raw_anchors": []
}
```

如实使用 `source_direct`、`source_inferred` 或 `ambiguous`。对于推断或歧义原子，包含支持它的直接锚点；推断原子还要给出 `inference_reason` 和替代解读，歧义原子则给出替代解读和审核问题。绝不能把沉默升级成动机、因果、身份、时序、关系或结果。

要求每个原子的 `pre_state`、`trigger`、`event` 和 `post_state` 描述同一次状态转换。以下内容即使发生在同一场景中，只要各自改变状态，通常都要拆分：发现（认知）、争论（立场/关系或计划）、决定（承诺）和离开（地点/在场状态）。不要合并两个主要变化，应再次拆分。如果原文动作没有因果后果，将其覆盖为 `consequence_free_action`。

每个锚点都必须保留 `source_id`、原文哈希、`segment_id`、原文锚点、缓存路径和精确局部文本定位器。`exact_text` 必须出现在指定的 UTF-8 缓存文件中。锚定原文证据本身，绝不能只锚定阶段 3 摘要。

## 写入并验证输出

在改编包根目录下写入 `03-story-atoms/`：

- `story-atoms.jsonl`：按原文顺序每行一个原文原子。
- `atom-source-coverage.json`：有序 `REG-*` 记录，每条都包含直接原始锚点、一个覆盖类别，以及一个 `atom_id` 或非原子原因。包含计数和验证结果。
- `atom-ambiguities.json`：所有歧义记录，包括 `REG-*` 和相关 `ATOM-SRC-*` 引用。没有歧义时使用空数组。
- `atomization-report.md`：输入、批准检查、原文区域清单、原子数、非原子计数、歧义数、验证结果，以及存在时的阻塞问题。

完成前，解析 JSON/JSONL；检查 `ATOM-SRC-*` ID 唯一且不存在 `ATOM-ADP-*`；解析每个原子和覆盖锚点；确认每个声明区域有且只有一个覆盖分类；确认每个 `atom_link` 指向现有原子，且每个原子至少有一个链接；检查主要状态变化是否为复合记录；保留所有歧义区域。向主 Agent 返回产物路径、ID、溯源和结果，供其记录。

只有全部检查通过后才返回 `candidate_ready`。主 Agent 提升产物，把阶段 4 设为 `completed`，并把 `current_stage` 推进到 5。失败时返回 `blocked`；子 Agent 不得修改工作流状态。

## 绝不能做的事

- 不得因为发现、争论、决定、离开或其他独立改变状态的事件发生在同一场景，就把它们合并。
- 不得把天气、装饰、重复事实、例行动作或无后果动作做成原子。
- 不得虚构 `ATOM-ADP-*`、影视化补充、动机、视觉、对白或后续阶段产物。
- 不得把阶段 3 的 `needs_review` 分析视为已批准。
- 不得把章节卡、故事模型或分析报告作为唯一原文证据。
