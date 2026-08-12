---
name: ebook-adaptation-design-story
description: 用于在 layout v4 的故事理解获批后，为每个原书章节生成包含故事弧、原子、取舍、节拍和连续底稿的自包含 Markdown。
---

# Step 3：设计自包含章节故事底稿

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [底稿契约](references/adaptation-design-contract.md)。本步无额外人工审核。

## 磁盘输入

要求唯一 `story_understanding` 决策已按路径/哈希批准。从磁盘读取获批 `global-story-canon.md`、freeze、审批身份、本章完整 `chapter-source.md`，以及按权威章节顺序实际存在的 previous/current/next `chapter-story.md`；不读取聊天摘要代替文件。邻章故事只读且仅用于连续性核对，不得改写邻章、补写未来事实或扩大本 shard 的候选范围。原文用于逐项核对，不得绕过获批故事理解改变事实。

## 产出

每章生成一个 `chapter-foundation.md` 自包含 Markdown。故事弧位置、全部相关来源原子、改编 disposition、取舍理由、完整节拍、连续故事底稿、伏笔风险、进入/结束状态和下章交接必须写在同一个文档中。

每章或自然情节弧使用独立 shard；有 SubAgent 能力时分派不同 SubAgent。执行者逐项回查来源原子指向的原文段落，覆盖清单必须证明每个来源原子已有处置且关键原文细节没有因上下文压缩而消失。

执行双遍核对与独立遗漏审计，验证每个原文区域及来源原子已被保留、合并、延后或有理由排除；运行适用的原文问题集回归并更新跨章状态矩阵。故事原子和节拍只有泛化措辞、无法说明主体/原因/动作/状态变化时必须修订。

章节展开本章适用的全局规范版本。每个来源原子恰有一个处置；保留/延后原子双向映射到 `BEAT-*`；有限 `ATOM-ADP-*` 只允许移动、时间、外化和连续性连接，不能改变故事事实。获批高潮不得移动。

相邻章节前章结束状态必须精确等于后章进入状态。内部索引只保存有序 ID、Markdown 锚点、上游路径/哈希和状态摘要哈希。

Worker 只写内部运行草稿。Step 3 validator 通过后总控发布到 `03-foundation/chapters/CH-*/chapter-foundation.md`，标记 `completed` 并自动进入 Step 4。
