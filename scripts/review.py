#!/usr/bin/env python3
import argparse,json
from topics import TOPICS
CHECKS=("original_context_only","real_vs_virtual","hidden_reviewed","day_month_balance","counterevidence","deduplicated","competing_interpretations","timing_checked","stage_separated")
def _validate(chart, a):
    errs=[]
    def filled(v):return isinstance(v,str) and bool(v.strip())
    if a.get("profile")!=chart.get("rule_profile"):errs.append("profile mismatch")
    topic=a.get("topic")
    if topic not in TOPICS:errs.append("unknown topic")
    if not filled(a.get("question")) or not filled(a.get("person")) or not filled(a.get("thing")):errs.append("missing question/person/thing")
    cov=a.get("coverage",[])
    if len(cov)!=6 or {x.get("pos") for x in cov}!=set(range(1,7)):errs.append("six-line coverage")
    for l in cov:
        if not all(filled(l.get(k)) for k in ("status","role","disposition")):errs.append("missing coverage detail")
    for k in CHECKS:
        if a.get("checks",{}).get(k) is not True:errs.append("unchecked "+k)
    for k in ("positive","negative"):
        if not a.get(k) or not all(filled(x) for x in a[k]):errs.append("missing "+k)
    ids={"DAY","MONTH","PATTERN","HORSE"}|{"L"+str(l["pos"]) for l in chart["lines"]}|{"C"+str(l["pos"]) for l in chart["lines"] if l["real_change"]}|{"H"+str(l["pos"]) for l in chart["lines"] if l["hidden"]}
    if not a.get("claims"):errs.append("missing claims")
    for c in a.get("claims",[]):
        if c.get("kind") not in ("supported","candidate","undetermined"):errs.append("bad claim kind")
        es=c.get("evidence",[])
        if not es or len(es)!=len(set(es)) or not set(es)<=ids:errs.append("invalid or repeated evidence")
        if not all(filled(c.get(k)) for k in ("stage","rule","limit")):errs.append("missing claim context")
        if c.get("kind")=="supported" and not any(e[0] in "LCH" and len(e)==2 for e in es):errs.append("auxiliary-only supported claim")
        if topic in TOPICS and c.get("stage") not in TOPICS[topic]["stages"]:errs.append("stage outside topic")
        if c.get("rule") not in {"R01","R02","R03","R04","R05","R06"}:errs.append("unknown rule ID")
        if not filled(c.get("chain")):errs.append("missing effective chain")
        if not filled(c.get("counter")):errs.append("missing claim counterevidence")
    dates={x["date"]:x for x in chart.get("calendar_candidates",[])}
    for t in a.get("timing",[]):
        if t.get("date") not in dates:errs.append("unverified timing date")
        if not all(filled(t.get(k)) for k in ("stage","trigger","limit")):errs.append("missing timing context")
        if topic in TOPICS and t.get("stage") not in TOPICS[topic]["stages"]:errs.append("timing stage outside topic")
        if not any(c.get("stage")==t.get("stage") and c.get("kind") in ("supported","candidate") for c in a.get("claims",[])):errs.append("timing without stage chain")
        if t.get("date") in dates:
            d=dates[t["date"]]
            match=t.get("match")
            if match not in d["matches"] and not (match=="原旬空解除" and d["first_release_of_original_xun"]):errs.append("timing trigger mismatch")
    return errs
