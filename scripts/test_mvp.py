"""Independent mechanical oracle, explicit regression fixtures and adversarial checks."""
import itertools,unittest,copy,json,datetime
from pathlib import Path
from chart import chart,xunkong,CYCLE,month_state,calendar_day
from cast import normalize,receipt,civil_time
from oracle import verify,T
from trace import graph,roles
from mvp import run
from review import validate
class TestMVP(unittest.TestCase):
    def test_all_4096_full_crosscheck(self):
        for vals in itertools.product((6,7,8,9),repeat=6):
            with self.subTest(values=vals):
                self.assertEqual(verify(chart(vals,'子','甲戌'),vals),[])
    def test_720_month_day_crosscheck(self):
        vals=[6,8,8,7,8,8]
        for month,day in itertools.product('子丑寅卯辰巳午未申酉戌亥',CYCLE):
            with self.subTest(month=month,day=day):
                self.assertEqual(verify(chart(vals,month,day),vals),[])
    def test_semantic_dataset_structure(self):
        from topics import TOPICS
        cases=json.loads((Path(__file__).parent/'fixtures/semantic_cases.json').read_text())
        self.assertEqual(len(cases),48)
        self.assertEqual(len({c['id'] for c in cases}),48)
        for topic in TOPICS:
            self.assertEqual(sum(c['topic']==topic for c in cases),3)
        self.assertTrue(all(c['status']=='not_run' for c in cases)) # Not interpretation passes.
    def test_120_day_pairs(self):
        expected=T['XUNKONG_BY_XUN']
        for i,d in enumerate(CYCLE):self.assertEqual(xunkong(d),expected[i//10])
        for g,z in itertools.product('甲乙丙丁戊己庚辛壬癸','子丑寅卯辰巳午未申酉戌亥'):
            if g+z not in CYCLE:
                with self.assertRaises(ValueError):xunkong(g+z)
    def test_coins_exhaustive(self):
        combinations=list(itertools.product((2,3),repeat=3))
        self.assertEqual([normalize([c]*6)[0] for c in combinations],[6,7,7,8,7,8,8,9])
        for c in combinations:
            a=run('coins','子','甲戌',throws=[c]*6)
            b=run('values','子','甲戌',values=[sum(c)]*6)
            self.assertEqual(a['lines'],b['lines']);self.assertEqual(a['original'],b['original'])
        for bad in [None,[],[[2,2,2]]*5,[[2,2,2]]*7,[[2,2,True]]*6,[[2,2,4]]*6]:
            with self.assertRaises(ValueError):normalize(bad)
    def test_time_boundary_and_dst(self):
        for boundary,date in [('midnight','2026-12-14'),('zi23','2026-12-15')]:
            v=civil_time('2026-12-14T23:30:00+08:00','Asia/Shanghai',boundary)
            self.assertEqual(v['effective_date'],date)
        for offset in ('-04:00','-05:00'):
            self.assertEqual(civil_time('2026-11-01T01:30:00'+offset,'America/New_York','midnight')['effective_date'],'2026-11-01')
        for bad in ['2026-03-08T02:30:00-05:00','2026-03-08T02:30:00','2026-12-14T00:00:00+08:00']:
            with self.assertRaises(ValueError):civil_time(bad,'America/New_York','midnight')
        self.assertEqual(calendar_day(datetime.date(2026,12,14)),'壬戌')
        with self.assertRaises(ValueError):run('values','子','甲子',values=[8]*6,at='2026-12-14T23:30:00+08:00',zone='Asia/Shanghai',boundary='midnight')
    def test_roles_all_elements(self):
        seen=set()
        expected={'木':('水','金','土'),'火':('木','水','金'),'土':('火','木','水'),'金':('土','火','木'),'水':('金','土','火')}
        for vals in ([7]*6,[8]*6,[7,8,8,7,8,8]):
            b=chart(vals,'子','甲戌'); nodes={ 'L'+str(x['pos']):x['element'] for x in b['lines']}
            nodes.update(DAY='土',MONTH='水')
            for key,e in nodes.items():
                seen.add(e);r=roles(b,key)
                for n,v in nodes.items():
                    want='用神' if n==key else '同类候选' if v==e else dict(zip(expected[e],['元神','忌神','仇神'])).get(v,'其他')
                    self.assertEqual(r['roles'][n],want)
        self.assertEqual(seen,set(expected))
    def test_frozen_regression_fixtures(self):
        f=json.loads((Path(__file__).parent/'fixtures/mvp_cases.json').read_text())
        for c in f:
            with self.subTest(case=c['id']):
                b=run('values',c['month'],c['day'],values=c['values'])
                for path,expected in c['expected'].items():
                    v=b
                    for k in path.split('.'):v=v[int(k)] if isinstance(v,list) else v[k]
                    self.assertEqual(v,expected)
    def test_graph_opposing_evidence(self):
        b=chart([7]*6,'午','戊辰');g=graph(b)
        for l in b['lines']:
            n='L'+str(l['pos']);s=g['balance'][n]
            if l['element']=='金':
                self.assertEqual(s['balance'],'conflicting')
                self.assertIn('MONTH>'+n,s['constraint_edges'])
                self.assertIn('DAY>'+n,s['support_edges'])
                self.assertEqual(s['actual_capacity'],'unresolved')
        b=chart([9,9,7,7,7,7],'子','甲戌');g=graph(b)
        self.assertNotIn('C3',g['nodes'])
        self.assertFalse(any(e['source']=='C1' and e['target']!='L1' for e in g['edges']))
        self.assertTrue(any(e['source']=='L4' and e['qualification']=='no_general_active_right' for e in g['edges'] if e['target'].startswith('L')))
    def test_receipt_tamper_and_review(self):
        b=run('values','子','甲戌',values=[9,9,7,7,7,7])
        from review import CHECKS
        edge=next(e for e in b['rule_trace']['edges'] if e['id']=='DAY>L1')
        a={'profile':b['rule_profile'],'chart_hash':b['chart_hash'],'topic':'career','question':'求职','person':'世','thing':'官','coverage':[{'pos':i,'status':'核查','role':'候选','disposition':'未定'} for i in range(1,7)],'checks':dict.fromkeys(CHECKS,True),'positive':['待核'],'negative':['待核'],'claims':[{'kind':'candidate','stage':'联系','evidence':['DAY','L1'],'rule':'R02','limit':'未定','chain':'日辰关系候选','counter':'资格未定','trace_ids':[edge['id']],'edge_assertions':[{k:edge[k] for k in ('id','relation','qualification')}]}]}
        self.assertEqual(validate(b,a),[])
        for field,x in [('rule','不存在的规则'),('trace_ids',['C9>L1']),('edge_assertions',[{'id':edge['id'],'relation':'伪造','qualification':'candidate'}]),('kind','supported'),('evidence',['DAY','L6'])]:
            bad=copy.deepcopy(a);bad['claims'][0][field]=x
            self.assertTrue(validate(b,bad),field)
        for bad in [None,dict(a,coverage=[None]*6),dict(a,claims=[None]),dict(a,chart_hash='x')]:
            self.assertTrue(validate(b,bad))
        tamper=copy.deepcopy(b);tamper['rule_trace']['edges'][0]['relation']='伪造'
        self.assertIn('rule trace mismatch',validate(tamper,a))
    def test_rng_and_hash(self):
        r=receipt('random');self.assertEqual(normalize(r['throws']),r['values'])
        b=run('values','子','甲戌',values=[8]*6);c=run('values','子','甲戌',values=[8]*6)
        self.assertEqual(b['chart_hash'],c['chart_hash'])
        self.assertNotEqual(b['chart_hash'],run('values','子','甲戌',values=[9]+[8]*5)['chart_hash'])
    def test_month_states_independent_table(self):
        # Literal seasonal table, columns wood,fire,earth,metal,water.
        rows={'木':'旺相死囚休','火':'休旺相死囚','土':'囚休旺相死','金':'死囚休旺相','水':'相死囚休旺'}
        for m,row in rows.items():
            for e,w in zip('木火土金水',row):self.assertEqual(month_state(e,m),w)
if __name__=='__main__':unittest.main(verbosity=2)
