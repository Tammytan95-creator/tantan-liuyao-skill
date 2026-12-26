#!/usr/bin/env python3
"""Local, deterministic chart facts. No network, no prediction."""
import argparse, datetime as dt, itertools, json

STEMS="甲乙丙丁戊己庚辛壬癸"; BRANCHES="子丑寅卯辰巳午未申酉戌亥"
CYCLE=[STEMS[i%10]+BRANCHES[i%12] for i in range(60)]
ELEMENT=dict(zip(BRANCHES,"水土木木土火火土金金土水"))
W="木火土金水"
SHENG={v:W[(i+1)%5] for i,v in enumerate(W)}
KE={v:W[(i+2)%5] for i,v in enumerate(W)}
BITS=dict(zip("乾兑离震巽坎艮坤",[(1,1,1),(1,1,0),(1,0,1),(1,0,0),(0,1,1),(0,1,0),(0,0,1),(0,0,0)]))
GUA_WX=dict(zip(BITS,"金金火木木水土土"))
NAGAN=dict(zip(BITS,["甲壬","丁丁","己己","庚庚","辛辛","戊戊","丙丙","乙癸"]))
NAZHI=dict(zip(BITS,["子寅辰午申戌","巳卯丑亥酉未","卯丑亥酉未巳","子寅辰午申戌","丑亥酉未巳卯","寅辰午申戌子","辰午申戌子寅","未巳卯丑亥酉"]))
NAMES=["乾为天 天风姤 天山遁 天地否 风地观 山地剥 火地晋 火天大有","兑为泽 泽水困 泽地萃 泽山咸 水山蹇 地山谦 雷山小过 雷泽归妹","离为火 火山旅 火风鼎 火水未济 山水蒙 风水涣 天水讼 天火同人","震为雷 雷地豫 雷水解 雷风恒 地风升 水风井 泽风大过 泽雷随","巽为风 风天小畜 风火家人 风雷益 天雷无妄 火雷噬嗑 山雷颐 山风蛊","坎为水 水泽节 水雷屯 水火既济 泽火革 雷火丰 地火明夷 地水师","艮为山 山火贲 山天大畜 山泽损 火泽睽 天泽履 风泽中孚 风山渐","坤为地 地雷复 地泽临 地天泰 雷天大壮 泽天夬 水天需 水地比"]
SHI=(6,1,2,3,4,5,4,3)
MASKS=((),(0,),(0,1),(0,1,2),(0,1,2,3),(0,1,2,3,4),(0,1,2,4),(4,))
GUA={}
for p, names in zip(BITS,NAMES):
    for j,name in enumerate(names.split()):
        bits=tuple(v^(i in MASKS[j]) for i,v in enumerate(BITS[p]*2))
        assert bits not in GUA
        GUA[bits]={"name":name,"palace":p,"shi":SHI[j],"ying":(SHI[j]+2)%6+1,"type":("本宫","一世","二世","三世","四世","五世","游魂","归魂")[j]}
REVERSE={v:k for k,v in BITS.items()}
CHONG=dict(zip(BRANCHES,BRANCHES[6:]+BRANCHES[:6]))
HE=dict(zip(BRANCHES,"丑子亥戌酉申未午巳辰卯寅"))
HAI=dict(zip(BRANCHES,"未午巳辰卯寅丑子亥戌酉申"))
STAGES="长生 沐浴 冠带 临官 帝旺 衰 病 死 墓 绝 胎 养".split()
START={"木":"亥","火":"寅","金":"巳","水":"申"}
JIN=dict(zip("寅巳申亥丑辰未戌","卯午酉子辰未戌丑"))
TUI={v:k for k,v in JIN.items()}
SANHE=("申子辰","亥卯未","寅午戌","巳酉丑")
GODS="青龙 朱雀 勾陈 螣蛇 白虎 玄武".split()
MARS=[("寅午戌","申"),("申子辰","寅"),("巳酉丑","亥"),("亥卯未","巳")]
def relation(a,b):
    if a==b:return "比"
    if SHENG[a]==b:return "生"
    if KE[a]==b:return "克"
    return "无主动生克"
