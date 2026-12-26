"""Strict three-coin normalization and immutable, replayable cast receipt."""
import secrets, hashlib,json
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def validate_values(values):
    if not isinstance(values,(list,tuple)) or len(values)!=6 or any(type(v)!=int or v not in (6,7,8,9) for v in values):
        raise ValueError('六个整数爻值6/7/8/9，初至上')
    return list(values)
def normalize(throws):
    if not isinstance(throws,(list,tuple)) or len(throws)!=6:raise ValueError('必须六次投掷')
    if any(not isinstance(t,(list,tuple)) or len(t)!=3 or any(type(x)!=int or x not in (2,3) for x in t) for t in throws):
        raise ValueError('每次必须三枚钱币，点值2或3')
    return [sum(t) for t in throws]
from common_calendar import civil_time
def receipt(method,*,values=None,throws=None,at=None,zone=None,boundary=None,time_basis='civil',longitude=None):
    from solar_time import validate_basis
    validate_basis(time_basis,longitude)
    if time_basis in ('true_solar','mean_solar') and not all(isinstance(x,str) and x for x in (at,zone,boundary)):raise ValueError('太阳时必须提供完整起卦时间、时区、日界')
    if method=='random':
        if values is not None or throws is not None:raise ValueError('自动摇卦不接收旧钱币/爻值')
        throws=[[2+secrets.randbelow(2) for _ in range(3)] for _ in range(6)]
    if method in ('random','coins'):
        if values is not None:raise ValueError('三钱入口不同时提交六值')
        values=normalize(throws);throws=[list(t) for t in throws]
    elif method=='values':
        if throws is not None:raise ValueError('六值入口不伪造钱币')
        values=validate_values(values)
    else:raise ValueError('未知起卦方式')
    if any(x is not None for x in (at,zone,boundary)):
        if not all(isinstance(x,str) and x for x in (at,zone,boundary)):raise ValueError('时间、时区、日界必须一起给')
        time=civil_time(at,zone,boundary)
        if time_basis in ('true_solar','mean_solar'):time.update(time_basis=time_basis,longitude=longitude)
    else:time=None
    r={'method':method,'values':values,'throws':throws,'order':'bottom_to_top','time':time}
    return dict(r,cast_hash=canonical_hash(r))
