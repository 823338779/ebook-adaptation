# 改编包产物布局

每个生成文件都有唯一的规范位置。不得把临时 JSON、Markdown 草稿、日志、提示词或审核备注放在无关产物旁边。

## 规范目录树

```text
<adaptation-package>/
├── project-config.json
├── source-inventory.json
├── workflow-state.json
├── package-manifest.json
├── 00-project-brief.md
├── 00-control/
│   ├── decisions/
│   ├── reviews/
│   └── agent-runs/
│       └── RUN-<timestamp>/
│           └── TASK-<id>/
│               ├── assignment.json
│               ├── handoff.json
│               └── validation.json
├── 01-source-ingestion/
│   ├── index/source-index.json
│   ├── structure/source-structure.json
│   ├── segments/source-segments.jsonl
│   ├── cache/<source-or-shard>/...
│   ├── shards/<shard>/manifest.json
│   └── reports/extraction-report.md
├── 02-story-analysis/
│   ├── manifests/
│   ├── segment-findings/
│   ├── chapter-facts/
│   ├── models/
│   ├── registers/
│   └── reports/
├── 03-story-atoms/
├── 04-story-graph/
├── 05-story-foundation/
│   └── shards/
├── 06-screenplay/
│   └── shards/
├── 07-entity-assets/
├── 08-storyboard/
│   ├── change-requests/
│   └── shards/
└── 09-release/
    ├── profiles/
    ├── suggestions/
    └── reports/
```

根目录中的五个文件是刻意设置的入口/控制产物，不是通用输出区。阶段 1 可以创建它们。所有后续产物都放在其所属的带编号阶段目录中。`package-manifest.json` 是权威路径索引；使用方应从中解析路径，而不是搜索整个项目。

## 放置规则

- 如果规范的机器可读记录是跨分片索引，把它放在阶段根目录；分片专属记录放在对应分片内。
- 人类可读报告放在阶段的 `reports/` 目录下，除非现有已锁定契约为报告指定了阶段根目录中的规范路径。
- 原始提取缓存只能放在 `01-source-ingestion/cache/`；绝不能与分析产物或项目源文件混放。
- 临时的子 Agent 任务分配、交接和验证记录只能放在 `00-control/agent-runs/`。它们不是创作产物，不得加入阶段的已批准产物集合。
- 审核导出和决策附件放在 `00-control/reviews/` 和 `00-control/decisions/`；权威决策状态仍保存在 `workflow-state.json` 中。
- 不得在阶段目录中创建 `final.json`、`result.json`、`output.md`、带编号副本或带时间戳草稿。使用稳定 ID 和清单版本。
- 重试时写入新的版本化产物或隔离的 agent-run 文件；绝不覆盖已批准产物。
- 每个阶段 Skill 都会声明允许写入的根目录。写入其外即验证失败。

## 兼容性

对于使用早期阶段 2 扁平文件（`source-index.json`、`source-structure.json`、`source-segments.jsonl`、`01-extraction-report.md` 或 `working/source-cache/`）的现有包，原地读取，不得静默移动。记录 `layout_version: 1-legacy`，并提供显式、可逆的迁移方案。新建包使用 `layout_version: 2` 和上述目录树。
