# 阶段 7 剧本契约

## 实时批准权威链

使用 `workflow-state.json` 和已解决的 `DEC-006-001` 作为阶段 6 的实时授权链。要求 `stage_06.status: approved`、决策状态/结果为 `approved`、已登记的阶段 6 产物路径位于 `approved_artifacts`，并且原文哈希与已批准故事基础输入一致。如果任何实时链路未解决，在不输出剧本的情况下阻塞阶段 7。

阶段 6 QC 文件最初的 `needs_review` 决策记录的是生成时关卡；工作流状态记录批准后，它不再构成实时否决。

## 必需记录

`scenes.jsonl` 记录使用 `scene_id`、`arc_id`、`order`、`beat_ids`、`source_atom_ids`、`adaptation_atom_ids`、`raw_anchor_refs`、`scene_goal`、`conflict`、`observable_action`、`dialogue_block_ids`、`sound`、`next_scene_handoff`、`start_state` 和 `end_state`。ID 必须唯一，原文顺序保持不变，每个引用的节拍/原子都要与场景双向对应。

`dialogue-provenance.jsonl` 记录使用 `dialogue_block_id`、`scene_id`、`speaker`、`text`、`provenance_type`、`source_atom_ids`、`adaptation_atom_id`、`claim_ids`、`source_basis` 和 `raw_anchor`。`provenance_type` 只能是 `source_direct` 或 `approved_bridge`。阶段 4 提供等价的原文原子登记表 `03-story-atoms/verbatim-dialogue-spans.json`，每个原文原子一条有序记录；不包含经验证的直接对白时，使用空 `spans` 列表。每个区间包含 `span_id`、`speaker`、`source_id`、`source_sha256`、`segment_id`、`cache_path`、`char_start`、`char_end` 和 `exact_text`。直接台词要求闭合的 `raw_anchor`，在这些原文字段之外还要加入 `dialogue_span_id` 及 `line_start`/`line_end`。被引用区间必须存在于所引原子中；区间说话者必须与账本说话者相同；账本文本、区间文本、原始锚点文本和缓存中对应偏移的子字符串必须完全一致。叙述文字不能仅通过填写说话者字段就变成 `source_direct`。桥接台词使用 `raw_anchor: null`，并解析到一个已批准的阶段 6 改编原子及所有被引用的声明/原文依据；不得添加事实。

每个分片剧本都是闭合且机器可读的 Markdown 序列：一个 `# ARC ARC-###` 标题，后接有序的 `## SCENE SCENE-####` 小节。每节准确包含一行等于 `observable_action` 的 `ACTION: ...`，然后是 `DIALOGUE: NONE`，或按顺序且恰好一次匹配对白账本的 `DIALOGUE: DIALOGUE-#### | Speaker | text` 行，最后是准确一行等于 `sound` 的 `SOUND: ...`。只允许空白分隔行。拒绝额外标题、文字、块、对白、场景 ID 或重排小节。

`scene-continuity.json` 保存以场景 ID 为键的 `scenes` 和有序 `handoffs`。状态对象使用 `story_state`、`location_state`、`objective_state` 和 `material_state`；相邻结束/开始状态必须是完全相同的 JSON 值。交接记录使用 `from_scene_id`、`to_scene_id`、`state` 和 `arc_boundary`。

`screenplay-qc.json` 记录原文锁定输入、清单、布尔验证结果、依据缺失条目和历史生成时 `{ "status": "needs_review", "next_stage_permitted": false }` 关卡。

## 供后续分镜使用的已批准动作声明

`approved-action-claims.jsonl` 是阶段 7 语义证据，不是阶段 9 输出。其闭合字段为 `claim_id`、`scene_id`、`source_atom_ids`、`adaptation_atom_ids`、`raw_anchor_refs`、`actors`、`recipients`、`target`、`action_predicate`、`predicate_evidence`、`action_count`、`action_type`、`state_preserving_transformations` 和 `ai_risk_features`。`predicate_evidence` 必须准确为 `{ "atom_id": "...", "relation_id": "...", "field": "..." }`；`action_count` 是整数 `1`。执行者、接收者和目标是剧本语义名称/别名，绝不是阶段 8 ID。允许的动作类型为 `source_event`、`source_context` 和 `approved_adaptation`；转换只能使用受控语义类别：`direct_semantic_rendering`、`preserve_actor_recipient_relation`、`preserve_target_state_change`、`approved_internal_state_externalization` 和 `approved_continuity_bridge`。

首先推导一份预期关系清单，明确覆盖每个已批准原文原子的可观察动作和每个已批准改编补充。每条清单记录拥有一个关系 ID、已批准字段、受控同一性/分句推导、谓词、执行者、接收者、目标、场景、原文/改编所有权、转换和风险特征。分句拆分可以选取一个精确并列项，并传播其已经确定的主语；不能虚构语义，也不能用抽象状态替换可观察动作。每条声明必须等于一条清单记录，并声明 `action_count: 1`。声明账本的关系身份必须与精确多重集匹配：每个预期关系出现一次，不得缺失、重复、额外或未批准。原始锚点文字仍是溯源，不构成独立批准。这是一项结构证据规则，不是禁止 `and`。拒绝自由改写、词元重叠、声明自身断言、景别、视角、镜头、摄影机、取景、构图、转场、剪辑、提示词或发布语言。批准前计算账本哈希。批准后，要求 DEC-007 已解决证据、阶段 7 工作流已批准产物对象、QC、包清单（`approved_by`）及两个分片清单/文件列表中存在完全相同的身份。已解决决策哈希是权威；除非新决策记录新哈希，否则同步修改账本/QC/工作流/包/分片也会失败。

## 拒绝的内容

拒绝没有原文或已批准桥接支持的童年经历、隐藏动机、新争论、推断关系事实、诊断、对手、未出现事件或其他改变情节的断言。同时拒绝剧本记录中出现 `shot_size`、`camera`、`framing`、`entity_id`、`generation_prompt`、`clip`、`release`、`hook`、`recap`、`preview` 或 `duration` 等制作字段。
