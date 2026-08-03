# 阶段 8 实体契约

## 选择规则

只有有原文依据的剧本用法满足以下一项或多项时，才使用可复用实体：观众重复识别、情节关键功能、被操作、发生状态变化或需要特写。把其他所有剧本名词候选记录为普通背景/非实体决策；不得仅为了完整性就把通用布景做成实体卡。

## Gate 8A 候选列表 schema

`entity-shortlist.json` 只包含 `{ "candidates": [...] }`。每行准确包含 `proposed_id`、`name`、`type`、`rationale`、`scene_ids`、`source_anchors` 和 `review_status`。临时 ID 以 `PROPOSED-` 开头；背景候选为 `null`。允许的类型为 `character`、`location`、`prop`、`costume`、`style` 和 `background`。

`rationale` 是受控选择字段，不是自由文字：使用由 `+` 连接的一个或多个原因，取自 `repeated`、`plot_critical`、`manipulated`、`state_changing` 和 `close_up`；非实体使用 `ordinary_background`；属于已批准父实体的组成部分使用 `folded_into:PROPOSED-*`。其锚点必须能证明该选择。此字段禁止视觉文字。

## Gate 8B 实体卡 schema

每张 JSONL 实体卡都包含七个核心字段：`identity`、`canonical_description`、`identity_features`、`mutable_states`、`appearances`、`visual_prompt` 和 `negative_prompt`。`identity` 只包含临时 ID、名称和类型。`identity_features` 包含三到七个短条目。`appearances` 只包含原文原子、故事弧和场景 ID；阶段 9 前禁止 `shot_ids`。

描述值使用 `{ "text": "...", "provenance": "source_locked|visualization_inference", "source_anchors": [...] }`。`source_locked` 文本必须出现在所引原始锚点中。原文未明确说明的任何视觉补全都属于 `visualization_inference`；它仍然可供审核，不会变成事实。

只允许以下可选 `type_specific` 字段：

| 类型 | 允许字段 |
|---|---|
| character | `personality`、`speech_tendency`、`core_relationships`、`prohibited_drift` |
| location | `overall_look`、`spatial_anchors`、`lighting_palette`、`fixed_set` |
| prop | `shape`、`material`、`dramatic_function`、`state_rules` |
| costume | `silhouette`、`color`、`material`、`condition` |
| style | `art_direction`、`palette`、`texture`、`photographic_tendency` |

## 稳定注册表

只有已批准的 `DEC-008B-*` 才允许创建 `entity-registry.json`（`CHAR-*`、`LOC-*`、`PROP-*`、`COSTUME-*`、`STYLE-*`）和 `scene-entity-backfill.json`。注册表记录其 Gate 8B 决策，并把每个临时 ID 映射到一个稳定 ID；回填必须与实体卡 appearances 双向对应。

## 合法阶段结构

- Gate 8A：`needs_review`，`DEC-008A-*` 待决，只存在候选列表和 QC。
- Gate 8B：`DEC-008A-*` 已批准，`DEC-008B-*` 待决，只存在候选列表/实体卡/QC。
- 最终锁定：两项决策均已批准；可以写入注册表、回填和仅引用型资源要求。

QC 在每个阶段都把核心候选列表检查记录为 `true`；实体卡检查在 Gate 8A 为 `not_run`，此后为 `true`；稳定 ID、回填、资源和最终清单检查在最终锁定前均为 `not_run`，且只能在最终锁定后为 `true`。不得仅因未来阶段文件尚不存在，就把未来阶段检查报告为 `false` 或 `true`。
