# ARC-006 分镜板

- 视觉媒介：二维绘本动画；分层插画与有限角色动画。
- 画风：英国乡野水彩与彩铅；低饱和自然色；纸张纹理。
- 实现：每镜只保留一条获批动作谓词和一次受动作驱动的二维画稿层平移。
- 平台：抖音，9:16，1080x1920，Seedance 2.0 首帧驱动图生视频。
- 时长：8 秒仅为分组软偏好；不删对白、不压动作、不改变结果。

| 顺序 | Node | Shot | Scene | Claim | 动作谓词 | 实体 | 风险 | 估算秒数 |
| ---: | --- | --- | --- | --- | --- | --- | --- | ---: |
| 39 | NODE-000039 | SHOT-000039 | SCENE-0040 | CLAIM-000039 | 蛤蟆追问剧本的来路；苍鹭列出四种人生坐标，双方讨论自证预言的机制。 | CHAR-001,CHAR-002,LOC-001,PROP-002,COSTUME-002,COSTUME-003 | medium | 9 |
| 40 | NODE-000040 | SHOT-000040 | SCENE-0040 | CLAIM-000040 | 蛤蟆追问剧本的来路；苍鹭列出四种人生坐标，双方讨论自证预言的机制。 | CHAR-001,CHAR-002,LOC-001,PROP-002,COSTUME-002,COSTUME-003 | medium | 9 |
| 41 | NODE-000041 | SHOT-000041 | SCENE-0040 | CLAIM-000041 | 蛤蟆追问剧本的来路；苍鹭列出四种人生坐标，双方讨论自证预言的机制。 | CHAR-001,CHAR-002,LOC-001,PROP-002,COSTUME-002,COSTUME-003 | medium | 9 |
| 42 | NODE-000042 | SHOT-000042 | SCENE-0043 | CLAIM-000042 | 蛤蟆回看咨询初期，把PLOM、自怜和自己的抑郁联系起来。 | CHAR-001,CHAR-002,LOC-001,COSTUME-002,COSTUME-003 | low | 8 |
| 77 | NODE-000077 | SHOT-000077 | SCENE-0040 | CLAIM-000077 | 蛤蟆追问剧本的来路；苍鹭列出四种人生坐标，双方讨论自证预言的机制。 | CHAR-001,CHAR-002,LOC-001,PROP-002,COSTUME-002,COSTUME-003 | medium | 9 |
| 78 | NODE-000078 | SHOT-000078 | SCENE-0040 | CLAIM-000078 | 蛤蟆追问剧本的来路；苍鹭列出四种人生坐标，双方讨论自证预言的机制。 | CHAR-001,CHAR-002,LOC-001,PROP-002,COSTUME-002,COSTUME-003 | medium | 9 |

## 弧首尾状态

- 首状态：`{"narrative_position":"完整人生叙述结束","toad_condition":"能够说出情感缺失、羞耻与求赞赏的循环","consulting_relationship":"蛤蟆主动设定叙述议题并完成讲述","autonomy":"成人状态与个人责任成为行动框架","open_threads":["人生脚本如何形成","重复机制如何打破"]}`
- 尾状态：`{"after_beat_id":"BEAT-0042","source_result":"人生剧本获得可观察的重复机制。"}`
