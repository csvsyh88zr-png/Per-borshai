"""OSEBX GR. Sammenlign datomerkede sluttverdier, aldri interpolerte kurser."""
from datetime import date, datetime, timedelta
from rapport import benchmark
import json
import math
import os
from urllib.parse import urlparse

ISIN = "NO0007035327"


def public_url(url):
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme == "https" and parsed.hostname and not (
        parsed.username or parsed.password or parsed.query or parsed.fragment)


def verified(data, now, close):
    if (data["symbol"], data["isin"], data["currency"]) != ("OSEBX", ISIN, "NOK"):
        raise ValueError("Feil indeks")
    result = {}
    for key, level in data["closes"].items():
        day = date.fromisoformat(key)
        stamp = datetime.fromisoformat(data["timestamps"][key])
        local = stamp.astimezone(now.tzinfo)
        if (not stamp.tzinfo or local.date() != day or stamp > now or not close(day)
                or local.hour*60+local.minute < close(day)
                or type(level) not in (int,float) or not math.isfinite(level) or level <= 0):
            raise ValueError("Ugyldig sluttverdi")
        result[day.isoformat()] = dict(kurs=level, tid=local.isoformat())
    return result


def series(history, index, start, end, capital, close):
    base = index.get(str(start))
    points = []
    day = start
    while day <= end:
        key = str(day)
        if close(day):
            value = capital if day == start else history.get(key, {}).get("verdi")
            observation = index.get(key)
            equivalent = percent = None
            if base and observation:
                percent = 100 * (observation["kurs"] / base["kurs"] - 1)
                equivalent = round(capital * observation["kurs"] / base["kurs"], 2)
            points.append(dict(dato=key, verdi=value, indeks=equivalent, indeksprosent=percent,
                               tid=observation["tid"] if observation else None))
        day += timedelta(days=1)
    return points


def comparison(p, now, evening, get, close, previous, index_file=None):
    if not p["handler"]:
        return dict(status="Ingen første handel å knytte sammenligningen til.")
    start = previous(datetime.fromisoformat(p["handler"][0]["tid"]).date())
    today = now.date()
    end = today if evening else previous(today)
    url = os.getenv("OSEBX_URL", "")
    status = "Ingen godkjent OSEBX-kilde er tilkoblet."
    index = {}
    info = {}
    if os.getenv("OSEBX_AUTHORIZED") == "1" and public_url(url):
        info["kilde"] = url
        try:
            saved = json.loads(index_file.read_text()) if index_file else {}
            if saved.get("kilde") == url:
                index = verified(saved, now, close)
            if evening and str(end) not in index:
                incoming = verified(json.loads(get(url)), now, close)
                index.update({k: v for k, v in incoming.items() if str(start) <= k <= str(end)})
                info["hentet"] = now.isoformat()
                if index_file and index:
                    data = dict(kilde=url, symbol="OSEBX", isin=ISIN, currency="NOK",
                                closes={k: v["kurs"] for k, v in index.items()},
                                timestamps={k: v["tid"] for k, v in index.items()})
                    index_file.write_text(json.dumps(data, indent=2, sort_keys=True)+"\n")
            status = "" if str(end) in index else "Siste sluttverdi mangler."
            if str(start) not in index:
                status = "Indeksverdien ved oppstart mangler."
        except Exception:
            status = "OSEBX kunne ikke hentes eller valideres."
    history = p.get("dagshistorikk", {})
    points = series(history, index, start, end, p["startkapital"], close)
    last = index.get(str(end))
    if last:
        info.update(slutt=last["kurs"],tid=last["tid"])
    levels = {key:row["kurs"] for key,row in index.items()}
    rates = benchmark(dict(symbol="OSEBX",currency="NOK",closes=levels),
                      str(end),str(previous(end)),str(start)) or {}
    # Bruk urundede indeksnivåer også når historikken kommer forsinket.
    for point in points:
        key = point["dato"]
        prior = str(previous(date.fromisoformat(key)))
        if key in history and key in levels and prior in levels:
            point["dag"] = 100 * (levels[key] / levels[prior] - 1)
    comparable = bool(points and points[-1]["verdi"] is not None)
    return dict(info, status=status, serie=points, fra=str(start), dato=str(end),
                dag=rates.get("dag"), total=rates.get("total"), sammenlignbar=comparable)
