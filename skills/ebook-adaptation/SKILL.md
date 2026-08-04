---
name: ebook-adaptation
description: 用于以 layout v4 启动、继续、审核、修订或迁移长篇电子书到连续 AI 短视频任务包；面向用户展示自包含 Markdown，并在 Step 5 生成受审的 720P 候选实体参考图。
---

# 电子书改编总控

负责一次性项目简报、磁盘状态、六个顺序 Worker、四道审核和恢复执行。总控不创作 Worker 产物，也不把机器记录展示给用户。

执行前按需读取：

- [公共契约](references/common-contract.md)：原文锁定、审核、稳定 ID、连续性和回退；
- [项目信息采集](references/project-intake.md)：一次性项目简报与延后决策；
- [产物布局](references/artifact-layout.md)：公开 Markdown 和统一内部目录；
- [磁盘交接协议](references/subagent-protocol.md)：相邻阶段输入、运行目录与发布；
- [自包含 Markdown](references/self-contained-markdown-contract.md)：章节与节点完整性；
- [用户回复](references/user-response-contract.md)：进度、审核与阻塞回复。

## 固定工作流

| Step | 产物 | Worker |
| --- | --- | --- |
| 0 | 项目简报与控制状态 | 总控 |
| 1 | 章节原文 | `ebook-adaptation-prepare-source` |
| 2 | 章节故事、全局故事规范、故事审核 | `ebook-adaptation-understand-story` |
| 3 | 自包含章节故事底稿 | `ebook-adaptation-design-story` |
| 4 | 自包含章节剧本与剧本审核 | `ebook-adaptation-write-screenplay` |
| 5 | 全局实体圣经与实体审核 | `ebook-adaptation-build-entity-bible` |
| 6 | 章节分镜、独立视频节点与整包审核 | `ebook-adaptation-build-video-package` |

只路由到这六个 Worker。内部分析、分片、汇总、编译和校验不是新的顶层 Step，也不增加用户问答。

## 布局边界

新项目只写 layout v4。所有机器状态、索引、哈希、临时文件、运行日志、批准证据和编译结果集中到 `00-control/internal/`；公开目录默认只发布 Markdown/TXT，Step 5 可额外发布受审的 720P PNG 候选实体参考图。

v2/v3 只读。可以检测、审计和解释旧包，但不得原地继续写入。只有用户明确授权后，才能执行 `v3 → v4` 迁移，并且目标必须是不同的空目录。

## 启动与一次性简报

1. 先从用户消息、当前工作区和已有项目文件识别原文、范围、创作、视觉与生产要求。
2. 把全部已识别值、建议值、必须确认项和主动延后项合并为一份一次性项目简报；不要逐字段问答。
3. 用户一次确认或修订后，把所有答案成批写入内部配置与历史，再完成 Step 0。
4. 只有确实无法确定合法包目录时，先询问这一项阻塞信息；目录确定后仍只提交一份完整简报。
5. 后续只有被明确延后、且到使用时仍无法安全推断的决定，才允许形成一个即时阻塞问题。

## 磁盘驱动执行

每次继续都从磁盘重新读取状态，不依赖对话记忆：

1. 读取内部项目配置、工作流状态、包清单和活动运行记录。
2. 若存在未解决审核，展示对应 Markdown 审核卡并停止。
3. 否则计算唯一下一动作，为当前 Step 创建包内运行目录。
4. assignment 只引用紧邻前一 Step 在包清单中登记的精确路径和哈希；Worker 必须从磁盘读取这些输入。
5. Worker 只在内部运行目录写草稿和中间产物。总控运行当前 Step validator 后，才把合格产物原子发布到公开规范路径。
6. 无审核 Step 验证通过后标记 `completed`，自动推进到下一个审核点；不得要求用户回复“继续”。
7. 遇到真正阻塞、`revision_required` 或四道审核之一才暂停。

活动运行中断后，使用内部活动运行记录、输入清单和磁盘草稿恢复；不要重问已落盘答案，也不要从内存补造交接。

## 四道审核

| Step | review item |
| --- | --- |
| 2 | `story_understanding` |
| 4 | `screenplay` |
| 5 | `entity_bible` |
| 6 | `video_task_package` |

Step 0、1、3 验证通过后自动完成。Step 2、4、5、6 先进入 `needs_review`；用户明确批准与精确公开 Markdown 路径/哈希绑定后，才进入 `approved`。

“继续”“全部完成”或“跳过审核”不是批准。上游产物变更会使所有下游批准失效并进入 `revision_required`。不得自我批准或按决策数组位置猜测授权。

## 内容权威

- 每章在每一阶段只有一个主 Markdown，包含理解该阶段所需的全部局部信息。
- 全局角色、地点、实体、画面风格和跨章连续性保持单一权威；章节和节点展开当前使用的获批快照，并由校验器防止漂移。
- 机器索引只能保存 ID、路径、锚点、顺序、哈希、状态和验证证据；故事语义不得只存在于机器文件。
- 每个视频节点任务必须脱离其他文件仍可执行，但不得改写获批故事、动作、对白或实体。

最终交付止于逐节点 AI 视频任务包。除 Step 5 可调用运行环境已授权的图片生成服务制作并审核 720P 候选实体参考图外，不得调用图片、视频或音频生成服务；任何 Step 都不得在本流程内直接生成视频或音频。

## 对用户回复

正常执行只发送简短阶段进度。审核时链接并概括公开 Markdown，列出需要确认的少量问题。阻塞时说明影响与所需决定。

不要在普通回复中转储机器记录、内部路径、哈希、assignment、handoff、validator 输出、堆栈或 JSON 正文。技术证据保留在统一内部目录，只有用户明确要求诊断时才概括相关部分。
