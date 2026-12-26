import json,unittest,subprocess,sys,hashlib,copy,math
from datetime import datetime,timedelta,timezone,date
from pathlib import Path
from zoneinfo import ZoneInfo
from common_calendar import resolve_for,solar_terms,lunar_to_civil_date,xun,CYCLE,calendar_day,resolve,flow_months,verify_receipt
ROOT=Path(__file__).parent
SYSTEMS=('liuyao','bazi','qimen')
DEFAULT=dict(at='2026-12-14T00:30:00+08:00',zone='Asia/Shanghai',boundary='midnight',time_basis='civil',late_zi_hour='effective_day')
def call(system,**kw):return resolve_for(system,**dict(DEFAULT,**kw))
class SharedCalendarTests(unittest.TestCase):
    def test_hko_all_24_terms(self):
        f=json.loads((ROOT/'fixtures/hko_2026_terms.json').read_text())
        terms=solar_terms(f['year'])
        for row,term in zip(f['rows'],terms):
            self.assertEqual(row[0],term['name'])
            truth=datetime.fromisoformat('2026-'+row[1]+':00+08:00')
            self.assertLessEqual(abs((datetime.fromisoformat(term['utc8'])-truth).total_seconds()),120)
        self.assertEqual(sum(t['kind']=='jie' for t in terms),12)
    def test_every_term_exact_boundary_three_systems(self):
        terms=solar_terms(2026)
        for i,t in enumerate(terms):
            at=datetime.fromisoformat(t['utc8'])
            for system in SYSTEMS:
                before=call(system,at=(at-timedelta(seconds=1)).isoformat())
                exact=call(system,at=at.isoformat())
                after=call(system,at=(at+timedelta(seconds=1)).isoformat())
                for a in (exact,after):
                    self.assertEqual(a['calendar']['prev_term']['name'],t['name'])
                    self.assertTrue(a['calendar']['near_term_boundary'])
                self.assertNotEqual(before['calendar']['prev_term']['name'],t['name'])
                self.assertEqual(before['calendar']['pillars']['month']!=exact['calendar']['pillars']['month'],t['kind']=='jie')
                self.assertEqual(before['calendar']['pillars']['year']!=exact['calendar']['pillars']['year'],t['name']=='立春')
                if system=='qimen':self.assertEqual(exact['status'],'boundary_uncertain')
    def test_hko_lunar_reference(self):
        f=json.loads((ROOT/'fixtures/calendar_reference_cases.json').read_text())
        for c in f['cases']:
            self.assertEqual(lunar_to_civil_date(*c['lunar']),c['civil'])
            a=call('bazi',at=c['civil']+'T12:00:00+08:00')['calendar']
            want=dict(zip(('year','month','day','leap'),c['lunar']))
            self.assertEqual(a['lunar_date_cn'],want)
            if 'day_pillar' in c:self.assertEqual(a['pillars']['day'],c['day_pillar'])
        edge=call('bazi',at='1901-01-01T12:00:00+08:00',zone='Etc/GMT-8')['calendar']['lunar_date_cn']
        self.assertEqual(edge['year'],1900)
        self.assertEqual(lunar_to_civil_date(**edge),'1901-01-01')
        with self.assertRaises(ValueError):lunar_to_civil_date(1900,1,1,False)
        for bad in [(2025,5,1,True),(2025,6,31,False),(2025,6,30,True),(2025,6,1,None)]:
            with self.assertRaises(ValueError):lunar_to_civil_date(*bad)
    def test_same_profile_same_facts(self):
        for basis,lon in [('civil',None),('mean_solar',87.6),('true_solar',87.6)]:
            for day_boundary in ('midnight','zi23'):
                for zi in ('effective_day','following_day'):
                    results=[call(s,time_basis=basis,longitude=lon,boundary=day_boundary,late_zi_hour=zi) for s in SYSTEMS]
                    self.assertTrue(all(x['calendar']==results[0]['calendar'] for x in results))
                    self.assertEqual(len({x['receipt_hash'] for x in results}),3)
                    li=results[0]['calendar_inputs']
                    self.assertEqual(li['day_void'],results[2]['calendar_inputs']['day_xun']['void'])
    def test_three_time_basis_cross_date_and_mean(self):
        a=call('liuyao')['calendar'];b=call('liuyao',time_basis='mean_solar',longitude=87.6)['calendar'];c=call('liuyao',time_basis='true_solar',longitude=87.6)['calendar']
        self.assertEqual(a['pillars']['day'],'壬戌')
        self.assertEqual(b['pillars']['day'],c['pillars']['day']);self.assertEqual(c['pillars']['day'],'辛酉')
        self.assertEqual(b['clock_time'],'2026-12-13T22:20:24')
        self.assertEqual(b['solar_details']['total_correction_minutes'],-129.6)
        self.assertNotEqual(b['clock_time'],c['clock_time'])
        self.assertEqual(a['prev_term'],b['prev_term']);self.assertEqual(b['prev_term'],c['prev_term'])
        self.assertEqual(a['lunar_date_cn'],c['lunar_date_cn'])
    def test_late_zi_independent(self):
        kw=dict(at='2026-12-14T23:30:00+08:00')
        a=call('bazi',**kw)['calendar'];b=call('bazi',**kw,late_zi_hour='following_day')['calendar']
        c=call('bazi',**kw,boundary='zi23')['calendar']
        self.assertEqual((a['pillars']['day'],a['pillars']['hour']),('壬戌','庚子'))
        self.assertEqual((b['pillars']['day'],b['pillars']['hour']),('壬戌','壬子'))
        self.assertEqual((c['pillars']['day'],c['pillars']['hour']),('癸亥','壬子'))
    def test_year_boundary_not_lunar_new_year(self):
        a=call('bazi',at='2026-02-10T12:00:00+08:00')['calendar']
        self.assertEqual(a['pillars']['year'],'丙午');self.assertEqual(a['lunar_year_pillar_cn'],'乙巳')
    def test_dst_gap_fold_zone_and_nonwhole_offset(self):
        for at in ('2026-03-08T02:30:00-05:00','2026-03-08T02:30:00-04:00','2026-11-01T01:30:00'):
            with self.assertRaises(ValueError):call('bazi',at=at,zone='America/New_York')
        a=call('bazi',at='2026-11-01T01:30:00-04:00',zone='America/New_York')['calendar']
        b=call('bazi',at='2026-11-01T01:30:00-05:00',zone='America/New_York')['calendar']
        self.assertEqual((datetime.fromisoformat(b['utc'])-datetime.fromisoformat(a['utc'])).total_seconds(),3600)
        a=call('qimen',at='2026-12-14T12:00:00+05:45',zone='Asia/Kathmandu',time_basis='true_solar',longitude=85.3)['calendar']
        b=call('qimen',at='2026-12-14T06:15:00+00:00',zone='UTC',time_basis='true_solar',longitude=85.3)['calendar']
        self.assertEqual(a['clock_time'],b['clock_time']);self.assertEqual(a['prev_term'],b['prev_term'])
    def test_solstices_and_not_month_boundary(self):
        for name,half,prior in [('夏至','yin','yang'),('冬至','yang','yin')]:
            t=next(t for t in solar_terms(2026) if t['name']==name)
            at=datetime.fromisoformat(t['utc8']);a=call('qimen',at=(at-timedelta(minutes=3)).isoformat());b=call('qimen',at=(at+timedelta(minutes=3)).isoformat())
            self.assertEqual(a['calendar_inputs']['seasonal_half'],prior);self.assertEqual(b['calendar_inputs']['seasonal_half'],half)
            self.assertEqual(a['calendar']['pillars']['month'],b['calendar']['pillars']['month'])
    def test_xun_and_futou_all_60(self):
        heads=['甲子','甲戌','甲申','甲午','甲辰','甲寅']
        voids=['戌亥','申酉','午未','辰巳','寅卯','子丑']
        for i,p in enumerate(CYCLE):
            self.assertEqual(xun(p)['head'],heads[i//10]);self.assertEqual(xun(p)['void'],list(voids[i//10]))
            d=date(2000,1,7)+timedelta(days=i)
            q=call('qimen',at=d.isoformat()+'T12:00:00+08:00',zone='Etc/GMT-8')['calendar_inputs']
            h=q['day_futou']; self.assertIn(h[0],'甲己');self.assertEqual(q['yuan_candidate'],'上' if h[1] in '子午卯酉' else '中' if h[1] in '寅申巳亥' else '下')
            self.assertEqual(calendar_day(date.fromisoformat(q['day_futou_effective_date'])),h)
    def test_year_range_and_term_table(self):
        for year in range(1901,2101):
            ts=solar_terms(year)
            self.assertEqual(len(ts),24);self.assertEqual(ts[0]['name'],'小寒');self.assertEqual(ts[-1]['name'],'冬至')
        for year in (1900,2101):
            with self.assertRaises(ValueError):solar_terms(year)
    def test_input_fail_closed(self):
        for kw in ({'zone':'Invalid/Zone'},{'time_basis':'fake'},{'boundary':'fake'},{'late_zi_hour':'fake'},{'time_basis':'true_solar'},{'time_basis':'mean_solar','longitude':181},{'longitude':120},{'at':'1900-12-14T12:00:00+08:00'},{'at':'2026-12-14T12:00:00.500+08:00'},{'at':'2026-12-14T12:00+08:00'}):
            for system in SYSTEMS:
                with self.assertRaises(ValueError):call(system,**kw)
    def test_legacy_liuyao_projection_and_cli(self):
        a=call('liuyao')['calendar_inputs'];legacy=resolve(DEFAULT['at'],DEFAULT['zone'],DEFAULT['boundary'])
        self.assertEqual((a['month_branch'],a['day_pillar']),(legacy['month_branch'],legacy['day_pillar']))
        for system in SYSTEMS:
            req=dict(DEFAULT,system=system)
            proc=subprocess.run([sys.executable,str(ROOT/'common_calendar.py'),'--request',json.dumps(req)],capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(proc.stdout),call(system))
        self.assertEqual(flow_months(DEFAULT['at'],DEFAULT['zone'],DEFAULT['boundary'],90)[0]['month_pillar'],legacy['month_pillar'])
    def test_integrity_and_elapsed(self):
        a=call('bazi');b=call('bazi')
        self.assertEqual(a['receipt_hash'],b['receipt_hash'])
        self.assertGreater(a['calendar_inputs']['previous_jie_seconds'],0)
        self.assertGreater(a['calendar_inputs']['following_jie_seconds'],0)
        self.assertNotEqual(a['receipt_hash'],call('bazi',late_zi_hour='following_day')['receipt_hash'])
    def test_replay_rejects_tamper(self):
        for system in SYSTEMS:
            a=call(system);self.assertTrue(verify_receipt(a))
            b=copy.deepcopy(a);b['calendar']['pillars']['day']='甲子'
            self.assertFalse(verify_receipt(b))
            b=copy.deepcopy(a);b['calendar']['tzdb_version']='different'
            self.assertFalse(verify_receipt(b))
    def test_vendor_blob_integrity(self):
        m=json.loads((ROOT/'vendor/source_manifest.json').read_text())
        self.assertEqual(m['version'],'1.4.8')
        for f in m['files']:
            b=(ROOT/'vendor'/f['p']).read_bytes()
            digest=hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()
            self.assertEqual(digest,f['sha'],f['p'])
    def test_equation_of_time_independent_expression(self):
        from solar_time import equation_minutes
        for year in (1901,1950,2000,2026,2050,2100):
            for month in range(1,13):
                t=datetime(year,month,15,12,tzinfo=timezone.utc)
                T=(t.timestamp()/86400+2440587.5-2451545)/36525
                l=math.radians((280.46646+T*(36000.76983+.0003032*T))%360)
                m=math.radians((357.52911+T*(35999.05029-.0001537*T))%360)
                e=.016708634-T*(.000042037+.0000001267*T)
                ob=math.radians(23+(26+(21.448-T*(46.815+T*(.00059-T*.001813)))/60)/60+.00256*math.cos(math.radians(125.04-1934.136*T)))
                y=math.tan(ob/2)**2
                ref=4*math.degrees(y*math.sin(2*l)-2*e*math.sin(m)+4*e*y*math.sin(m)*math.cos(2*l)-.5*y*y*math.sin(4*l)-1.25*e*e*math.sin(2*m))
                self.assertLess(abs(equation_minutes(t)-ref),1)
if __name__=='__main__':unittest.main()
