"""Shared calendar engine, no divination or model dependencies. Legacy resolve projection preserved."""
from datetime import datetime,date,timedelta,timezone
from pathlib import Path
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import hashlib,json,re
STEMS="甲乙丙丁戊己庚辛壬癸"; BRANCHES="子丑寅卯辰巳午未申酉戌亥"
CYCLE=tuple(STEMS[i%10]+BRANCHES[i%12] for i in range(60))
VERSION="calendar-1.0.0"
def calendar_day(d):return CYCLE[(d-date(2000,1,7)).days%60]
def xun(pillar):
    if pillar not in CYCLE:raise ValueError("非法六十甲子")
    i=CYCLE.index(pillar);head=CYCLE[i//10*10];k=BRANCHES.index(head[1])
    return {"head":head,"void":[BRANCHES[(k+10)%12],BRANCHES[(k+11)%12]],"index":i//10}

# Vendor exact MIT files; no network dependency or system-installed substitution.
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
from lunar_python import Solar
import lunar_python
if Path(lunar_python.__file__).resolve().parent != (Path(__file__).parent/"vendor"/"lunar_python").resolve():
    raise RuntimeError("历法提供方并非锁定的本地版本")
def civil_time(at,zone,boundary):
    if boundary not in ('midnight','zi23'):raise ValueError('日界 midnight 或 zi23')
    when=datetime.fromisoformat(at)
    if when.tzinfo is None:raise ValueError('时间必须包含UTC偏移，避免夏令时歧义')
    try:local=when.astimezone(ZoneInfo(zone))
    except ZoneInfoNotFoundError as e:raise ValueError("未知IANA时区") from e
    if local.replace(tzinfo=None)!=when.replace(tzinfo=None) or local.utcoffset()!=when.utcoffset():
        raise ValueError('本地时间/偏移与所给时区不一致')
    day=local.date()+timedelta(days=int(boundary=='zi23' and local.hour==23))
    return {'at':local.isoformat(),'timezone':zone,'day_boundary':boundary,'effective_date':day.isoformat(),
            'utc':local.astimezone(timezone.utc).isoformat()}
CN=timezone(timedelta(hours=8))
JIE={'小寒':'丑','立春':'寅','惊蛰':'卯','清明':'辰','立夏':'巳','芒种':'午','小暑':'未','立秋':'申','白露':'酉','寒露':'戌','立冬':'亥','大雪':'子'}
def lunar_at(d):return Solar.fromYmdHms(d.year,d.month,d.day,d.hour,d.minute,d.second).getLunar()
def term(j):
    t=datetime.fromisoformat(j.getSolar().toYmdHms()).replace(tzinfo=CN)
    return {'name':j.getName(),'utc':t.astimezone(timezone.utc).isoformat(),'utc8':t.isoformat()}
def resolve(at,zone,boundary,time_basis="civil",longitude=None):
    from solar_time import validate_basis,describe
    validate_basis(time_basis,longitude)
    r=civil_time(at,zone,boundary)
    local=datetime.fromisoformat(r['at'])
    ref=local.astimezone(CN)
    if not 1901<=local.year<=2100 or not 1901<=ref.year<=2100:raise ValueError('支持范围1901–2100民用公历年')
    l=lunar_at(ref);prev=term(l.getPrevJie(False));nxt=term(l.getNextJie(False))
    month=l.getMonthInGanZhiExact()
    # The library returns the previous term including an exact crossing; check independent branch map.
    if JIE.get(prev['name'])!=month[-1]:raise ValueError('节气与月柱不一致，暂停排盘')
    local_lunar=lunar_at(local)
    clock=local; solar={}
    if time_basis in ('true_solar','mean_solar'):
        clock,effective,solar=describe(local,longitude,boundary,time_basis)
        if not 1901<=clock.year<=2100:raise ValueError('真太阳时校正后超出1901–2100年')
        r['civil_effective_date']=r['effective_date'];r['effective_date']=effective.isoformat()
        solar_lunar=lunar_at(clock)
        solar['solar_lunar_date']={'year':solar_lunar.getYear(),'month':solar_lunar.getMonth(),'day':solar_lunar.getDay()}
    day_lunar=lunar_at(clock)
    day=day_lunar.getDayInGanZhiExact() if boundary=='zi23' else day_lunar.getDayInGanZhiExact2()
    if day!=calendar_day(date.fromisoformat(r['effective_date'])):raise ValueError('历法库日柱与独立锚点不一致')
    hb=(clock.hour+1)//2%12
    hour=STEMS[((STEMS.index(day[0])%5)*2+hb)%10]+BRANCHES[hb]
    # Near a crossing, library precision is not an independently certified exact second.
    delta=min(abs((ref-datetime.fromisoformat(t['utc8'])).total_seconds()) for t in (prev,nxt))
    return dict(r,**solar,year_pillar=l.getYearInGanZhiExact(),month_pillar=month,month_branch=month[-1],day_pillar=day,hour_pillar=hour,
        lunar_date={'year':local_lunar.getYear(),'month':local_lunar.getMonth(),'day':local_lunar.getDay()},
        prev_jie=prev,next_jie=nxt,near_jie_boundary=delta<=120,
        convention=('节气绝对时刻以UTC+08计算并转换；真太阳时日时柱' if time_basis=='true_solar' else '节气绝对时刻以UTC+08计算并转换；平太阳时日时柱') if solar else '节气绝对时刻以UTC+08计算并转换；起卦当地民用日界；非真太阳时',
        source='6tail/lunar-python v1.4.8 MIT; local date anchor cross-check')
def flow_months(at,zone,boundary,days):
    if type(days)!=int or not 0<=days<=366:raise ValueError('流时窗口0–366日')
    first=resolve(at,zone,boundary);end=datetime.fromisoformat(first['utc'])+timedelta(days=days)
    cur=first
    out=[{'month_pillar':cur['month_pillar'],'starts':first['utc'],'next_jie':cur['next_jie']}]
    from zoneinfo import ZoneInfo
    while datetime.fromisoformat(cur['next_jie']['utc'])<=end:
        point=datetime.fromisoformat(cur['next_jie']['utc'])+timedelta(seconds=1)
        loc=point.astimezone(ZoneInfo(zone))
        nxt=resolve(loc.isoformat(),zone,boundary)
        if nxt['month_pillar']==cur['month_pillar']:raise ValueError('节气递进失败')
        out.append({'month_pillar':nxt['month_pillar'],'starts':cur['next_jie']['utc'],'next_jie':nxt['next_jie']});cur=nxt
    return out


def lunar_label(l):
    m=l.getMonth()
    return {'year':l.getYear(),'month':abs(m),'leap':m<0,'day':l.getDay()}

def lunar_to_civil_date(year,month,day,leap):
    """Chinese calendar UTC+08 civil date label, not a birth instant."""
    from lunar_python import Lunar
    if any(type(v)!=int for v in (year,month,day)) or type(leap)!=bool or not 1900<=year<=2100 or not 1<=month<=12 or not 1<=day<=30:
        raise ValueError('非法农历输入，必须明确闰月标志')
    try:
        l=Lunar.fromYmd(year,-month if leap else month,day)
    except Exception as e:raise ValueError('农历月份/闰月/日期不存在') from e
    result=l.getSolar().toYmd()
    if not 1901<=date.fromisoformat(result).year<=2100:raise ValueError('转换超出支持公历年范围')
    if lunar_label(lunar_at(datetime.fromisoformat(result)))!={'year':year,'month':month,'leap':leap,'day':day}:raise ValueError('农历往返核验失败')
    return result

def solar_terms(year):
    """All 24 terms of a UTC+08 Gregorian year, including the 12 zhongqi."""
    if type(year)!=int or not 1901<=year<=2100:raise ValueError('节气公历年1901–2100')
    l=lunar_at(datetime(year,6,15,12))
    aliases={'DA_XUE':'大雪','DONG_ZHI':'冬至','XIAO_HAN':'小寒','DA_HAN':'大寒','LI_CHUN':'立春','YU_SHUI':'雨水','JING_ZHE':'惊蛰'}
    out=[]
    for k,v in l.getJieQiTable().items():
        dt=datetime.fromisoformat(v.toYmdHms()).replace(tzinfo=CN)
        if dt.year==year:
            name=aliases.get(k,k)
            out.append({'name':name,'utc':dt.astimezone(timezone.utc).isoformat(),'utc8':dt.isoformat(),'kind':'jie' if name in JIE else 'zhongqi'})
    out.sort(key=lambda x:x['utc'])
    if len(out)!=24 or len({x['name'] for x in out})!=24:raise ValueError('节气表完整性异常')
    return out

def tzdb_version():
    # Version of OS IANA data if available; not falsely reported as pinned.
    for root in __import__('zoneinfo').TZPATH:
        p=Path(root)/'tzdata.zi'
        if p.is_file():
            with p.open(encoding='utf8') as f:line=f.readline().strip()
            if line.startswith('# version '):return line.split()[-1]
    try:
        from importlib.metadata import version
        return 'tzdata-'+version('tzdata')
    except Exception:return 'unknown'

def resolve_for(system,*,at,zone,boundary,time_basis,longitude=None,late_zi_hour):
    """Explicit per-system contract; only calendar inputs, not a full Bazi/Qimen chart.
    late_zi_hour: effective_day (existing Liuyao convention) or following_day
    (23:00 on midnight boundary, use following day's stem for the hour only).
    """
    if system not in ('liuyao','bazi','qimen'):raise ValueError('未知体系')
    if late_zi_hour not in ('effective_day','following_day'):raise ValueError('晚子时取时干规则必须明确')
    if not isinstance(at,str) or not isinstance(zone,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}(?::\d{2})?)",at):raise ValueError("须提供明确到整秒的带偏移ISO时间和IANA时区")
    cal=resolve(at,zone,boundary,time_basis,longitude)
    local=datetime.fromisoformat(cal['at']);ref=local.astimezone(CN)
    if not 1901<=date.fromisoformat(cal["effective_date"]).year<=2100:raise ValueError("有效日超出支持范围")
    if local.microsecond:raise ValueError('公共接口精度为整秒，请确认原始时间')
    clock=local.replace(tzinfo=None)
    if time_basis=='mean_solar':clock=datetime.fromisoformat(cal['solar_mean_time'])
    if time_basis=='true_solar':clock=datetime.fromisoformat(cal['solar_time'])
    l=lunar_at(ref);prev=term(l.getPrevJieQi(False));nxt=term(l.getNextJieQi(False))
    hour_day=cal['day_pillar']
    if boundary=='midnight' and late_zi_hour=='following_day' and clock.hour==23:
        hour_day=calendar_day(date.fromisoformat(cal['effective_date'])+timedelta(days=1))
    hb=(clock.hour+1)//2%12
    hour=STEMS[((STEMS.index(hour_day[0])%5)*2+hb)%10]+BRANCHES[hb]
    utc=local.astimezone(timezone.utc)
    def elapsed(t):return (utc-datetime.fromisoformat(t['utc'])).total_seconds()
    to_prev=elapsed(cal['prev_jie']);to_next=-elapsed(cal['next_jie'])
    near=min(abs(elapsed(prev)),abs(elapsed(nxt)))<=120
    # Same instant/lunar reference everywhere, independent of clock projection.
    facts={'engine_version':VERSION,'tzdb_version':tzdb_version(),'provider':'6tail/lunar-python 1.4.8',
           'source':{'at':at,'zone':zone,'time_basis':time_basis,'longitude':longitude,'day_boundary':boundary,'late_zi_hour':late_zi_hour,'year_boundary':'lichun_exact','month_boundary':'jie_exact'},
           'utc':cal['utc'],'civil_time':cal['at'],'reference_utc8':ref.isoformat(),'clock_time':clock.isoformat(),
           'effective_date':cal['effective_date'],'pillars':{'year':cal['year_pillar'],'month':cal['month_pillar'],'day':cal['day_pillar'],'hour':hour},
           'hour_stem_day':hour_day,'lunar_date_cn':lunar_label(l),'lunar_year_pillar_cn':l.getYearInGanZhi(),
           'prev_jie':cal['prev_jie'],'next_jie':cal['next_jie'],'prev_term':prev,'next_term':nxt,
           'prev_jie_seconds':to_prev,'next_jie_seconds':to_next,'near_jie_boundary':cal['near_jie_boundary'],'near_term_boundary':near,
           'near_solar_boundary':cal.get('near_solar_boundary',False),
           'xun':{k:xun(v) for k,v in [('year',cal['year_pillar']),('month',cal['month_pillar']),('day',cal['day_pillar']),('hour',hour)]},
           'solar_details':{k:cal[k] for k in ('solar_algorithm','solar_mean_time','solar_time','longitude_offset_minutes','equation_of_time_minutes','total_correction_minutes') if k in cal}}
    if system=='liuyao':
        inputs={'month_branch':cal['month_branch'],'day_pillar':cal['day_pillar'],'day_void':facts['xun']['day']['void']}
    elif system=='bazi':
        inputs={'pillars':facts['pillars'],'previous_jie_seconds':to_prev,'following_jie_seconds':to_next,'lunar_birth_date_cn':facts['lunar_date_cn']}
    else:
        d=CYCLE.index(cal['day_pillar']); head=CYCLE[d//5*5]
        inputs={'pillars':facts['pillars'],'current_term':prev,'next_term':nxt,
                'seasonal_half':'yang' if prev['name'] in ('冬至','小寒','大寒','立春','雨水','惊蛰','春分','清明','谷雨','立夏','小满','芒种') else 'yin',
                'day_futou':head,'day_futou_effective_date':(date.fromisoformat(cal['effective_date'])-timedelta(days=d%5)).isoformat(),
                'yuan_candidate':('上','中','下')[d//5%3],
                'hour_xun':facts['xun']['hour'],'day_xun':facts['xun']['day'],
                'note':'节气与符头为原始事实；定局法、超神接气、置闰及局数由奇门规则引擎处理'}
    result={'system':system,'calendar':facts,'calendar_inputs':inputs,'status':'boundary_uncertain' if (facts['near_solar_boundary'] or facts['near_jie_boundary'] or (system=='qimen' and near)) else 'ok'}
    result['receipt_hash']=hashlib.sha256(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result

def verify_receipt(receipt):
    """Replay, not a cryptographic signature; version/tzdb mismatch is not silently accepted."""
    if not isinstance(receipt,dict):return False
    try:
        src=receipt['calendar']['source']
        return receipt==resolve_for(receipt['system'],at=src['at'],zone=src['zone'],boundary=src['day_boundary'],time_basis=src['time_basis'],longitude=src['longitude'],late_zi_hour=src['late_zi_hour'])
    except (KeyError,TypeError,ValueError,OverflowError):return False

def main():
    import argparse,sys
    parser=argparse.ArgumentParser(description='公共历法接口，JSON请求/响应')
    parser.add_argument('--request',help='JSON object; otherwise stdin')
    a=parser.parse_args()
    try:
        req=json.loads(a.request if a.request is not None else sys.stdin.read())
        if not isinstance(req,dict):raise ValueError('请求必须为对象')
        op=req.pop('op','resolve')
        if op=='resolve':out=resolve_for(**req)
        elif op=='verify_receipt':out={'valid':verify_receipt(**req)}
        elif op=='solar_terms':out=solar_terms(**req)
        elif op=='lunar_to_civil_date':out={'civil_date_cn':lunar_to_civil_date(**req)}
        else:raise ValueError('未知操作')
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except (TypeError,ValueError,KeyError,OverflowError) as e:
        print(json.dumps({'status':'invalid_or_conflict','error':str(e)},ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
