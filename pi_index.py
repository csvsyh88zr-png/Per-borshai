"""Private OSEBX GR sluttkurser fra Euronext sitt eksportskjema."""
import csv
import io
import json
import math
import os
from datetime import datetime, timedelta
from pathlib import Path
from urllib.request import urlopen
from zoneinfo import ZoneInfo

OSLO = ZoneInfo("Europe/Oslo")
URL = ("https://live.euronext.com/en/ajax/AwlHistoricalPrice/getFullDownloadAjax/"
       "NO0007035327-XOSL?format=csv&separator=comma&dateFormat=Y-m-d")


def parse_csv(raw, today):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";")
    if next(rows) != ["Historical Data"]:
        raise ValueError("Format")
    next(rows)
    if next(rows) != ["NO0007035327"] or next(rows)[:6] != [
        "Date", "Open", "High", "Low", "Last", "Close"
    ]:
        raise ValueError("Feil indeks eller kolonner")
    results = {}
    for row in rows:
        if not row:
            continue
        day = datetime.strptime(row[0], "%d/%m/%Y").date()
        if day >= today:
            continue
        level = float(row[5])
        if not math.isfinite(level) or level <= 0 or results.setdefault(str(day), level) != level:
            raise ValueError("Ugyldig sluttverdi")
    if not results:
        raise ValueError("Ingen sluttkurser")
    return results


def refresh():
    now = datetime.now(OSLO)
    cache = Path("index.json")
    if cache.exists() and 0 <= now.timestamp()-cache.stat().st_mtime < 21600:
        return
    with urlopen(URL, timeout=15) as res:
        raw = res.read(1000001)
        if len(raw) > 1000000 or res.url != URL:
            raise ValueError("Uventet eksport")
    levels = parse_csv(raw, now.date())
    if cache.exists():
        old = json.loads(cache.read_text())["levels"]
        if max(levels) < max(old):
            raise ValueError("Eldre eksport")
        levels = {**old, **levels}
    Path("index.tmp").write_text(json.dumps(dict(levels=levels, ts=now.isoformat())))
    os.replace("index.tmp", cache)


def overlay(p, cache):
    index = p["osebx"]
    points = index["serie"]
    if not points or any(x.get("slutt") is not None for x in points):
        return p
    levels = cache["levels"]
    def change(a, b):
        return 100*(a/b-1) if a and b else None
    base = levels.get(points[0]["dato"])
    for x in points:
        n = levels.get(x["dato"])
        x.update(slutt=n, eod=bool(n), indeksprosent=change(n, base),
                 indeks=round(p["startkapital"]*n/base, 2) if n and base else None)
    end = points[-1]
    old = datetime.now(OSLO)-datetime.fromisoformat(cache["ts"]) > timedelta(hours=8)
    index.update(kilde=URL, hentet=cache["ts"], dato=end["dato"],
                 total=end["indeksprosent"], sammenlignbar=end["indeksprosent"] is not None,
                 dag=change(end["slutt"], points[-2]["slutt"]) if len(points)>1 else None,
                 status=("Utdatert kildekontroll. " if old else "") +
                 "Euronext · sluttkurser til og med foregående kalenderdag. Hull beholdes.")
    return p