def kin(p,v):
    return "兄弟" if p==v else "父母" if SHENG[v]==p else "子孙" if SHENG[p]==v else "官鬼" if KE[v]==p else "妻财"
def month_state(v,m):
    return "旺" if v==m else "相" if SHENG[m]==v else "休" if SHENG[v]==m else "囚" if KE[v]==m else "死"
def xunkong(day):
    from common_calendar import xun
    return xun(day)["void"]

def stage(e,b):
    return STAGES[(BRANCHES.index(b)-BRANCHES.index(START[e]))%12] if e in START else None
def branch_rels(a,b):
    out=[]
    if CHONG[a]==b:out.append("冲")
    if HE[a]==b:out.append("六合")
    if HAI[a]==b:out.append("害候选")
    if a==b:out.append("同支")
    if any(a!=b and a in g and b in g for g in ("寅巳申","丑戌未","子卯")):out.append("刑候选")
    if a==b and a in "辰午酉亥":out.append("自刑象")
    return out
def raw_lines(bits,home):
    low,up=REVERSE[bits[:3]],REVERSE[bits[3:]]
    out=[]
    for i in range(6):
        trig=low if i<3 else up; stem=NAGAN[trig][int(i>=3)]
        b=NAZHI[trig][i]; e=ELEMENT[b]
        out.append({"pos":i+1,"stem":stem,"branch":b,"element":e,"relative":kin(GUA_WX[home],e),"yang":bool(bits[i])})
    return out
from common_calendar import calendar_day

def annotate(line,month,day,void):
    b,e=line["branch"],line["element"]; d=day[1]
    return dict(line,month_state=month_state(e,ELEMENT[month]),month_relation=relation(ELEMENT[month],e),day_relation=relation(ELEMENT[d],e),
        month_relations=branch_rels(month,b),day_relations=branch_rels(d,b),
        month_break=CHONG[month]==b,void=b in void,day_stage=stage(e,d),
        day_tomb_candidate=stage(e,d)=="墓",
        day_clash=CHONG[d]==b)
