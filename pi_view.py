"""Lesestatus for Pi-visningen, uten tilgang til ordrefunksjoner."""
from collections import Counter
import json
from pathlib import Path
import sqlite3

from pi_index import overlay
from pi_signals import evaluate
from pi_risk import paired
from pi_text import MODEL


def portfolio(root, original):
    latest = root/"current"
    return (latest if latest.is_file() else original).read_bytes()


def enrich(root, original):
    p = json.loads(portfolio(root, original))
    try:
        overlay(p, json.loads((root/"index.json").read_text()))
    except (OSError, ValueError, TypeError, KeyError):
        p["osebx"]["status"] = "Lokal indeks utilgjengelig"
    p["pi_risk"] = paired(p["osebx"]["serie"])
    return p


def status(root, original):
    data = json.loads((root/"radar.json").read_text())
    p = enrich(root, original)
    data["signals"] = evaluate(p.get("pi_signaler", {}), {x["dato"]:x["slutt"] for x in p["osebx"]["serie"] if x.get("slutt")})
    blocked = Counter(x["grunn"] for x in p.get("avvist", {}).get(p["dato"], {}).values())
    data.update(risk=p["pi_risk"], invested=100*(1-p["kontanter"]/p["portefoljeverdi"])
                if p["portefoljeverdi"]>0 else None, positions=len(p["beholdning"]),
                day=p["dato"], blocked=blocked.most_common(3))
    if (root/"text.json").exists():
        data["text"] = json.loads((root/"text.json").read_text())
        with sqlite3.connect((root/"news.sqlite").as_uri()+"?mode=ro", uri=True) as c:
            for item in data.get("items", []):
                row = c.execute("""SELECT label FROM labels l JOIN news n ON n.rowid=l.article
                    WHERE n.url=? AND n.title=? AND n.published=? AND l.engine=?""",
                    (item["url"],item["title"],item["published"],MODEL)).fetchone()
                if row:
                    item["topic"] = row[0]
    return data
