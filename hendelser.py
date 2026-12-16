"""Versjonerte, manuelt kontrollerte selskapsbegivenheter. Ingen friteksttolking."""
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
import json
import math
from risiko import isin_ok

BOOK = Path(__file__).with_name("selskapshendelser.json")
ISSUERS = {row["isin"]: row["nettsted"].strip().lower().removeprefix("www.").rstrip("/")
           for row in json.loads(BOOK.with_name("utstedere.json").read_text()).values()}
# Utstederens investorside og eget publiseringsdomene kan avvike fra registeret.
# Disse vertene er hentet fra IR-lenkene i kildekart.csv for de aktuelle posisjonene.
IR = {"NO0010000045":{"photocure.com"}, "NO0013751966":{"hexagonpurus.com"},
      "NO0010708605":{"eqva.no","ir.eqva.no"}, "NO0003679102":{"nrcgroup.com"}}
EXCHANGE = {"live.euronext.com", "www.euronext.com", "www.sec.gov"}


def verified(rows, now, universe):
    ids, dates = set(), set()
    for e in rows:
        code = e["isin"]
        ex = date.fromisoformat(e["ex"])
        checked = datetime.fromisoformat(e["kontrollert"])
        links = [urlsplit(url) for url in e["kilder"]]
        hosts = IR.get(code,set()) | {ISSUERS.get(code)}
        if (not isin_ok(code) or code not in universe or not checked.tzinfo
                or checked > now or checked.astimezone(now.tzinfo).date() >= ex
                or not e["id"] or e["id"] in ids or (code, ex) in dates
                or ex.isoformat() != e["ex"] or len(links) != 2
                or any(x.scheme != "https" or x.username or not x.hostname or
                       x.port or not x.path.strip("/") for x in links)
                or links[0].hostname.removeprefix("www.") not in hosts
                or links[1].hostname not in EXCHANGE):
            raise ValueError("Uavklart eller duplisert selskapsbegivenhet")
        ids.add(e["id"])
        dates.add((code, ex))
    return rows


def load(now, universe):
    # Historiske tester får aldri fremtidig informasjon.
    rows = json.loads(BOOK.read_text())
    known = [e for e in rows if datetime.fromisoformat(e["kontrollert"]) <= now]
    return verified(known, now, {r[0] for r in universe})


def terms(e, n):
    if e["type"] in ("splitt", "spleis"):
        old, new = e["gamle"], e["nye"]
        if (not all(type(i) is int and 0 < i <= 1000000 for i in (old, new))
                or old == new or (new > old) != (e["type"] == "splitt")):
            raise ValueError("Ugyldig forhold")
        if n * new % old:
            raise ValueError("Brøkaksjer må avstemmes")
        return n * new // old, old / new, 0
    if e["type"] in ("utbytte", "kapitalutdeling"):
        amount = e["nok"]
        payment = date.fromisoformat(e["betaling"])
        if (type(amount) not in (int, float) or not math.isfinite(amount) or amount <= 0
                or payment.isoformat() != e["betaling"] or e["betaling"] < e["ex"]):
            raise ValueError("Kontroller beløp og betalingsdag")
        return n, 1, amount
    raise ValueError("Vilkår krever manuell behandling")


def adjusted(value, ratio, dividend):
    price = round((value - dividend) * ratio, 10)
    if price <= 0 or not math.isfinite(price):
        raise ValueError("Uavklart kursgrunnlag")
    return price


def apply(p, now, rows, aliases, restored=False):
    day = now.date().isoformat()
    journal = p.setdefault("hendelsesbok", {})
    blocked = p.setdefault("sperret", {})
    current = {e["id"]:e for e in rows}
    for identifier, entry in journal.items():
        terms_now = current.get(identifier)
        if not terms_now or any(entry.get(k)!=v for k,v in terms_now.items()):
            blocked[entry["ticker"]] = "Endret hendelse krever avstemming"
    for e in sorted(rows, key=lambda x:x["ex"]):
        key = aliases.get(e["isin"], e["isin"])
        old = journal.get(e["id"])
        if e["ex"] > day or key in blocked:
            continue
        a = next((a for a in p["beholdning"] if a["ticker"] == key), None)
        n = a["antall"] if a else 0
        try:
            if old:
                if any(old.get(k) != v for k,v in e.items()):
                    raise ValueError("Endret hendelse krever avstemming")
                if not restored or e["ex"] != day:
                    continue
            elif day != e["ex"] or any(h["ticker"] == key and h["tid"][:10] >= day for h in p["handler"]):
                raise ValueError("Krever historisk avstemming")
            qty, ratio, dividend = terms(e, old["antall"] if old else n)
            # Ved forsinket levering av gårsdagens fil må bare referansene gjenopprettes.
            refs = [(p[field], adjusted(p[field][key], ratio, dividend))
                    for field in ("referanse", "apning") if key in p.get(field, {})]
            claim = float(round(Decimal(str(dividend))*n, 2))
            entry = dict(e, ticker=key, antall=n, krav=claim)
            if a and not old:
                changes = {k:adjusted(a[k], ratio, dividend)
                           for k in ("kurs","topp","stopp","salgslimit") if a.get(k)}
                base = a.get("sikringsgrunnlag", a["inngang"])
                changes.update(inngang=a["inngang"]*ratio, antall=qty,
                               sikringsgrunnlag=adjusted(base, ratio, dividend),
                               utdelt=round(a.get("utdelt",0)+claim, 2))
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            blocked[key] = str(exc)
            continue
        for mapping, value in refs:
            mapping[key] = value
        if old:
            continue
        if a:
            if "ordre" in a:
                entry["kansellert"] = a.pop("ordre")
            a.update(changes)
        p["kurser"].pop(key, None)
        rotation = p.get("rotasjon", {})
        order = rotation.get("ordre") or {}
        if key in (order.get("ut"), order.get("inn")):
            entry["bytte"] = rotation.pop("ordre")
        for record in p.get("radarlogg", {}).values():
            if record["ticker"] == key and "start" in record:
                record["avbrutt"] = day
        journal[e["id"]] = entry
    for item in journal.values():
        if (item["krav"] and item["betaling"] <= day and not item.get("betalt")
                and item["ticker"] not in blocked):
            p["kontanter"] = round(p["kontanter"]+item["krav"], 2)
            item["betalt"] = day
    p["fordringer"] = round(sum(x["krav"] for x in journal.values() if not x.get("betalt")), 2)
