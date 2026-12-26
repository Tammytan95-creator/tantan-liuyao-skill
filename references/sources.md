# 规则来源与取舍
以下项目记录 V1 开发时的来源与原取舍，仅为历史档案；V2 不以这些决定覆盖现行主规则。
- 主规则：Song 的分层六爻（MIT），阅读 https://github.com/songgoldenwind-crypto/liuyao-skills/tree/main/skills/liuyao ，尤其 01-power-order、02-interactions、03-subject-timing、12-execution-rules。选原月定旺衰、原日裁决、作用权限及固定原局。其另一套双原/病药规则不用于核心裁决；采用独立的事件阶段检查思路。
- Johnson（MIT） https://github.com/Johnson-Jia/liuyao-divination ：参考排盘及六十四卦表、传统术语、回归测试/多条件应期/象义语法；不使用其日月同权、静衰日冲即日破、广义旺相判据来覆盖主规则。
- Erwin https://github.com/erwinmsmith/liuyao-charting-skill ：参考结构化字段、伏神；拒绝按日干查旬空的实现。
- MIAO https://github.com/MIAOzhenhao2002/liuyao ：只保留算与解分离思路，不采用其爻序、月建、暗动计算。
- Leon https://github.com/Leon-Drq/liuyao-skill ：参考证据链及同卦追问一致性，不接入外部 API，不发送用户数据。
- LINJIANG https://github.com/LINJIANG12/ziwei-liuyao-skills ：仅参考可追溯计算过程的理念，未复制其非商业授权代码、评分权重或私有知识库；其未来截面算法不参与裁决。
- 传统纳甲、八宫、干支、五行关系采用公共传统事实，自行实现本地脚本；V1 未逐条直接校勘古籍原文，引用为项目规则出处，不冒称古籍原文定论。不将不同理论混用或称为唯一正统。后续只有在明确记录差异、增加回归用例后才调整主体系。

## V2 更新
原 Song v1 是历史来源，不再作为默认裁决。现行以 references/classics.md 与 rules.md 为准；不沿用其绝对日优、全静冲暗动等冲突条款。
