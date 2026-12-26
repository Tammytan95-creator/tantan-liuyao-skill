#!/usr/bin/env python3
"""Classical retrospective chart checks; deliberately no success-rate claim."""
import unittest
from chart import chart
from topics import candidates,TOPICS
from review import validate
# Independent transcriptions of original line marks (bottom-up), expected use positions and facts.
CASES=[
("A01","health",[8,6,8,8,8,8],"寅","己未","坤为地","地水师",6,[(4,"丑","void",True),(4,"丑","initial_action","冲空有援候选"),(6,"酉","relative","子孙")]),
("A02","return",[8,7,8,8,7,9],"丑","丁酉","风水涣","坎为水",5,[(6,"卯","initial_action","明动受日冲待复核"),(6,"卯","real_change.return_relation","生")]),
("A03","debt",[8,8,8,7,8,7],"未","丁卯","火地晋",None,4,[(3,"卯","relative","妻财"),(4,"酉","initial_action","暗动候选"),(1,"未","ying",True)]),
("A04","money",[9,6,9,8,7,6],"巳","丁巳","水火既济","风水涣",3,[(3,"亥","month_break",True),(3,"亥","real_change.relative","妻财"),(6,"子","void",True)]),
("A05","relationship",[8,7,7,7,8,6],"子","癸酉","雷风恒","火风鼎",3,[(6,"戌","void",True),(6,"戌","real_change.return_relation","生"),(6,"戌","relative","妻财")]),
("A06","study",[7,8,7,7,6,8],"亥","丙戌","雷火丰","泽火革",5,[(5,"申","real_change.advance_retreat","进"),(5,"申","relative","父母"),(5,"申","day_relation","生")]),
("A07","study",[8,7,7,7,9,6],"申","乙巳","泽风大过","火风鼎",4,[(4,"亥","initial_action","暗动候选"),(5,"酉","relative","官鬼"),(6,"未","relative","妻财")]),
("A08","return",[8,8,7,9,8,7],"酉","戊申","火山旅","艮为山",1,[(1,"辰","hidden.branch","卯"),(1,"辰","hidden.month_break",True)]),
("A09","return",[7,7,7,7,7,9],"辰","戊子","乾为天","泽天夬",6,[(6,"戌","month_break",True),(6,"戌","real_change.void",True),(6,"戌","real_change.advance_retreat","退")]),
("B01","health",[7,8,7,6,7,8],"辰","丙申","水火既济","泽火革",3,[(3,"亥","day_relation","生"),(3,"亥","month_relation","克"),(4,"申","real_change.branch","亥")]),
("B02","dispute",[8,7,6,7,9,8],"午","丁未","泽水困","雷风恒",1,[(5,"酉","day_relation","生"),(5,"酉","month_relation","克"),(5,"酉","real_change.advance_retreat","退")]),
("B03","health",[8,8,8,7,8,7],"午","戊辰","火地晋",None,4,[(4,"酉","day_relation","生"),(4,"酉","month_relation","克"),(4,"酉","day_relations",["六合"])]),
("B04","health",[8,7,7,7,9,6],"巳","乙未","泽风大过","火风鼎",4,[(4,"亥","month_break",True),(4,"亥","day_relation","克")]),
("B05","money",[6,8,7,8,8,9],"寅","辛酉","艮为山","地火明夷",6,[(6,"寅","month_state","旺"),(6,"寅","day_relation","克"),(6,"寅","real_change.return_relation","克")]),
("B06","money",[7,6,7,8,7,7],"卯","乙未","风火家人","风天小畜",2,[(2,"丑","initial_action","明动受日冲待复核"),(2,"丑","month_relation","克"),(2,"丑","real_change.return_relation","克")]),
("B07","dispute",[6,8,6,7,7,6],"卯","戊辰","泽地萃","天火同人",2,[(6,"未","month_relation","克"),(3,"卯","real_change.branch","亥"),(4,"亥","void",True)]),
("B08","return",[7,7,9,7,7,6],"巳","丁亥","泽天夬","天泽履",5,[(4,"亥","month_break",True),(4,"亥","day_relations",["同支","自刑象"]),(3,"辰","relative","兄弟")]),
("A10","career",[9,7,8,7,7,6],"亥","己丑","兑为泽","天水讼",6,[(1,"巳","month_break",True),(1,"巳","relative","官鬼"),(6,"未","void",True),(6,"未","real_change.advance_retreat","进")]),
("A11","relocation",[8,8,8,7,7,8],"子","丁酉","泽地萃",None,2,[(3,"卯","initial_action","暗动候选"),(1,"未","relative","父母"),(6,"未","relative","父母")])
]
def get(o,path):
    for p in path.split("."):o=o[p]
    return o
class Tests(unittest.TestCase):
    def test_classical_fixtures(self):
        for ident,topic,v,m,d,base,changed,shi,facts in CASES:
            with self.subTest(case=ident):
                b=chart(v,m,d)
                self.assertEqual(b["original"]["name"],base)
                self.assertEqual(b["changed"]["name"] if b["changed"] else None,changed)
                self.assertEqual(b["original"]["shi"],shi)
                for p,z,k,expected in facts:
                    line=b["lines"][p-1];self.assertEqual(line["branch"],z);self.assertEqual(get(line,k),expected)
                self.assertIn(topic,TOPICS)
    def test_all_topic_routes(self):
        b=chart([6,8,8,7,8,8],"子","壬戌")
        for tid,cfg in TOPICS.items():
            with self.subTest(topic=tid):
                t=candidates(b,tid,"世")
                self.assertEqual(t["person_id"],"L1")
                self.assertEqual(t["stages"],cfg["stages"])
                for ids in t["candidates"].values():
                    self.assertNotIn("C2",ids)
        self.assertIn("H1",candidates(b,"career","世")["candidates"]["父母"])
    def test_counterexamples(self):
        # Same gua, different day/month: A07 vs B04
        a=chart(*CASES[6][2:5]);b=chart(*CASES[12][2:5])
        self.assertEqual(a["original"],b["original"])
        self.assertEqual(a["lines"][3]["initial_action"],"暗动候选")
        self.assertTrue(b["lines"][3]["month_break"])
        self.assertEqual(b["lines"][3]["day_relation"],"克")
        from chart import JIN,TUI
        self.assertEqual(JIN["戌"],"丑");self.assertEqual(TUI["丑"],"戌")
    def test_review_guardrails(self):
        b=chart([6,8,8,7,8,8],"子","壬戌")
        a={"topic":"career","claims":[{"stage":"确切城市","kind":"supported","evidence":["HORSE"],"rule":"马","limit":"无"}]}
        e=validate(b,a)
        self.assertIn("stage outside topic",e);self.assertIn("auxiliary-only supported claim",e)
        self.assertIn("missing effective chain",e);self.assertIn("missing claim counterevidence",e)
        self.assertIn("missing effective chain",validate(b,{"topic":"career","claims":[{"kind":"candidate","stage":"到岗","evidence":["L5"],"rule":"R01","limit":"未定","counter":"官静"}]}))
        self.assertIn("stage outside topic",validate(b,{"topic":"career","claims":[{"kind":"candidate","stage":"迁居","evidence":["L5"],"rule":"R01","limit":"未定","chain":"未见宅证","counter":"官静"}]}))
if __name__=="__main__":unittest.main(verbosity=2)
