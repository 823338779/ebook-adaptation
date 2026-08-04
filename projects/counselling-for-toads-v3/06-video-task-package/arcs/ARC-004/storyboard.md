# ARC-004 分镜板

- 视觉媒介：二维绘本动画；分层插画与有限角色动画。
- 画风：英国乡野水彩与彩铅；低饱和自然色；纸张纹理。
- 实现：每镜只保留一条获批动作谓词和一次受动作驱动的二维画稿层平移。
- 平台：抖音，9:16，1080x1920，Seedance 2.0 首帧驱动图生视频。
- 时长：8 秒仅为分组软偏好；不删对白、不压动作、不改变结果。

| 顺序 | Node | Shot | Scene | Claim | 动作谓词 | 实体 | 风险 | 估算秒数 |
| ---: | --- | --- | --- | --- | --- | --- | --- | ---: |
| 23 | NODE-000023 | SHOT-000023 | SCENE-0024 | CLAIM-000023 | 獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。 | CHAR-001,CHAR-005,LOC-002,COSTUME-002,COSTUME-006 | medium | 9 |
| 24 | NODE-000024 | SHOT-000024 | SCENE-0024 | CLAIM-000024 | 獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。 | CHAR-001,CHAR-005,LOC-002,COSTUME-002,COSTUME-006 | medium | 9 |
| 25 | NODE-000025 | SHOT-000025 | SCENE-0024 | CLAIM-000025 | 獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。 | CHAR-001,CHAR-005,LOC-002,COSTUME-002,COSTUME-006 | medium | 9 |
| 26 | NODE-000026 | SHOT-000026 | SCENE-0027 | CLAIM-000026 | 苍鹭点出PLOM游戏和挑剔型父母状态，追问蛤蟆究竟在审判谁。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 12 |
| 27 | NODE-000027 | SHOT-000027 | SCENE-0027 | CLAIM-000027 | 苍鹭点出PLOM游戏和挑剔型父母状态，追问蛤蟆究竟在审判谁。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 12 |
| 28 | NODE-000028 | SHOT-000028 | SCENE-0027 | CLAIM-000028 | 苍鹭点出PLOM游戏和挑剔型父母状态，追问蛤蟆究竟在审判谁。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 12 |
| 29 | NODE-000029 | SHOT-000029 | SCENE-0030 | CLAIM-000029 | 蛤蟆把旧赛艇拖到河边，控制船桨划上河面，再平安返航。 | CHAR-001,PROP-004,COSTUME-002 | low | 8 |
| 30 | NODE-000030 | SHOT-000030 | SCENE-0031 | CLAIM-000030 | 蛤蟆给獾留下便条，明确表示自己不会辞职。 | CHAR-001,PROP-005,COSTUME-002 | low | 8 |
| 31 | NODE-000031 | SHOT-000031 | SCENE-0032 | CLAIM-000031 | 蛤蟆离席后，朋友们谈起他拒绝獾的决定，并承认他的变化。 | CHAR-001,CHAR-003,CHAR-004,CHAR-005,LOC-003,COSTUME-002,COSTUME-004,COSTUME-005,COSTUME-006 | low | 8 |
| 69 | NODE-000069 | SHOT-000069 | SCENE-0024 | CLAIM-000069 | 獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。 | CHAR-001,CHAR-005,LOC-002,COSTUME-002,COSTUME-006 | medium | 9 |
| 70 | NODE-000070 | SHOT-000070 | SCENE-0024 | CLAIM-000070 | 獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。 | CHAR-001,CHAR-005,LOC-002,COSTUME-002,COSTUME-006 | medium | 9 |
| 71 | NODE-000071 | SHOT-000071 | SCENE-0027 | CLAIM-000071 | 苍鹭点出PLOM游戏和挑剔型父母状态，追问蛤蟆究竟在审判谁。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 12 |
| 72 | NODE-000072 | SHOT-000072 | SCENE-0027 | CLAIM-000072 | 苍鹭点出PLOM游戏和挑剔型父母状态，追问蛤蟆究竟在审判谁。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 12 |
| 73 | NODE-000073 | SHOT-000073 | SCENE-0031 | CLAIM-000073 | 蛤蟆给獾留下便条，明确表示自己不会辞职。 | CHAR-001,PROP-005,COSTUME-002 | low | 8 |
| 92 | NODE-000092 | SHOT-000092 | SCENE-0031 | CLAIM-000092 | 蛤蟆给獾留下便条，明确表示自己不会辞职。 | CHAR-001,PROP-005,COSTUME-002 | low | 8 |
| 93 | NODE-000093 | SHOT-000093 | SCENE-0024 | CLAIM-000093 | 獾提出接替方案并催促答复；蛤蟆没有立刻屈从，而是要求更多时间。 | CHAR-001,CHAR-005,LOC-002,COSTUME-002,COSTUME-006 | medium | 9 |

## 弧首尾状态

- 首状态：`{"narrative_position":"儿童状态与防御已被识别","toad_condition":"情绪较初访改善，能观察童年与愤怒模式","consulting_relationship":"蛤蟆开始把理论用于自身经验","autonomy":"已形成观察能力但现实行动尚待检验","open_threads":["獾的压力","能否停止顺从"]}`
- 尾状态：`{"after_beat_id":"BEAT-0026","source_result":"他为独立决定保留空间。"}`
