"""Simulerte bytter. Kun nye observasjoner fra samme uttrekk."""
from datetime import datetime, timedelta
from analyse import score


from risiko import assess, grade, guard, estimated_spread


def rotate(p, positions, fresh, prices, now, trade, previous, money, commission, protect, previous_prices):
    day = str(now.date())
    state = p.setdefault("rotasjon", {})
    order = state.get("ordre")
    events = p.get("hendelser", [])
    prior = previous(now.date())
    dates = [str(previous(prior)), str(prior)]
    grades, moves = {}, {}
    for key, signal in fresh.items():
        ref = p["referanse"].get(key)
        moves[key] = 100*(signal["kurs"]/ref-1) if ref else None
        g = grade(prices[key], moves[key], score(events, key))
        if g:
            signal["rangering"] = grades[key] = g

    def cancel(reason):
        if state.pop("ordre", None):
            state["sist_avbrutt"] = dict(**order, slutt=now.isoformat(), status=reason)

    if order and (not trade or now-datetime.fromisoformat(order["opprettet"]) >= timedelta(hours=1)):
        return cancel("Utløpt uten bekreftet bytte")
    if not trade:
        return
    trial=p.get("_forsok",False)
    if any(a.get("ordre") for a in positions.values()) or len(positions) < (4 if trial else 5):
        return cancel("Beskyttelsesordre eller ledig plass")
    if day in state.get("bytter", {}):
        return
    if order and not {order["ut"], order["inn"]} <= fresh.keys():
        return

    traded = {h["ticker"] for h in p["handler"] if h["tid"][:10] == day}
    def eligible(k):
        points = score(events, k)
        return (k not in traded and k not in positions and points > -1.5
                and max(.25, 1-points) <= moves[k] <= 5
                and grades[k]["sum"] >= 70 and grades[k]["moment"] > 0
                and prices[k]["omsetning"] >= 100000)

    def weak(k):
        flat = all(abs(positions[k].get("dagsendringer", {}).get(d, 100)) <= .5 for d in dates)
        return grades[k]["sum"] - (5 if flat else 0), flat

    candidates = [k for k in grades if eligible(k)]
    held = [k for k in positions if k in grades and prices[k]["omsetning"] >= 100000]
    if not candidates or not held:
        return cancel("Utilstrekkelig grunnlag eller bortfalt kjøpssignal")
    old = min(held, key=lambda k: weak(k)[0])
    new = max(candidates, key=lambda k: grades[k]["sum"])
    if order and (old != order["ut"] or new != order["inn"]):
        return cancel("Rangeringen endret seg")
    a = positions[old]
    out, into = fresh[old], fresh[new]
    t1, t2 = (datetime.fromisoformat(q["tid"]) for q in (out, into))
    if abs(t2-t1) > timedelta(minutes=5):
        return
    gross = money(a["antall"] * out["kurs"])
    value, blocked = guard(p, positions, now)
    if blocked or out["siste_volum"] < a["antall"]:
        return cancel(blocked or "For lite dokumentert salgsvolum")
    n, reason, info = assess(p,new,prices[new],moves[new],score(events,new),
                             previous_prices.get(new),value-commission(gross),
                             p["kontanter"]+gross-commission(gross),commission,
                             extra_fee=commission(gross), ceiling=min(4000,gross-commission(gross)))
    if not n or n > into["siste_volum"]:
        return cancel(reason if not n else "For lite dokumentert kjøpsvolum")
    into["analyse"] = info
    p["kurser"][new]["analyse"] = info
    cost = money(n*into["kurs"])
    fees = commission(cost)+commission(gross)
    gap = grades[new]["sum"]-grades[old]["sum"]
    flat = weak(old)[1]
    edge = moves[new]-moves[old]
    if trial:
        spread=100*(estimated_spread(prices[new])+estimated_spread(prices[old]))/2
        if (not flat and (moves[old]>=0 or grades[old]["moment"]>=0)
                or cost*(edge-spread)/100<fees+commission(cost)
                or info["netto"]<commission(cost)/2):
            return cancel("For liten nettofordel ved bytte")
    if gap < (15 if flat else 20) or cost*(edge-.5)/100 <= fees:
        return cancel("For liten forskjell etter kurtasje")
    reason = (f"Rotasjon {old} → {new} · {grades[old]['sum']} mot {grades[new]['sum']} poeng"
              f" · kursforskjell {edge:.2f} prosentpoeng · kurtasje {fees:.2f} kr")
    if flat:
        reason += " · liten bevegelse i to børsdager"
    if not order:
        state["ordre"] = dict(ut=old, inn=new, opprettet=now.isoformat(), kurs=out["kurs"],
                              limit=a["salgslimit"], grunn=reason)
        return
    if t1 <= datetime.fromisoformat(order["opprettet"]) or t2 < t1 or out["kurs"] < order["limit"]:
        return

    # Begge ben er bekreftet. Ingen reservasjon krediteres før nå.
    balance = money(gross-cost-fees)
    if balance < 0:
        return cancel("Utilstrekkelig dekning")
    p["kontanter"] = money(p["kontanter"]+balance)
    del positions[old]
    positions[new] = dict(ticker=new, antall=n, inngang=into["kurs"], **p["kurser"][new])
    protect(positions[new], into["kurs"])
    for key, kind, qty, amount, extra in (
        (old, "Salg", a["antall"], gross, dict(inngang=a["inngang"], ordre=order, **({"utdelt":a["utdelt"]} if "utdelt" in a else {}))),
        (new, "Kjøp", n, cost, {}),
    ):
        p["handler"].append(dict(ticker=key, type=kind, antall=qty, grunn=reason,
                                 detalj=" · simulert bytte", kontroll=now.isoformat(),
                                 kurtasje=commission(amount), poeng=score(events,key),
                                 endring=fresh[key]["endring"], bytte=day,
                                 kilder=[e for e in events if e["mal"] in ("Marked",key) and e["poeng"]],
                                 **extra, **p["kurser"][key]))
        fresh[key]["signal"] = kind+" · "+reason
    state.setdefault("bytter", {})[day] = dict(ut=old, inn=new, solgt=a["antall"], kjopt=n,
        rest=balance, tid=into["tid"], grunn=reason, rangering=[grades[old], grades[new]])
    del state["ordre"]


