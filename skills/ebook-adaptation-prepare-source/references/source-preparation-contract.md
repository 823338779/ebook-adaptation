# layout v4 原文准备契约

公开规范产物只有 `01-source/chapters/CH-*/chapter-source.md`。每章必须含：`原文版本`、`章节范围`、`完整章节文本`、`提取风险`、`前后章节`。

`完整章节文本` 必须与内部 UTF-8 缓存对应半开区间逐字相等。所有章区间按原书顺序无缺口、无重叠覆盖声明范围；前后章节链接与顺序一致。

独立审计以权威 Step 1 索引记录的 `start_ordinal`、`end_ordinal` 为唯一位置依据，直接比较 `parse_sections(chapter-source.md)["完整章节文本"]` 与 `source-cache[start_ordinal:end_ordinal]`。禁止用 `cache.find(chapter_text)`、全文搜索结果或第一次匹配位置推断实际区间；相同文本可能在缓存中重复出现。

内部 Step 1 索引分开记录选定原始文件与派生缓存的路径/哈希，并记录章节 ID、区间、Markdown 路径/哈希和前后链接。索引不得保存故事摘要或解释。

提取优先级为嵌入文本、结构化导出、版面解析、OCR。OCR 与不可逆修订必须在章节 Markdown 的风险部分可见。不得切断连续对白、连续动作、诗歌、书信、表格或不可分单元。

本步禁止生成事实、人物诊断、主题、故事原子、关系或情节摘要。
