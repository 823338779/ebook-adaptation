# layout v4 公共契约

总控和六个 Worker 必须共同遵守本契约。

## 顺序、状态与审核

顶层只有 Step 0–6，每个 Step 只消费紧邻前序在包清单登记且哈希匹配的磁盘产物。状态只允许 `pending`、`in_progress`、`needs_review`、`approved`、`revision_required`、`blocked` 和 `completed`。

只有四道人工审核：Step 2 `story_understanding`、Step 4 `screenplay`、Step 5 `entity_bible`、Step 6 `video_task_package`。Step 0、1、3 验证通过后自动完成并继续。内部 Pass、分片、汇总、编译和 QC 不增加审核。

审核绑定唯一决策 ID、公开 Markdown 精确路径和内容哈希。Step 2 还绑定内部 freeze。重复决策 ID、变化后的哈希或模糊授权必须拒绝。

## Markdown 语义权威

- 公开内容目录默认只包含 Markdown/TXT；Step 5 例外允许在 `05-entity-bible/reference-images/` 发布受审的 720P PNG 候选参考图。
- 每章主文档必须自包含本阶段全部局部信息，不得让用户拼接多个 sidecar 才能理解。
- 全局故事规范和实体圣经保持单一权威；章节/节点展开相关获批快照并标明版本。
- 内部机器文件只保存 ID、路径、锚点、偏移、顺序、状态、哈希和验证证据。删除机器文件不应让公开内容失去人类可理解的语义。
- 稳定对象使用三级标题和可读字段，不能只出现 ID。

## 原文锁定

原始文件身份与派生 UTF-8 缓存身份分开保存。原文锚点包含缓存路径、缓存哈希和半开字符区间。事实、故事原子、关系、场景、对白与动作必须来自原文锚点，或来自已批准且有基础原子的有限桥接。

证据类型固定为 `source_direct`、`source_inferred`、`ambiguous`、`approved_bridge` 与 `project_override`。不得用摘要或模型记忆替代原文，不得虚构人物经历、关系、动机、关键事件、道具或结局。

平台、画幅、分辨率、生成方式和时长只影响实现，不得移动高潮、改变因果、增加对白/动作/道具或删除故事结果。

## 稳定 ID

使用 `SRC-*`、`CH-*`、`FACT-*`、`ATOM-SRC-*`、`ATOM-ADP-*`、`ARC-*`、`BEAT-*`、`SCENE-*`、`DIALOGUE-*`、`CLAIM-*`、`CHAR-*`、`LOC-*`、`PROP-*`、`COSTUME-*`、`SHOT-*`、`NODE-*` 和 `DEC-*`。ID 一经分配不得复用。

实体稳定 ID 只能在 Step 5 审核批准后写入最小内部注册表；所有描述仍以实体圣经 Markdown 中的最小视觉卡为权威。Step 5 参考图是卡片的受审实现，不得反向覆盖卡片语义。

## 覆盖与连续性

聚合顺序固定为：

`章节原文 → 章节事实/原子 → 全局故事规范 → 章节底稿 → 章节剧本 → 全局实体圣经 → 章节分镜 → 视频节点`

每个来源原子在底稿中恰有一个 disposition；每个保留或延后原子映射到节拍；每个剧本主要动作被镜头完整且恰好一次覆盖；每个镜头被节点完整且恰好一次覆盖。

相邻章节、场景和节点的离开/进入状态必须精确一致。全局实体和风格快照必须与获批实体圣经一致。

## 回退

发现缺陷时回到最早拥有该语义的 Step：提取/章节边界回 Step 1，事实/原子/全局故事回 Step 2，取舍/节拍/底稿回 Step 3，场景/对白/动作回 Step 4，实体/视觉一致性回 Step 5，镜头/节点/实现回 Step 6。

上游修订把所有下游标记为 `revision_required`。不得直接修补下游掩盖上游错误，已批准文件变化后旧批准立即失效。