def results(p, now, evening, prices, money):
    day = str(now.date())
    swaps = p["rotasjon"].get("bytter", {})
    s = swaps.get(day)
    if evening:
        for a in p["beholdning"]:
            k = a["ticker"]
            if k in prices and p["referanse"].get(k) and not any(
                    h["ticker"] == k and h["tid"][:10] == day for h in p["handler"]):
                changes = a.setdefault("dagsendringer", {})
                changes[day] = 100*(prices[k]["kurs"]/p["referanse"][k]-1)
                a["dagsendringer"] = dict(sorted(changes.items())[-2:])
    if evening and s and "forskjell" not in s:
        sales = [h for h in p["handler"] if h["ticker"] == s["inn"]
                     and h["type"] == "Salg" and s["tid"] < h["tid"] and h["tid"][:10] == day]
        def late(k):
            return k in prices and prices[k]["tid"] > s["tid"] and prices[k]["tid"][:10] == day
        remaining = s["kjopt"] - sum(h["antall"] for h in sales)
        if late(s["ut"]) and (not remaining or late(s["inn"])):
            held = money(s["solgt"]*prices[s["ut"]]["kurs"])
            actual = sum(money(h["antall"]*h["kurs"])-h["kurtasje"] for h in sales)
            if remaining:
                actual += money(remaining*prices[s["inn"]]["kurs"])
            s.update(forskjell=money(actual+s["rest"]-held), beholdt=held,
                     ut_tid=prices[s["ut"]]["tid"], inn_tid=(prices[s["inn"]] if remaining else sales[-1])["tid"])
    values = [x["forskjell"] for x in swaps.values() if "forskjell" in x]
    return dict(antall=len(swaps), malt=len(values), bedre=sum(v>0 for v in values),
                netto=money(sum(values)) if values else None, dagens=s,
                avbrutt=p["rotasjon"].get("sist_avbrutt"))
