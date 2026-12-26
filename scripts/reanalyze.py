"""Reassess a frozen chart's question, never recast it or change its fact hash."""
import argparse,json
from copy import deepcopy
from pathlib import Path
from cast import canonical_hash,normalize
from chart import chart
from oracle import verify
from trace import graph,roles,VERSION
from adjudicate import adjudicate
def run(b,topic,person,stage,thing=None,goal='get',use=None):
    if b.get('calculation_version')!=VERSION:raise ValueError('旧版本盘请保留原始记录，显式重新核盘升级')
    r=b['cast'];core=chart(r['values'],b['month'],b['day'])
    if r['cast_hash']!=canonical_hash({k:v for k,v in r.items() if k!='cast_hash'}):raise ValueError('原始记录指纹异常')
    if r['throws'] is not None and normalize(r['throws'])!=r['values']:raise ValueError('原始钱币和六值不一致')
    if b['chart_hash']!=canonical_hash({'cast':r,'month':b['month'],'day':b['day'],'version':VERSION,'profile':b['rule_profile']}):raise ValueError('原盘指纹异常')
    if any(b.get(k)!=v for k,v in core.items()) or verify(b,r['values']) or b['rule_trace']!=graph(b):raise ValueError('原盘事实核验失败')
    if r['time']:
        from calendar_engine import resolve
        tm=r['time'];cal=resolve(tm['at'],tm['timezone'],tm['day_boundary'],tm.get('time_basis','civil'),tm.get('longitude'))
        if b.get('calendar')!=cal or cal['month_branch']!=b['month'] or cal['day_pillar']!=b['day']:raise ValueError('历法事实异常')
        if 'calendar_candidates' in b:
            from calendar_engine import flow_days,flow_months
            n=len(b['calendar_candidates'])-1
            if b['calendar_candidates']!=flow_days(core,cal,n) or b.get('flow_months')!=flow_months(tm['at'],tm['timezone'],tm['day_boundary'],n):raise ValueError('原盘流日流月核验失败')
    out=deepcopy(b)
    out.pop('use_roles',None)
    if use:out['use_roles']=roles(out,use)
    out['adjudication']=adjudicate(out,topic,person,thing,stage,goal,use)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--chart',required=True);p.add_argument('--topic',required=True);p.add_argument('--person',required=True);p.add_argument('--stage',required=True);p.add_argument('--thing');p.add_argument('--goal',default='get');p.add_argument('--use')
    a=p.parse_args()
    try:print(json.dumps(run(json.loads(Path(a.chart).read_text()),a.topic,a.person,a.stage,a.thing,a.goal,a.use),ensure_ascii=False,indent=2))
    except (TypeError,ValueError,KeyError) as e:print(json.dumps({'status':'invalid_or_conflict','error':str(e)},ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
