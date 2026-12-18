"""Felles risikokontroll for simulert handel."""
import kapital
import math
import re
from datetime import datetime, timedelta

def grade(q, move, news):
    required = ("volum", "handler_i_fil", "omsetning", "forste", "maks", "min", "forste_tid")
    if move is None or not all(q.get(field) for field in required) or q["handler_i_fil"] < 3:
        return
    if datetime.fromisoformat(q["tid"]) - datetime.fromisoformat(q["forste_tid"]) < timedelta(minutes=5):
        return
    momentum = 100 * (q["kurs"] / q["forste"] - 1)
    price_range = 100 * (q["maks"] / q["min"] - 1)

    def bound(x, limit):
        return min(limit, max(0, x))

    parts = dict(kurs=bound(10+2*move, 20), momentum=bound(10+5*momentum, 20),
                 nyheter_og_meldinger=bound(10+news*10/3, 20),
                 volum=bound(q["volum"]/1000, 10),
                 likviditet=10*min(1, q["omsetning"]/500000, q["handler_i_fil"]/30),
                 risiko=bound(20-4*price_range, 20))
    return dict(sum=round(sum(parts.values()), 2), moment=momentum, deler=parts)


def isin_ok(code):
    if not isinstance(code,str) or not re.fullmatch("[A-Z]{2}[A-Z0-9]{9}[0-9]", code):
        return False
    digits = ''.join(str(int(c, 36)) for c in code)
    return sum(sum(divmod(int(c)*(1+i%2), 10)) for i,c in enumerate(reversed(digits))) % 10 == 0


def quality(q):
    try:
        fields = ("volum", "omsetning", "handler_i_fil", "forste", "maks", "min")
        if not all(type(q[k]) in (int,float) and math.isfinite(q[k]) and q[k]>0 for k in fields):
            return False
        start, end = (datetime.fromisoformat(q[k]) for k in ("forste_tid","tid"))
        return (start.date() == end.date() and start <= end
                and q["min"] <= q["kurs"] <= q["maks"]
                and q["min"] <= q["forste"] <= q["maks"]
                and q["min"]-.000001 <= q["omsetning"]/q["volum"] <= q["maks"]+.000001)
    except (TypeError, KeyError, ValueError):
        return False


def guard(p, positions, now):
    value = round(p["kontanter"] + p.get("fordringer",0) + sum(round(a.get("kurs",a["inngang"])*a["antall"],2)
                                      for a in positions.values()),2)
    day = now.date().isoformat()
    base = p.get("dagstart")
    if positions.keys() & p.get("sperret",{}).keys():
        return value,"Uavklart selskapsbegivenhet"
    if not base or not math.isfinite(base) or base <= 0:
        return value, "Ukjent dagstart"
    if min([kapital.daily_value(p, now.isoformat(), value)]+[kapital.daily_value(p, t, v) for t,v in p["historikk"] if t.startswith(day)]) <= round(.98*base, 6):
        p["kjopsstopp"] = day
    if p.get("kjopsstopp") == day:
        return value, "Dagstap minst 2 %"
    for a in positions.values():
        if not a.get("tid") or not timedelta(minutes=15) <= now-datetime.fromisoformat(a["tid"]) <= timedelta(minutes=35):
            return value, "Utdatert verdsetting"
    return value, None


def estimated_spread(q):
    width=q["maks"]/q["min"]-1
    return max(.003,width/math.sqrt(q["handler_i_fil"]),.005*min(1,500000/q["omsetning"]))


