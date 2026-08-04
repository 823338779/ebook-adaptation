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

原始文件、UTF-8 缓存、字符区间、章节顺序和哈希只写统一内部目录。公开目录不得出现机器 sidecar。

Worker 只在本次内部运行目录写草稿。完成后运行 Step 1 validator；总控验证通过后发布到 `01-source/chapters/CH-*/chapter-source.md` 并自动进入 Step 2。本步没有人工审核。

密码保护、来源冲突、不可逆提取或无法确定安全边界时返回真正阻塞，不猜测正文。
