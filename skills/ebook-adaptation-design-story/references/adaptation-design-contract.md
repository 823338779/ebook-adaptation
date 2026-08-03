# 改编设计契约

## 规范产物

```text
03-adaptation-design/
├── adaptation-design-overview.md
├── data/
│   ├── relation-graph.json
│   ├── arc-index.json
│   ├── atom-dispositions.jsonl
│   ├── source-to-beat-map.jsonl
│   ├── omission-register.jsonl
│   └── bridge-claims.jsonl
└── arcs/ARC-*/
    ├── story-foundation.md
    ├── beats.jsonl
    ├── continuity.json
    └── manifest.json
```

## 关系图

节点集合必须与已批准 `ATOM-SRC-*` 集合相等。关系端点必须存在，关系 ID 全局唯一。因果关系不可成环；`setup_for` 与 `payoff_of` 使用同一 pair ID 并成对存在。

## 故事弧所有权

`arc-index.json` 固定声明 `arc_strategy: natural_story_boundaries`、完整有序来源原子、获批高潮原子和有序故事弧。

把所有弧的 `source_atom_ids` 按弧序拼接，必须精确得到获批来源原子顺序。弧可以跨相邻章节，但不能倒序、复制、遗漏或按等时长切分。

## disposition 与映射

每个来源原子在 `atom-dispositions.jsonl` 恰有一行，包含 disposition、operation、arc ID 与 beat IDs。`source-to-beat-map.jsonl` 必须与 disposition 和每个弧的 `beats.jsonl` 双向一致。

`omit`/`defer` 必须进入 omission register，写明依据、影响和恢复位置。`reorder` 必须证明所有因果前置、setup/payoff 和高潮身份不变。

## 桥接 claim ledger

每个 `ATOM-ADP-*` 包含 kind、claim、一个或多个 `basis_atom_ids` 和 `changes_story_fact: false`。允许 kind：

- `implied_movement`；
- `elapsed_time`；
- `externalize_internal_state`；
- `continuity_link`。

bridge claim 集合必须与所有节拍引用的 bridge ID 集合完全相等。无基础引用、未被使用或新增故事事实都必须拒绝。

## 连续性与哈希

每个弧保存结构化 `start_state`/`end_state`；相邻弧精确交接。弧 manifest 绑定 Step 2 批准证据、来源原子、Markdown/节拍/连续性哈希。`arc-index.json` 再绑定各弧 manifest 哈希。

Step 3 没有人工审核。状态必须为 `completed`，且决策历史不能出现 Step 3 pending 项。
