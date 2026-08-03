---
name: ebook-adaptation-build-video-package
description: 用于在 screenplay 与实体圣经均精确获批后，生成语义镜头、连续视频节点、分层提示词和逐节点 AI 视频任务包。
---

# 构建视频节点任务包

只负责 Step 6。完成语义镜头、节点分组、提示词编译和整包 QC 四个内部 Pass，最后停在 `video_task_package` 审核；不得调用图片、视频或音频生成服务。

开始前读取：

- `../ebook-adaptation/references/common-contract.md`；
- `../ebook-adaptation/references/artifact-layout.md`；
- `references/video-package-contract.md`。

## 输入资格

要求 `screenplay` 与 `entity_bible` 都有路径/哈希/决策一致的批准证据，Step 5 为 `approved`，稳定实体 registry、批准卡片和场景 backfill 双向一致。平台、画幅、分辨率、生成方式与节点时长偏好必须已确认。

时长默认是软偏好，只能影响相邻镜头的节点分组，不能压缩对白、改写动作、移动高潮或改变场景结果。

## Pass A：语义镜头

从每条 `CLAIM-*` 生成一个或多个 `SHOT-*`，但每个 shot 只允许一个 `action_count: 1` 的主要动作。镜头必须保留 claim、scene、beat、source atoms、稳定 entity IDs、对白块和首尾状态。

构图和 camera 只实现已批准动作；不能新增动作、对白、道具、实体或故事事实。

## Pass B：视频节点分组

默认一镜一 `NODE-*`。只有镜头相邻、同场、状态连续且目标生成方式支持分段任务时，才可把连续镜头放入同一节点；不得重排或重复镜头。

旧发布切片职责在本 Pass 内完成：节点就是可生成/可审阅的交付单元，不再另建 Stage 10 或 release master。节点时长与平台配置只作为分组建议。

中高风险节点必须提供结构化 fallback，明确保留动作谓词、稳定实体、首状态和尾状态。

## Pass C：确定性提示词编译

调用 `compile_video_node.py`，严格分层：

- `static_first_frame`：只来自镜头构图和已批准实体卡；
- `dynamic_motion`：逐字使用 shot 的 `action_predicate`；
- `camera`：只使用已批准镜头实现；
- `audio`：分别保存对白块、旁白、音乐和音效；
- `negative_prompt`：合并项目、镜头、节点和实体卡约束，不重定义实体；
- `continuity`：逐字使用节点首尾状态；
- `platform`：平台、画幅、分辨率、生成方式；
- `fallback`：只使用节点结构化降级方案。

编译器不得创作。改变任一上游语义后，必须回退到拥有该语义的最早 Step。

## Pass D：整包 QC 与审核

验证：

- 剧本 claim 被有序、完整、恰好一次覆盖；
- 所有 entity ID 来自获批稳定 registry；
- 节点镜头连续，节点首尾与相邻状态一致；
- 机器编译结果可由上游输入确定性重建；
- 每个节点有 `video-node-task.md` 与 manifest；
- 每弧有 `storyboard.md`；
- 审核 sidecar 绑定所有上游批准和当前节点/分镜哈希。

校验通过后请求总控把 Step 6 设为 `needs_review`，创建唯一 `video_task_package` 待决项并停止。用户明确批准后任务包才是最终交付；任一节点哈希变化都会使批准失效。

只写 `06-video-task-package/` 和任务目录，不生成 `.mp4`、`.wav`、`.png` 等媒体。
