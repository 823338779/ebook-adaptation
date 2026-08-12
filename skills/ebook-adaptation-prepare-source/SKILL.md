---
name: ebook-adaptation-prepare-source
description: 用于在 layout v4 中把已选电子书可逆提取为按原书章节划分的自包含章节原文 Markdown。
---

# Step 1：准备章节原文

只负责原文提取、结构识别、可逆覆盖和章节链接，不做故事解释。

先读取总控的公共契约、产物布局、自包含 Markdown 合同，以及 [原文准备契约](references/source-preparation-contract.md)。

## 磁盘输入

要求 Step 0 `completed`。从磁盘读取本次运行的 input manifest、一次性项目简报和内部项目配置；原始文件路径与哈希必须匹配。不要从对话记忆补正文。

## 产出

按原书顺序为每章生成一个 `chapter-source.md` 自包含 Markdown，完整写入原文版本、章节范围、完整章节文本、提取风险和前后章节。超长章只在自然安全边界处理内部子片，公开章节文本仍完整连续。

章节边界确定后，按章节分派独立 shard；有 SubAgent 能力且存在多个章节时使用不同 SubAgent 分批提取和核对。每个 shard 直接读取原始文件或已验证 UTF-8 缓存的精确范围，不继承其他章节的聊天摘要，并登记原始字符覆盖范围。聚合只按原书顺序拼装落盘章节结果。

独立审计者必须读取权威 `step-01.json`、UTF-8 缓存和候选 `chapter-source.md`，对每章直接验证 `parse_sections(chapter-source.md)["完整章节文本"] == source-cache[start_ordinal:end_ordinal]`。不得用 `cache.find(chapter_text)`、全文搜索或第一次匹配位置反推区间；重复段落或重复章节标题可能命中其他位置并制造假阳性。

按抗压缩与完整性契约记录连续、无重叠、无空洞的章节字符范围，并为后续自然安全区域切分提供边界。若单章超过 assignment 的 `source_budget`，只在段落、场景、视角或时间切换处拆内部 shard，不能删节或摘要完整章节文本。

原始文件、UTF-8 缓存、字符区间、章节顺序和哈希只写统一内部目录。公开目录不得出现机器 sidecar。

Worker 只在本次内部运行目录写草稿。完成后运行 Step 1 validator；总控验证通过后发布到 `01-source/chapters/CH-*/chapter-source.md` 并自动进入 Step 2。本步没有人工审核。

密码保护、来源冲突、不可逆提取或无法确定安全边界时返回真正阻塞，不猜测正文。
