# 阶段 9 镜头契约

每个创作镜头恰好包含八个核心字段：`shot_id`、`scene_id`、`duration_seconds`、`visual`、`performance`、`dialogue_audio`、`entity_ids` 和 `end_state`。

阶段 7 在独立且顺序相同的 `shot-derived.jsonl` 出现前写入 `06-screenplay/approved-action-claims.jsonl`，并由 DEC-007 锁定。声明只包含语义，字段准确为：`claim_id`、所属 `scene_id`、原文/改编原子、原始锚点、`actors`、`recipients`、`target`、`action_predicate`、`predicate_evidence`、`action_count`、`action_type`、`state_preserving_transformations` 和 `ai_risk_features`。`action_count` 必须为一。不得包含取景、景别、摄影机、调度、提示词文字、降级方案文字或阶段 9 ID。阶段 9 使用这些声明前，对其嵌入的上游包调用权威阶段 7 验证器。

阶段 9 重新计算规范 JSONL 哈希，并验证 DEC-007 结果、工作流阶段 7 已批准产物、剧本 QC、每个剧本分片清单和包清单中存在相同路径/哈希。任何声明字节与 DEC 已批准哈希不一致的同步下游改写都会被拒绝。阶段 9 绝不创建或输出声明。

顺序相同的派生行准确引用一条已锁定原子声明，把精确的结构化关系复制到 `semantic_realization`（`actors`、`recipients`、`target`、`action_predicate`），只选择已声明的 `state_preserving_transformations`，并单独推导 `framing`（`shot_size`、`composition`）。复合原文关系必须变成独立的有序行/镜头。构图是受限枚举（`single-subject`、`actor-recipient`、`dialogue-pause` 或 `environment-target`），不是自由提示词。确定性的静态视觉实现为 `<shot_size> view of <actors>[; recipient ...][; target ...]; composition <composition>`；只有 performance 等于已锁定谓词。因此首帧保持静态，阶段 9 拥有影视化表达，阶段 7 拥有故事语义。派生行还保存故事弧/节拍/顺序、溯源、对白块 ID、开始/结束状态、已锁定风格/服装引用、风险/降级方案、提示词层、QC 和双向实体出场记录。默认值是固定摄影机、剪切转场和音乐不变。三个理由字段在使用默认值时为 null/空，覆盖默认值时必须给出具体原因。

`visual` 是一段组合的静态描述。`performance` 准确描述一个可观察主要动作，并只带必要表情。镜头不得引入已批准场景和原文锚点中不存在的情节事实、对白、动作、实体或发布边界。未知或临时实体需要阶段 8 变更请求，绝不能使用临时 ID。

提示词记录保留六个独立层：项目全局上下文、已锁定实体上下文、镜头上下文、静态首帧、动态运动和负面约束。它们根据稳定 ID 到已批准实体卡的映射编译，并且必须与编译器输出完全匹配。首帧层只包含静态视觉信息；运动层只包含表演/摄影机运动；负面层组合项目、实体和镜头限制，不得重新定义规范实体。`environmental_motion`、`complex_motion` 和 `multi_actor_coordination` 为高风险；其他任何非空特征、双人互动或对白/口型同步为中风险。中/高风险镜头必须使用受限降级类型、已批准声明依据、精确复制的语义关系、所选状态保持转换、允许的已锁定实体和继承的结束状态。不存在可用于夹带新故事内容的自由形式降级指令。完成一个已批准故事弧，验证它，输出批准决策，并在下一个故事弧前停止。

## 每个故事弧的已批准母版摘要

审核前，每个分镜分片写入 `arc-master-digest.json`，包含：

- `schema_version`、`shard_id`、`arc_id` 和从一开始的 `arc_order`；
- 用于后续全局母版排序的 `predecessor_arc_id` 和 `successor_arc_id`，绝不用于发布拆分；
- `ordered_shot_ids`；
- `shots`，其中每项包含 `order`、`shot_id` 和 `authored_row_sha256`；
- `derived_rows_sha256` 和 `prompt_rows_sha256`；
- `aggregate_sha256`。

规范值哈希是对按键排序、使用紧凑分隔符且没有尾随换行的 UTF-8 JSON 计算 SHA-256。每个创作哈希覆盖完整的闭合八字段镜头行。派生/提示词哈希覆盖其完整有序数组。聚合哈希依次覆盖 `arc_id`、故事弧顺序/相邻关系、有序镜头 ID、镜头哈希和派生/提示词哈希。摘要产物保存为一个紧凑 JSON 对象加换行；其文件 SHA-256 是批准身份。

查询任何决策前，对所有 `pending_decisions` 建立一个经过验证的索引。每项必须是对象，具有匹配决策 ID 语法的非空 ID，并且 ID 全局唯一。把同一索引传给摘要批准检查、上游批准链检查和故事弧关卡；从重复项中选择第一条或最后一条无效。当 `DEC-009-<arc>` 待决时，阶段 9 为 `needs_review`，决策结果为 null，精确摘要身份在工作流 `review_artifacts` 中出现一次，并且当前摘要不存在于阶段 9 和全局工作流 `approved_artifacts` 中。分镜清单/QC 和包清单只携带待审核证据。批准要求阶段 9 为 `approved`，结构化决策结果包含精确摘要路径和 SHA-256，并且阶段 9 与全局工作流 `approved_artifacts` 都包含相同身份；审核证据保持相同，包、清单和 QC 把同一决策标记为已批准。待决/已批准证据混合无效。不同摘要哈希不能继承先前决策。每个故事弧独立冻结，后续阶段按 `arc_order` 组装故事弧摘要，不改变镜头内容。
