"""Per-BørsHai – kun simulering. Alle beløp i NOK."""
import csv
import io
import json
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, date, timedelta
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

OSLO = ZoneInfo("Europe/Oslo")
BASE = "https://marketdata.euronext.com/data-reporting-service/trades-file/download/EQUITIES/"
RSS = "https://www.norges-bank.no/RSS/Pressemeldinger---Norges-Bank/"
SEC = "https://data.sec.gov/submissions/CIK0001140625.json"
SHARES = dict(zip(
    "NO0010096985 NO0011202772 NO0010345853 NO0010161896 NO0010196140 NO0005052605 NO0003079709 NO0003053605 NO0003054108 NO0003733800".split(),
    "EQNR VAR AKRBP DNB NAS NHY KIT STB MOWI ORK".split(), strict=True))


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
    with ZipFile(io.BytesIO(data)) as archive:
        entry = archive.getinfo("Trades_Equities.csv")
        if entry.file_size > 180_000_000:
            raise ValueError("For stor fil")
        with io.TextIOWrapper(archive.open(entry), encoding="utf-8-sig") as stream:
            next(stream)
            for row in csv.DictReader(stream):
                key = SHARES.get(row["MifidInstrumentID"])
                if not key or (row["Venue"], row["MifidCurrency"], row["MifidPriceNotation"],
                               row["MmtModificationIndicator"], row["MmtMarketMechanism"]) != (
                                   "XOSL", "NOK", "MONE", "-", "1"):
                    continue
                at = datetime.fromisoformat(row["TradingDateTime"]).astimezone(OSLO)
                price = float(row["MifidPrice"])
                if (at.date() == day and at <= cutoff and 540 <= at.hour*60+at.minute < close(day)
                        and math.isfinite(price) and price > 0 and float(row["MifidQuantity"]) > 0
                        and (key not in latest or latest[key]["tid"] <= at.isoformat())):
                    latest[key] = dict(kurs=price, tid=at.isoformat())
    return latest


def news(data):
    return [[item.findtext("title"), item.findtext("link")] for item in
            ET.fromstring(data).findall("./channel/item")
            if (item.findtext("link") or "").startswith("https://www.norges-bank.no/")][:5]


def filings(data):
    rows = json.loads(data)["filings"]["recent"]
    return [[f"Equinor · {d} · {form}", "https://www.sec.gov/Archives/edgar/data/1140625/"
             + num.replace("-", "") + "/" + num + "-index.htm"]
            for d, form, num in zip(rows["filingDate"], rows["form"], rows["accessionNumber"])
            if form in ("6-K", "20-F") and re.fullmatch(r"\d{10}-\d{2}-\d{6}", num)][:5]


def money(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01")))


def stop_level(entry, high):
    return high*.98 if high >= entry*1.04 else entry*.97


def process(p, now, prices, trade):
    positions = {a["ticker"]: a for a in p["beholdning"]}
    signals = []
    for key, q in prices.items():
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
        reason = "Avvent"
        action = None
        if pos:
            pos["topp"] = max(pos["topp"], price)
            pos["stopp"] = stop_level(pos["inngang"], pos["topp"])
            if price <= pos["stopp"]:
                reason = "Stop-loss" if price < pos["inngang"] else "Gevinstsikring"
                action = "Salg"
            elif change is not None and change <= -2:
                action, reason = "Salg", "Fall fra forrige børsdag"
        elif change is not None and 1 <= change <= 5:
            if not any(h["ticker"] == key and h["tid"][:10] == stamp[:10] for h in p["handler"][-10:]):
                reason = "Kjøpssignal"
                count = int(min(4000, p["kontanter"]) / price)
                if count and len(positions) < 5:
                    action = "Kjøp"
                    positions[key] = dict(ticker=key, antall=count, inngang=price,
                                          topp=price, stopp=price*.97, **q)
        if action:
            count = positions[key]["antall"]
            if action == "Salg":
                del positions[key]
            cost = money(price*count)
            p["kontanter"] = money(p["kontanter"] + (cost if action == "Salg" else -cost))
            p["handler"].append(dict(ticker=key, type=action, grunn=reason,
                                     antall=count, kontroll=now.isoformat(), **q))
        signals.append(dict(ticker=key, endring=round(change, 2) if change is not None else None,
                            signal=reason, **q))
    p["beholdning"] = list(positions.values())
    p["signaler"] = signals
    value = money(p["kontanter"] + sum(money(x["kurs"]*x["antall"]) for x in positions.values()))
    p.update(portefoljeverdi=value, dagens_resultat=money(value-p["dagstart"]),
             avkastning=round((value/p["startkapital"]-1)*100, 3))
    if prices:
        p["historikk"] = (p["historikk"] + [[now.isoformat(), value]])[-2000:]


def update(p, now, get=fetch, schedule=""):
    day = now.date()
    minute = now.hour*60+now.minute
    end = close(day)
    if not end or minute < 525:
        return False
    morning = minute < 540 or schedule.startswith("45 8 ")
    evening = minute >= 1050
    if end < minute < 1050 and not (minute < end+15 and not schedule.startswith("30 17")):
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
        p.update(dato=str(day), dagstart=p["portefoljeverdi"], referanse={})
    cutoff = now - timedelta(minutes=15)
    if not p["referanse"]:
        prior = load("Forrige børsdag", BASE+"PREVIOUS_TRADING_DAY/OSL",
                     lambda b: quotes(b, previous(day), cutoff)) or {}
        p["referanse"] = {k: q["kurs"] for k, q in prior.items()}
        for key, q in prior.items():
            if p["kurser"].get(key, {}).get("tid", "") < q["tid"]:
                p["kurser"][key] = q
    if morning or evening or "nyheter" not in p or minute % 60 < 15:
        for key, url, parse in [("nyheter", RSS, news), ("meldinger", SEC, filings)]:
            p[key] = load(key, url, parse) or []
    prices = {}
    if minute >= 555 and not morning:
        period = "CURRENT_TRADING_DAY" if evening else "LAST_HOUR"
        prices = load("Dagens kurser", BASE+period+"/OSL",
                      lambda b: quotes(b, day, cutoff)) or {}
    process(p, now, prices, minute < end and not morning)
    for a in p["beholdning"]:
        if minute >= 555 and not morning and (a["ticker"] not in prices or
                (not evening and now-datetime.fromisoformat(a["tid"]) > timedelta(minutes=35))):
            errors.append("Eldre verdsetting " + a["ticker"])
    if prices and len(prices) < len(SHARES):
        errors.append(f"Kurser for {len(prices)} av {len(SHARES)} aksjer")
    p.update(feil=errors, sist_oppdatert=now.strftime("%d.%m.%Y %H:%M"))
    if morning or evening:
        p["morgen" if morning else "kveld"] = dict(
            tid=p["sist_oppdatert"], verdi=p["portefoljeverdi"], kontanter=p["kontanter"],
            resultat=p["dagens_resultat"], feil=errors, nyheter=p["nyheter"], meldinger=p["meldinger"],
            kurser=p["referanse"] if morning else {k:q["kurs"] for k,q in prices.items()},
            referanse=p["referanse"],
            handler=[h for h in p["handler"] if h["tid"][:10] == str(day)])
    return True


if __name__ == "__main__":
    path = Path("portfolio.json")
    state = json.loads(path.read_text())
    if update(state, datetime.now(OSLO), schedule=os.getenv("SCHEDULE", "")):
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
