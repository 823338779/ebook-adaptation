# layout v4 故事理解契约

## 章节故事

`02-story/chapters/CH-*/chapter-story.md` 必须包含：`完整故事`、`人物与关系`、`事实与来源`、`因果故事原子`、`跨章故事线`、`进入状态`、`离开状态`、`下一章交接`。

`FACT-*`、`EVENT-*` 和 `ATOM-SRC-*` 使用三级标题与可读字段。每项内部锚点指向 Step 1 缓存的精确路径、哈希和偏移；索引不得另存 statement、事件正文或原子正文。

分类只允许 `source_direct`、`source_inferred` 或 `ambiguous`。推断写明依据，歧义保持未决。本步禁止 `ATOM-ADP-*` 和为改编便利新增的事实。

## 全局故事规范

`02-story/global-story-canon.md` 必须包含：`人物与别名`、`人物关系`、`时间线`、`故事弧`、`高潮`、`伏笔与回收`、`全局连续性`、`未解决歧义`。高潮引用现存 `ATOM-SRC-*`；跨章别名与关系拥有逐章证据。

`reviews/story-understanding-review.md` 概括章节覆盖、故事弧、高潮和未决风险。内部 freeze 精确绑定所有章节故事、全局规范和审核 Markdown。状态停在 `needs_review`，只允许一个 pending `story_understanding` 决策。
