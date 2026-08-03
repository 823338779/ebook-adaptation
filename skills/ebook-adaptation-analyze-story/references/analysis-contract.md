# 阶段 3 原文故事分析契约

只有完整的阶段 2 索引存在后才使用本契约。阶段 3 是原文锁定分析，不是改编开发。

## 输入与原始锚点结构

按列出的顺序，读取清单声明的阶段 2 片段文件中的每条记录及其指定的缓存文件。布局 v2 使用 `01-source-ingestion/segments/source-segments.jsonl`；旧版包可以保留 `source-segments.jsonl`。在每个原文锚点中保留阶段 2 的 `source_id`、SHA-256、格式、原文锚点、缓存路径和精确的局部文本定位器：

```json
{
  "source_id": "SRC-001",
  "source_sha256": "...",
  "segment_id": "SEG-00001",
  "source_anchor": {"heading_path": ["..."], "line": 1, "character": 0},
  "cache_path": "01-source-ingestion/cache/SHARD-001/SEG-00001.txt",
  "text_locator": {"line_start": 5, "line_end": 5, "exact_text": "short source phrase"}
}
```

`exact_text` 必须出现在指定的 UTF-8 缓存文件中，且片段必须匹配其阶段 2 原文元数据。关键结论或事件需要一个或多个有效原始锚点；聚合引用只能作为补充，绝不足够。

## 必需产物

把产物放在改编包根目录下的 `02-story-analysis/`：

| 产物 | 必需用途 |
| --- | --- |
| `analysis-manifest.json` | 有序、完整的片段覆盖；分片列表；产物路径；覆盖和锚点验证结果。每个片段恰好出现一次。 |
| `shards/ANALYSIS-SHARD-*/manifest.json` | 范围、有序的所含片段、前序/后续、原始输入路径、输出路径、状态和验证。 |
| `segment-findings/SEG-*.json` | 基于原始文本的单个片段观察和候选事实；不得使用改编语言。 |
| `chapter-fact-cards/CH-*.json` | 单章的事实、事件、视角、时序、别名和未解决问题。卡本身必须包含足以支持每个所列事实/事件的 `raw_anchors`，同时包含片段发现溯源；只有事实/事件 ID 或低层文件引用并不充分。 |
| `story-model.json` | 仅在有依据时记录全书前提、事件登记表、因果链接、主题、视角模型、时序模型、开放歧义和溯源。 |
| `timeline.json` | 原文顺序与故事时间顺序、关系（`before`、`after`、`simultaneous`、`unknown`）、证据和未解决顺序。 |
| `character-arcs.json` | 分析阶段局部参与者、观察到的状态变化、证据限制，且不得包含视觉/实体 ID。 |
| `relationship-map.json` | 有依据的关系、方向、证据、替代解读和未知关系。 |
| `plot-thread-register.json` | 情节线的开启、发展、闭合或未解决状态，并带锚点。 |
| `alias-registry.json` | 有依据的别名、证据、置信度和刻意保持未解决的身份候选。 |
| `source-conflicts.json` | 相互冲突的原文声明或版本/索引差异；没有证据时不得解决。 |
| `02-story-analysis-report.md` | 输入、顺序阅读证据、验证证据、发现、歧义、冲突和精确审核请求。 |

只使用分析阶段局部稳定 ID：`FACT-*`、`EVENT-*`、`ACTOR-*`、`REL-*`、`THREAD-*`、`CONFLICT-*` 和 `QUESTION-*`。不得输出 `ATOM-*`、`ARC-*`、`BEAT-*`、`SCENE-*`、`SHOT-*`、`CHAR-*`、`LOC-*`、`PROP-*`、`COSTUME-*`、`STYLE-*` 或资产 ID。

## 发现记录 schema 规则

所有事实记录都需要 `finding_id`、`classification`、`claim`、`raw_anchors`、`source_segments` 和 `confidence`。原文推断记录还需要 `inference_reason` 和 `alternatives`。歧义记录需要 `ambiguity`、`alternatives` 和 `review_question`。为兼容性，`project_override` 是允许的词表值，但禁止作为阶段 3 输出。

分别维护原文顺序、故事时间位置、叙述者/视角证据和推断时序字段。除非原始文本明确说明，否则不得把章节标题、地点变化或物体状态当作角色动机、因果链接或经过时长的证据。

## 验证与转换

验证 JSON/JSONL 解析、唯一 ID、片段恰好一次且顺序一致的覆盖、分片链接、章节归属、原始锚点解析、关键事件锚点数量、分类词表、无 `project_override`、别名证据，以及不存在禁止的改编/视觉 ID 或术语。记录失败检查，并以 `blocked` 停止。

全部检查通过后，返回 `candidate_ready` 交接，并将 `source_understanding` 指定为建议决策，同时保留歧义问题。主 Agent 验证、提升产物、更新状态/清单并请求批准。批准来自外部；不得创建任何下游产物。
