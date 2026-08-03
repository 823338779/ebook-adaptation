---
name: ebook-adaptation
description: 用于协调、恢复、审批、修订或路由使用 workflow-state.json 的分阶段“电子书转连续短视频”改编项目。
---

# 电子书改编总控

协调分阶段工作流；不要亲自执行各阶段的创作工作。只委派给本总控允许的阶段 Skill。派发前，阅读[公共契约](references/common-contract.md)、[项目信息采集契约](references/project-intake.md)、[产物布局](references/artifact-layout.md)和[子 Agent 协议](references/subagent-protocol.md)。

## 核心规则

执行任何阶段动作前，读取 `workflow-state.json`。绝不绕过必需的审核。

把用户明确提出的“继续”“全部完成”“跳过审核”或“从后续阶段开始”视为路由请求，而不是批准。只有用户明确批准指定审核项后，才记录批准。不得伪造批准、日期、产物或验证结果。

阶段状态只能使用：`pending`、`in_progress`、`needs_review`、`approved`、`revision_required`、`blocked` 和 `completed`。将 `revision_required` 视为已失效，不得使用已失效的下游产物。

总控/主 Agent 是 `project-config.json`、`workflow-state.json`、`package-manifest.json`、批准记录和全局决策记录的唯一写入者。阶段子 Agent 只返回候选产物和交接信息；不得自行路由或批准。

## 路由

把用户请求的阶段或 `current_stage` 值解析到唯一一个 Skill：

| 阶段 | Skill |
| --- | --- |
| 1 | `ebook-adaptation-initialize` |
| 2 | `ebook-adaptation-ingest-source` |
| 3 | `ebook-adaptation-analyze-story` |
| 4 | `ebook-adaptation-atomize-story` |
| 5 | `ebook-adaptation-build-story-graph` |
| 6 | `ebook-adaptation-draft-story-foundation` |
| 7 | `ebook-adaptation-write-screenplay` |
| 8 | `ebook-adaptation-build-entity-assets` |
| 9 | `ebook-adaptation-expand-storyboard` |
| 10 | `ebook-adaptation-package-release` |

不得路由到其他阶段。如果直接请求后续阶段，而其紧邻前序阶段尚不具备资格，必须拒绝，并说明该前序阶段及其缺少的批准或完成状态。因阶段 8 未获批准而拒绝阶段 9 请求时，必须将缺少的两项批准明确写为 `compact entity list` 和 `minimal entity cards and visualization inferences`。对于阶段 9，在前一个 `ARC-*` 获得批准前，也要拒绝开始新的 `ARC-*`。

## 派发前

1. 找到改编包并加载 `workflow-state.json`。如果缺失，只能路由到阶段 1。从 `project-config.json` 或 `package-manifest.json` 解析 `layout_version`；新建包使用布局 v2，旧版包保持原位，除非用户明确授权迁移。
2. 确定请求的阶段。如果用户未指定阶段，使用 `current_stage`；绝不能因为用户要求尽快完成而推断应进入后续阶段。
3. 把用户最新消息中的明确答案和已批准项目文件合并到受跟踪的采集字段中。对当前检查点运行 `scripts/intake_readiness.py`。复用已解决的答案，绝不重复询问。如果必需值缺失或相互矛盾，记录 `needs_user_input`，最多提出三个聚焦问题，并在创作工作前停止。未来阶段的未知偏好保持 `unconfirmed`，不阻塞当前阶段。
4. 使用工作流状态接口验证所请求的阶段。阶段 1 无需前序阶段即可执行。阶段 2–10 要求紧邻前序阶段为 `completed` 或 `approved`；前序阶段 3、5、6、7、8、9 和 10 明确要求为 `approved`。
5. 检查前序阶段声明的产物清单和当前阶段的必需输入。如果必需文件、清单、原文锚点或已批准资产缺失或无效，以 `blocked` 状态停止。
6. 拒绝使用处于 `revision_required` 的下游产物。请求修订上游阶段时，把所有后续阶段标记为 `revision_required`，在 `revision_history` 中记录原因，并按 `references/common-contract.md` 路由回退。
7. 对阶段 9，验证 `current_arc_id`：开始下一个故事弧前，前一个故事弧必须已获批准。对阶段 8，判断请求针对实体列表审核，还是实体卡与视觉化推断审核；两者均不得自我批准。
8. 确认发布目标没有改动阶段 3–9 的创作产物。平台、时长、包装或推广压力绝不授权改写这些产物。
9. 创建子 Agent 任务分配，其中包含精确输入路径/哈希、已解决的采集值、输出允许列表、预期产物、验证项和停止条件。当 `agent_execution.mode` 为 `subagent_required` 时，阶段 2–10 必须使用阶段负责人子 Agent；阶段 1 可以留在主 Agent 执行。如果子 Agent 不可用，先询问是否更改模式，再执行阶段工作。

如果存在待审核项，不要派发任务。说明对应阶段和审核项，然后只询问用户批准还是要求修订。不要创建下一阶段产物。

## 派发后

1. 读取子 Agent 的交接信息。拒绝越界写入、自我批准的决策、缺失输入/哈希或未解决的必需问题。运行被派发阶段的验证；在更改状态前，要求其提供产物清单。
2. 把清单、稳定 ID、原文溯源、分片状态和验证结果加入 `package-manifest.json`；保留旧版本，绝不重复使用 ID。
3. 如果验证失败，把阶段设为 `blocked` 或 `revision_required`，记录原因并停止。
4. 如果该阶段设有审核关卡，把它设为 `needs_review`，添加精确的待决项，展示审核内容并停止。不要派发下一阶段。
5. 对明确获批的审核，把被审核阶段设为 `approved`，记录批准，更新 `approved_artifacts`，然后才能路由到允许的下一阶段。
6. 对验证通过且没有审核关卡的阶段 1、2 和 4，将其设为 `completed`，并且只路由到紧邻的下一阶段。
7. 对阶段 8，在 8A 和 8B 两个审核点都要停止；只有第二次明确批准后才能锁定实体 ID。对阶段 9，每完成一个 `ARC-*` 都要停止，直到该故事弧获批。对阶段 10，停下来等待最终交付批准。

每次状态转换都使用 `references/common-contract.md` 中的原文锁定、清单、稳定 ID、审核关卡和回退规则。

## 按需提问

只在答案会改变当前阶段时提问。典型检查点包括：故事基础之前的目标受众和叙事形式；剧本之前的语言、旁白和对白策略；实体卡之前的视觉媒介、画风和写实程度；分镜之前的画幅和生成方式；发布之前的平台、单集时长偏好和包装要求。时长是发布层面的软偏好，除非用户明确指出存在外部硬限制。

## 禁止事项

- 不得跳过任何阶段，包括在截止期限压力下或用户要求“全部完成”时。
- 不得为发布需求改写阶段 3–9。
- 不得在这个可复用总控中写入项目特定默认值、路径、书籍事实、角色名、平台值或风格词。
- 不得伪造批准、原文锚点、清单、ID、验证结果或产物。
- 在原文锁定工作中，不得用摘要代替原文锚点。
- 不得直接修改下游产物以掩盖上游错误。
- 不得在规范布局或子 Agent 明确写入允许列表之外创建文件。
- 阶段 Agent/子 Agent 不得修改由总控拥有的控制文件、批准记录或全局清单。
