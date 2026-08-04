---
name: ebook-adaptation-understand-story
description: 用于在 layout v4 中从获验证章节原文生成自包含章节故事、唯一全局故事规范和故事理解审核。
---

# Step 2：理解章节与全书故事

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [故事理解契约](references/story-understanding-contract.md)。

## 磁盘输入

要求 Step 1 `completed`。从磁盘读取 input manifest 指定的全部 `chapter-source.md`，逐章直接阅读完整章节文本；不得只读报告、摘要或内部索引。

## 逐章产出

每章生成一个 `chapter-story.md` 自包含 Markdown，包含完整故事、人物关系、事实与来源、因果故事原子、跨章故事线、进入/离开状态和下一章交接。事实、事件和 `ATOM-SRC-*` 在 Markdown 中同时具有可读含义和原文依据。

## 全局产出与审核

生成唯一 `global-story-canon.md`，统一管理人物/别名、关系、时间线、故事弧、高潮、伏笔回收、全局连续性和未解决歧义。章节文档不创建另一份全局权威。

内部索引只保存 ID、Markdown 锚点、原文偏移、顺序和哈希。最后冻结章节故事、全局规范和审核 Markdown；冻结后本候选只读。

运行 Step 2 validator。通过后总控发布公开 Markdown，创建唯一 `story_understanding` 审核并停止；不得进入 Step 3 或自我批准。
