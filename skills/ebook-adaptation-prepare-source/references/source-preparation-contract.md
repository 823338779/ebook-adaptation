# 原文准备契约

## 规范产物

```text
01-source-preparation/
├── cache/<selected-source>
├── book-index.json
├── source-preparation-report.md
└── chapters/CH-*/
    ├── source.txt
    ├── structure.json
    ├── segments.jsonl
    └── manifest.json
```

`book-index.json` 至少包含 `source_id`、`source_path`、`source_sha256`、`declared_start_ordinal`、`declared_end_ordinal`、有序 `chapter_ids` 和 `coverage`。

`coverage` 的每项包含 `chapter_id`、`start_ordinal` 与 `end_ordinal`。区间采用 `[start, end)`；第一项从声明起点开始，下一项起点必须等于上一项终点，最后一项终点必须等于声明终点。

## 章节四件套

- `source.txt`：选定原文对应区间的 UTF-8 精确文本，不做润色或摘要。
- `structure.json`：章节 ID、标题、全局起止序号和不可切分范围。
- `segments.jsonl`：有序、完整、无重叠子片；每项只有一个可逆原文锚点。
- `manifest.json`：章节范围、前后章节 ID、原文/章节/分片哈希和处理状态。

每个 segment 的锚点必须指向同一个选定原文缓存与哈希，并复述该 segment 的精确半开区间。恢复时，把 segment 对应原文片段按序拼接，必须得到 `source.txt`。

## 边界安全

以下范围不能从内部切分：

- 同一轮连续对白或引语；
- 尚未完成的连续动作；
- 诗歌、歌词、书信、清单、表格或代码块；
- 标题与其紧随的不可分首段；
- 提取器声明为不可逆的排版单元。

无法找到安全边界时保留为一个超长 segment，并在报告中给出警告。不能为了固定长度强行拆开。

## 提取与 OCR

按可逆性优先选择：嵌入文本、结构化导出、版面解析，最后才是 OCR。OCR 必须保留页码/区域锚点、识别置信度和人工复核状态。不得把 OCR 修订静默写成原文；修订要保留原识别值与依据。

## 禁止语义工作

本步骤不生成事实、人物诊断、主题、故事原子、关系或情节摘要。报告只能描述文件质量、结构、覆盖、OCR 和分片，不解释故事内容。
