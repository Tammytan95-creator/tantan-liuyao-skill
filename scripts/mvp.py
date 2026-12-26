"""Cast -> validate -> chart -> independent check -> trace. No LLM or hidden clock."""
import argparse,json,datetime
from cast import receipt,canonical_hash
from chart import chart,calendar_day,timing
from oracle import verify
from trace import graph,roles,VERSION
def run(method,month=None,day=None,values=None,throws=None,at=None,zone=None,boundary=None,days=None,use=None,topic=None,person=None,thing=None,event_stage=None,goal="get",time_basis="civil",longitude=None):
    from solar_time import validate_basis
    validate_basis(time_basis,longitude)
    if time_basis in ("true_solar","mean_solar") and not all(isinstance(x,str) and x for x in (at,zone,boundary)):raise ValueError("太阳时必须提供完整起卦时间、时区、日界")
    calendar=None
    if any(x is not None for x in (at,zone,boundary)):
        from calendar_engine import resolve
        if not all(isinstance(x,str) and x for x in (at,zone,boundary)):raise ValueError("起卦时间、时区、日界必须一起给")
        calendar=resolve(at,zone,boundary,time_basis,longitude)
        if day is not None and day!=calendar['day_pillar']:raise ValueError('用户日柱与明确日界下的计算不一致')
        if month is not None and month!=calendar['month_branch']:raise ValueError('用户月支与实际节气不一致；请核实原盘口径')
        month,day=calendar['month_branch'],calendar['day_pillar']
        effective=datetime.date.fromisoformat(calendar['effective_date'])
    if month is None or day is None:raise ValueError('给完整时间、时区、日界，或已有卦盘的已核实节气月支及日柱')
    # Validate the calendar before generating a random cast; do not throw to resolve errors.
    from chart import xunkong,BRANCHES
    if not isinstance(month,str) or len(month)!=1 or month not in BRANCHES:raise ValueError("非法月支")
    xunkong(day)
    r=receipt(method,values=values,throws=throws,at=at,zone=zone,boundary=boundary,time_basis=time_basis,longitude=longitude)
    b=chart(r['values'],month,day)
    errors=verify(b,r['values'])
    if errors:raise ValueError('独立核盘不一致: '+json.dumps(errors,ensure_ascii=False))
    b['calculation_version']=VERSION
    b['cast']=r
    b['calendar']=calendar
    b['calendar_scope']='自动节气历法已计算' if calendar else '原盘月支日柱由输入确认'
    b['chart_hash']=canonical_hash({'cast':r,'month':month,'day':day,'version':VERSION,'profile':b['rule_profile']})
    b['cross_check']={'status':'passed','source':'Johnson static table; independent lookup, not absolute truth'}
    b['rule_trace']=graph(b)
    if use:b['use_roles']=roles(b,use)
    if days is not None:
        if not r['time']:raise ValueError('精确流日需要完整起卦时间')
        from calendar_engine import flow_months,flow_days
        b['calendar_candidates']=flow_days(b,calendar,days)
        b['flow_months']=flow_months(at,zone,boundary,days)
    from adjudicate import adjudicate
    b['adjudication']=adjudicate(b,topic,person,thing,event_stage,goal,use)
    return b
def main():
    p=argparse.ArgumentParser();p.add_argument('--method',choices=['random','coins','values'],required=True)
    p.add_argument('--month');p.add_argument('--day');p.add_argument('--yao');p.add_argument('--coins',help='JSON six arrays of three 2/3 values')
    p.add_argument('--at');p.add_argument('--timezone');p.add_argument('--boundary');p.add_argument('--days',type=int);p.add_argument('--use');p.add_argument('--topic');p.add_argument('--person');p.add_argument('--thing');p.add_argument('--stage');p.add_argument('--goal',choices=['get','release','return'],default='get')
    p.add_argument("--time-basis",choices=["civil","mean_solar","true_solar"],default="civil");p.add_argument("--longitude",type=float)
    a=p.parse_args()
    try:
        b=run(a.method,a.month,a.day,[int(x) for x in a.yao.split(',')] if a.yao else None,json.loads(a.coins) if a.coins else None,a.at,a.timezone,a.boundary,a.days,a.use,a.topic,a.person,a.thing,a.stage,a.goal,a.time_basis,a.longitude)
        print(json.dumps(b,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError) as e:
        print(json.dumps({'status':'invalid_or_conflict','error':str(e)},ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
