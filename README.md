# Ebook Adaptation Skill Suite

一套面向 Codex 的电子书影视化改编 Skill：以电子书为输入，在尊重原著事实、人物关系、因果和情绪逻辑的前提下，逐阶段产出连续剧本、精简实体资产、分镜提示词与自然发布切片。

核心结构是 **1 个总控 Skill + 10 个独立阶段 Skill**。总控依据 `workflow-state.json` 路由任务，关键创作阶段均有人工审批门。

## 本次工作方式

- **按需询问**：不在开场一次询问几十项。总控只在某项信息即将影响当前阶段时询问，每次最多三个关键问题。
- **基础信息可追踪**：目标观众、叙事形式、视频风格、画风、写实程度、语言、旁白、画幅、生成方式、每段时长、平台和交付要求均记录状态与确认依据。
- **SubAgent 优先**：主 Agent 只负责编排、询问、审批、验收与全局状态；Stage 2–10 默认交给对应 Stage Owner SubAgent。可并行内容必须先划定互不重叠的分片和写入范围。
- **产物集中分层**：根目录只保留稳定控制入口；后续文件进入 `01-source-ingestion/` 至 `09-release/` 的阶段目录。SubAgent 的任务与交接记录集中在 `00-control/agent-runs/`。
- **存量项目安全**：旧目录布局只读兼容，不会静默搬迁已批准文件。迁移必须显式授权并重新验证受影响的批准哈希。

## 工作流

| 阶段 | Skill | 主要产出 |
| --- | --- | --- |
| 总控 | `$ebook-adaptation` | 初始化、恢复、按需提问、SubAgent 编排、审批与失效传播 |
| 1 | `$ebook-adaptation-initialize` | 项目边界、来源清单、基础信息状态、工作流状态 |
| 2 | `$ebook-adaptation-ingest-source` | 可逆提取、长文本分片、来源索引 |
| 3 | `$ebook-adaptation-analyze-story` | 带原文锚点的剧情分析 |
| 4 | `$ebook-adaptation-atomize-story` | 剧情原子节点与来源覆盖 |
| 5 | `$ebook-adaptation-build-story-graph` | 因果关系图与自然故事弧 |
| 6 | `$ebook-adaptation-draft-story-foundation` | 忠于原著的连续内容底稿 |
| 7 | `$ebook-adaptation-write-screenplay` | 连续场景剧本 |
| 8 | `$ebook-adaptation-build-entity-assets` | 两次人工审批的精简实体资产 |
| 9 | `$ebook-adaptation-expand-storyboard` | 按故事弧审批的分镜与提示词 |
| 10 | `$ebook-adaptation-package-release` | 不改写母版的自然发布切片 |

关键规则：

- 长电子书按来源结构分片，允许输出多个文档，并保留稳定清单与锚点。
- 扩写必须服从原著；无依据内容不得伪装成原著事实。
- 完整剧本批准后才盘点实体。
- Stage 8A 只审批实体候选，不要求先确定画风；在 Stage 8B 写实体视觉卡前才确认视频媒介、画风和写实程度。
- 分镜按故事弧逐批审批；发布时长是软目标，不能反向改写剧情设计。
- 主 Agent 是控制文件、全局清单、稳定 ID 和批准记录的唯一写入者。

## 安装

```powershell
git clone https://github.com/823338779/ebook-adaptation.git
Set-Location ebook-adaptation
Get-ChildItem .\skills -Directory | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $env:USERPROFILE '.codex\skills') -Recurse
}
```

重新打开 Codex 任务后，从总控开始：

```text
使用 $ebook-adaptation，把当前电子书项目初始化为分阶段改编工作流。
```

## 验证

要求 Python 3.11+，测试不依赖第三方 Python 包。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'

python -B .\tests\integration\validate_full_pipeline.py
python -B -m unittest discover -s .\tests\unit -p 'test_*.py'

Get-ChildItem .\tests\pressure\validate_stage_*.py | Sort-Object Name | ForEach-Object {
  python -B $_.FullName
}
```

本仓库负责从电子书到前期制作包的规划、审核和验证，不直接执行图片、视频或音频生成。
