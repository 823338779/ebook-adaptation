# ARC-001 分镜板

- 视觉媒介：二维绘本动画；分层插画与有限角色动画。
- 画风：英国乡野水彩与彩铅；低饱和自然色；纸张纹理。
- 实现：每镜只保留一条获批动作谓词和一次受动作驱动的二维画稿层平移。
- 平台：抖音，9:16，1080x1920，Seedance 2.0 首帧驱动图生视频。
- 时长：8 秒仅为分组软偏好；不删对白、不压动作、不改变结果。

| 顺序 | Node | Shot | Scene | Claim | 动作谓词 | 实体 | 风险 | 估算秒数 |
| ---: | --- | --- | --- | --- | --- | --- | --- | ---: |
| 1 | NODE-000001 | SHOT-000001 | SCENE-0001 | CLAIM-000001 | 蛤蟆询问自己能否好转，苍鹭确认每个人都有变好的能力。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | low | 8 |
| 83 | NODE-000083 | SHOT-000083 | SCENE-0001 | CLAIM-000083 | 蛤蟆询问自己能否好转，苍鹭确认每个人都有变好的能力。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | low | 8 |

## 弧首尾状态

- 首状态：`{"narrative_position":"开篇咨询提问","toad_condition":"担忧自己能否康复","consulting_relationship":"蛤蟆已向苍鹭提出问题","autonomy":"尚未展开","open_threads":["能否变好"]}`
- 尾状态：`{"narrative_position":"改变可能性已被回应","toad_condition":"仍在危机叙事展开之前","consulting_relationship":"苍鹭相信每个人具有变好的能力","autonomy":"改变被确认为可能但尚未落实","open_threads":["危机如何发生","蛤蟆是否主动求助"]}`