def assess(p, key, q, move, points, previous, value, cash, fee, extra_fee=0, ceiling=4000):
    if any(not e.get("kun_radar") and e["mal"] == key and e.get("fare") for e in p.get("hendelser", [])):
        return 0, "Alvorlig selskapsrisiko", {}
    if key in p.get("registerstopp", []):
        return 0, "Registervarsel", {}
    if key in p.get("kildefeil", []):
        return 0, "Mangler utstederdata", {}
    g = grade(q, move, points)
    if not g or g["sum"] < 65 or q["omsetning"] < 100000 or q["handler_i_fil"] < 10:
        return 0, "Utilstrekkelig styrke eller likviditet", {}
    price = q["kurs"]
    width = q["maks"]/q["min"]-1
    vwap = q["omsetning"]/q["volum"]
    if (width > .06 or g["moment"] <= 0 or price < vwap
            or not previous or previous["tid"][:10] != q["tid"][:10]
            or datetime.fromisoformat(q["tid"])-datetime.fromisoformat(previous["tid"]) < timedelta(minutes=5)
            or not q["forste"] <= previous["kurs"] <= price <= previous["kurs"]*1.025):
        return 0, "Ubekreftet trend eller kurstopp", {}
    # Konservativ reserve før begge gebyrer. Maksbeløpet gir minstekurtasje.
    reserve=p["_reserve"] if p.get("_forsok") else .20
    budget = min(ceiling, cash-reserve*value, .2*value)
    n = max(0, int((budget-fee(4000))/price))
    if not n:
        return 0, "Kontantreserve eller posisjonsgrense", {}
    spread = estimated_spread(q)
    expected = min(.04, g["moment"]/100)
    cost = round(price*n,2)
    net = cost*(expected-spread)-fee(cost)-fee(cost*(1+expected))-extra_fee
    info = dict(spread=round(spread,6), forventet=round(expected,6), netto=round(net,2))
    if net < .01:
        return 0, "For liten forventet netto", info
    return n, "Kjøpssignal", info


def lessons(p, prices, day):
    trades = [h for h in p["handler"] if h.get("tid","").startswith(day)]
    def name(k):
        return p.get("navn",{}).get(k,{}).get("ticker",k)
    losses, delays, missed, opportunities = [], [], [], []
    for h in trades:
        k = h["ticker"]
        if h["type"] == "Kjøp":
            sales = [s for s in trades if s["ticker"]==k and s["type"]=="Salg" and s["tid"]>h["tid"]]
            remaining = h["antall"] - sum(s["antall"] for s in sales)
            mark = prices.get(k)
            if not remaining or (mark and mark["tid"] >= h["tid"]):
                result = sum(round(s["kurs"]*s["antall"],2)-s["kurtasje"] for s in sales)
                result -= round(h["kurs"]*h["antall"],2)+h["kurtasje"]
                if remaining:
                    result += round(mark["kurs"]*remaining,2)
                if result < 0:
                    losses.append(f"{name(k)} {result:.2f} kr")
            for e in p.get("hendelser",[]):
                if (e["mal"]==k and (e.get("fare") or e["poeng"]<0)
                        and datetime.fromisoformat(e["tid"]) <= datetime.fromisoformat(h.get("kontroll",h["tid"]))
                        and e["url"] not in [x["url"] for x in h.get("kilder",[])]):
                    missed.append(name(k)+" · "+e["tittel"])
    for a in p["beholdning"]+trades:
        o = a.get("ordre")
        if o and ("type" not in a or datetime.fromisoformat(a["tid"])-datetime.fromisoformat(o["opprettet"])>timedelta(minutes=35)):
            delays.append(name(a["ticker"])+" fra "+o["opprettet"][:16])
    for k,q in p.get("avvist",{}).get(day,{}).items():
        if k in prices and prices[k]["tid"]>q["tid"] and not any(h["ticker"]==k for h in trades):
            move = prices[k]["kurs"]/q["kurs"]-1
            if move > .025:
                opportunities.append(f"{name(k)} +{move:.1%} før kostnader ({q['grunn']})")
    return [label+" · "+(", ".join(items[:5]) or "Ingen dokumentert")
            for label,items in (("Tapskjøp",losses),("Ventende eller sene salg",delays),
                                ("Mulig oversette nyheter i innleste kilder",missed),
                                ("Muligheter i ettertid",opportunities))]
