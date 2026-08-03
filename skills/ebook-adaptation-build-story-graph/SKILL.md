---
name: ebook-adaptation-build-story-graph
description: 用于在改编前，把已验证的故事原子构建为原文锁定的关系图和自然故事弧。
---

# 构建故事图与故事弧

连接已批准的原文原子，不改变其顺序或有原文依据的结果。本阶段提出可供人工审核的故事基础；不编写改编内容、节拍、场景、镜头、时长、切片或发布计划。

作为阶段 5 负责人子 Agent 运行。只能写入分配的任务工作区和 `04-story-graph/`；不得修改总控拥有的状态、批准记录或清单。关系候选可以并行审核，但故事图、故事弧边界、稳定 ID、QC 和最终交接均为单写入者。

## 前置条件

1. 读取 `workflow-state.json`、`project-config.json`、`package-manifest.json`、阶段 3 分析和所有阶段 4 产物，尤其是 `03-story-atoms/story-atoms.jsonl` 和 `atom-source-coverage.json`。
2. 只有阶段 1、2 和 4 为 `completed` 或 `approved`、阶段 3 明确为 `approved`，且阶段 5 为 `pending`、`in_progress` 或明确授权的 `revision_required` 时才继续。绝不能把阶段 4 的 `needs_review` 结果当作有效输入。
3. 按原文文件顺序解析每个原子。在推导关系前，确认 `ATOM-SRC-####` ID 唯一、直接锚点有效、阶段 4 覆盖精确，并且工作流/包清单有效。这些输入无效时，以 `blocked` 停止；不得写入不完整的故事图。

## 推导关系

只能使用以下关系词表：`causal`、`enabling`、`blocking`、`revealing`、`goal`、`relationship`、`setup/payoff`、`parallel` 和 `temporal`。只有引用的原子状态能支持关系时才添加边。关系不构成虚构动机、时序、隐藏原因、新结果或改编原子的许可。

向 `04-story-graph/atom-relations.jsonl` 每行写入一个 UTF-8 JSON 对象：

```json
{"relation_id":"REL-0001","relation_type":"causal","from_atom_id":"ATOM-SRC-0001","to_atom_id":"ATOM-SRC-0002","direction":"forward","evidence_atom_ids":["ATOM-SRC-0001","ATOM-SRC-0002"],"rationale":"The first post-state makes the second action possible.","confidence":"source_direct"}
```

对于 setup/payoff，创建具有相同 `pair_id` 的成对双向记录：一个 `direction` 为 `setup_to_payoff`，另一个为 `payoff_to_setup`；`from_atom_id` 和 `to_atom_id` 必须对调。不得把重复意象或巧合相似称为 setup/payoff 对。给每条关系分配稳定的 `REL-####` ID，并保持关系列表中的原文顺序。

创建 `04-story-graph/atom-graph.json`，其中包含有序 `source_atom_ids` 数组、每个原文原子的一个节点、完整边集，以及孤立/孤儿节点、因果循环和所有图循环的验证字段。原文根节点或终点节点不因缺少入边或出边就成为孤儿；孤儿指两个方向都没有受支持关系的节点。因果循环会阻塞阶段。报告任何其他有向循环并予以解决，除非其关系语义明确为双向（只允许 `setup/payoff` 对）。

## 提出自然故事弧

只能依据原文原子中已有的持续目标、核心问题、升级、不可逆变化和高潮创建故事弧。保持原子原文顺序并保留原始高潮位置。不得为了均衡章节数、时长、切片数、发布节奏或发布包装而拆分、合并、重排或移动高潮。故事弧不等长是预期结果。

写入带稳定 `ARC-###` ID 的 `04-story-graph/story-arcs.json`。每个故事弧必须包含 `primary_atom_ids`、`sustained_goal`、`central_question`、`escalation_atom_ids`、`irreversible_change_atom_ids`、`climax_atom_id`、`entry_state`、`exit_state` 和 `handoff_to_next`。把每个原子恰好分配给一个主要故事弧；跨故事弧关系保留为图关系，不得重复归属。前一故事弧的 `exit_state` 必须与下一故事弧的 `entry_state` 在实质上逐字一致。

写入 `04-story-graph/arc-boundary-options.md`，说明所选边界及其证据。只有原文证据确实留下边界歧义时才提供替代方案。说明为何确有歧义、哪些原子会移动，以及为何两种选择都不改变原文顺序或高潮位置。没有真实歧义时写入 `No alternative proposed`；不得为了形式平衡而虚构替代方案。

## 验证并停下来审核

写入完成状态前，解析所有 JSON 和 JSONL，并检查：

- 每个原文原子在故事图节点中出现一次，并在 `primary_atom_ids` 中恰好出现一次；
- 故事图和每个故事弧中的原文原子顺序未改变；
- 所有关系端点和证据 ID 可解析，且只出现允许的关系类型；
- 所有 setup/payoff 引用成对且双向；
- 已报告孤立/孤儿节点和循环；因果循环会阻塞阶段；
- 所有相邻故事弧的退出/进入交接一致；
- 故事弧由故事证据而非章节、时长、切片或发布平衡来证明。

把结果、输入、关系/故事弧清单、失败检查和建议审核项写入 `04-story-graph/story-graph-qc.md`。验证通过时返回 `candidate_ready`；主 Agent 提升全部五个产物，把阶段 5 设为 `needs_review`，保持 `current_stage` 为 `5`，并添加批准决策。不得开始阶段 6。检查失败时返回 `blocked`，不得修改控制文件。

## 绝不能做的事

- 不得按章节、秒数、切片数、集数或发布排期平衡故事弧。
- 不得为了包装移动高潮、改变原文原子顺序或重新解释结果。
- 不得虚构因果、关系、目标、setup/payoff 或角色动机链接。
- 不得遗漏原子、重复其主要故事弧归属、隐瞒孤儿/循环，或留下单向 setup/payoff 引用。
- 不得把 `needs_review` 当作批准，也不得启动下游改编工作。
