"""Per-BørsHai – kun simulering. Alle beløp i NOK."""
from rapport import breadth, shortlist, follow_up
from valuta import rates
from kilder import DNB, identities
import csv
import io
import json
import math
import os
import re
import urllib.request
from analyse import archive, collect, evaluate, score, MARKET
from datetime import datetime, date, timedelta
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

OSLO = ZoneInfo("Europe/Oslo")
BASE = "https://marketdata.euronext.com/data-reporting-service/trades-file/download/EQUITIES/"
SHARES = dict(zip(
    "NO0010096985 NO0011202772 NO0010345853 NO0010161896 NO0010196140 NO0005052605 NO0003079709 NO0003053605 NO0003054108 NO0003733800".split(),
    "EQNR VAR AKRBP DNB NAS NHY KIT STB MOWI ORK".split(), strict=True))


SHARES["CY0200352116"] = "FRO"


def close(day):
    # Gregorian Easter (Meeus)
    y = day.year
    a, b, c = y % 19, y // 100, y % 100
    h = (19*a + b - b//4 - (b-(b+8)//25+1)//3 + 15) % 30
    l = (32 + 2*(b%4) + 2*(c//4) - h - c%4) % 7
    n = h + l - 7*((a + 11*h + 22*l)//451) + 114
    offset = (day - date(y, n//31, n%31+1)).days
    if (day.weekday() >= 5 or offset in (-3, -2, 1, 39, 50)
            or day.strftime("%m%d") in "0101 0501 0517 1224 1225 1226 1231".split()):
        return 0
    return 790 if offset == -4 else 990


def previous(day):
    day -= timedelta(days=1)
    while not close(day):
        day -= timedelta(days=1)
    return day


def fetch(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": "Per-BorsHai/1.0 github.com/csvsyh88zr-png/Per-borshai"})
    with urllib.request.urlopen(request, timeout=35) as response:
        return response.read(32_000_000)


def quotes(data, day, cutoff):
    latest = {}
    first = {}
    with ZipFile(io.BytesIO(data)) as archive:
        entry = archive.getinfo("Trades_Equities.csv")
        if entry.file_size > 180_000_000:
            raise ValueError("For stor fil")
        with io.TextIOWrapper(archive.open(entry), encoding="utf-8-sig") as stream:
            next(stream)
            for row in csv.DictReader(stream):
                isin = row["MifidInstrumentID"]
                if not re.fullmatch("[A-Z]{2}[A-Z0-9]{9}[0-9]", isin):
                    continue
                key = SHARES.get(isin, isin)
                if not key or (row["Venue"], row["MifidCurrency"], row["MifidPriceNotation"],
                               row["MmtModificationIndicator"], row["MmtMarketMechanism"]) != (
                                   "XOSL", "NOK", "MONE", "-", "1"):
                    continue
                at = datetime.fromisoformat(row["TradingDateTime"]).astimezone(OSLO)
                price = float(row["MifidPrice"])
                if (at.date() == day and at <= cutoff and 540 <= at.hour*60+at.minute < close(day)
                        and math.isfinite(price) and price > 0 and float(row["MifidQuantity"]) > 0):
                    if key not in first or at < first[key][0]:
                        first[key] = (at, price)
                    if key in latest and latest[key]["tid"] > at.isoformat():
                        continue
                    latest[key] = dict(kurs=price, tid=at.isoformat())
    for key, q in latest.items():
        q["forste"] = first[key][1]
    return latest


def money(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01")))


def commission(amount):
    return money(max(29, amount * .0015))


def stop_level(entry, high):
    return high*.98 if high >= entry*1.04 else entry*.97


def process(p, now, prices, trade):
    positions = {a["ticker"]: a for a in p["beholdning"]}
    signals = []
    events = p.get("hendelser", [])

    def priority(key):
        ref = p["referanse"].get(key)
        move = 100*(prices[key]["kurs"]/ref-1) if ref else 0
        return (key not in positions, -(move+score(events, key)), key)

    traded = {h["ticker"] for h in p["handler"] if h.get("tid","")[:10] == str(now.date())}
    for key in sorted(prices, key=priority):
        q = prices[key]
        price, stamp = q["kurs"], q["tid"]
        old = p["kurser"].get(key)
        if old and datetime.fromisoformat(old["tid"]) >= datetime.fromisoformat(stamp):
            continue
        p["kurser"][key] = q
        pos = positions.get(key)
        if pos:
            pos.update(q)
        if not trade or not timedelta(minutes=15) <= now - datetime.fromisoformat(stamp) <= timedelta(minutes=35):
            continue
        ref = p["referanse"].get(key)
        change = 100*(price/ref-1) if ref else None
        points = score(events, key)
        entry = max(.25, 1-points)
        exit_limit = min(-.25, -2-points)
        reason = "Avvent" if ref else "Mangler referanse"
        if change is not None and 1 <= change <= 5 and change < entry:
            reason = "Nyheter hever kjøpsgrensen"
        action = None
        if pos:
            reason = "Behold"
            pos["topp"] = max(pos["topp"], price)
            pos["stopp"] = stop_level(pos["inngang"], pos["topp"])
            if price <= pos["stopp"]:
                reason = "Stop-loss" if price < pos["inngang"] else "Gevinstsikring"
                action = "Salg"
            elif points <= -1.5:
                action, reason = "Salg", "Sterkt negativ nyhetsvekt"
            elif change is not None and change <= exit_limit:
                action, reason = "Salg", "Fall fra forrige børsdag"
        elif change is not None and entry <= change <= 5 and points > -1.5:
            if key in traded:
                reason = "Allerede handlet i dag"
            else:
                reason = "Kjøpssignal"
                budget = min(4000, p["kontanter"])
                count = max(0, int((budget - commission(budget)) / price))
                if len(positions) >= 5:
                    reason = "Fem posisjoner fylt"
                elif not count:
                    reason = "For lite disponibelt"
                else:
                    action = "Kjøp"
                    positions[key] = dict(ticker=key, antall=count, inngang=price,
                                          topp=price, stopp=price*.97, **q)
        if points <= -1.5 and not pos:
            reason = "Kjøpsstopp ved negative nyheter"
        detail = f" · nyheter {points:+.3f} · kjøp fra {entry:.2f} % · salg ved {exit_limit:.2f} %"
        if action:
            count = positions[key]["antall"]
            basis = {}
            if action == "Salg":
                basis["inngang"] = positions.pop(key)["inngang"]
            cost = money(price*count)
            p["kontanter"] = money(p["kontanter"] - commission(cost) + (cost if action == "Salg" else -cost))
            p["handler"].append(dict(ticker=key, type=action, grunn=reason, detalj=detail,
                                     antall=count, kurtasje=commission(cost), kontroll=now.isoformat(), poeng=points,
                                     endring=change, kilder=[x for x in events if x["poeng"] and
                                                            x["mal"] in ("Marked",key)], **basis, **q))
        reasons = p.setdefault("vurderinger", {})
        reasons[reason] = reasons.get(reason, 0)+1
        signals.append(dict(ticker=key, endring=round(change, 2) if change is not None else None,
                            signal=reason+detail, **q))
    p["beholdning"] = list(positions.values())
    p["signaler"] = signals
    p["statistikk"] = evaluate(p["handler"])
    value = money(p["kontanter"] + sum(money(x["kurs"]*x["antall"]) for x in positions.values()))
    p.update(portefoljeverdi=value, dagens_resultat=money(value-p["dagstart"]),
             avkastning=round((value/p["startkapital"]-1)*100, 3))
    if prices:
        p["historikk"] = (p["historikk"] + [[now.isoformat(), value]])[-2000:]


def update(p, now, get=fetch, schedule=""):
    day = now.date()
    minute = now.hour*60+now.minute
    end = close(day)
    if not end or minute < 497:
        return False
    def missing(kind):
        return not p.get(kind, {}).get("tid", "").startswith(now.strftime("%d.%m.%Y "))

    morning = minute < 1050 and missing("morgen")
    evening = minute >= 1050
    if (minute < 540 and not morning) or (evening and not missing("kveld")):
        return False
    if end+15 <= minute < 1050:
        return False
    errors = []

    def load(name, url, parse):
        try:
            result = parse(get(url))
            if result:
                return result
        except Exception as exc:
            print(name, type(exc).__name__)
        errors.append(name)
        return None

    p.setdefault("kurser", {})
    if p.get("dato") != str(day):
        p.update(dato=str(day), dagstart=p["portefoljeverdi"], referanse={}, vurderinger={},
                 kurser={x["ticker"]: p["kurser"][x["ticker"]] for x in p["beholdning"]
                         if x["ticker"] in p["kurser"]})
    cutoff = now - timedelta(minutes=15)
    prior = {}
    if not p["referanse"]:
        prior = load("Forrige børsdag", BASE+"PREVIOUS_TRADING_DAY/OSL",
                     lambda b: quotes(b, previous(day), cutoff)) or {}
        p["referanse"] = {k: q["kurs"] for k, q in prior.items()}
        p["apning"] = {k: q["forste"] for k, q in prior.items()}
        for key, q in prior.items():
            if p["kurser"].get(key, {}).get("tid", "") < q["tid"]:
                p["kurser"][key] = q
    if p.get("navnedato") != str(day):
        names = load("DNB · selskapsnavn", DNB, lambda raw: identities(
            raw, SHARES, set(p["kurser"]) | {x["ticker"] for x in p["handler"] + p["beholdning"]}))
        p["navn"] = names or {}
        if names:
            p["navnedato"] = str(day)
    collect(p, now, get, errors)
    prices = {}
    if minute >= 555:
        period = "CURRENT_TRADING_DAY" if evening else "LAST_HOUR"
        prices = load("Dagens kurser", BASE+period+"/OSL",
                      lambda b: quotes(b, day, cutoff)) or {}
    process(p, now, prices, minute < end)
    for a in p["beholdning"]:
        if minute >= 555 and (a["ticker"] not in prices or
                (not evening and now-datetime.fromisoformat(a["tid"]) > timedelta(minutes=35))):
            errors.append("Eldre verdsetting " + a["ticker"])
    if prices and p["referanse"]:
        missing = len(p["referanse"].keys()-prices.keys())
        if missing:
            errors.append(f"{missing} fra forrige børsdag uten ny kurs i uttrekket")
    p.update(feil=errors, sist_oppdatert=now.strftime("%d.%m.%Y %H:%M"))
    if morning or evening:
        p["morgen" if morning else "kveld"] = dict(
            navn=p["navn"], forsinket=minute > (525 if morning else 1050), vurderinger=p.get("vurderinger", {}), hendelser=p["hendelser"], statistikk=p["statistikk"], beholdning=p["beholdning"],
            kilde=MARKET, forrige=str(previous(day)), avkastning=p["avkastning"],
            tid=p["sist_oppdatert"], verdi=p["portefoljeverdi"], kontanter=p["kontanter"],
            resultat=p["dagens_resultat"], feil=errors, nyheter=p["nyheter"], meldinger=p["meldinger"],
            kurser=p["referanse"] if morning else {k:q["kurs"] for k,q in prices.items()},
            referanse=p.get("apning", {}) if morning else p["referanse"],
            handler=[h for h in p["handler"] if h["tid"][:10] == str(day)])
        report = p["morgen" if morning else "kveld"]
        report["bredde"] = breadth(report)
        report["valuta"] = rates(get, day, errors)
        if morning:
            report["utvalg"] = shortlist(report, prior) if minute < 540 and prior else None
        else:
            report["oppfolging"] = follow_up(p.get("morgen"), day, prices)
    return True


if __name__ == "__main__":
    path = Path("portfolio.json")
    state = json.loads(path.read_text())
    archive(state)
    if update(state, datetime.now(OSLO), schedule=os.getenv("SCHEDULE", "")):
        archive(state)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
