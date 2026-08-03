---
name: ebook-adaptation-build-entity-assets
description: 用于在分镜前，为已有获批连续剧本的原文锁定改编项目建立精简、经人工批准的可复用角色、场景、道具、服装或风格资产清单。
---

# 构建精简实体资产

只创建观众需要稳定识别的资产。本阶段有两道审核关卡：先审核候选列表，再审核最小实体卡；绝不编写分镜。

作为阶段 8 负责人子 Agent 运行。只能写入分配的任务工作区和 `07-entity-assets/`；不得修改总控拥有的状态、批准记录或清单。Gate 8A 候选发现可以使用只读分片执行者，但候选列表去重为单写入者。8A 获批后，可按实体并行生成实体卡候选；稳定 ID 锁定、注册表/回填、QC 和交接为单写入者。

## 前置条件

1. 读取 `workflow-state.json`、`package-manifest.json`、`project-config.json`、已批准的阶段 7 剧本记录/分片/QC、阶段 6 故事基础，以及每个被引用的阶段 4 原文原子/原始锚点。针对每个实体断言重新读取原始文本。
2. 只有 `stage_07.status` 为 `approved`、已解决的 `DEC-007-*` 批准剧本，且阶段 8 为 `pending`、`in_progress` 或获授权的修订状态时才继续。后来批准之前创建的阶段 7 QC 记录只是历史证据，不构成实时否决。
3. 要求路径、哈希、场景/故事弧/原子 ID 和剧本交接都可解析。失败时返回 `blocked`；不得写入不完整的实体卡、稳定 ID、场景回填或工作流状态。

## Gate 8A——只做候选列表

扫描剧本名词，并为每个候选记录决策。只有对象会重复出现且观众可识别，或对情节关键、被操作、会改变状态或需要特写时，才把它实体化。普通树木、椅子、杯子、路人、偶发服装细节和通用背景保持非实体，除非有证据满足上述标准之一。

Gate 8A 不要求确认视觉风格。不得仅因尚未选择视频风格、画风或写实程度，就阻塞名词/实体选择。

写入 `07-entity-assets/entity-shortlist.json`。其根对象只包含 `candidates`；每个候选准确包含以下字段：

| 字段 | 必需值 |
|---|---|
| `proposed_id` | 实体使用临时 `PROPOSED-*` ID；非实体背景为 `null` |
| `name`, `type` | 简洁名称和一种允许类型 |
| `rationale` | 受控选择原因：`repeated`、`plot_critical`、`manipulated`、`state_changing`、`close_up`、`ordinary_background` 或 `folded_into:PROPOSED-*` |
| `scene_ids` | 其具有意义的每个剧本场景 |
| `source_anchors` | 支持该决策的精确阶段 4 锚点 |
| `review_status` | Gate 8A 批准前为 `proposed`，之后为记录的最终审核结果 |

`rationale` 不是视觉描述：Gate 8A 禁止颜色、材料、象征、性格、服装或其他视觉事实。属于已选父实体的非实体（例如已选场景的固定组成部分）使用 `folded_into:PROPOSED-*`，不得把会改变状态的组成部分错误标为普通背景。

本关卡不得输出实体卡、稳定 `CHAR-*` / `LOC-*` / `PROP-*` ID、资产注册表、场景实体引用、视觉提示词或分镜数据。为 Gate 8A 返回 `candidate_ready`；主 Agent 把阶段 8 设为 `needs_review` 并创建 `DEC-008A-*`。

## Gate 8B——只做最小实体卡

只有实时阶段 8 决策记录 `DEC-008A-*` 已批准后才运行。对且仅对每个已批准的候选列表条目创建一条 `entity-cards.jsonl` 记录。保留临时 ID：此时稳定 ID 仍不存在。

编写任何实体卡或视觉提示词前，运行阶段 8B 信息就绪检查。确认视觉媒介、画风和写实/风格化程度；如果用户提供了参考和禁止风格，将其纳入。如果不清楚，返回 `needs_user_input` 和聚焦选项。不得仅为避免询问项目基础美术方向而自行作出视觉化推断。

每张实体卡准确包含以下七个核心字段；只添加 [entity-contract.md](references/entity-contract.md) 允许的 `type_specific` 字段：

1. `identity`——临时 ID、名称和类型；
2. `canonical_description`——一句话；
3. `identity_features`——三到七个简洁的稳定特征；
4. `mutable_states`——只有有依据的允许变化；
5. `appearances`——仅原文原子、故事弧和场景 ID；
6. `visual_prompt`——简洁的图像生成描述；
7. `negative_prompt`——针对性的漂移防止项。

原文未提供的每个视觉属性都必须带 `provenance: visualization_inference` 和最近的原文锚点。不得把推断的颜色、材料、年龄、象征、心理、经历、服装或关系变成原文事实。没有安全视觉化推断时保留歧义。

实体卡和 `entity-qc.json` 验证通过后，为 Gate 8B 返回 `candidate_ready`。主 Agent 把阶段 8 设为 `needs_review` 并创建 `DEC-008B-*`。不得开始阶段 9。

## 仅在第二次批准后锁定

后续调用中，只有 `DEC-008B-*` 已批准才继续。然后创建带稳定 ID 的 `entity-registry.json`、`scene-entity-backfill.json`、`resource-requirements.json`（只包含引用，绝不包含生成媒体）和最终 QC 记录。回填必须双向对应。把这些已锁定候选返回主 Agent，由其记录已批准的阶段 8 状态；只有此后阶段 9 才能使用它们。

## 验证

解析所有 JSON/JSONL。验证：

- 阶段 7 批准处于实时有效状态，两项 Gate 8 决策都存在于各自边界，并且 Gate 8B 批准前不存在锁定/回填；
- 每个剧本名词候选都有 Gate 8A 决策，但普通背景没有实体卡；
- 候选列表记录只使用其七个允许字段；实体卡使用七个核心字段，外加且仅外加允许的类型字段；
- 临时/稳定 ID 唯一，并且稳定 ID 只在第二次批准后创建；
- 每个故事弧和场景都存在；每个所引场景属于某个所引故事弧；每个所引原文原子确实由某个所引剧本场景及其映射的故事基础节拍承载；实体卡/注册表/回填中的 appearances 双向对应；阶段 9 前不存在 `SHOT-*` 或镜头出场记录；
- Gate 8A 在结构上只包含候选列表，Gate 8B 在结构上只包含实体卡；第二次批准前稳定注册表/资源/回填文件不存在；QC 对未来阶段检查标记为 `not_run`，而不是通过或失败；
- 每个无依据的视觉细节都明确标记为 `visualization_inference`；
- 清单和 QC 计数一致。

## 绝不能做的事

- 不得为每个背景物体、装饰细节或一次性且不关键的物体创建独立实体。
- 不得在未标记为 `visualization_inference` 的情况下虚构颜色、材料、创伤、诊断、动机、关系、过往事件、象征或视觉事实。
- 在必需的人工决策前，不得锁定 ID、回填剧本场景、生成资源图像或进入分镜工作。
- 不得添加镜头、时长、摄影机/取景、平台/发布结构或图像/视频生成工作。
