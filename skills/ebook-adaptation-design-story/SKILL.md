---
name: ebook-adaptation-design-story
description: 用于在 layout v4 的故事理解获批后，为每个原书章节生成包含故事弧、原子、取舍、节拍和连续底稿的自包含 Markdown。
---

# Step 3：设计自包含章节故事底稿

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [底稿契约](references/adaptation-design-contract.md)。本步无额外人工审核。

## 磁盘输入

要求唯一 `story_understanding` 决策已按路径/哈希批准。从磁盘读取获批 `chapter-story.md`、`global-story-canon.md`、freeze 与审批身份；不读取聊天摘要代替文件。

## 产出

每章生成一个 `chapter-foundation.md` 自包含 Markdown。故事弧位置、全部相关来源原子、改编 disposition、取舍理由、完整节拍、连续故事底稿、伏笔风险、进入/结束状态和下章交接必须写在同一个文档中。

章节展开本章适用的全局规范版本。每个来源原子恰有一个处置；保留/延后原子双向映射到 `BEAT-*`；有限 `ATOM-ADP-*` 只允许移动、时间、外化和连续性连接，不能改变故事事实。获批高潮不得移动。

相邻章节前章结束状态必须精确等于后章进入状态。内部索引只保存有序 ID、Markdown 锚点、上游路径/哈希和状态摘要哈希。

Worker 只写内部运行草稿。Step 3 validator 通过后总控发布到 `03-foundation/chapters/CH-*/chapter-foundation.md`，标记 `completed` 并自动进入 Step 4。
