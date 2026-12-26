"""Independent table-based cross-check of core chart facts, MIT data in fixtures."""
import json
from pathlib import Path
T=json.loads((Path(__file__).parent/'fixtures/johnson_tables.json').read_text())
BY_BITS={tuple(v['yao']):k for k,v in T['BAGUA'].items()}
HEX={(lo,up):(name,pal,wx,shi) for name,_,up,lo,pal,wx,shi in T['_HEX']}
S='甲乙丙丁戊己庚辛壬癸'; B='子丑寅卯辰巳午未申酉戌亥'
def lookup(bits):
    return HEX[(BY_BITS[tuple(bits[:3])],BY_BITS[tuple(bits[3:])])]
def relative(p,e):
    if p==e:return '兄弟'
    if T['WUXING_SHENG'][e]==p:return '父母'
    if T['WUXING_SHENG'][p]==e:return '子孙'
    if T['WUXING_KE'][e]==p:return '官鬼'
    return '妻财'
def raw(bits,wx):
    lo,up=BY_BITS[tuple(bits[:3])],BY_BITS[tuple(bits[3:])]
    return [(T['BAGUA_NAGAN'][lo if i<3 else up][i//3],
             T['BAGUA_NAZHI'][lo if i<3 else up][i]) for i in range(6)]
def verify(chart,values):
    errors=[]
    def eq(label,actual,want):
        if actual!=want: errors.append({'field':label,'actual':actual,'expected':want})
    bits=[int(v in (7,9)) for v in values]
    moves=[i+1 for i,v in enumerate(values) if v in (6,9)]
    end=[1-x if i+1 in moves else x for i,x in enumerate(bits)]
    name,pal,wx,shi=lookup(bits)
    for k,w in [('name',name),('palace',pal),('shi',shi),('ying',shi+3 if shi<=3 else shi-3)]:eq('original.'+k,chart['original'][k],w)
    eq('moving',chart['moving'],moves)
    if moves:
        n,p,_,s=lookup(end)
        for k,w in [('name',n),('palace',p),('shi',s),('ying',s+3 if s<=3 else s-3)]:eq('changed.'+k,chart['changed'][k],w)
    else:eq('changed',chart['changed'],None)
    # Determine xun from both stem/branch, independently of primary cycle-index method.
    day=chart['day']; start=(B.index(day[1])-S.index(day[0]))%12
    eq('void',chart['void'],[B[(start+10)%12],B[(start+11)%12]])
    gs=T['LIUSHEN_ORDER']; g0=gs.index(T['LIUSHEN_START'][day[0]])
    base=raw(bits,wx); change=raw(end,wx); home=raw(T['BAGUA'][pal]['yao']*2,wx)
    visible={relative(wx,T['DIZHI_WUXING'][z]) for _,z in base}
    def relation(a,z):
        return '比' if a==z else '生' if T['WUXING_SHENG'][a]==z else '克' if T['WUXING_KE'][a]==z else '无主动生克'
    states={'木':'旺相死囚休','火':'休旺相死囚','土':'囚休旺相死','金':'死囚休旺相','水':'相死囚休旺'}
    def check_state(label,obj,branch):
        if not obj:return
        me=T['DIZHI_WUXING'][chart['month']]; de=T['DIZHI_WUXING'][day[1]];e=T['DIZHI_WUXING'][branch]
        for k,w in [('month_state',states[me]['木火土金水'.index(e)]),('month_relation',relation(me,e)),
                    ('day_relation',relation(de,e)),('month_break',T['CHONG'][chart['month']]==branch),
                    ('day_clash',T['CHONG'][day[1]]==branch),('void',branch in [B[(start+10)%12],B[(start+11)%12]])]:
            eq(label+'.'+k,obj[k],w)
    def check(label,obj,sz):
        s,z=sz; e=T['DIZHI_WUXING'][z]
        for k,w in [('stem',s),('branch',z),('element',e),('relative',relative(wx,e))]:eq(label+'.'+k,obj[k] if obj else None,w)
    for i,l in enumerate(chart['lines']):
        label='L'+str(i+1)
        check(label,l,base[i]);check_state(label,l,base[i][1]);eq(label+'.yang',l['yang'],bool(bits[i]));eq(label+'.six_god',l['six_god'],gs[(g0+i)%6])
        eq(label+'.shi',l['shi'],i+1==shi);eq(label+'.ying',l['ying'],i+1==(shi+3 if shi<=3 else shi-3))
        eq(label+'.moving',l['moving'],i+1 in moves)
        for field,eligible in [('real_change',i+1 in moves),('virtual_change',bool(moves) and i+1 not in moves)]:
            if eligible:
                check(label+'.'+field,l[field],change[i])
                if field=='real_change':check_state(label+'.'+field,l[field],change[i][1])
            else:eq(label+'.'+field,l[field],None)
        if relative(wx,T['DIZHI_WUXING'][home[i][1]]) not in visible:
            check(label+'.hidden',l['hidden'],home[i]);check_state(label+'.hidden',l['hidden'],home[i][1])
        else:eq(label+'.hidden',l['hidden'],None)
    return errors
