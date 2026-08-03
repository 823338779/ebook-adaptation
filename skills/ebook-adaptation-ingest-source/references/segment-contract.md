# 阶段 2 原文片段契约

阶段 1 选定一个可读源文件后使用本契约。这些产物只包含提取溯源和结构；不得包含情节、角色、事件、关系、主题、诊断或改编分析。

## 格式适配器

| 格式 | 原生顺序与锚点 | OCR 规则 |
| --- | --- | --- |
| EPUB | 包的 spine 顺序；`spine_item` 加片段/标题或字符偏移 | 只对没有可用文本的嵌入页图区域执行 OCR |
| PDF | 按页的阅读顺序，再按有边界的文本块/字符范围 | 只对没有可用文本层的页/区域执行 OCR |
| DOCX | 文档正文顺序；段落索引加字符范围 | 只对声明为原文文本且没有替代文本的图像执行 OCR |
| TXT | 字节/字符顺序；行和字符范围 | 禁止 OCR |
| Markdown | 文件顺序；标题路径、行和字符范围 | 禁止 OCR |

记录适配器名称/版本或可复现的工具/命令、原文 SHA-256、转换决策和规范化操作。保留文本顺序。原文锚点必须可逆：通过原文 ID 加格式锚点解析到原始项目/页/段落/行范围，再匹配缓存文本范围。

## 必需记录

`source-index.json` 必须包含 `schema_version`、`source_id`、`source_sha256`、`source_inventory_path`、`adapter`、`declared_range`、`coverage`、`segment_ids` 和 `artifact_manifest`。`artifact_manifest` 必须明确列出全部四个必需产物路径和缓存根目录。

`source-structure.json` 必须包含 `source_id`、`source_sha256` 和有序 `nodes` 树。每个节点都需要 `node_id`、`node_type`（`volume`、`part`、`chapter`、`section`、`scene` 或 `page`）、`parent_id`（或 `null`）、`order` 和 `anchor_range`。标题只能作为提取出的标签使用；不得添加描述性文字。

每条 `source-segments.jsonl` 记录必须恰好包含一个有序且互不重叠的提取范围，并且至少包括：

```json
{
  "segment_id": "SEG-00001",
  "source": {"source_id": "SRC-001", "sha256": "...", "format": "markdown"},
  "start": {"anchor": {"heading_path": ["..."], "line": 1, "character": 0}, "ordinal": 0},
  "end": {"anchor": {"heading_path": ["..."], "line": 20, "character": 400}, "ordinal": 400},
  "cache": {"path": "01-source-ingestion/cache/SEG-00001.txt", "encoding": "utf-8", "start_offset": 0, "end_offset": 400},
  "previous_segment_id": null,
  "next_segment_id": "SEG-00002"
}
```

`start.ordinal` 和 `end.ordinal` 使用同一套规范化原文坐标系。当半开区间 `[start.ordinal, end.ordinal)` 的并集与声明范围完全相等，且无缺口和重叠时，覆盖才完整。第一条记录的前序和最后一条记录的后续必须为 `null`；所有中间链接必须双向对应。

在每个分片/缓存组旁保存一个 `manifest.json`。它必须包含 `shard_id`、`processing_scope`、`start_anchor`、`end_anchor`、`predecessor_shard_id`、`successor_shard_id`、`file_paths`、`processing_status`、`included_in_parent_aggregate` 和 `validation_results`。

## 自然分片与验证

在每个明确的卷/部或章节边界创建独立分片；既无卷/部也无章节的原文可以合理地产生一个分片。如果单个章节分片超过运行大小限制，只能在明确的场景/分节/叙事边界拆分，并记录原因。片段绝不重叠，也绝不在连续对话或动作中间切断。不得为了达到目标分片数而虚构结构。

交接前，解析 JSON/JSONL；重新计算原始文件哈希；把首、中、尾片段锚点解析到缓存和原始原文；验证缓存路径；验证范围 100% 覆盖；并扫描报告/结构是否包含过早分析。任何不可读或无法解析的范围都会导致验证失败，并阻塞阶段完成。
