"""Frys beslutningsgrunnlaget før åpning og mål samme utvalg etterpå."""
from datetime import date, datetime
import json
from math import isfinite
from zoneinfo import ZoneInfo
from statistics import median
from analyse import score

OSLO = ZoneInfo("Europe/Oslo")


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
        picks.append(dict(key=key, **identity, retning="opp", kurs=price, tid=quote["tid"], fra=base,
                          endring=move, poeng=points, nyheter=news, risiko=risk,
                          grunner=reasons or ["Flere positive meldinger, oppgang under 4 % og ingen negativ samlet markedsvekt."]))
    return sorted(picks, key=lambda x: (-(x["endring"]+x["poeng"]), x["ticker"]))[:5]


def morning_on(report, day):
    try:
        stamp = datetime.strptime(report["tid"], "%d.%m.%Y %H:%M")
    except (TypeError, KeyError, ValueError):
        return False
    picks = report.get("utvalg")
    if (stamp.date() != day or stamp.hour >= 9 or report.get("dato", str(day)) != str(day)
            or not isinstance(picks, list)):
        return False
    keys = [x.get("key") for x in picks if isinstance(x, dict)]
    return (len(keys) == len(picks) and all(isinstance(k, str) and k for k in keys)
            and len(set(keys)) == len(keys))


def accuracy(hits, count):
    return dict(treff=hits, antall=count, prosent=round(100*hits/count, 2) if count else None)


def outcome(pick, price, legacy):
    base = pick.get("kurs")
    # Det opprinnelige morgenutvalget forventet alltid videre oppgang.
    direction = pick.get("retning", "opp" if legacy else None)
    if direction not in ("opp", "ned") or not all(
            type(x) in (int, float) and isfinite(x) and x > 0 for x in (base, price)):
        return None, None
    return 100*(price/base-1), (price > base if direction == "opp" else price < base)


def follow_up(morning, day, observations):
    if not morning_on(morning, day):
        return None
    results = []
    for pick in morning["utvalg"]:
        quote = observations.get(pick["key"])
        try:
            stamp = datetime.fromisoformat(quote["tid"])
            if not stamp.tzinfo or stamp.astimezone(OSLO).date() != day:
                quote = None
        except (KeyError, TypeError, ValueError):
            quote = None
        change, hit = outcome(pick, quote.get("kurs") if quote else None, "dato" not in morning)
        results.append(dict(aksje=pick, siste=quote if hit is not None else None,
                            endring=change, treff=hit))
    measured = [x["treff"] for x in results if x["treff"] is not None]
    return dict(tid=morning["tid"], resultater=results, **accuracy(sum(measured), len(measured)))


def archived(directory, day, kind):
    path = directory / f"{day}-{kind}.json"
    try:
        report = json.loads(path.read_text())
        stamp = datetime.strptime(report["tid"], "%d.%m.%Y %H:%M")
        if stamp.date() == day:
            return report
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return None


def recover_accuracy(history, directory, before):
    """Bruk kun låste forhåndsvalg og samme dags arkiverte kveldspriser."""
    for path in directory.glob("????-??-??-morgen.json"):
        key = path.name[:10]
        if key in history or key >= str(before):
            continue
        try:
            day = date.fromisoformat(key)
        except ValueError:
            continue
        morning = archived(directory, day, "morgen")
        if not morning_on(morning, day):
            continue
        evening = archived(directory, day, "kveld")
        if not evening or evening["tid"][-5:] < "17:30":
            continue
        prices = evening.get("kurser")
        if not isinstance(prices, dict):
            continue
        outcomes = [outcome(pick, prices.get(pick["key"]), "dato" not in morning)[1]
                    for pick in morning["utvalg"]]
        measured = [hit for hit in outcomes if hit is not None]
        history[key] = accuracy(sum(measured), len(measured))


def review_day(p, report, day, prices, directory):
    history = p.setdefault("morgentreff", {})
    morning = p.get("morgen")
    if directory is not None:
        recover_accuracy(history, directory, day)
        if (directory / f"{day}-morgen.json").exists():
            morning = archived(directory, day, "morgen")
            if morning:
                p["morgen"] = morning
    result = report["oppfolging"] = follow_up(morning, day, prices)
    if result is not None:
        history.setdefault(str(day), accuracy(result["treff"], result["antall"]))
    elif morning and morning.get("tid", "").startswith(day.strftime("%d.%m.%Y ")):
        report["uten_utvalg"] = morning["tid"]
    days = [row for key, row in history.items() if key <= str(day)]
    report["samlet_morgentreff"] = accuracy(sum(x["treff"] for x in days),
                                           sum(x["antall"] for x in days))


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


def dashboard(report, p, observations):
    report.update(startkapital=p["startkapital"], dagstart=p["dagstart"],
                  kurtasje=round(sum(h.get("kurtasje", 0) for h in p["handler"]), 2))
    stamps = [q["tid"] for q in observations.values()]
    report["siste_tid"] = max(stamps, default=None)
