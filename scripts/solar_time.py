"""Apparent solar clock, USNO approximate solar position (UTC approximates UT1).
https://aa.usno.navy.mil/faq/sun_approx
Longitude east positive. Calendar labels are not timezone-aware timestamps.
"""
from datetime import datetime, timedelta, timezone
from math import sin, cos, atan2, radians, degrees, isfinite
from zoneinfo import ZoneInfo

ALGORITHM = 'usno-approx-sun-v1'
def validate_basis(basis, longitude):
    if basis not in ('civil', 'mean_solar', 'true_solar'):
        raise ValueError('时间口径须为 civil、mean_solar 或 true_solar')
    if basis == 'civil':
        if longitude is not None: raise ValueError('民用时口径不接受经度，须明确选择平太阳时或真太阳时')
    elif type(longitude) not in (float, int) or not isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError('太阳时需要明确东经为正、西经为负的经度[-180,180]')
def equation_minutes(utc):
    d = utc.timestamp()/86400 + 2440587.5 - 2451545.0
    g = radians((357.529 + .98560028*d) % 360)
    q = (280.459 + .98564736*d) % 360
    lon = radians((q + 1.915*sin(g) + .020*sin(2*g)) % 360)
    e = radians(23.439 - .00000036*d)
    ra = degrees(atan2(cos(e)*sin(lon), cos(lon)))
    return 4*((q-ra+180)%360-180)
def clocks(utc, longitude):
    mean = utc.astimezone(timezone.utc).replace(tzinfo=None) + timedelta(minutes=4*longitude)
    eot = equation_minutes(utc)
    return mean, mean + timedelta(minutes=eot), eot
def describe(local, longitude, boundary, basis='true_solar'):
    validate_basis(basis, longitude)
    mean, apparent, eot = clocks(local, longitude)
    clock=apparent if basis=='true_solar' else mean
    correction = 4*longitude - local.utcoffset().total_seconds()/60
    sec = (clock - clock.replace(hour=0,minute=0,second=0,microsecond=0)).total_seconds()
    phase = (sec-3600)%7200
    dist = min(phase,7200-phase)
    if boundary == 'midnight': dist=min(dist,sec,86400-sec)
    effective=clock.date()+timedelta(days=int(boundary=='zi23' and clock.hour==23))
    return clock, effective, {'time_basis':basis,'longitude':longitude,
        'solar_algorithm':ALGORITHM, 'solar_mean_time':mean.isoformat(),
        'solar_time':apparent.isoformat(), 'longitude_offset_minutes':round(correction,8),
        'equation_of_time_minutes':round(eot,8),'total_correction_minutes':round(correction+(eot if basis=='true_solar' else 0),8),
        'near_solar_boundary':dist<=120}
def civil_window(day, zone, boundary, longitude,basis="true_solar"):
    start=datetime.combine(day,datetime.min.time())
    if boundary=='zi23':start-=timedelta(hours=1)
    def invert(t):
        guess=(t-timedelta(minutes=4*longitude)).replace(tzinfo=timezone.utc)
        lo=guess-timedelta(minutes=30); hi=guess+timedelta(minutes=30)
        for _ in range(25):
            mid=lo+(hi-lo)/2
            if clocks(mid,longitude)[1 if basis=='true_solar' else 0]<t:lo=mid
            else:hi=mid
        return (lo+(hi-lo)/2).astimezone(ZoneInfo(zone)).isoformat(timespec='seconds')
    return {'date_basis':basis+'_effective_day','civil_start':invert(start),
            'civil_end':invert(start+timedelta(days=1))}