def validate(chart,a):
    # Keep the legacy structural checks, reject malformed JSON instead of crashing.
    if not isinstance(chart,dict) or not isinstance(a,dict):return ["invalid object schema"]
    try:
        errs=_validate(chart,a)
        if chart.get("calculation_version"):
            from trace import graph
            from cast import canonical_hash, normalize
            from chart import chart as build_chart
            from oracle import verify
            raw=chart["cast"]
            if raw["cast_hash"]!=canonical_hash({k:v for k,v in raw.items() if k!="cast_hash"}):errs.append("cast hash mismatch")
            if raw["throws"] is not None and normalize(raw["throws"])!=raw["values"]:errs.append("coin/value mismatch")
            frozen=canonical_hash({"cast":raw,"month":chart["month"],"day":chart["day"],"version":chart["calculation_version"],"profile":chart["rule_profile"]})
            if frozen!=chart.get("chart_hash"):errs.append("chart fingerprint mismatch")
            fresh=build_chart(raw["values"],chart["month"],chart["day"])
            if any(chart.get(k)!=v for k,v in fresh.items()):errs.append("chart facts mismatch")
            if verify(chart,raw["values"]):errs.append("independent chart mismatch")
            if raw.get("time"):
                from calendar_engine import resolve,flow_months
                tm=raw["time"]
                cal=resolve(tm["at"],tm["timezone"],tm["day_boundary"],tm.get("time_basis","civil"),tm.get("longitude"))
                if chart.get("calendar")!=cal or cal["month_branch"]!=chart["month"] or cal["day_pillar"]!=chart["day"]:errs.append("calendar mismatch")
                if "calendar_candidates" in chart:
                    from calendar_engine import flow_days
                    from datetime import date
                    n=len(chart["calendar_candidates"])-1
                    if chart["calendar_candidates"]!=flow_days(fresh,cal,n):errs.append("calendar timing mismatch")
                    if chart.get("flow_months")!=flow_months(tm["at"],tm["timezone"],tm["day_boundary"],n):errs.append("flow months mismatch")
            if chart.get("calculation_version")in ("mvp-1.1","mvp-1.2") and "adjudication" not in chart:errs.append("missing adjudication")
            if "adjudication" in chart:
                from adjudicate import adjudicate
                ev=chart["adjudication"]["event"]
                use=chart.get("use_roles",{}).get("selected")
                calculated=adjudicate(chart,ev.get("topic"),ev.get("person"),ev.get("thing"),ev.get("stage"),ev.get("goal","get"),use)
                if chart["adjudication"]!=calculated:errs.append("adjudication mismatch")
                if ev.get("topic") and a.get("topic")!=ev["topic"]:errs.append("adjudication topic mismatch")
                if ev.get("stage") and any(c.get("stage")!=ev["stage"] for c in a.get("claims",[])):errs.append("adjudication stage mismatch")
            if a.get("chart_hash")!=chart.get("chart_hash"):errs.append("chart hash mismatch")
            expected=graph(chart)
            if chart.get("rule_trace")!=expected:errs.append("rule trace mismatch")
            traces={x["id"]:x for x in expected["edges"]}
            for c in a.get("claims",[]):
                refs=c.get("trace_ids",[])
                if not isinstance(refs,list) or not refs or len(refs)!=len(set(refs)) or not set(refs)<=traces.keys():
                    errs.append("invalid or missing trace IDs")
                    continue
                es=set(c["evidence"])
                selected=[traces[x] for x in refs]
                if any(e["source"] not in es or e["target"] not in es for e in selected):errs.append("trace/evidence mismatch")
                if c["rule"] not in {e["rule"] for e in selected} and c["rule"] not in {"R01","R03","R05","R06"}:
                    errs.append("trace/rule mismatch")
                if c["kind"]=="supported":
                    # Traditional rule tendency is not factual event authorization.
                    errs.append("event verdict not machine-authorized; use candidate or undetermined")
                claims_edges=c.get("edge_assertions",[])
                wanted=[{"id":e["id"],"relation":e["relation"],"qualification":e["qualification"]} for e in selected]
                if claims_edges!=wanted:errs.append("edge assertion mismatch")
        return errs
    except (AttributeError,TypeError,KeyError,ValueError,IndexError):
        return ["invalid object schema"]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--chart",required=True);p.add_argument("--analysis",required=True);args=p.parse_args()
    with open(args.chart,encoding="utf8") as f:b=json.load(f)
    with open(args.analysis,encoding="utf8") as f:a=json.load(f)
    errors=validate(b,a)
    print(json.dumps({"passed":not errors,"errors":errors,"scope":"schema, rule IDs and trace checks when MVP chart supplied; not proof of interpretation or prediction"},ensure_ascii=False));raise SystemExit(bool(errors))
