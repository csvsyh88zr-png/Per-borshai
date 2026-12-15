"""Frys beslutningsgrunnlaget før åpning og mål samme utvalg etterpå."""
from datetime import datetime
from statistics import median
from analyse import score


def breadth(report):
    changes = [100*(price/report["referanse"][key]-1)
               for key, price in report["kurser"].items()
               if report.get("referanse", {}).get(key, 0) > 0 and price > 0]
    if not changes:
        return None
    return dict(antall=len(changes), opp=sum(x > 0 for x in changes),
                ned=sum(x < 0 for x in changes), median=median(changes))


def shortlist(report, observations):
    events = report["hendelser"]
    picks = []
    for key, price in report["kurser"].items():
        base = report["referanse"].get(key)
        identity = report["navn"].get(key)
        quote = observations.get(key)
        if not (base and identity and quote and quote["kurs"] == price
                and quote["tid"][:10] == report["forrige"] and 0 < price <= 3971):
            continue
        move = round(100*(price/base-1), 8)
        news = [x for x in events if x["mal"] == key]
        points = score(events, key)
        if not (1 <= move <= 5 and points >= 1 and any(x["poeng"] > 0 for x in news)
                and all(x["poeng"] >= 0 for x in news)):
            continue
        # Risiko gjelder signalets sårbarhet, ikke selskapets kredittrisiko.
        reasons = []
        if move >= 4:
            reasons.append("Kursen har allerede steget minst 4 % og ligger nær øvre kjøpsgrense.")
        if len({x["url"] for x in news if x["poeng"] > 0}) == 1:
            reasons.append("Bare én positiv selskapskilde støtter utvalget.")
        if score(events, "") < 0:
            reasons.append("Markedsnyhetene trekker i motsatt retning.")
        risk = ["Grønn", "Gul", "Rød"][min(2, len(reasons))]
        picks.append(dict(key=key, **identity, kurs=price, tid=quote["tid"], fra=base,
                          endring=move, poeng=points, nyheter=news, risiko=risk,
                          grunner=reasons or ["Flere positive meldinger, oppgang under 4 % og ingen negativ samlet markedsvekt."]))
    return sorted(picks, key=lambda x: (-(x["endring"]+x["poeng"]), x["ticker"]))[:5]


def follow_up(morning, day, observations):
    if (not morning or not morning["tid"].startswith(day.strftime("%d.%m.%Y "))
            or morning.get("utvalg") is None or morning["tid"][-5:] >= "09:00"):
        return None
    results = []
    for pick in morning["utvalg"]:
        quote = observations.get(pick["key"])
        if not quote or datetime.fromisoformat(quote["tid"]).date() != day:
            quote = None
        change = 100*(quote["kurs"]/pick["kurs"]-1) if quote else None
        results.append(dict(aksje=pick, siste=quote, endring=change))
    measured = [x["endring"] for x in results if x["endring"] is not None]
    return dict(tid=morning["tid"], resultater=results, antall=len(measured),
                treff=sum(x > 0 for x in measured))


def benchmark(data, day, previous, start):
    """Sammenlign bare datomerkede OSEBX-sluttverdier i NOK."""
    if data.get("symbol") != "OSEBX" or data.get("currency") != "NOK":
        return None
    from math import isfinite
    def value(date):
        n = data["closes"].get(date)
        return n if type(n) in (int,float) and isfinite(n) and n > 0 else None
    close = value(day)
    if close is None:
        return None
    def change(date):
        base = value(date)
        return 100*(close/base-1) if base else None
    return dict(dato=day, slutt=close, dag=change(previous), total=change(start), fra=start)


def dashboard(report, p, observations, day, previous, get, index_url):
    report.update(startkapital=p["startkapital"], dagstart=p["dagstart"],
                  kurtasje=round(sum(h.get("kurtasje", 0) for h in p["handler"]), 2))
    stamps = [q["tid"] for q in observations.values()]
    report["siste_tid"] = max(stamps, default=None)
    if not index_url.startswith("https://") or not p["handler"]:
        return
    import json
    try:
        start = previous(datetime.fromisoformat(p["handler"][0]["tid"]).date())
        result = benchmark(json.loads(get(index_url)), str(day), str(previous(day)), str(start))
        if result:
            report["osebx"] = dict(result, kilde=index_url)
    except (KeyError, TypeError, ValueError, OSError, AttributeError):
        report["feil"].append("Kunne ikke validere OSEBX")
