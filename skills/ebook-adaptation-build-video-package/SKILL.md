---
name: ebook-adaptation-build-video-package
description: 用于在 layout v4 剧本与实体圣经获批后生成自包含章节分镜、独立视频节点 Markdown 和内部确定性编译任务。
---

# Step 6：构建独立视频节点任务包

先读取公共契约、产物布局、自包含 Markdown 合同，以及 [视频任务包契约](references/video-package-contract.md)。不得调用图片、视频或音频生成服务。

## 磁盘输入

要求 `screenplay` 与 `entity_bible` 精确批准，Step 5 为 `approved`。从磁盘读取全部章节剧本、全局实体圣经、最小注册表和确认的生产设置。

## 章节分镜

每章生成一个 `chapter-storyboard.md` 自包含 Markdown，包含剧本上下文、本章使用的实体与全局风格完整快照、有序镜头、有序节点分组和连续性。每个 `SHOT-*` 只有一个获批主动作，完整且恰好一次覆盖剧本 claim。

## 视频节点

每个 `NODE-*` 生成一个 `video-node-task.md` 自包含 Markdown，展开节点目标、故事位置、角色/地点/道具、首帧、动作、摄影机、声音/对白、全局画面约束、进入/离开状态、相邻交接、负面约束和降级方案。节点离开其他文件也能直接执行。

实体和风格快照必须逐字匹配获批实体圣经；动作、对白和状态匹配章节剧本。时长只是相邻镜头分组软偏好，不能改写语义。

确定性编译结果只写统一内部 `compiled-tasks/`，公开节点目录不得出现编译机器文件。Step 6 validator 通过后发布分镜、节点和审核 Markdown，创建唯一 `video_task_package` 审核并停止。
