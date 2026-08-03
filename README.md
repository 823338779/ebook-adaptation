# 电子书连续短视频改编 Skill 套件

这是一套面向 Codex 的电子书改编工作流：以原书为事实边界，逐步产出故事理解、改编设计、连续场景剧本、实体圣经，以及可直接交给 AI 视频平台执行的逐节点任务包。

套件采用 **1 个总控 Skill + 6 个执行 Skill**。总控维护 `workflow-state.json`、按当前阻塞点每次只问一个问题、路由执行 Skill，并在四个关键节点等待人工确认。本仓库负责编排、文档、审核和任务打包，不直接生成图片、视频或音频。

## 聚合后的工作流

| 步骤 | Skill | 主要产物 | 人工审核 |
| --- | --- | --- | --- |
| Step 0 | `$ebook-adaptation` | 发布平台、画幅、分辨率、视觉风格、AI 视频平台等项目定义 | 按需询问，每次一个问题 |
| Step 1 | `$ebook-adaptation-prepare-source` | 可逆提取、按原书章节分档、来源索引和完整性报告 | — |
| Step 2 | `$ebook-adaptation-understand-story` | 有原文锚点的情节、人物、关系、时间线与歧义记录 | 故事理解审核 |
| Step 3 | `$ebook-adaptation-design-story` | 因果图、自然故事弧、铺垫回收与改编处置 | — |
| Step 4 | `$ebook-adaptation-write-screenplay` | 连续场景剧本、对白、旁白、动作节拍与交接表 | 剧本审核 |
| Step 5 | `$ebook-adaptation-build-entity-bible` | 角色、场景、道具等可复用实体及稳定 ID | 实体清单审核、实体视觉卡审核 |
| Step 6 | `$ebook-adaptation-build-video-package` | 镜头、视频节点、逐节点提示词与生成任务 | 视频任务包审核 |

## 设计原则

- **先明确必要信息**：Step 0 记录发布平台、画面尺寸、分辨率、风格、生成平台等基础约束；尚不影响当前工作的字段可以延后确认。
- **一次只问一个问题**：询问方式与 Superpowers 的渐进式澄清保持一致，优先询问当前最能解除阻塞的问题，并记录答案、依据和历史。
- **长书按章节分档**：来源准备和故事理解优先沿用原书卷、章结构；超长章节可继续切成连续子片段，避免单个产物过大。
- **面向人和机器分层**：人工主要阅读 Markdown/TXT 视图；JSON/JSONL 保存稳定 ID、引用、状态和验证数据，供 Skill 与 LLM 精确处理。
- **原文事实可追溯**：事实、关系和因果都必须能回到来源锚点；视觉推断和改编新增内容要明确标注，不能伪装成原著事实。
- **生产限制是软约束**：节点时长、平台限制和发布节奏用于合理分组，不允许反向删改已经批准的故事逻辑。
- **最终交付按节点执行**：每个视频节点包含连续镜头、实体引用、画面/动作/镜头/声音层提示词及生成参数，便于单独生成、失败重试和拼接。

## 目录与兼容性

新项目使用 `layout v3`，根目录按 `00-control/`、`01-source/` 至 `06-video-package/` 分层。来源阶段按章节组织，进入改编后按故事弧、场景、镜头和视频节点组织。

旧的 v2 项目保持**只读兼容**。控制器不会静默改写旧目录；需要升级时，先生成迁移计划，只有显式执行 `migrate_v2_to_v3.py --apply` 才会写入一个全新的 v3 目标目录，并保留迁移证据。

## 安装

```powershell
git clone https://github.com/823338779/ebook-adaptation.git
Set-Location ebook-adaptation
Get-ChildItem .\skills -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $env:USERPROFILE '.codex\skills') -Recurse
}
```

重新打开 Codex 任务后，从总控开始：

```text
使用 $ebook-adaptation，把这本电子书规划成连续短视频。先检查已有材料，并从当前最关键的一项基础信息开始询问我。
```

## 验证

要求 Python 3.11+，测试不依赖第三方 Python 包。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'

python -B -m unittest discover -s .\tests\unit -p 'test_*.py'
python -B .\tests\integration\validate_full_pipeline.py
python -B .\tests\integration\validate_v3_full_pipeline.py

Get-ChildItem .\tests\pressure\validate_stage_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
Get-ChildItem .\tests\pressure\v3\validate_step_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
```
