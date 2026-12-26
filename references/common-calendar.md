# 公共历法引擎 calendar-1.0.0

这是三类专业排盘的底层确定性计算模块，不是新的占卜理论，不依赖 LLM、其他会话、真实用户隐私或在线 API。六爻已接入；八字、奇门只完成公共历法调用适配，尚未交付其专业盘面与解读规则。正式平台应将该模块作为独立共享包/服务维护，避免为各专业复制再修改一份。

## 接口与运行
Python 3.9+、IANA tzdb（运行机须安装；记录可检测版本），vendor/ 锁定 MIT lunar-python 1.4.8，不另装依赖。通过 CLI JSON 请求，或 Python import common_calendar；不能混装未锁定 lunar_python。默认不推测地点、时间或经度；缺时区、偏移、日界、时间口径、晚子取干规则即拒绝。时间为整秒带 UTC 偏移的当地 ISO 8601。

```bash
python scripts/common_calendar.py --request '{"system":"bazi","at":"2026-12-14T23:30:00+08:00","zone":"Asia/Shanghai","boundary":"midnight","time_basis":"civil","late_zi_hour":"following_day"}'
python scripts/common_calendar.py --request '{"op":"solar_terms","year":2026}'
python scripts/common_calendar.py --request '{"op":"lunar_to_civil_date","year":2025,"month":6,"day":1,"leap":true}'
```

- system = liuyao / bazi / qimen；time_basis = civil / mean_solar / true_solar；solar 两种须经度 longitude（东正西负；-180 到 180），civil 不得带经度；boundary = midnight / zi23。late_zi_hour = effective_day（按已选日界的日干）/ following_day（午夜换日而23时用次日日干起时；zi23 两选同结果）。
- 公共 year/month 四柱口径固定为立春精确时刻、十二节精确时刻；另回返 CN 农历年的干支。其他年/月约定目前不支持直接改写月柱，需另外审定并测试。月建不是农历月。24个节气的 UTC 时刻共享，与经度、时区/日界无关。
- 农历以 UTC+08 中国历法日期标记为公共标准，显式 leap；lunar_to_civil_date 只返回中国历法对应公历日期，不替海外出生者推断当地出生瞬间。legacy resolve 仍保留六爻原历史字段（当地日期标签），不能把它当全球统一农历。未知出生时刻和日期口径须澄清。
- 输出 calendar（输入/时间/四柱/节气/当天及各柱旬首旬空/昼夜换界/时区版本）、calendar_inputs（体系所需字段）、status（ok、boundary_uncertain，失败 invalid_or_conflict）、receipt_hash。verify_receipt(receipt) 重新计算并全量比较，不是签名或持久化授权；历史时区库变更后须保留旧版本明确重算。
- liuyao: 月支、日柱、日旬空；旧 mvp.py 用 calendar_engine.py 适配同一核心，保持日干起时既有方式，支持三时间口径，原盘不覆盖。flow_days 保留卦爻业务触发；不属于公共层。
- bazi: 四柱、CN 农历标签、距前一节/下一节的绝对秒差；后续八字引擎独立选择大运顺逆、起运换算公式、流年/流月、未知时辰及其他门派，不放入公共层。需要性别或流派参数由专业端获取，不由历法推测。
- qimen: 24 节气前后、日/时旬首旬空、五日符头、上中下元候选、冬至/夏至季节半区 (yang/yin)。这些只是定局用原子事实，并非所有流派实际遁型或最终局数。时家/日家/年家、拆补/置闰/茅山/转飞盘及超神接气由奇门端显式配置，其结果可能冲突，不强行统一。
- 1901–2100 支持公历输入、参考日期及所选钟面/有效日；超界拒绝。农历1900年如可映射到1901年公历则允许往返，否则拒绝；2100年末午夜换日且晚子取次日干仅允许干支算术延伸，不扩展历法日期支持范围。真太阳时用 USNO 近似公式，UTC 近似 UT1；不宣称秒级独立认证。近交节或太阳时日/时界120秒标不确定，qimen 对24节气均标；时间本身不确定时必须先获得范围，需要区间多盘的产品层尚未实现。
- 平太阳时 = UTC + 经度×4分钟；真太阳时 = 平太阳时 + 均时差；绝对交节不能二次经度校正。历史民用时间按 IANA 及输入偏移校验，DST 重叠须显式偏移，跳过时间拒绝。OS tzdb 尚未固定到单一版本；生产交付须锁版本并用历史时区外部样例验收。

## 溯源及测试
- lunar-python v1.4.8 MIT：vendor/LICENSE、source_manifest.json 保留来源及 Git blob SHA；测试重新核对全部 manifest 文件。
- https://www.hko.gov.hk/en/gts/astronomy/Solar_Term.htm ：2026 年24节气独立分钟级数据，fixture hko_2026_terms.json。
- https://www.hko.gov.hk/en/gts/time/calendar/pdf/files/2025e.pdf 与 https://my.weather.gov.hk/en/gts/astron2025/files/HKO_almanac_2025.pdf#page=14 ：2025闰六月及两日干支，fixture calendar_reference_cases.json。
- https://aa.usno.navy.mil/faq/sun_approx ：真太阳时算法；独立表达式抽样只检验公式一致性。
- https://github.com/SpenserCai/qimen-rs/blob/main/docs/algorithm-sources.md 与 https://github.com/kentang2017/kinqimen/issues/43 ：符头/三元候选与不同定局法可能分歧；只参考文档，不复用代码、不将其当权威定局真值。
- 运行 `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s scripts -p 'test_*.py' -v`；独立包内 `python -m unittest discover -s . -p 'test_common_calendar.py' -v`。
- 新集：24独立节气对照误差<=120秒、24×3体系×前/当/后秒数边界断言、200年每年24节气完整性（库内结构，不是4800外部真值）、5农历独立样本含闰月、2日柱官方锚点/60甲子旬首空亡及符头、72均时差独立公式采样、三时间口径×两日界×两晚子时×三体系一致、DST缺失/两次重复、不整点时区、立春与春节、冬夏至、错误拒绝、CLI与程序一致、收据重算/篡改、vendor blob 完整性。原六爻回归全部继续执行。验收不得把测试点数累加成预测正确率。
- 新专业模块接入后必须用实际八字/奇门排盘运行接口端到端测试，再对经典/可靠专业排盘基准逐字段独立验收；未运行完整专业排盘不能称整套八字/奇门已验收。任何超范围流派不得静默回退。新失败加入原始输入+口径+来源+预期+实际的夹具，修复后全量回放。
