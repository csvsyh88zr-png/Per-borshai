"""Sammenlign bare sammenhengende, kapitaljusterte børssluttpar."""
from statistics import stdev
import math


def metrics(values):
    peak = values[0]
    fall = 0
    for value in values:
        peak = max(peak, value)
        fall = min(fall, value/peak-1)
    daily = [b/a-1 for a, b in zip(values, values[1:])]
    return {"total": 100*(values[-1]/values[0]-1), "fall": 100*fall,
            "daglig": 100*stdev(daily) if len(daily)>1 else None}


def paired(points):
    if len(points)<2 or any(not isinstance(p.get(k), (int,float)) or
                            not math.isfinite(p[k]) or p[k]<=0
                            for p in points for k in ("verdi","slutt")):
        return None
    if any(a["dato"]>=b["dato"] for a,b in zip(points,points[1:])):
        return None
    own = [p["verdi"] for p in points]
    index = [p["slutt"] for p in points]
    wins = sum(b/a>d/c for a,b,c,d in zip(own,own[1:],index,index[1:]))
    return dict(start=points[0]["dato"], end=points[-1]["dato"], days=len(points)-1,
                wins=wins, oslo=metrics(own), osebx=metrics(index))