def chart(values,month,day):
    if not isinstance(values,(list,tuple)) or len(values)!=6 or any(type(x)!=int or x not in (6,7,8,9) for x in values):raise ValueError("六个爻值 6/7/8/9，初爻至上爻")
    if not isinstance(month,str) or month not in BRANCHES or len(month)!=1:raise ValueError("须给定已核实的节气月支")
    void=xunkong(day); bits=tuple(x%2 for x in values); moves=[i+1 for i,x in enumerate(values) if x in (6,9)]
    changed_bits=tuple(v^(i+1 in moves) for i,v in enumerate(bits)); base=GUA[bits]; changed=GUA[changed_bits] if moves else None
    lines=raw_lines(bits,base["palace"]); transformed=raw_lines(changed_bits,base["palace"]) if moves else []
    home=raw_lines(BITS[base["palace"]]*2,base["palace"]); visible={l["relative"] for l in lines}
    gods_start={"甲":0,"乙":0,"丙":1,"丁":1,"戊":2,"己":3,"庚":4,"辛":4,"壬":5,"癸":5}[day[0]]
    for i,a in enumerate(lines):
        l=annotate(a,month,day,void); l.update(value=values[i],moving=i+1 in moves,shi=i+1==base["shi"],ying=i+1==base["ying"],six_god=GODS[(gods_start+i)%6])
        l["real_change"]=annotate(transformed[i],month,day,void) if l["moving"] else None
        l["virtual_change"]=transformed[i] if moves and not l["moving"] else None
        h=home[i]; l["hidden"]=annotate(h,month,day,void) if h["relative"] not in visible else None
        if l["hidden"]:
            h=l["hidden"]; h["flying_to_hidden"]=relation(l["element"],h["element"])
        c=l["real_change"]
        # Classical-first candidate labels, not final judgments. Monthly/solar-day
        # facts are kept separate; active rescue can alter a weak candidate.
        supported=l["month_state"] in ("旺","相") or l["day_relation"] in ("生","比")
        if l["day_clash"]:
            if l["moving"]: action="明动受日冲待复核"
            elif supported: action="冲空有援候选" if l["void"] else "暗动候选"
            else: action="冲空弱待复核" if l["void"] else "日破候选"
        elif l["moving"]: action="明动待复核"
        elif l["void"]: action="静空待复核"
        else: action="静无一般主动权"
        l["initial_action"]=action
        if c:
            c["return_relation"]=relation(c["element"],l["element"]); c["original_to_change"]=relation(l["element"],c["element"]); c["return_branch_relations"]=branch_rels(c["branch"],l["branch"])
            c["advance_retreat"]="进" if JIN.get(l["branch"])==c["branch"] else "退" if TUI.get(l["branch"])==c["branch"] else None
            if c["day_clash"]:c["action_note"]="真实变受日冲；复核根气与后续条件，不能直接作废"
        lines[i]=l
    pairs=[]
    for a,b in itertools.combinations(lines,2):
        pairs.append({"a":a["pos"],"b":b["pos"],"branch_relations":branch_rels(a["branch"],b["branch"]),"a_to_b":relation(a["element"],b["element"]),"b_to_a":relation(b["element"],a["element"])})
    def pattern(ls):
        return "六合" if all(HE[ls[i]["branch"]]==ls[i+3]["branch"] for i in range(3)) else "六冲" if all(CHONG[ls[i]["branch"]]==ls[i+3]["branch"] for i in range(3)) else "其他"
    return {"rule_profile":"classical-integrated-v2","month":month,"day":day,"void":void,"day_horse":next(m for g,m in MARS if day[1] in g),"original":dict(base,pattern=pattern(lines)),"changed":dict(changed,pattern=pattern(transformed)) if changed else None,"moving":moves,"lines":lines,"pair_candidates":pairs,"sanhe_candidates":[{"branches":g,"positions":[l["pos"] for l in lines if l["branch"] in g]} for g in SANHE],"note":"关系/墓/刑/合均为候选事实；作用资格须按主规则逐项裁决；静位虚化不得参与。"}
def timing(b,date,days):
    if not 0<=days<=366:raise ValueError("时间窗0–366日")
    if calendar_day(date)!=b["day"]:raise ValueError("日期与日柱不一致；核对当地日期、日界 convention")
    out=[]
    first_new_xun=10-(CYCLE.index(b["day"])%10)
    for i in range(days+1):
        d=date+dt.timedelta(days=i); g=calendar_day(d); v=xunkong(g); z=g[1]; matches=[]
        for line in b["lines"]:
            for kind,l in (("本",line),("变",line["real_change"]),("伏",line["hidden"])):
                if not l:continue
                branch=l["branch"]; reasons=[]
                if branch==z:reasons.append(kind+"支值")
                if CHONG[branch]==z:reasons.append(kind+"支逢冲")
                if HE[branch]==z:reasons.append(kind+"支逢合")
                if l.get("day_tomb_candidate") and CHONG[b["day"][1]]==z:reasons.append("原日墓逢冲")
                if l.get("month_break") and (branch==z or HE[branch]==z):reasons.append("月破爻值合候选")
                for reason in reasons:
                    matches.append({"pos":l["pos"],"line_kind":kind,"kind":reason})
        out.append({"date":str(d),"day":g,"void":v,
            "original_void_released":list(b["void"]) if i>=first_new_xun else [],
            "first_release_of_original_xun":i==first_new_xun,"matches":matches,
            "note":"流日只生成候选触发；当日旬空不覆盖固定原局空亡/暗动/裁决。"})
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--yao",required=True);p.add_argument("--month",required=True);p.add_argument("--day",required=True);p.add_argument("--date");p.add_argument("--days",type=int,default=0);a=p.parse_args()
    b=chart([int(x.strip()) for x in a.yao.split(",")],a.month,a.day)
    if a.date:b["calendar_candidates"]=timing(b,dt.date.fromisoformat(a.date),a.days)
    print(json.dumps(b,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
