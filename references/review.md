# 审查协议
输出前逐项审查。检查未通过先重算，再报告。
1. 原图与程序一致，六爻、原月原日、真实变爻、伏神、世应、旬空、相关神煞无遗漏。看完六爻不等于六爻都写入结论。
2. 每个实质判断写“事实（爻位/原始字段）→规则（主体系）→作用资格与方向→事件阶段”。明确哪些仅候选、哪些被排除；日月联合核验，不将静相生当主动。
3. 用神、元忌仇及世应检查，正反证至少各一项或说明为何不存在；先理后象、不单凭卦格/六神/驿马裁决。
4. 同源证据去重；禁止以爻数推出 offer 数、以父母一象推书面录用、以世动推出搬迁/入职。具体事件必要条件不齐只说未定；强反证不得被弱象堆叠抵消。
5. 对时间以脚本日期和原局条件交叉核对；说明应的是哪一环，未解完的限制，排除已过日期作为未来预测。
6. 对竞争解释分别对照支持、反对、缺失；若无可区分证据不排序。用户此前要求仅盘面时不得引入真实求职信息。
7. 输出先给直接结论，给最强依据和限制。无科学验证的术数倾向不随口写成事实或现实概率。
## 可执行结构检查 JSON
chart.py 输出另存 chart.json。写 review.json，不能用空字符串占位：
{
 "profile":"classical-integrated-v2",
 "chart_hash":"复制本次chart_hash",
 "topic":"career","question":"何时获得书面录用","person":"世，对应问者","thing":"官职位、父文书，主次解释",
 "coverage":[{"pos":1,"status":"实际状态与资格","role":"题中角色","disposition":"相关作用/排除理由"}],
 "checks":{"original_context_only":true,"real_vs_virtual":true,"hidden_reviewed":true,"day_month_balance":true,"counterevidence":true,"deduplicated":true,"competing_interpretations":true,"timing_checked":true,"stage_separated":true},
 "positive":["具体正证"],"negative":["具体反证"],
 "claims":[{"stage":"书面录用","kind":"candidate","evidence":["DAY","L5"],"rule":"R02","trace_ids":["DAY>L5"],"edge_assertions":[{"id":"DAY>L5","relation":"从本次实际edge逐字复制","qualification":"calendar_relation"}],"chain":"有效方向和资格","counter":"最强反证或经检查无","limit":"具体限制"}],
 "timing":[]
}
coverage 必须列 1–6；claims kind 仅 supported/candidate/undetermined；证据 ID L1–L6、本爻真实变 C1–C6、实际伏 H1–H6、DAY/MONTH/PATTERN/HORSE；真正独立证据不能只靠 ID 不同；timing 可为空（不问时间或不能给日期）。结构检查不能判断文义真假，不得宣称通过就必然断对。

如需给具体日，timing 每项须含 date、stage、trigger、limit、match（精确复制该日期 calendar_candidates.matches 某项对象，或首次出旬时字符串“原旬空解除”）。每个阶段需先有 supported/candidate claim；阶段取 topics.json 列的值，未知使用 general 或相应所问事项。不允许把同一事件的其他专题生硬并入主专题事实；如需交叉专题分别列独立审查（如求职伴随迁居，career 与 relocation 分开）。结构检查只防字段和证据锚点错误，不校验自然语言推断真假。

## MVP 强化校验
优先以 mvp.py 原始输出作为 chart.json，review 中 chart_hash 精确复制。每个 claim 必须引用本次实际生成的 trace_ids；edge_assertions 依次精确复制各边 id、relation、qualification，evidence 包含其两个端点。rule 仅 R01–R06；R02/R04 必须匹配至少一条边。其他规则依主规则和证据解释，尚非程序级触发证明。review 重新排盘、比对独立表、核原钱币/哈希及 trace；无程序裁决事件的 MVP 一律不接受 supported 标签，传统判断可标 candidate 或 undetermined。程序校验不证明自然语言 chain、counter、结论本身充分，不可假称通过即断对。审查失败修正一次，仍失败只报告可核事实与未定。
