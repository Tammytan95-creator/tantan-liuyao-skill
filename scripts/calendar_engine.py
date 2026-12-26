"""Liuyao-only compatibility adapter; shared calculation lives in common_calendar."""
from datetime import date
from common_calendar import resolve,flow_months
def flow_days(b,cal,days):
    from chart import timing
    from solar_time import civil_window
    out=timing(b,date.fromisoformat(cal['effective_date']),days)
    if cal.get('time_basis') in ('true_solar','mean_solar'):
        for x in out:
            x.update(civil_window(date.fromisoformat(x['date']),cal['timezone'],cal['day_boundary'],cal['longitude'],cal['time_basis']))
    return out
