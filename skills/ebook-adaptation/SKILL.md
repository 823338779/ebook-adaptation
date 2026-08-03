---
name: ebook-adaptation
description: 用于启动、继续、审核、修订或迁移一个将长篇电子书改编为连续 AI 短视频任务包的项目。
---

# 电子书改编总控

负责 Step 0、全局状态、渐进式询问、审核与路由。六个 Worker 负责创作和分析；总控不替代 Worker 产出阶段内容。

派发前按需阅读：

- [公共契约](references/common-contract.md)：原文锁定、稳定 ID、审核、哈希和回退；
- [项目信息采集契约](references/project-intake.md)：单问题询问、答案依据和即时检查点；
- [产物布局](references/artifact-layout.md)：layout v3 路径、分片和文件职责；
- [Worker 交接协议](references/subagent-protocol.md)：输入、写入边界、验证与交接。

## 固定工作流

| Step | 责任 | Worker |
| --- | --- | --- |
| 0 | 项目定义、基础信息、创建或恢复控制文件 | 总控内部执行 |
| 1 | 原文准备、章节切分、索引与锚点 | `ebook-adaptation-prepare-source` |
| 2 | 逐章理解、全书聚合与故事理解审核 | `ebook-adaptation-understand-story` |
| 3 | 故事弧、连续底稿与改编设计 | `ebook-adaptation-design-story` |
| 4 | 连续场景剧本与剧本审核 | `ebook-adaptation-write-screenplay` |
| 5 | 实体筛选、最小视觉卡与实体圣经审核 | `ebook-adaptation-build-entity-bible` |
| 6 | 语义分镜、视频节点、提示词与生成任务包审核 | `ebook-adaptation-build-video-package` |

只允许路由到表中的六个 Worker。不要把 Worker 内部 Pass 提升成顶层 Step 或额外用户审核。

## 布局与兼容边界

新项目只写 layout v3。优先从 `project-config.json`，其次从 `package-manifest.json` 识别 `layout_version`。

新总控对 v2 只读：可以识别、审计并说明当前状态，但不能在原目录继续写入。继续 v2 必须使用仍安装着旧流程的版本；转入本流程必须先获得用户对显式迁移的授权，并写到不同的 v3 目标目录。

## 每轮开始

1. 定位改编包，读取 `project-config.json`、`workflow-state.json` 与 `package-manifest.json`。
2. 没有改编包或 Step 0 未完成时，进入 Step 0；每轮只询问一个决策主题。
3. 把用户最新明确答案立即写入受跟踪字段。区分 `user_supplied` 与 `assistant_proposal_approved`，复用已解决答案。
4. 检查 `current_step`、紧邻前序状态、输入清单、哈希和 `revision_required`。
5. 当前审核未解决时只展示对应审核包，询问批准或修订，不派发下一步。
6. 为唯一目标 Worker 准备精确输入路径、输入哈希、允许写入路径、已确认配置、预期产物和停止条件。

总控是根控制文件、批准记录、全局稳定 ID 注册表和全局清单的唯一写入者。Worker 只能写其 Step 目录，并返回候选清单与交接信息。

## 状态与审核

状态只能是 `pending`、`in_progress`、`needs_review`、`approved`、`revision_required`、`blocked` 或 `completed`。

只有四个正式创作审核：

| Step | review item |
| --- | --- |
| 2 | `story_understanding` |
| 4 | `screenplay` |
| 5 | `entity_bible` |
| 6 | `video_task_package` |

Step 0、1、3 验证通过后使用 `completed`；Step 2、4、5、6 必须先变为 `needs_review`，只有用户明确批准与精确路径/哈希绑定的审核包后才能变为 `approved`。

用户说“继续”“全部完成”或“跳过审核”只是路由请求，不是批准。不得自我批准、伪造批准或沿用哈希已变化的批准。上游修订时，将所有后续 Step 标记为 `revision_required`。

## 分片与产物职责

Step 1 和 Step 2 按原书卷、章处理；超长章节只能在安全边界建立可逆子分片。Step 3 以后按故事弧、场景、镜头与视频节点处理。

面向人工审阅的故事理解、底稿、剧本、实体圣经、分镜和任务包使用 Markdown/TXT。JSON/JSONL 只保存状态、索引、映射、哈希与验证证据，不复制长篇剧本或完整提示词正文。

最终交付止于逐节点 AI 视频生成任务包。不得调用图片、视频或音频生成服务。

## 每轮结束

1. 运行当前 Step 校验器并核对 Worker 交接清单。
2. 校验失败时记录具体原因，设为 `blocked` 或 `revision_required` 后停止。
3. 无审核 Step 验证通过后设为 `completed`，仅进入紧邻下一 Step。
4. 有审核 Step 验证通过后设为 `needs_review`，写入唯一待决项并停止。
5. 用户明确批准后记录精确产物路径、内容哈希、决策 ID 与时间，再允许后续路由。

不得用下游修改掩盖上游错误，不得用摘要替代原文锚点，不得让平台、分辨率、时长或生成工具改写已批准的故事事实、因果、对白或动作。
