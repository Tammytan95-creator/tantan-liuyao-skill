import unittest, math, copy
from datetime import datetime, timezone
from calendar_engine import resolve
from mvp import run
from solar_time import equation_minutes,clocks
from reanalyze import run as reanalyze
from zoneinfo import ZoneInfo

def meeus_eot(t):
    # Independent expression: NOAA/Meeus-style eccentricity-obliquity series.
    T=(t.timestamp()/86400+2440587.5-2451545)/36525
    l=math.radians((280.46646+T*(36000.76983+.0003032*T))%360)
    m=math.radians((357.52911+T*(35999.05029-.0001537*T))%360)
    e=.016708634-T*(.000042037+.0000001267*T)
    obl=23+(26+(21.448-T*(46.815+T*(.00059-T*.001813)))/60)/60
    ob=math.radians(obl+.00256*math.cos(math.radians(125.04-1934.136*T)))
    y=math.tan(ob/2)**2
    return 4*math.degrees(y*math.sin(2*l)-2*e*math.sin(m)+4*e*y*math.sin(m)*math.cos(2*l)-.5*y*y*math.sin(4*l)-1.25*e*e*math.sin(2*m))

class SolarTest(unittest.TestCase):
    def test_independent_eot(self):
        for year in (1901,1950,2000,2026,2050,2100):
            for month in range(1,13):
                t=datetime(year,month,15,12,tzinfo=timezone.utc)
                self.assertLess(abs(equation_minutes(t)-meeus_eot(t)),1)
    def test_cross_date(self):
        a=resolve('2026-12-14T00:30:00+08:00','Asia/Shanghai','midnight')
        b=resolve('2026-12-14T00:30:00+08:00','Asia/Shanghai','midnight','true_solar',87.6)
        self.assertEqual((a['day_pillar'],b['day_pillar']),('壬戌','辛酉'))
        self.assertEqual(b['hour_pillar'],'己亥')
        for k in ('month_pillar','year_pillar','prev_jie','next_jie','utc'):self.assertEqual(a[k],b[k])
        self.assertAlmostEqual(b['total_correction_minutes'],-123.85,places=2)
    def test_longitude_and_zone_dst(self):
        t=datetime(2026,7,15,12,tzinfo=timezone.utc)
        self.assertEqual((clocks(t,15)[1]-clocks(t,0)[1]).total_seconds(),3600)
        a=resolve(t.isoformat(),'UTC','midnight','true_solar',-120)
        b=resolve(t.astimezone(ZoneInfo('America/Los_Angeles')).isoformat(),'America/Los_Angeles','midnight','true_solar',-120)
        self.assertEqual(a['solar_time'],b['solar_time'])
        self.assertEqual(a['day_pillar'],b['day_pillar'])
        self.assertAlmostEqual(a['total_correction_minutes']-b['total_correction_minutes'],-420)
    def test_boundary_and_inputs(self):
        v='2026-12-14T22:55:00+08:00'
        a=resolve(v,'Asia/Shanghai','midnight','true_solar',120)
        b=resolve(v,'Asia/Shanghai','zi23','true_solar',120)
        self.assertTrue(a['near_solar_boundary'])
        self.assertNotEqual(a['day_pillar'],b['day_pillar'])
        for lon in (None,181,-181,float('nan'),True):
            with self.assertRaises(ValueError):resolve(v,'Asia/Shanghai','midnight','true_solar',lon)
        with self.assertRaises(ValueError):resolve(v,'Asia/Shanghai','midnight','civil',120)
        with self.assertRaises(ValueError):run('values',month='子',day='壬戌',values=[6]*6,time_basis='true_solar',longitude=120)
    def test_trace_and_reanalysis(self):
        kw=dict(values=[6,8,8,7,8,8],at='2026-12-14T00:30:00+08:00',zone='Asia/Shanghai',boundary='midnight',days=2)
        a=run('values',**kw)
        b=run('values',**kw,time_basis='true_solar',longitude=87.6)
        self.assertNotEqual(a['chart_hash'],b['chart_hash'])
        self.assertEqual(b['calendar_candidates'][0]['date'],'2026-12-13')
        self.assertEqual(b['calendar_candidates'][0]['civil_end'],b['calendar_candidates'][1]['civil_start'])
        c=reanalyze(b,'career','世','书面录用')
        self.assertEqual(b['chart_hash'],c['chart_hash'])
        bad=copy.deepcopy(b);bad['calendar_candidates'][0]['date']='2026-12-12'
        with self.assertRaises(ValueError):reanalyze(bad,'career','世','书面录用')
        bad=copy.deepcopy(b);bad['cast']['time']['longitude']=90
        with self.assertRaises(ValueError):reanalyze(bad,'career','世','书面录用')

    def test_mean_solar_mvp_and_reanalysis(self):
        kw=dict(values=[6,8,8,7,8,8],at='2026-12-14T00:30:00+08:00',zone='Asia/Shanghai',boundary='midnight',days=2,time_basis='mean_solar',longitude=87.6)
        b=run('values',**kw)
        self.assertEqual(b['day'],'辛酉')
        self.assertEqual(b['cast']['time']['time_basis'],'mean_solar')
        self.assertEqual(b['calendar_candidates'][0]['date_basis'],'mean_solar_effective_day')
        self.assertEqual(b['chart_hash'],reanalyze(b,'career','世','书面录用')['chart_hash'])
if __name__=='__main__':unittest.main()
