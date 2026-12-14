"""Offentlige referansekurser. Benyttes bare i rapportene."""
import csv
import io
import math
import xml.etree.ElementTree as ET
from datetime import date


def usd(raw):
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"):
        if (row["BASE_CUR"], row["QUOTE_CUR"], row["UNIT_MULT"]) == ("USD", "NOK", "0"):
            yield row["TIME_PERIOD"], float(row["OBS_VALUE"])


def eur(raw):
    for day in ET.fromstring(raw).findall(".//{*}Cube[@time]"):
        for row in day.findall("{*}Cube[@currency='NOK']"):
            yield day.attrib["time"], float(row.attrib["rate"])


SOURCES = [
    ("USD", "Norges Bank", "https://data.norges-bank.no/api/data/EXR/B.USD.NOK.SP?format=csv&lastNObservations=2", usd),
    ("EUR", "Den europeiske sentralbanken (ECB)", "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml", eur),
]


def rates(get, today, errors):
    result = []
    for currency, source, url, parse in SOURCES:
        try:
            rows = sorted({day: value for day, value in parse(get(url))
                           if 0 <= (today-date.fromisoformat(day)).days <= 10
                           and math.isfinite(value) and value > 0}.items())
            if len(rows) < 2 or (today-date.fromisoformat(rows[-1][0])).days > 5:
                raise ValueError
            result.append(dict(valuta=currency, kilde=source, url=url, verdier=rows[-2:]))
        except Exception:
            errors.append(f"{currency}/NOK · mangler ferske referansekurser fra {source}")
    return result
