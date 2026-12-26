#!/usr/bin/env python3
"""Enumerate subject and thing candidates, not an automated verdict."""
import argparse,json
from pathlib import Path
TOPICS=json.loads((Path(__file__).resolve().parent.parent/"references/topics.json").read_text())
KIN={"父母","兄弟","官鬼","妻财","子孙"}
def candidates(b,topic,person=None,thing=None):
    cfg=TOPICS[topic]
    if person not in ({None,"世","应"}|KIN):raise ValueError("person must be 世/应 or 六亲")
    if thing is not None and thing not in KIN:raise ValueError("thing must be 六亲")
    kinds=list(dict.fromkeys(([thing] if thing else cfg["primary"])+cfg["support"]+([person] if person in KIN else [])))
    out={k:[] for k in kinds}
    for l in b["lines"]:
        for prefix,x in (("L",l),("C",l.get("real_change")),("H",l.get("hidden"))):
            if x and x["relative"] in out:out[x["relative"]].append(prefix+str(l["pos"]))
    for prefix,branch in (("DAY",b["day"][1]),("MONTH",b["month"])):
        from chart import kin,GUA_WX,ELEMENT
        k=kin(GUA_WX[b["original"]["palace"]],ELEMENT[branch])
        if k in out:out[k].append(prefix)
    return {"topic":topic,"stages":cfg["stages"],"person":person,"person_id":next(("L"+str(l["pos"]) for l in b["lines"] if l.get("shi" if person=="世" else "ying")),None) if person in ("世","应") else None,"candidates":out,"needs_explicit_person":person is None,"needs_explicit_thing":not cfg["primary"] and not thing,"note":"候选非等权；须按题意确定主用，日月、真变、伏分别核资格。"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--chart",required=True);p.add_argument("--topic",choices=TOPICS,required=True);p.add_argument("--person");p.add_argument("--thing");a=p.parse_args()
    print(json.dumps(candidates(json.loads(Path(a.chart).read_text()),a.topic,a.person,a.thing),ensure_ascii=False,indent=2))
