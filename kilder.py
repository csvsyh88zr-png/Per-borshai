"""Koble kun entydige XOSL-identiteter. Behold interne porteføljenøkler."""
import html
import json
import re
from datetime import datetime

DNB = "https://www.dnb.no/en/markets/shares/si-systematic-internaliser"
NEWSWEB = ("https://allemannsdata.com/wiki/api/v1/kilder/newsweb/"
           "search_announcements?market=XOSL&limit=5&offset=0")


def identities(raw, shares, observed):
    found = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", raw.decode(), re.S | re.I):
        cells = [" ".join(html.unescape(re.sub("<[^>]+>", "", x)).split())
                 for x in re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S | re.I)]
        if len(cells) != 6:
            continue
        ticker, code, name, isin, currency, mic = cells
        key = shares.get(isin, isin)
        if (mic == "XOSL" and currency == "NOK" and key in observed and name
                and code == ticker+" NO Equity" and re.fullmatch(r"[A-Z0-9.]+", ticker)
                and shares.get(isin, ticker) == ticker):
            found.setdefault(key, set()).add((ticker, name, isin))
    if not found:
        raise ValueError("Ingen verifiserte identiteter")
    return {k: dict(ticker=t, navn=n, isin=i) for k, values in found.items()
            if len(values) == 1 for t, n, i in values}


def announcements(raw, names, event):
    data = json.loads(raw)
    if data["source"] != "newsweb":
        raise ValueError("Ukjent kilde")
    retrieved = datetime.fromisoformat(data["_meta"]["retrieved_at"])
    rows = data["data"]["announcements"]
    if not isinstance(rows, list) or not retrieved.tzinfo:
        raise ValueError("Ukjent format")
    for row in rows:
        keys = [k for k, v in names.items() if v["ticker"] == row["issuer_sign"]]
        url = row["url"]
        stamp = datetime.fromisoformat(row["published"])
        if (len(keys) != 1 or "XOSL" not in row["markets"] or not stamp.tzinfo
                or stamp > retrieved or type(row["id"]) is not int
                or url != f'https://newsweb.oslobors.no/message/{row["id"]}'):
            continue
        item = event(keys[0], f'NewsWeb · {row["issuer_sign"]} · {row["id"]}',
                     url, stamp, row["title"])
        item.update(kilde="Oslo Børs (Euronext) via Allemannsdata", tillit=.9,
                    hentet=retrieved.isoformat())
        yield item
