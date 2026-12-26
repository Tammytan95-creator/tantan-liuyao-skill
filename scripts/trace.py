"""Deterministic evidence graph. Facts and eligibility are not event verdicts."""
from chart import relation,SHENG,KE,stage,ELEMENT
from cast import canonical_hash
VERSION='mvp-1.2'
def graph(b):
    nodes={'DAY':{'element':ELEMENT[b['day'][1]],'branch':b['day'][1]},'MONTH':{'element':ELEMENT[b['month']],'branch':b['month']}}
    for l in b['lines']:
        n='L'+str(l['pos']);nodes[n]=l
        for p,k in [('C','real_change'),('H','hidden')]:
            if l[k]:nodes[p+str(l['pos'])]=l[k]
    edges=[]
    def add(a,z,rule,qualification,detail=None):
        x,y=nodes[a],nodes[z]
        edges.append({'id':a+'>'+z,'source':a,'target':z,'rule':rule,'relation':relation(x['element'],y['element']),'qualification':qualification,'detail':detail})
    # Calendar action and raw support/constraint, not proof of final efficacy.
    for n,l in nodes.items():
        if n in ('DAY','MONTH'):continue
        for a in ('DAY','MONTH'):
            add(a,n,'R02','calendar_relation',l['day_relations'] if a=='DAY' else l['month_relations'])
    for p in b['pair_candidates']:
        for a,z in [(p['a'],p['b']),(p['b'],p['a'])]:
            l=b['lines'][a-1]
            q='candidate' if l['moving'] or l['initial_action'] in ('暗动候选','冲空有援候选') else 'no_general_active_right'
            add('L'+str(a),'L'+str(z),'R04',q,p['branch_relations'])
    for l in b['lines']:
        i=str(l['pos']);n='L'+i
        if l['real_change']:
            add('C'+i,n,'R04','candidate',l['real_change']['return_branch_relations'])
        if l['hidden']:
            add(n,'H'+i,'R04','candidate')
            add('H'+i,n,'R04','candidate')
    summaries={}
    for n,l in nodes.items():
        if n in ('DAY','MONTH'):continue
        pos=[];neg=[]
        for a,k in [('MONTH','month_relation'),('DAY','day_relation')]:
            r=l[k]
            if r in ('生','比'):pos.append(a+'>'+n)
            elif r=='克':neg.append(a+'>'+n)
        if l['month_break'] and 'MONTH>'+n not in neg:neg.append('MONTH>'+n)
        if n.startswith('L') and l['real_change']:
            e=l['real_change']['return_relation']
            if e=='生':pos.append('C'+n[1:]+ '>'+n)
            if e=='克':neg.append('C'+n[1:]+ '>'+n)
        summaries[n]={'rule':'R02','support_edges':pos,'constraint_edges':neg,
          'balance':'conflicting' if pos and neg else 'support_present' if pos else 'constraint_present' if neg else 'unresolved',
          'void':l['void'],'month_break':l['month_break'],'day_clash':l['day_clash'],
          'actual_capacity':'unresolved',
          'mortuary_candidates':[{'source':a,'branch':x['branch'],'status':'candidate'} for a,x in nodes.items() if a!=n and (a in ('DAY','MONTH') or a.startswith('L') and x['moving'] or a=='C'+n[1:] and n.startswith('L')) and stage(l['element'],x['branch'])=='墓']}
    return {'version':VERSION,'nodes':list(nodes),'edges':edges,'balance':summaries,'event_verdict':'unresolved'}
def roles(b,use):
    nodes={p+str(l['pos']):x for l in b['lines'] for p,x in [('L',l),('C',l['real_change']),('H',l['hidden'])] if x}
    nodes.update(DAY={'element':ELEMENT[b['day'][1]]},MONTH={'element':ELEMENT[b['month']]})
    if use not in nodes:raise ValueError('用神必须是实际存在的证据ID')
    u=nodes[use]['element']; parent=next(x for x,y in SHENG.items() if y==u); enemy=next(x for x,y in KE.items() if y==u)
    foe=next(x for x,y in KE.items() if y==parent)
    return {'selected':use,'element':u,'roles':{n:'用神' if n==use else '同类候选' if x['element']==u else '元神' if x['element']==parent else '忌神' if x['element']==enemy else '仇神' if x['element']==foe else '其他' for n,x in nodes.items()},'rule':'R01','qualification':'role_only'}
