# 连续场景剧本契约

## 规范产物

```text
04-screenplay/
├── screenplay-review.md
├── data/
│   ├── scene-index.json
│   ├── dialogue-blocks.jsonl
│   ├── scene-continuity.jsonl
│   ├── semantic-action-claims.jsonl
│   └── screenplay-review.json
└── arcs/ARC-*/
    ├── screenplay.md
    └── manifest.json
```

## Markdown 场景块

每弧 Markdown 按以下顺序重复场景块，不在声明块外加入装饰性正文：

```text
# ARC ARC-001
## SCENE SCENE-0001
GOAL: 与 scene index 完全相同
CONFLICT: 与 scene index 完全相同
ACTION: 与 scene index 完全相同
DIALOGUE: DIALOGUE-0001 | 说话者 | 与 ledger 完全相同的文本
NARRATION: NONE
SOUND: 与 scene index 完全相同
```

无对白时使用 `DIALOGUE: NONE`。多条对白按 `dialogue_block_ids` 顺序逐行写。机器 sidecar 是一致性索引，不替代人工阅读的 Markdown。

## 对白 provenance

`source_direct` 行包含 dialogue ID、scene ID、speaker label、精确 text、source atom ID，以及指向章节 `source.txt` 的路径、SHA-256、字符半开区间与 excerpt。text 必须等于 excerpt。

`approved_bridge` 行必须引用 Step 3 现存 bridge atom。允许的 provenance 只有 `source_direct` 与 `approved_bridge`。narration 与 dialogue 使用不同 `block_type`。

## 连续性

`scene-index.json` 保存唯一有序 `SCENE-*`。`scene-continuity.jsonl` 顺序必须相同，且每行状态与 scene index 完全一致。相邻场景精确交接；每弧首尾还要匹配 Step 3 `continuity.json`。

## 语义动作 claim

每条 claim 包含 `CLAIM-*`、scene、beat、relation、source atoms、actor label、单一 predicate、target label 和整数 `action_count: 1`。

claim relation ID 的集合与 Step 3 获准关系集合完全相等，既不能缺失，也不能重复或新增。claim predicate 必须等于对应场景的 `observable_action`。

严禁在 scene、dialogue、continuity 或 claim 中加入 `entity_id`、`shot_size`、`camera`、`framing`、`lens`、`prompt`、`duration`、`aspect_ratio`、`resolution` 等生产字段。

## 审核证据

`screenplay-review.json` 绑定：

- 所有 Step 3 弧 manifest 当前路径与哈希；
- 所有 Step 4 弧 manifest 当前路径与哈希；
- semantic action claims 哈希；
- `screenplay-review.md` 路径与哈希。

状态固定停在 `needs_review`，只有一个 pending `screenplay` 决策，并且不能同时出现相同剧本的 approved artifact。
