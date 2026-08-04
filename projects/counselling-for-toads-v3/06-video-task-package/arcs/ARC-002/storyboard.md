# ARC-002 分镜板

- 视觉媒介：二维绘本动画；分层插画与有限角色动画。
- 画风：英国乡野水彩与彩铅；低饱和自然色；纸张纹理。
- 实现：每镜只保留一条获批动作谓词和一次受动作驱动的二维画稿层平移。
- 平台：抖音，9:16，1080x1920，Seedance 2.0 首帧驱动图生视频。
- 时长：8 秒仅为分组软偏好；不删对白、不压动作、不改变结果。

| 顺序 | Node | Shot | Scene | Claim | 动作谓词 | 实体 | 风险 | 估算秒数 |
| ---: | --- | --- | --- | --- | --- | --- | --- | ---: |
| 2 | NODE-000002 | SHOT-000002 | SCENE-0003 | CLAIM-000002 | 鼹鼠绕到后门，在厨房找到憔悴的蛤蟆；蛤蟆承认自己很不好并哭了起来。 | CHAR-001,CHAR-003,LOC-002,COSTUME-001,COSTUME-004 | medium | 8 |
| 3 | NODE-000003 | SHOT-000003 | SCENE-0003 | CLAIM-000003 | 鼹鼠绕到后门，在厨房找到憔悴的蛤蟆；蛤蟆承认自己很不好并哭了起来。 | CHAR-001,CHAR-003,LOC-002,COSTUME-001,COSTUME-004 | medium | 8 |
| 4 | NODE-000004 | SHOT-000004 | SCENE-0003 | CLAIM-000004 | 鼹鼠绕到后门，在厨房找到憔悴的蛤蟆；蛤蟆承认自己很不好并哭了起来。 | CHAR-001,CHAR-003,LOC-002,COSTUME-001,COSTUME-004 | medium | 8 |
| 5 | NODE-000005 | SHOT-000005 | SCENE-0006 | CLAIM-000005 | 鼹鼠讲述所见，河鼠读出苍鹭的咨询广告。 | CHAR-003,CHAR-004,LOC-003,PROP-001,COSTUME-004,COSTUME-005 | low | 8 |
| 6 | NODE-000006 | SHOT-000006 | SCENE-0006 | CLAIM-000006 | 鼹鼠讲述所见，河鼠读出苍鹭的咨询广告。 | CHAR-003,CHAR-004,LOC-003,PROP-001,COSTUME-004,COSTUME-005 | low | 8 |
| 7 | NODE-000007 | SHOT-000007 | SCENE-0008 | CLAIM-000007 | 獾加入鼹鼠和河鼠去探望蛤蟆，三人持续劝说，却未能使他振作。 | CHAR-001,CHAR-003,CHAR-004,CHAR-005,LOC-002,COSTUME-001,COSTUME-004,COSTUME-005,COSTUME-006 | low | 8 |
| 8 | NODE-000008 | SHOT-000008 | SCENE-0008 | CLAIM-000008 | 獾加入鼹鼠和河鼠去探望蛤蟆，三人持续劝说，却未能使他振作。 | CHAR-001,CHAR-003,CHAR-004,CHAR-005,LOC-002,COSTUME-001,COSTUME-004,COSTUME-005,COSTUME-006 | low | 8 |
| 9 | NODE-000009 | SHOT-000009 | SCENE-0010 | CLAIM-000009 | 苍鹭拒绝替蛤蟆负责；蛤蟆随后自愿合作，并决定寻找痛苦的原因。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 10 | NODE-000010 | SHOT-000010 | SCENE-0010 | CLAIM-000010 | 苍鹭拒绝替蛤蟆负责；蛤蟆随后自愿合作，并决定寻找痛苦的原因。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 61 | NODE-000061 | SHOT-000061 | SCENE-0003 | CLAIM-000061 | 鼹鼠绕到后门，在厨房找到憔悴的蛤蟆；蛤蟆承认自己很不好并哭了起来。 | CHAR-001,CHAR-003,LOC-002,COSTUME-001,COSTUME-004 | medium | 8 |
| 62 | NODE-000062 | SHOT-000062 | SCENE-0006 | CLAIM-000062 | 鼹鼠讲述所见，河鼠读出苍鹭的咨询广告。 | CHAR-003,CHAR-004,LOC-003,PROP-001,COSTUME-004,COSTUME-005 | low | 8 |
| 63 | NODE-000063 | SHOT-000063 | SCENE-0006 | CLAIM-000063 | 鼹鼠讲述所见，河鼠读出苍鹭的咨询广告。 | CHAR-003,CHAR-004,LOC-003,PROP-001,COSTUME-004,COSTUME-005 | low | 8 |
| 64 | NODE-000064 | SHOT-000064 | SCENE-0008 | CLAIM-000064 | 獾加入鼹鼠和河鼠去探望蛤蟆，三人持续劝说，却未能使他振作。 | CHAR-001,CHAR-003,CHAR-004,CHAR-005,LOC-002,COSTUME-001,COSTUME-004,COSTUME-005,COSTUME-006 | low | 8 |
| 65 | NODE-000065 | SHOT-000065 | SCENE-0010 | CLAIM-000065 | 苍鹭拒绝替蛤蟆负责；蛤蟆随后自愿合作，并决定寻找痛苦的原因。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 66 | NODE-000066 | SHOT-000066 | SCENE-0010 | CLAIM-000066 | 苍鹭拒绝替蛤蟆负责；蛤蟆随后自愿合作，并决定寻找痛苦的原因。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 85 | NODE-000085 | SHOT-000085 | SCENE-0003 | CLAIM-000085 | 鼹鼠绕到后门，在厨房找到憔悴的蛤蟆；蛤蟆承认自己很不好并哭了起来。 | CHAR-001,CHAR-003,LOC-002,COSTUME-001,COSTUME-004 | medium | 8 |

## 弧首尾状态

- 首状态：`{"narrative_position":"改变可能性已被回应","toad_condition":"仍在危机叙事展开之前","consulting_relationship":"苍鹭相信每个人具有变好的能力","autonomy":"改变被确认为可能但尚未落实","open_threads":["危机如何发生","蛤蟆是否主动求助"]}`
- 尾状态：`{"after_beat_id":"BEAT-0005","source_result":"蛤蟆随即放声大哭。"}`
