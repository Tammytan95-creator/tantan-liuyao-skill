"""Independent HKO terms, calendar boundaries and rule qualification regressions."""
import unittest,json,itertools
from datetime import datetime,timedelta,timezone
from pathlib import Path
from calendar_engine import resolve,flow_months
from chart import chart
from mvp import run
from adjudicate import adjudicate,CLEAR,DISPUTED,BLOCK,WAIT
from trace import graph
class Engines(unittest.TestCase):
    def test_hko_12_jie(self):
        f=json.loads((Path(__file__).parent/'fixtures/hko_2026_jie.json').read_text())
        for name,t,branch in f['terms']:
            with self.subTest(name=name):
                hko=datetime.fromisoformat(t)
                before=resolve((hko-timedelta(minutes=3)).isoformat(),'Asia/Shanghai','midnight')
                after=resolve((hko+timedelta(minutes=3)).isoformat(),'Asia/Shanghai','midnight')
                self.assertNotEqual(before['month_branch'],branch)
                self.assertEqual(after['month_branch'],branch)
                self.assertEqual(after['prev_jie']['name'],name)
                delta=abs((datetime.fromisoformat(after['prev_jie']['utc8'])-hko).total_seconds())
                self.assertLessEqual(delta,120)
                actual=datetime.fromisoformat(after['prev_jie']['utc8'])
                for seconds,want in [(-1,before['month_branch']),(0,branch),(1,branch)]:
                    x=resolve((actual+timedelta(seconds=seconds)).isoformat(),'Asia/Shanghai','midnight')
                    self.assertEqual(x['month_branch'],want);self.assertTrue(x['near_jie_boundary'])
    def test_cross_zone_same_instant(self):
        a=resolve('2026-12-07T10:52:32+08:00','Asia/Shanghai','midnight')
        b=resolve('2026-12-06T18:52:32-08:00','America/Los_Angeles','midnight')
        self.assertEqual(a['month_pillar'],b['month_pillar']);self.assertEqual(a['prev_jie'],b['prev_jie'])
        self.assertNotEqual(a['day_pillar'],b['day_pillar'])
    def test_day_boundary_and_four_pillars(self):
        a=resolve('2026-12-14T23:30:00+08:00','Asia/Shanghai','midnight')
        b=resolve('2026-12-14T23:30:00+08:00','Asia/Shanghai','zi23')
        self.assertEqual([a['year_pillar'],a['month_pillar'],a['day_pillar'],a['hour_pillar']],['丙午','庚子','壬戌','庚子'])
        self.assertEqual(b['day_pillar'],'癸亥');self.assertEqual(b['hour_pillar'],'壬子')
    def test_200_year_sample(self):
        for year in range(1901,2101):
            x=resolve(f'{year}-06-15T12:00:00+08:00','Asia/Shanghai' if year>=1992 else 'Etc/GMT-8','midnight')
            self.assertEqual(x['month_branch'],'午')
    def test_auto_and_conflict(self):
        kwargs=dict(values=[9,9,7,7,7,7],at='2026-12-14T21:42:00+08:00',zone='Asia/Shanghai',boundary='midnight')
        b=run('values',**kwargs,days=90)
        self.assertEqual(b['day'],'壬戌');self.assertEqual(b['month'],'子')
        self.assertEqual([x['month_pillar'][-1] for x in b['flow_months']],list('子丑寅卯'))
        with self.assertRaises(ValueError):run('values','丑',**kwargs)
        with self.assertRaises(ValueError):run('values',day='甲子',**kwargs)
    def test_all_topic_routes_program(self):
        from topics import TOPICS
        b=chart([6,8,8,7,8,8],'子','壬戌')
        for topic,cfg in TOPICS.items():
            for e in cfg['stages']:
                d=adjudicate(b,topic,'世',None if cfg['primary'] else '父母',e)
                self.assertNotEqual(d['event']['status'],'needs_clarification')
                self.assertTrue(d['event']['not_real_world_prediction'])
        x=adjudicate(b,'career','世',None,'书面录用')
        self.assertEqual({z['role'] for z in x['event']['branches']},{'官鬼','父母'})
        self.assertEqual(adjudicate(b,'relationship','世',None,'确认')['event']['status'],'needs_clarification')
        self.assertEqual(adjudicate(b,'relocation','世',None,'入住')['event']['status'],'undetermined_residence_change')
        with self.assertRaises(ValueError):adjudicate(b,'career','世',None,'入住')
    def test_opposition_and_change_rules(self):
        d=adjudicate(chart([7]*6,'午','戊辰'))
        self.assertEqual(d['states']['L5']['capacity'],DISPUTED)
        b=chart([9,9,7,7,7,7],'子','甲戌');d=adjudicate(b)
        self.assertNotIn('C3',d['states'])
        self.assertEqual({x['change'] for x in d['change_facts']},{'C1','C2'})
        self.assertTrue(all(e['source'].startswith('L') for e in d['effective_edges']))
        self.assertTrue(all(d['states'][e['source']]['active'] for e in d['effective_edges'] if e['status']=='qualified'))
        self.assertTrue(all(len(set(p['nodes']))==3 for p in d['chains']))
    def test_all_4096_adjudication_invariants(self):
        for vals in itertools.product((6,7,8,9),repeat=6):
            d=adjudicate(chart(vals,'子','甲戌'))
            self.assertTrue(all(e['source'] in d['states'] and e['target'] in d['states'] for e in d['effective_edges']))
            self.assertTrue(all(d['states'][e['source']]['active'] for e in d['effective_edges'] if e['status']=='qualified'))
            self.assertTrue(all(len(set(p['nodes']))==3 for p in d['chains']))
    def test_frozen_random_followup_and_tamper(self):
        from reanalyze import run as re
        b=run('random','子','甲戌',topic='career',person='世',event_stage='书面录用')
        x=re(b,'relocation','世','入住')
        self.assertEqual(b['cast'],x['cast']);self.assertEqual(b['chart_hash'],x['chart_hash'])
        self.assertEqual(x['adjudication']['event']['status'],'undetermined_residence_change')
        b['cast']['values'][0]=5
        with self.assertRaises(ValueError):re(b,'relocation','世','入住')
    def test_no_self_proof_and_triad(self):
        for m,d in [('子','甲戌'),('午','戊辰'),('卯','丁酉')]:
            for vals in ([8]*6,[7]*6,[9]*6,[6,8,6,7,7,6]):
                x=adjudicate(chart(vals,m,d))
                for t in x['triads']:
                    self.assertTrue(all(len(c['dynamic_roots'])>=2 for c in t['eligible']))
                    self.assertEqual(t['effect'],'not_automatically_transformed')
                for e in x['effective_edges']:
                    if e['status']=='qualified':self.assertTrue(x['states'][e['source']]['active'])
                self.assertTrue(all(not n.startswith('C') or not l['active'] for n,l in x['states'].items()))
if __name__=='__main__':unittest.main(verbosity=2)
