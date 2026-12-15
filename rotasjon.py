"""Simulerte bytter. Kun nye observasjoner fra samme uttrekk."""
from datetime import datetime, timedelta
from analyse import score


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


def rotate(p, positions, fresh, prices, now, trade, previous, money, commission, protect):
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
    if any(a.get("ordre") for a in positions.values()) or len(positions) < 5:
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
    budget = min(4000, gross-commission(gross))
    n = int((budget-commission(budget))/into["kurs"])
    if n < 1:
        return cancel("For lite salgsproveny")
    cost = money(n*into["kurs"])
    fees = commission(cost)+commission(gross)
    gap = grades[new]["sum"]-grades[old]["sum"]
    flat = weak(old)[1]
    edge = moves[new]-moves[old]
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
        (old, "Salg", a["antall"], gross, dict(inngang=a["inngang"], ordre=order)),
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
        sold = next((h for h in p["handler"] if h["ticker"] == s["inn"]
                     and h["type"] == "Salg" and s["tid"] < h["tid"] and h["tid"][:10] == day), None)
        def late(k):
            return k in prices and prices[k]["tid"] > s["tid"] and prices[k]["tid"][:10] == day
        if late(s["ut"]) and (sold or late(s["inn"])):
            held = money(s["solgt"]*prices[s["ut"]]["kurs"])
            actual = (money(sold["antall"]*sold["kurs"])-sold["kurtasje"] if sold
                      else money(s["kjopt"]*prices[s["inn"]]["kurs"]))
            s.update(forskjell=money(actual+s["rest"]-held), beholdt=held,
                     ut_tid=prices[s["ut"]]["tid"], inn_tid=(sold or prices[s["inn"]])["tid"])
    values = [x["forskjell"] for x in swaps.values() if "forskjell" in x]
    return dict(antall=len(swaps), malt=len(values), bedre=sum(v>0 for v in values),
                netto=money(sum(values)) if values else None, dagens=s,
                avbrutt=p["rotasjon"].get("sist_avbrutt"))
