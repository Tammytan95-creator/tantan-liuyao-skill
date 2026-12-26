"""External source checks and upstream candidate smoke tests, NOT professional chart certification."""
import json
import unittest
from datetime import datetime
from pathlib import Path
from common_calendar import resolve_for, solar_terms

FIX=Path(__file__).parent/'fixtures'
def case(system,at):
    return resolve_for(system,at=at,zone='Asia/Shanghai',boundary='midnight',time_basis='civil',late_zi_hour='effective_day')

def term_errors(fixture):
    f=json.loads((FIX/fixture).read_text())
    terms={x['name']:x for x in solar_terms(f['year'])}
    return {name:abs((datetime.fromisoformat(terms[name]['utc8'])-datetime.fromisoformat(f"{f['year']}-{value}:00+08:00")).total_seconds()) for name,value in f['rows']}

class ExternalCalendarTest(unittest.TestCase):
    def test_hko_2025_12_zhongqi(self):
        errors=term_errors('hko_2025_zhongqi.json')
        self.assertEqual(len(errors),12)
        for name,error in errors.items():
            with self.subTest(term=name):self.assertLessEqual(error,120)

    def test_bazi_reported_sxtwl_case(self):
        # Public issue #16, independent user-reported sxtwl output; not a fresh sxtwl run.
        x=case('bazi','2024-08-21T20:00:00+08:00')
        self.assertEqual(x['calendar']['pillars'],dict(year='甲辰',month='壬申',day='丁巳',hour='庚戌'))

    def test_qimen_issue_43_input_only(self):
        # Public issue #43 expects different schools on this date. Verify shared inputs only.
        x=case('qimen','2004-09-01T12:00:00+08:00')['calendar_inputs']
        self.assertEqual(x['current_term']['name'],'处暑')
        self.assertEqual(x['next_term']['name'],'白露')
        self.assertEqual(x['seasonal_half'],'yin')
        self.assertEqual(x['yuan_candidate'],'上')
        self.assertNotIn('ju',x) # calendar must not pretend to have resolved method-specific ju

    def test_upstream_bazi_dayun_smoke(self):
        # Existing vendor API. Same source, consistency not independent accuracy.
        from lunar_python import Solar
        e=Solar.fromYmdHms(2024,8,21,20,0,0).getLunar().getEightChar()
        for gender,forward,expected in [(0,False,['辛未','庚午','己巳']),(1,True,['癸酉','甲戌','乙亥'])]:
            a,b=(e.getYun(gender,sect) for sect in (1,2))
            self.assertEqual(a.isForward(),forward)
            self.assertEqual(b.isForward(),forward)
            for y in (a,b):self.assertEqual([d.getGanZhi() for d in y.getDaYun(4)][1:],expected)
            self.assertNotEqual(a.getStartSolar().toYmdHms(),b.getStartSolar().toYmdHms())

if __name__=='__main__':
    unittest.main()
