---
name: ebook-adaptation-write-screenplay
description: 用于在 layout v4 中把获验证章节底稿写成自包含章节剧本 Markdown，并提交一次 screenplay 审核。
---

# Step 4：编写自包含章节剧本

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [剧本契约](references/screenplay-contract.md)。

## 磁盘输入

要求 Step 3 `completed`。从磁盘读取 input manifest 指定的全部 `chapter-foundation.md` 和已确认创作设置。不得绕过底稿直接根据摘要写剧本。

## 产出

每章生成一个 `chapter-screenplay.md` 自包含 Markdown，完整包含适用底稿、进入状态、连续场景剧本、对白及来源、动作声明、离开状态和跨章交接。

每个 `SCENE-*` 具有目标、冲突、一个可观察主动作、节拍/来源原子和首尾状态。`DIALOGUE-*` 在同一 Markdown 中写说话者、文本、来源和所属场景。`CLAIM-*` 写一个且只有一个主要动作，并与场景主动作一致。

本步禁止实体稳定 ID、景别、摄影机、构图、镜头运动、提示词、时长、画幅、分辨率和平台字段。相邻场景/章节状态必须精确交接。

内部索引只保存 ID、Markdown 锚点、原文锚点、顺序和哈希。Step 4 validator 通过后发布章节剧本与审核 Markdown，创建唯一 `screenplay` 审核并停止。
