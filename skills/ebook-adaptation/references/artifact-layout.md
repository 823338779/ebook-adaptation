# layout v3 产物布局

每个文件只有一个规范位置。人工创作视图使用 Markdown/TXT；JSON/JSONL 只承担状态、索引、映射、哈希和验证证据，不复制长篇正文。

## 根目录

```text
<adaptation-package>/
├── project-config.json
├── workflow-state.json
├── package-manifest.json
├── project-brief.md
├── 00-control/
│   ├── decisions/
│   ├── reviews/
│   └── worker-runs/RUN-<timestamp>/TASK-<id>/
├── 01-source-preparation/
├── 02-story-understanding/
├── 03-adaptation-design/
├── 04-screenplay/
├── 05-entity-bible/
└── 06-video-task-package/
```

根控制文件、`00-control/`、全局决策、批准记录和 `package-manifest.json` 只能由总控写入。Worker 只能写自己负责的数字目录和被分配的任务目录。

## Step 1：原文准备

```text
01-source-preparation/
├── source-preparation-report.md
├── source-inventory.json
├── source-index.json
├── volumes/VOL-*/manifest.json
└── chapters/CH-*/
    ├── source.txt
    ├── anchors.jsonl
    ├── manifest.json
    └── shards/SEG-*/manifest.json
```

按原书卷、章保存。只有超长章节需要 `SEG-*` 子分片；子分片必须可逆，并且不能切断连续对白、连续动作或不可分叙述单元。

## Step 2：故事理解

```text
02-story-understanding/
├── story-understanding-review.md
├── data/global-registers.json
├── volumes/VOL-*/volume-understanding.md
└── chapters/CH-*/
    ├── chapter-understanding.md
    ├── facts.jsonl
    ├── story-atoms.jsonl
    ├── relations.jsonl
    └── manifest.json
```

逐章文件引用 Step 1 原文锚点。全书聚合只引用逐章记录，不把各章正文复制进单一 JSON。

## Step 3：改编设计

```text
03-adaptation-design/
├── adaptation-design.md
├── data/arc-index.json
└── arcs/ARC-*/
    ├── story-foundation.md
    ├── beats.jsonl
    ├── atom-dispositions.jsonl
    └── manifest.json
```

从本步开始按故事弧聚合；章节仍作为溯源边界，不能被丢失。

## Step 4：连续剧本

```text
04-screenplay/
├── screenplay-review.md
├── data/scene-index.json
├── data/semantic-action-claims.jsonl
└── arcs/ARC-*/
    ├── screenplay.md
    └── scenes/SCENE-*/
        ├── scene-state.json
        ├── dialogue-blocks.jsonl
        └── manifest.json
```

剧本正文只存在于按故事弧拆分的 `screenplay.md`。sidecar 保存场景、对白、连续性与动作声明的结构化索引。

## Step 5：实体圣经

```text
05-entity-bible/
├── entity-bible.md
├── entity-bible-review.md
└── data/
    ├── entity-candidates.jsonl
    ├── provisional-entity-cards.jsonl
    ├── entity-registry.json
    └── scene-entity-backfill.jsonl
```

审核前只允许候选与临时卡；精确审核包获批后才能创建稳定实体注册表和场景回填。

## Step 6：视频任务包

```text
06-video-task-package/
├── video-package-review.md
├── data/
│   ├── shot-index.jsonl
│   ├── node-index.jsonl
│   └── continuity.jsonl
├── arcs/ARC-*/storyboard.md
└── nodes/NODE-*/
    ├── video-node-task.md
    └── manifest.json
```

逐节点 Markdown 是人工和生成执行者使用的任务正文；JSONL 保存镜头/节点次序、引用、连续性、哈希和 QC。任务包不得包含实际生成的图片、视频或音频。

## 版本与不可变性

- 新建包固定为 `layout_version: 3`。
- 新总控对 layout v2 只读；迁移必须写到不同目标目录。
- 已批准文件不可原地覆盖。修订创建新版本并使下游进入 `revision_required`。
- 临时 assignment、handoff 和 validation 只放在 `00-control/worker-runs/`，不属于创作批准物。
- 不创建含义不明的 `final.json`、`result.json` 或 `output.md`。
