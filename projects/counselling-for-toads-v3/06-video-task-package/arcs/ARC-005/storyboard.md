# ARC-005 分镜板

- 视觉媒介：二维绘本动画；分层插画与有限角色动画。
- 画风：英国乡野水彩与彩铅；低饱和自然色；纸张纹理。
- 实现：每镜只保留一条获批动作谓词和一次受动作驱动的二维画稿层平移。
- 平台：抖音，9:16，1080x1920，Seedance 2.0 首帧驱动图生视频。
- 时长：8 秒仅为分组软偏好；不删对白、不压动作、不改变结果。

| 顺序 | Node | Shot | Scene | Claim | 动作谓词 | 实体 | 风险 | 估算秒数 |
| ---: | --- | --- | --- | --- | --- | --- | --- | ---: |
| 32 | NODE-000032 | SHOT-000032 | SCENE-0033 | CLAIM-000032 | 蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 33 | NODE-000033 | SHOT-000033 | SCENE-0033 | CLAIM-000033 | 蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 34 | NODE-000034 | SHOT-000034 | SCENE-0033 | CLAIM-000034 | 蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 35 | NODE-000035 | SHOT-000035 | SCENE-0036 | CLAIM-000035 | 蛤蟆从父子关系讲到大学、继承庄园和反复追逐赞赏，完成一次连续的人生叙述。 | CHAR-001,CHAR-002,CHAR-006,LOC-001,COSTUME-002,COSTUME-003,COSTUME-007 | medium | 8 |
| 36 | NODE-000036 | SHOT-000036 | SCENE-0036 | CLAIM-000036 | 蛤蟆从父子关系讲到大学、继承庄园和反复追逐赞赏，完成一次连续的人生叙述。 | CHAR-001,CHAR-002,CHAR-006,LOC-001,COSTUME-002,COSTUME-003,COSTUME-007 | medium | 8 |
| 37 | NODE-000037 | SHOT-000037 | SCENE-0036 | CLAIM-000037 | 蛤蟆从父子关系讲到大学、继承庄园和反复追逐赞赏，完成一次连续的人生叙述。 | CHAR-001,CHAR-002,CHAR-006,LOC-001,COSTUME-002,COSTUME-003,COSTUME-007 | medium | 8 |
| 38 | NODE-000038 | SHOT-000038 | SCENE-0036 | CLAIM-000038 | 蛤蟆从父子关系讲到大学、继承庄园和反复追逐赞赏，完成一次连续的人生叙述。 | CHAR-001,CHAR-002,CHAR-006,LOC-001,COSTUME-002,COSTUME-003,COSTUME-007 | medium | 8 |
| 74 | NODE-000074 | SHOT-000074 | SCENE-0033 | CLAIM-000074 | 蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 75 | NODE-000075 | SHOT-000075 | SCENE-0033 | CLAIM-000075 | 蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |
| 76 | NODE-000076 | SHOT-000076 | SCENE-0036 | CLAIM-000076 | 蛤蟆从父子关系讲到大学、继承庄园和反复追逐赞赏，完成一次连续的人生叙述。 | CHAR-001,CHAR-002,CHAR-006,LOC-001,COSTUME-002,COSTUME-003,COSTUME-007 | medium | 8 |
| 97 | NODE-000097 | SHOT-000097 | SCENE-0033 | CLAIM-000097 | 蛤蟆推导出成人状态；苍鹭追问责任，蛤蟆主动提出完整讲述自己的人生。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | medium | 16 |

## 弧首尾状态

- 首状态：`{"narrative_position":"现实自主行动完成","toad_condition":"精力与理性思考恢复，变化获朋友观察","consulting_relationship":"咨询洞见已转化为拒绝辞职的行动","autonomy":"保留校董职位并自主作答","open_threads":["责任归属","人生经历整合"]}`
- 尾状态：`{"after_beat_id":"BEAT-0035","source_result":"下一阶段的自我整合由蛤蟆设定议题。"}`
