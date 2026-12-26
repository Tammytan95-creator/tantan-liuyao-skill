#!/usr/bin/env python3
import unittest,itertools,datetime as dt,copy
import chart as c
from review import validate
class Tests(unittest.TestCase):
    def test_all_4096_casts(self):
        for vals in itertools.product((6,7,8,9),repeat=6):
            b=c.chart(vals,"子","壬戌")
            self.assertEqual(len(b["lines"]),6)
            self.assertEqual(b["moving"],[i+1 for i,v in enumerate(vals) if v in (6,9)])
            self.assertEqual(bool(b["changed"]),bool(b["moving"]))
            self.assertEqual(sum(l["real_change"] is not None for l in b["lines"]),len(b["moving"]))
            self.assertEqual(sum(l["shi"] for l in b["lines"]),1)
            self.assertEqual(sum(l["ying"] for l in b["lines"]),1)
            self.assertEqual(len(b["pair_candidates"]),15)
    def test_60_void(self):
        for i,d in enumerate(c.CYCLE):
            others={x[1] for x in c.CYCLE[i//10*10:i//10*10+10]}
            self.assertEqual(set(c.xunkong(d)),set(c.BRANCHES)-others)
    def test_invalid(self):
        for args in [([8]*5,"子","壬戌"),([8]*6,"12","壬戌"),([8]*6,"子","甲丑"),([5]*6,"子","壬戌")]:
            with self.assertRaises(ValueError):c.chart(*args)
    def test_example(self):
        b=c.chart([6,8,8,7,8,8],"子","壬戌")
        self.assertEqual((b["original"]["name"],b["changed"]["name"]),("雷地豫","震为雷"))
        self.assertEqual((b["original"]["shi"],b["original"]["ying"]),(1,4))
        self.assertEqual([l["stem"]+l["branch"] for l in b["lines"]],["乙未","乙巳","乙卯","庚午","庚申","庚戌"])
        self.assertEqual([l["relative"] for l in b["lines"]],["妻财","子孙","兄弟","子孙","官鬼","妻财"])
        self.assertEqual(b["lines"][0]["hidden"]["branch"],"子")
        self.assertEqual(b["lines"][0]["hidden"]["flying_to_hidden"],"克")
        self.assertEqual(b["lines"][0]["hidden"]["day_relation"],"克")
        self.assertEqual(b["lines"][0]["real_change"]["original_to_change"],"克")
        self.assertEqual(b["lines"][0]["real_change"]["return_relation"],"无主动生克")
        self.assertEqual(b["day_horse"],"申")
        self.assertEqual(b["void"],["子","丑"])
        self.assertTrue(b["lines"][3]["month_break"])
        self.assertEqual(b["lines"][4]["month_state"],"休")
        self.assertEqual(b["lines"][4]["day_relation"],"生")
        self.assertTrue(b["lines"][1]["day_tomb_candidate"] and b["lines"][3]["day_tomb_candidate"])
        self.assertEqual(b["lines"][2]["day_relations"],["六合"])
        self.assertTrue(any(x["a"]==1 and x["b"]==4 and "六合" in x["branch_relations"] for x in b["pair_candidates"]))
    def test_timing(self):
        b=c.chart([6,8,8,7,8,8],"子","壬戌")
        t=c.timing(b,dt.date(2026,12,14),25)
        self.assertEqual(t[2]["day"],"甲子")
        self.assertEqual(set(t[2]["original_void_released"]),{"子","丑"})
        self.assertEqual(t[10]["day"],"壬申")
        self.assertEqual(t[14]["day"],"丙子")
        self.assertTrue(t[2]["first_release_of_original_xun"])
        later=c.timing(b,dt.date(2026,12,14),60)
        self.assertEqual(set(later[60]["original_void_released"]),{"子","丑"})
        self.assertEqual(set(later[60]["void"]),{"子","丑"})
        self.assertTrue(any(x["kind"]=="原日墓逢冲" for x in t[6]["matches"]))
        with self.assertRaises(ValueError):c.timing(b,dt.date(2026,12,15),3)
    def test_dark_and_void_separation(self):
        b=c.chart([8]*6,"子","壬戌")
        # 日冲旺/有援与无援分离，空不自动冲脱。
        seen=set()
        for d in c.CYCLE:
            for m in c.BRANCHES:
                b=c.chart([8]*6,m,d)
                for l in b["lines"]:
                    if l["day_clash"] and not l["void"]:
                        expected="暗动候选" if l["month_state"] in ("旺","相") or l["day_relation"] in ("生","比") else "日破候选"
                        self.assertEqual(l["initial_action"],expected);seen.add(expected)
        self.assertEqual(seen,{"暗动候选","日破候选"})
    def test_reviewer_rejects_bad(self):
        b=c.chart([6,8,8,7,8,8],"子","壬戌")
        self.assertTrue(validate(b,{"profile":"other","coverage":[],"claims":[{"kind":"supported","stage":"迁居","rule":"驿马","limit":"无","evidence":["HORSE"]}]}))
        self.assertIn("auxiliary-only supported claim",validate(b,{"profile":b["rule_profile"],"claims":[{"kind":"supported","stage":"迁居","rule":"驿马","limit":"无","evidence":["HORSE"]}]}))
        self.assertIn("invalid or repeated evidence",validate(b,{"claims":[{"kind":"candidate","stage":"书面文书","rule":"虚化","limit":"无","evidence":["C2"]}]}))
        self.assertIn("unverified timing date",validate(b,{"timing":[{"date":"2026-12-26","stage":"入职","trigger":"空","limit":"无"}]}))
if __name__=="__main__":unittest.main(verbosity=2)
