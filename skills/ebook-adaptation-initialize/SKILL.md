---
name: ebook-adaptation-initialize
description: 用于开始电子书改编，或原文范围与改编包边界尚未确定时。
---

# 初始化电子书改编

创建可恢复的阶段 1 改编包。本阶段只做清点和边界确定：不得提取、概述、解读或分析故事内容。

阅读总控的 `references/common-contract.md`、`references/project-intake.md`、`references/artifact-layout.md` 和 `references/subagent-protocol.md`。新建包使用布局 v2。阶段 1 只做非语义清点，可以由主 Agent 执行。

## 安全与最低信息要求

检查原文内容前：

1. 找出每个候选源文件和用户请求的改编包根目录。
2. 只收集非语义文件事实：绝对路径、文件名、扩展名/格式、字节大小、带时区的修改时间、SHA-256、结构可读性，以及声明的或暂定的用途。允许计算哈希和检查压缩包完整性；不得打开叙事文本。
3. 合并用户或项目文件已经提供的基础信息。不要重复询问。
4. 确认改编范围（`whole_source`、声明的章节/范围或声明的故事线）。如果不明确，立即询问；不得静默假定为整部原文。
5. 把其他所有未知偏好记录为受跟踪的 `unconfirmed` 字段，并写明其 `required_by` 检查点。视频风格、画风、受众、旁白、画幅、单集时长、平台和制作方式通常是未来问题，不阻塞阶段 1。

一轮最多提出三个聚焦问题。版本/译本冲突、必需原文不可读、范围含糊和覆盖风险均为 `required_now`。如果用户把选择委托给 Agent，把接受的建议记录为 `assistant_proposal_approved`。

不得因为某个源文件更新或文件名相似就选中它。把存在实质差异的候选版本、译本、修订版或残缺副本标记为版本冲突，直到用户作出选择。如果改编包根目录包含可能被替换的内容，保留它们，并要求用户授权，同时明确列出路径或范围。目录存在本身不构成覆盖授权。

## 写入初始化产物

只向规范布局写入 UTF-8 文件。在改编包根目录中准确创建以下五个控制/入口产物：

1. `project-config.json`
2. `source-inventory.json`
3. `workflow-state.json`
4. `package-manifest.json`
5. `00-project-brief.md`

只有存在真实记录时才创建 `00-control/agent-runs/`、`00-control/decisions/` 和 `00-control/reviews/`；绝不添加空的占位 JSON 文件。阶段 1 不得创建任何后续阶段目录或产物。

如果五个文件名中任意一个已存在，未经明确授权不得替换。当可以安全添加新文件时，把阻塞项写入控制包并停止；否则只报告文件冲突，不写入任何内容。

### `project-config.json`

包括：

- `project_id`（或 `null`）、`layout_version: 2`、`adaptation_package_root`，以及受跟踪分组 `source_scope`、`creative_brief`、`visual_brief`、`episode_brief`、`release_brief` 和 `production_brief`；
- 现有使用方需要时，加入与旧版兼容的摘要对象 `source_and_adaptation_constraints`、`production_constraints` 和 `release_constraints`；
- `agent_execution`，其中 `mode: subagent_required`，除非用户明确选择另一种受支持模式；
- `question_preferences`（语言、每轮最多问题数、是否欢迎建议）、`assumptions`、`open_questions`、`intake_history` 和 `blockers`。

每个受跟踪字段都遵循 `project-intake.md`。不得把项目特定默认值写入未确认字段。

### `source-inventory.json`

包括 `sources`、`edition_conflicts`、`unreadable_sources` 和 `inventory_timestamp`。每个源文件包含 `source_id`、`path`、`filename`、`format`、`size_bytes`、`modified_at`、`sha256`、`readability`、`proposed_use` 和 `selection_status`。ID 按确定性的路径顺序分配。`selection_status` 为 `candidate`、`selected`、`rejected` 或 `blocked`；没有用户明确选择时绝不能使用 `selected`。

### `workflow-state.json`

把 `current_stage` 设为 `1`，`review_mode` 设为 `key-gates`，并从项目配置读取 `agent_execution.mode`。为兼容旧版，也可以包含 `execution_mode: key-gates`。包括从 `stage_01` 到 `stage_10` 的阶段记录，以及顶层的 `approved_artifacts`、`pending_decisions`、`assumptions`、`open_questions` 和 `revision_history`。

任何当前必答问题未解决时，阶段 1 为 `blocked`。否则为 `completed`，后续阶段保持 `pending`。把 `needs_user_input` 记录为阻塞原因，而不是阶段状态。

### `package-manifest.json`

创建初始权威路径索引，包含 `layout_version: 2`、五个阶段 1 路径、除清单自身引用外的 SHA-256 值、原文 ID、当前版本和验证状态。后续阶段必须从该清单发现输入，不得四处搜索文件。

### `00-project-brief.md`

以人类可读形式映射清单和决策。分别列出 `Confirmed now`、`Unconfirmed and required later`、`Current blockers` 和 `Next questions`。明确写入：`No story content was read or analyzed during stage 1.` 不得添加情节事实、角色、事件、主题或推断的原文内容。

## 停止条件与交接

如果被阻塞，询问精确的缺失决策并停止。不得路由到阶段 2。五个产物全部验证通过后，主 Agent 把阶段 1 标记为完成，并可以准备阶段 2 的子 Agent 任务分配。

## 报告前验证

1. 解析全部四个 JSON 文件。
2. 确认五个文件名是唯一新建的根目录产物，且没有创建后续阶段目录。
3. 确认每个源文件都有完整的非语义文件事实，且未按更新时间选择源文件。
4. 运行 `scripts/intake_readiness.py --checkpoint stage_01`；范围未解决时必须阻塞。
5. 确认清单路径可解析、布局版本为 2，并且已记录子 Agent 模式。
