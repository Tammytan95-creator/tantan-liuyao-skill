"""Executable conservative traditional profile, R01–R06. No scores, no factual predictions."""
from chart import ELEMENT,relation,branch_rels,stage,CHONG,HE,SANHE
from trace import graph,roles
from topics import TOPICS,candidates
from itertools import product

CLEAR='available'; DISPUTED='contested'; BLOCK='constrained'; WAIT='waiting'; STATIC='static'; UNKNOWN='undetermined'
def nodes_of(b):
    out={}
    for l in b['lines']:
        for p,x in [('L',l),('C',l['real_change']),('H',l['hidden'])]:
            if x:out[p+str(l['pos'])]=x
    return out

def adjudicate(b,topic=None,person=None,thing=None,event_stage=None,goal='get',use=None):
    if goal not in ('get','release','return'):raise ValueError('目标不合法')
    ns=nodes_of(b);g=graph(b)
    state={}
    # Pass 1: independent original time support and prohibitions. Do not infer from self-supporting cycles.
    for n,l in ns.items():
        s=g['balance'][n];support=list(s['support_edges']);block=list(s['constraint_edges'])
        # A true change relation is not yet an effective action; defer it.
        support=[x for x in support if not x.startswith('C')]
        block=[x for x in block if not x.startswith('C')]
        if l['day_clash'] and 'DAY>'+n not in block:block.append('DAY>'+n)
        # Day combine can bind a moving actor; purpose/direction unresolved, not automatic blessing.
        bind='六合' in l['day_relations'] and n.startswith('L') and l['moving']
        state[n]={'support':support,'constraints':block,'flags':{'void':l['void'],'month_break':l['month_break'],
                  'day_clash':l['day_clash'],'possible_bind':bind},'roots':sorted(set(x.split('>')[0] for x in support)),
                  'capacity':UNKNOWN,'active':False,'reason':[],'rules':['R02','R03']}
    # Calendar relation can be supporting/restricting even if not enough to make event.
    def classify(n,allow_external=False):
        l=ns[n];x=state[n];pos=x['support'];neg=x['constraints'];f=x['flags'];reason=[]
        root=bool(pos)
        if l['void'] or f['possible_bind']:
            cap=DISPUTED if root and neg else WAIT
            reason.append('空或合绊，核解除；不自动真亡')
        elif root and neg:
            cap=DISPUTED;reason.append('原日月/动变一正一反，无固定压制比例')
        elif root:
            cap=CLEAR;reason.append('有独立支持且未列强约束')
        elif neg:
            cap=BLOCK;reason.append('受制且未发现有资格救应')
        else:
            cap=UNKNOWN;reason.append('未发现充分独立根气')
        if n[0]=='L' and l['day_clash'] and not l['moving']:
            # A clash is trigger not automatically a negative for supported static line.
            other=[e for e in neg if e!='DAY>'+n or l['day_relation']=='克']
            if root and not other and not l['void'] and not f['possible_bind']:
                cap=CLEAR;reason.append('有援静爻日冲，具暗动资格')
            elif not root:
                cap=WAIT if l['void'] else BLOCK;reason.append('静弱受冲，日破/弱空待复核')
        if n[0]=='H':
            cap=WAIT if cap==CLEAR else cap
            reason.append('伏神还需核飞神覆盖与引拔')
        return cap,reason
    for n in ns:
        state[n]['capacity'],state[n]['reason']=classify(n)
    # Pass 2: same-position return, flying/hidden. Never treat mere same-palace display as actual change.
    def push(source,target,r):
        if r not in ('生','克','比'):return
        key=source+'>'+target
        q='support' if r in ('生','比') else 'constraints'
        if key not in state[target][q]:state[target][q].append(key)
    for n,l in ns.items():
        if not n.startswith('L'):continue
        c='C'+n[1:];h='H'+n[1:]
        if c in ns:
            r=l['real_change']['return_relation'];a=state[c]
            if a['capacity']==CLEAR:push(c,n,r)
            elif r in ('生','克'):
                state[n]['reason'].append('真变回'+r+'受制或无根，保留反事实分支')
                state[n].setdefault('pending_edges',[]).append(c+'>'+n)
        if h in ns:
            r=ns[h]['flying_to_hidden'];x=state[h]
            if state[n]['capacity']==CLEAR and r=='克':
                push(n,h,'克')
                x['reason'].append('飞神有根且克伏，覆盖未解除')
            elif state[n]['capacity']==CLEAR and r=='生':push(n,h,'生')
            if state[n]['capacity']==BLOCK and x['support'] and not x['constraints'] and not ns[h]['void']:
                x['released']=True;x['reason'].append('飞神受制且伏有根，开放候选资格')
    for n in ns:
        c,r=classify(n);x=state[n];x['capacity']=c;x['reason']+=r
        if n[0]=='H' and x.get('released'):x['capacity']=CLEAR
        if x.get('pending_edges') and x['capacity']==CLEAR:x['capacity']=DISPUTED
    # Acyclic bounded pass: only independently established actors can affect other base lines.
    # Ordinary static lines cannot originate side actions. Reciprocal/multi-hop dependencies become unresolved.
    actors={n for n,l in ns.items() if n[0]=='L' and state[n]['capacity']==CLEAR and
            (l['moving'] or l['day_clash'] and not l['void'])}
    for n in actors:state[n]['active']=True
    side=[]
    for e in g['edges']:
        a,z=e['source'],e['target']
        if a not in actors or not z.startswith('L') or z==a:continue
        if e['relation'] not in ('生','克') and not any(v in e['detail'] for v in ('冲','六合')):continue
        side.append(dict(e,status='qualified'))
    # Competing qualified actors can clash/克 each other; suspend causal propagation instead of circular proof.
    attacked={e['target'] for e in side if e['target'] in actors and
              (e['relation']=='克' or '冲' in e['detail'] or '六合' in e['detail'])}
    for n in attacked:
        if state[n]['capacity']==CLEAR:state[n]['capacity']=DISPUTED
        state[n]['active']=False;state[n]['reason'].append('合资格动爻竞争/冲克，后续链待决')
    effective=[]
    for e in side:
        a,z=e['source'],e['target'];e=dict(e)
        if a in attacked or '六合' in e['detail']:
            e['status']='contested';state[z].setdefault('pending_edges',[]).append(e['id'])
        else:
            e['status']='qualified';push(a,z,e['relation'])
            if '冲' in e['detail'] and e['id'] not in state[z]['constraints']:state[z]['constraints'].append(e['id'])
        effective.append(e)
    for n,x in state.items():
        cap,why=classify(n)
        x['reason']+=why
        if n in attacked or x.get('pending_edges') and cap==CLEAR:cap=DISPUTED
        if n.startswith('H') and x.get('released') and cap==WAIT and not ns[n]['void']:cap=CLEAR
        x['capacity']=cap
        x['active']=n in actors and n not in attacked and cap==CLEAR
        x['roots']=list(dict.fromkeys(k.split('>')[0] for k in x['support']))
        x['reason']=list(dict.fromkeys(x['reason']))
    # Re-check after incoming effects: qualified must never originate at a now-contested actor.
    # Downgrade the edges and keep their effects only as pending evidence, bounded (no cycles).
    for _ in range(len(ns)):
        invalid=[e for e in effective if e['status']=='qualified' and not state[e['source']]['active']]
        if not invalid:break
        for e in invalid:
            e['status']='contested';x=state[e['target']]
            for k in ('support','constraints'):
                if e['id'] in x[k]:x[k].remove(e['id'])
            x.setdefault('pending_edges',[]).append(e['id'])
            x['capacity']=DISPUTED;x['active']=False
            x['reason'].append('来源后续受制，边降级为未决')
    # Link/chain records: only actual qualified edges, plus explicit disputed branches; no closed-cycle self proof.
    paths=[]
    for e,f in product(effective,repeat=2):
        if e['target']==f['source'] and len({e['source'],e['target'],f['target']})==3 and e['relation']=='生' and f['relation']=='生':
            paths.append({'nodes':[e['source'],e['target'],f['target']],'edges':[e['id'],f['id']],
                          'status':'qualified' if e['status']==f['status']=='qualified' and state[e['target']]['active'] else 'contested','rule':'R04'})
    # Triads: identity, eligibility and effect are separate; avoid counting members plus triad twice.
    triads=[]
    for zset in SANHE:
        groups=[[n for n,l in ns.items() if l['branch']==z] + [x for x,k in [('DAY',b['day'][1]),('MONTH',b['month'])] if k==z] for z in zset]
        combos=[]
        if all(groups):
            for m in product(*groups):
                dynamic_roots={n[1:] for n in m if n.startswith('L') and state[n]['active'] or n.startswith('C') and state[n]['capacity']==CLEAR and state.get('L'+n[1:],{}).get('active')}
                if len(dynamic_roots)>=2:
                    condition='eligible_for_review' if all(n in ('DAY','MONTH') or state[n]['capacity']==CLEAR for n in m) else 'contested'
                    combos.append({'members':list(m),'dynamic_roots':sorted(dynamic_roots),'condition':condition})
        triads.append({'branches':zset,'missing':[z for z,x in zip(zset,groups) if not x],'groups':groups,'eligible':combos,'formation':('eligible_for_review' if any(c['condition']=='eligible_for_review' for c in combos) else 'pending' if combos else 'not_established'),'effect':'not_automatically_transformed','rule':'R05'})
    change_facts=[]
    for n,l in ns.items():
        if n[0]!='L' or not l['real_change']:continue
        c=l['real_change'];change_facts.append({'source':n,'change':'C'+n[1:],'advance_retreat':c['advance_retreat'],
            'advance_retreat_effect':'pending_conditions' if state[n]['capacity']!=CLEAR or state['C'+n[1:]]['capacity']!=CLEAR else 'eligible_tendency',
            'original_element_at_changed_branch':stage(l['element'],c['branch']),
            'same_branch':c['branch']==l['branch'],'return_clash':CHONG[l['branch']]==c['branch'],'rule':'R05'})
    triggers={}
    for n,l in ns.items():
        x=state[n];ts=[]
        if l['void']:ts.extend(['出原旬','值该支','冲空须核援'])
        if l['month_break']:ts.extend(['换节气月','值该支','合破支'])
        if x['flags']['possible_bind']:ts.append('冲开合绊')
        if g['balance'][n]['mortuary_candidates']:ts.append('核墓源受冲与实际资格')
        triggers[n]={'status':x['capacity'],'conditions':ts,'rule':'R03/R05','event_confirmation':False}
    result={'profile':'classical-integrated-v2','policy_version':'r01-r06-executable-1','states':state,'effective_edges':effective,'chains':paths,'triads':triads,'change_facts':change_facts,'timing_conditions':triggers,
            'event':{'status':'needs_question','rule':'R01/R06'}}
    if topic is None:return result
    if topic not in TOPICS:raise ValueError('未知专题')
    if event_stage is not None and event_stage not in TOPICS[topic]['stages']:raise ValueError('阶段不属于该专题')
    cfg=candidates(b,topic,person,thing)
    if use is not None:
        roles(b,use)
        allowed=set(sum(cfg['candidates'].values(),[]))
        if use not in allowed:raise ValueError('用神不在该专题已确认候选内')
    event={'topic':topic,'person':person,'thing':thing,'stage':event_stage,'goal':goal,'candidates':cfg,'rule':'R01/R06','status':'undetermined','branches':[]}
    if not person or not event_stage or cfg['needs_explicit_thing']:
        event['status']='needs_clarification';result['event']=event;return result
    primary=[thing] if thing else TOPICS[topic]['primary']
    # Stage-specific evidence requirements; conservative engineering conventions, not exact ancient quotations.
    if topic=='career' and event_stage in ('书面录用','接受','到岗','稳定'):primary=list(dict.fromkeys(primary+['父母']))
    if topic=='money' and event_stage=='净收益':primary=list(dict.fromkeys(primary+['子孙','兄弟']))
    if topic=='debt' and event_stage in ('约定','支付','清偿'):primary=list(dict.fromkeys(primary+['父母']))
    if topic=='approval' and event_stage in ('决定','生效'):primary=list(dict.fromkeys(primary+['官鬼','父母']))
    # A distinct stage cannot be authorized by a fact from another role.
    stage_roles={
        ('study','录取'):['父母','官鬼'],('study','注册'):['父母','官鬼'],
        ('property','签约'):['父母','妻财'],('property','交割'):['父母','妻财'],
        ('project','签署'):['父母'],('project','验收'):['父母','子孙'],('project','回款'):['妻财','子孙'],
        ('debt','支付'):['妻财','父母'],('debt','清偿'):['妻财','父母'],
        ('approval','文书'):['父母','官鬼']}
    if (topic,event_stage) in stage_roles:primary=list(dict.fromkeys(primary+stage_roles[(topic,event_stage)]))
    if not primary:primary=[thing] if thing else []
    # Add required role if it was an explicit stage requirement rather than a default topic candidate.
    for k in primary:
        if k not in cfg['candidates']:cfg['candidates'][k]=candidates(b,topic,person,k)['candidates'][k]
    for k in primary:
        ids=cfg['candidates'].get(k,[])
        if use and use in ids:ids=[use]
        evidence=[{'id':n,'capacity':state[n]['capacity'],'support':state[n]['support'],'constraints':state[n]['constraints']} for n in ids if n in state]
        caps={e['capacity'] for e in evidence}
        if not caps:status='undetermined'
        elif caps=={CLEAR}:status='support'
        elif caps=={BLOCK}:status='obstruct'
        else:status='mixed_or_pending'
        event['branches'].append({'role':k,'evidence':evidence,'calendar_only':[n for n in ids if n in ('DAY','MONTH')],'status':status})
    # Don't infer a completed stage from one line. The person and each required role need an independently supported chain.
    p=cfg['person_id']
    person_ids=[p] if p else [n for n in cfg['candidates'].get(person,[]) if n in state]
    person_caps={state[n]['capacity'] for n in person_ids}
    person_state=next(iter(person_caps)) if len(person_caps)==1 else None
    event['person_candidates']=person_ids
    event['person_capacity']=person_state
    event['subject_ambiguous']=len(person_ids)!=1
    statuses={x['status'] for x in event['branches']}
    if topic in ('health','dispute','money'):event['status']='traditional_symbol_only'
    elif goal=='release':
        # Explicit harmful target only. Do not mechanically invert 'get' or infer resignation from a weak job.
        if thing and statuses=={'obstruct'} and person_state==CLEAR and not event['subject_ambiguous']:
            event['status']='traditional_relief_tendency'
        elif thing and statuses=={'support'} and person_state==BLOCK:
            event['status']='traditional_persistence_tendency'
        else:event['status']='undetermined_relief_target_or_chain'
    elif goal=='return':
        target_ids={x['id'] for branch in event['branches'] for x in branch['evidence']}
        return_paths=[e['id'] for e in effective if e['status']=='qualified' and e['source'] in target_ids and e['target'] in person_ids]
        retreat=[c['source'] for c in change_facts if c['source'] in target_ids and c['advance_retreat']=='退' and c['advance_retreat_effect']=='eligible_tendency']
        event['return_direction_candidates']={'links_to_subject':return_paths,'retreat':retreat}
        event['status']='traditional_return_tendency' if topic=='return' and statuses=={'support'} and not event['subject_ambiguous'] and (return_paths or retreat) else 'undetermined_return_chain'
    elif statuses=={'support'} and person_state==CLEAR and not event['subject_ambiguous']:event['status']='traditional_support_tendency'
    elif statuses=={'obstruct'}:event['status']='traditional_obstruction_tendency'
    elif statuses:event['status']='mixed_or_pending'
    if topic=='relocation' and event_stage in ('搬出','入住','长期'):
        event['status']='undetermined_residence_change'
    if b.get('calendar') and b['calendar'].get('near_jie_boundary'):
        event['pre_boundary_status']=event['status'];event['status']='undetermined_calendar_boundary'
    if b.get('calendar') and b['calendar'].get('near_solar_boundary'):
        event.setdefault('pre_boundary_status',event['status']);event['status']='undetermined_solar_boundary'
    event['rule']='R01/R06; stage role mapping is engineering guardrail'
    event['not_real_world_prediction']=True
    result['event']=event
    return result
