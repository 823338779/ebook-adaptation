---
name: ebook-adaptation-write-screenplay
description: 用于在 layout v4 中把获验证章节底稿写成自包含章节剧本 Markdown，并提交一次 screenplay 审核。
---

# Step 4：编写自包含章节剧本

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [剧本契约](references/screenplay-contract.md)。

## 磁盘输入

要求 Step 3 `completed`。从磁盘读取已确认创作设置、负责章节的完整 `chapter-source.md`，以及按权威章节顺序实际存在的 previous/current/next `chapter-foundation.md`。邻章底稿只读且仅用于连续性核对，不得改写邻章、补写未来事实或扩大本 shard 的候选范围。不得绕过本章底稿直接根据摘要写剧本；原文回查只用于验证底稿对应的动作、对白、语气、因果和细节，发现冲突必须回退上游。

## 产出

每章生成一个 `chapter-screenplay.md` 自包含 Markdown，完整包含适用底稿、进入状态、连续场景剧本、对白及来源、动作声明、离开状态和跨章交接。

每章或自然情节弧使用独立 shard；有 SubAgent 能力时分派不同 SubAgent。写每个场景前重新读取对应原文范围与底稿节拍，写完后用覆盖清单逐项核对节拍、动作、对白来源、明确取舍和首尾状态。不得以全书摘要或总控记忆补齐场景。

独立遗漏审计者从原文和底稿反查候选剧本，检查弱化的因果、心理变化、对白对象、动作结果与伏笔。运行原文问题集回归和状态矩阵交接检查；每个场景必须有具体目标、冲突、可观察主动作和状态变化，只有泛化句时不得提交审核。

每个 `SCENE-*` 具有目标、冲突、一个可观察主动作、节拍/来源原子和首尾状态。`DIALOGUE-*` 在同一 Markdown 中写说话者、文本、来源和所属场景。`CLAIM-*` 写一个且只有一个主要动作，并与场景主动作一致。

本步禁止实体稳定 ID、景别、摄影机、构图、镜头运动、提示词、时长、画幅、分辨率和平台字段。相邻场景/章节状态必须精确交接。

内部索引只保存 ID、Markdown 锚点、原文锚点、顺序和哈希。Step 4 validator 通过后发布章节剧本与审核 Markdown，创建唯一 `screenplay` 审核并停止。
