"""OSEBX GR. Sammenlign datomerkede sluttverdier, aldri interpolerte kurser."""
from datetime import date, datetime, timedelta
from rapport import benchmark
import csv
import json
import re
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


def manual_closes(path, start, now, close):
    """Les det versjonerte CSV-arkivet uten å tildele manuelle tall et fiktivt klokkeslett."""
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        first = source.readline()
        source.seek(0)
        reader = csv.reader(source, delimiter=";" if ";" in first else ",", strict=True)
        for line, cells in enumerate(reader, 1):
            if not cells:
                continue
            day_text, value = (cell.strip() for cell in cells)
            if (line == 1 and day_text.lower() in ("dato", "date")
                    and value.lower() in ("sluttverdi", "sluttkurs", "close", "osebx")):
                continue
            day = (datetime.strptime(day_text, "%d.%m.%Y").date() if "." in day_text
                   else date.fromisoformat(day_text))
            if (not start <= day <= now.date() or not close(day)
                    or day == now.date() and now.hour*60+now.minute < close(day)
                    or not re.fullmatch(r"[0-9]+([.,][0-9]+)?", value)):
                raise ValueError("Ugyldig børsdag eller sluttverdi")
            level = float(value.replace(",", "."))
            if not math.isfinite(level) or level <= 0 or rows.get(str(day), level) != level:
                raise ValueError("Ugyldig eller motstridende sluttverdi")
            rows[str(day)] = level
    return rows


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
                               slutt=observation["kurs"] if observation else None,
                               manuell=bool(observation and observation.get("manuell")),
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
    errors = []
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
        except Exception:
            errors.append("OSEBX kunne ikke hentes eller valideres.")
    # Hold publisert CSV adskilt fra leverandørens mellomlager og tillatelser.
    if index_file:
        manual = index_file.with_name("osebx-manuell.csv")
        if manual.exists():
            try:
                levels = manual_closes(manual, start, now, close)
                for key, level in levels.items():
                    if key <= str(end) and key not in index:
                        index[key] = dict(kurs=level, tid=None, manuell=True)
                        info["manuell"] = True
            except (OSError, ValueError, csv.Error):
                errors.append("Manuell OSEBX-fil kunne ikke leses eller valideres.")
    if not index and not info and not errors:
        errors.append("Ingen godkjent OSEBX-kilde er tilkoblet.")
    elif str(start) not in index:
        errors.append("Indeksverdien ved oppstart mangler.")
    elif str(end) not in index:
        errors.append("Siste sluttverdi mangler.")
    status = " ".join(errors)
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
