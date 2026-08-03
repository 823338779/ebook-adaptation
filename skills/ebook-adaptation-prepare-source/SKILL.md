---
name: ebook-adaptation-prepare-source
description: 用于对已选定的电子书原文按原书卷、部、章节执行可逆提取、结构识别、安全分片和原文锚点索引。
---

# 按章节准备原文

只负责 Step 1 原文准备，不做人物、情节、主题、因果或改编分析。

开始前读取：

- `../ebook-adaptation/references/common-contract.md`；
- `../ebook-adaptation/references/artifact-layout.md`；
- `references/source-preparation-contract.md`。

## 输入资格

要求 Step 0 为 `completed`，并取得：

- 用户选定的原文身份、精确路径与 SHA-256；
- 改编范围和版本选择；
- 允许写入的 `01-source-preparation/` 路径。

输入哈希不匹配、来源冲突、密码保护或无法可靠提取时返回 `blocked`，不要猜测正文。

## 执行顺序

1. 固定选定原文的身份、字节哈希和提取方式，保存不可变缓存。
2. 优先使用嵌入文本；只有嵌入文本不可用时才使用 OCR，并在报告中标出 OCR 范围与风险。
3. 按原书卷、部、章节和原始顺序识别边界。无显式章节时记录可解释的自然结构边界。
4. 为每章保存 `source.txt`、`structure.json`、`segments.jsonl` 和 `manifest.json`。
5. 章节过长时只在自然安全边界分片；不得切断连续对白、连续动作、诗行、表格或不可分叙述单元。
6. 生成 `book-index.json`，证明声明范围由有序、无重叠、无缺口的半开区间完整覆盖。
7. 写 `source-preparation-report.md`，供人工检查提取质量、章节顺序、OCR 与分片；明确声明本步未进行故事解释。
8. 运行 Step 1 校验器。只有精确覆盖、缓存/章节/分片哈希和前后章节链接全部有效时，返回 `candidate_ready`。

## 输出边界

只写 `01-source-preparation/` 和当前任务目录。不要修改根控制文件、批准记录或全局状态。

人工检查内容使用 Markdown/TXT；JSON/JSONL 仅保存结构、序号、锚点、哈希和 manifest。不得在本目录创建 `story-atoms.jsonl` 或任何故事理解产物。

交接必须列出每章 ID、范围、文件与哈希，以及失败/未处理章节。一个章节失败时父级不得标记为完成。
