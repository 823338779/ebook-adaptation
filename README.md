# 电子书连续短视频改编 Skill 套件

这是一套面向 Codex 的电子书改编工作流：以原书为事实边界，顺序产出可追溯的章节故事、章节故事底稿、连续剧本、实体圣经，以及可直接交给 AI 视频平台的逐节点任务包。

当前新项目使用 `layout v4`。它采用一个总控 Skill 和六个执行 Skill，但整个流程由磁盘上的阶段产物连续驱动：每一步只读取紧邻上一步的已登记产物，完成后自动推进，直到真正需要用户审核或遇到阻塞。

本仓库负责编排、文档、审核与任务打包。Step 5 可调用已授权的图片生成服务制作 720P 候选实体参考图；流程不直接生成视频或音频。

## 用户实际经历的流程

启动时，总控会把已识别信息、建议值、必须确认项和主动延后项合并成一份 `project-brief.md`，一次提交给用户确认，不再逐字段产生大量中间问答。

之后只有四道人工审核：

| Step | 用户阅读的主要 Markdown | 是否暂停审核 |
| --- | --- | --- |
| 0 | `project-brief.md` | 初始简报一次确认 |
| 1 | `01-source/chapters/CH-xxxx/chapter-source.md` | 自动推进 |
| 2 | 每章 `chapter-story.md`、`global-story-canon.md`、故事审核卡 | 审核 1：故事理解 |
| 3 | 每章 `chapter-foundation.md` | 自动推进 |
| 4 | 每章 `chapter-screenplay.md`、剧本审核卡 | 审核 2：剧本 |
| 5 | `entity-bible.md`、实体审核卡 | 审核 3：实体圣经 |
| 6 | 每章 `chapter-storyboard.md`、每节点 `video-node-task.md`、整包审核卡 | 审核 4：视频任务包 |

Step 0、1、3 完成校验后自动继续，不要求用户反复回复“继续”。运行中断时，总控从项目磁盘状态和已写入草稿恢复，不依赖对话内存，也不会重问已经确认的内容。

## 自包含产物

- 每章在每个阶段只有一份主 Markdown。章节故事底稿会把故事弧、因果原子、改编取舍、完整节拍、连续底稿、来源依据、进入/离开状态和跨章交接写在一起。
- 章节剧本和章节分镜同样包含执行本阶段所需的完整局部信息，不要求用户在多个机器文件之间拼接语义。
- 每个 `video-node-task.md` 都展开该节点实际使用的角色、地点、道具、全局画面风格、首帧、动作、摄影机、声音、首尾状态、负面约束和降级方案，可以独立执行。
- 全局人物身份与关系、地点、实体、画面风格和跨章连续性保持单一权威。章节与节点使用获批快照，校验器会拒绝局部漂移。

## 文件边界

用户日常只需要查看这些公开位置：

```text
project-brief.md
01-source/chapters/
02-story/chapters/
02-story/global-story-canon.md
03-foundation/chapters/
04-screenplay/chapters/
05-entity-bible/entity-bible.md
06-video-package/chapters/
06-video-package/nodes/
reviews/
```

所有状态、索引、哈希、批准证据、迁移证据、编译结果、运行日志、草稿和临时文件统一收敛在 `00-control/internal/`。公开目录默认只允许 Markdown/TXT，Step 5 的 `05-entity-bible/reference-images/` 可发布受审的 720P PNG；机器记录和图片都不能成为故事语义的唯一载体。正常用户回复不会转储内部路径、JSON、哈希、validator 输出或堆栈。

## 旧项目与迁移

layout v2 和 v3 项目保持只读：可以检测、审计和解释，但不能原地继续写入。v3 项目必须迁移到一个不同且尚不存在的 v4 目标目录。

先做只读预检：

```powershell
python -B .\skills\ebook-adaptation\scripts\migrate_v3_to_v4.py <v3源目录> <v4目标目录>
```

确认后显式执行：

```powershell
python -B .\skills\ebook-adaptation\scripts\migrate_v3_to_v4.py <v3源目录> <v4目标目录> --apply
```

迁移会把 v3 分散的章节原文、故事、底稿、剧本、实体和视频节点语义聚合为 v4 自包含 Markdown；旧文件按原路径和哈希保存在新包的内部迁移证据区。全部转换和校验先在目标同级暂存目录完成，成功后才发布目标目录；任何无法无损映射的内容都会停止迁移，且不产生部分目标包，也不会修改 v3 来源。

## 安装与使用

```powershell
git clone https://github.com/823338779/ebook-adaptation.git
Set-Location ebook-adaptation
Get-ChildItem .\skills -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $env:USERPROFILE '.codex\skills') -Recurse
}
```

重新打开 Codex 任务后，从总控开始：

```text
使用 $ebook-adaptation，把这本电子书规划成连续短视频。请先检查已有材料，并把需要我确认的初始信息合并成一份项目简报。
```

## 验证

要求 Python 3.11+，测试不依赖第三方 Python 包。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'

python -B -m unittest discover -s .\tests\unit -p 'test_*.py'
python -B .\tests\integration\validate_full_pipeline.py
python -B .\tests\integration\validate_v3_full_pipeline.py
python -B .\tests\integration\validate_v4_full_pipeline.py

Get-ChildItem .\tests\pressure\validate_stage_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
Get-ChildItem .\tests\pressure\v3\validate_step_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
Get-ChildItem .\tests\pressure\v4\validate_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
```
