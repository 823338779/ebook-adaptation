# 实体圣经契约

## 规范产物

```text
05-entity-bible/
├── entity-bible.md
├── entity-bible-review.md
└── data/
    ├── scene-noun-inventory.jsonl
    ├── entity-candidates.jsonl
    ├── provisional-entity-cards.jsonl
    ├── entity-bible-review.json
    ├── entity-registry.json              # 仅批准后
    └── scene-entity-backfill.jsonl        # 仅批准后
```

## 候选覆盖

scene noun inventory 中的每个 `CAND-*` 在 candidate ledger 恰有一行。候选行复述 label、kind、scene IDs 与原始锚点，并记录布尔 selected 与受控 selection reason。

允许的理由包括：`recurring_story_bearing_character`、`recurring_story_bearing_location`、`story_bearing_prop`、`continuity_critical_costume`、`ordinary_background`、`one_off_non_reusable`、`unsupported`。

`ordinary_background` 必须拒绝且不能拥有卡片。卡片候选集合必须与 selected 候选集合完全相等。

## 临时卡

批准前只使用 `PROV-*`。每张卡包含 candidate、kind、label、完整 scene IDs 和最小 `visual_details`。

`source_locked` detail 必须有一个或多个章节 `source.txt` 锚点。`visualization_inference` detail 必须有明确 basis，不能被下游当成故事事实。卡片 scene IDs 必须与候选 ledger 完全相同，且全部场景存在。

## 审核绑定

`entity-bible-review.json` 绑定：

- 已批准 screenplay 产物身份；
- noun inventory、candidate ledger、provisional cards 哈希；
- `entity-bible.md` 与 `entity-bible-review.md` 路径/哈希。

一个项目在本步只有一个 `entity_bible` 决策。`needs_review` 阶段不得存在稳定 registry/backfill 或 entity_bible approved artifact。

## 批准后锁定

获批 resolution 必须同时列出审核 Markdown、provisional cards 和 entity bible 当前哈希。稳定 ID 按 kind 使用 `CHAR-*`、`LOC-*`、`PROP-*` 或 `COSTUME-*`，并保存 provisional/candidate 映射、批准卡片哈希和完整 scene IDs。

scene backfill 覆盖所有剧本场景。对每个 `(entity_id, scene_id)`，registry appearance 与 backfill membership 必须同真同假；不得出现单向引用或未知实体。
