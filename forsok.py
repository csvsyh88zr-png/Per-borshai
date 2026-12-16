"""Kandidaten brukes bare i isolerte sammenligninger. Ingen parameteroptimalisering."""
from datetime import datetime, timedelta
from statistics import median
from risiko import estimated_spread, grade
from analyse import score


def reserve(p,prices,now):
    moves=[]
    opportunities=0
    held={a["ticker"] for a in p["beholdning"]}
    for key,q in prices.items():
        ref=p["referanse"].get(key)
        if not ref or now-datetime.fromisoformat(q["tid"])>timedelta(minutes=35):
            continue
        change=100*(q["kurs"]/ref-1)
        moves.append(change)
        weight=score(p.get("hendelser",[]),key)
        g=grade(q,change,weight)
        if (key not in held and g and g["sum"]>=70 and g["moment"]>0
                and 1<=change<=5 and weight>=0 and q["omsetning"]>=100000
                and estimated_spread(q)<=.01):
            opportunities+=1
    if (len(moves)<10 or median(moves)<0 or score(p.get("hendelser",[]),"")<-.5
            or not p.get("dagstart") or p.get("portefoljeverdi",0)<p["dagstart"]*.99):
        return .20
    if opportunities>=3 and median(moves)>=.5:
        return .10
    return .15 if opportunities else .20


def tighten(a,q):
    if a.get("ordre") or not q.get("handler_i_fil"):
        return
    entry,high=a.get("sikringsgrunnlag",a["inngang"]),a["topp"]
    # Juster avstand innenfor et intervall. Ordinær beskyttelse er gulv.
    width=q["maks"]/q["min"]-1
    spread=estimated_spread(q)
    if high>=entry*1.02:
        distance=min(.03,max(.012,.5*width+spread))
        stop=max(entry,high*(1-distance))
    else:
        stop=entry*(1-min(.03,max(.02,width+spread)))
    a["stopp"]=max(a["stopp"],round(stop,8))
    a["salgslimit"]=max(a["salgslimit"],round(a["stopp"]*(1-max(.005,spread)),8))


def execution(a,prints,now):
    """Første tilstrekkelige enkeltobservasjon etter ordre, aldri en konstruert pris."""
    order=a.get("ordre")
    if not order:
        return None
    active=datetime.fromisoformat(order.get("justert",order["opprettet"]))
    last=datetime.fromisoformat(a["tid"])
    for at,price,qty in prints:
        if (max(active,last)<at and timedelta(minutes=15)<=now-at<=timedelta(minutes=35)
                and price>=order["limit"] and qty>=a["antall"]):
            return at,price,qty
    return None
