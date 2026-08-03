# 故事理解契约

## 每章产物

```text
02-story-understanding/chapters/CH-*/
├── chapter-analysis.md
├── facts.jsonl
├── story-atoms.jsonl
├── ambiguities.json
└── manifest.json
```

`chapter-analysis.md` 是人工阅读视图。JSON/JSONL 只保存稳定 ID、原子字段、锚点、分类、覆盖和哈希，不复制整章原文。

## 原始锚点

每个事实、事件、演员证据、原子和歧义都使用：

```json
{
  "chapter_id": "CH-0001",
  "path": "01-source-preparation/chapters/CH-0001/source.txt",
  "sha256": "<sha256>",
  "start_offset": 0,
  "end_offset": 4,
  "excerpt": "原文片段"
}
```

路径必须解析到声明章节的 `source.txt`；哈希、半开偏移和 excerpt 必须同时匹配。指向摘要、分析文件、模型记忆或无偏移文本不构成原始证据。

## 分类

- `source_direct`：原文明示；
- `source_inferred`：由同一组锚点必然推出，需写推理链；
- `ambiguous`：原文允许多个解释，必须在 `ambiguities.json` 保留对应区域。

本步骤禁止 `project_override`、`approved_bridge`、`ATOM-ADP-*` 和任何为后续改编便利而增加的内容。

## 覆盖

每个 Step 1 segment 在章节 manifest 中恰好有一个 outcome，例如 `atomized`、`context_only` 或 `ambiguous_preserved`。不得遗漏、重复或让两个章节拥有同一来源区域。

## 全书寄存器

`data/global-registers.json` 至少保存：

- Step 1 章节 manifest 路径与哈希；
- 全局唯一 `ACTOR-*` 与别名证据；
- 有证据的关系；
- 引用现存 `EVENT-*`/`ATOM-SRC-*` 的时间线；
- 引用现存原子的跨章情节线。

跨章 alias 的 `chapter_ids` 必须被其 `raw_anchors` 完整覆盖。全局聚合只能引用已验证的逐章文件。

## 审核证据

`data/story-understanding-review.json` 固定包含 `review_item: story_understanding`、每个 Step 2 章节 manifest 的当前 SHA-256，以及 `story-understanding-review.md` 的路径和哈希。

状态必须停在 `needs_review`，决策历史中只有一个匹配的 pending 审核项，且不得同时出现相同产物的 approved 证据。
