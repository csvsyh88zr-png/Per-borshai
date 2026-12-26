"""Per-BørsHai – kun simulering. Alle beløp i NOK."""
from risiko import assess, guard, quality, isin_ok, lessons
from rotasjon import rotate, results
from indeks import comparison
from rapport import archived, dashboard, breadth, shortlist, review_day
from valuta import rates
from kilder import DNB, identities
from copy import deepcopy
import kapital
import radar
import forsok
import hendelser
import offentlige
from analyse import news_lists
import csv
import io
import json
import math
import os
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
    data=offentlige.ted_body(datetime.now(OSLO).date()) if url==offentlige.TED else None
    request = urllib.request.Request(url, data=data, headers={
        "User-Agent": "Per-BorsHai/1.0 github.com/csvsyh88zr-png/Per-borshai"})
    if data:
        request.add_header("Content-Type","application/json")
    with urllib.request.urlopen(request, timeout=35) as response:
        return response.read(32_000_000)


def quotes(data, day, cutoff, holdings=(), observations=None, tape=None):
    extra={isin:mic for isin,mic,*_ in radar.UNIVERSE if mic in ("MERK","XOAS")}
    since = {a["ticker"]: datetime.fromisoformat(a["tid"]) for a in holdings}
    accepted = {}
    stats = {}
    highs = {}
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
                if isin not in accepted:
                    accepted[isin] = isin_ok(isin)
                if not accepted[isin]:
                    continue
                key = SHARES.get(isin, isin)
                venue=row["Venue"]
                if venue!="XOSL" and (observations is None or extra.get(isin)!=venue):
                    continue
                if not key or (row["MifidCurrency"], row["MifidPriceNotation"],
                               row["MmtModificationIndicator"], row["MmtMarketMechanism"]) != (
                                   "NOK", "MONE", "-", "1"):
                    continue
                try:
                    at = datetime.fromisoformat(row["TradingDateTime"])
                    if not at.tzinfo:
                        continue
                    at = at.astimezone(OSLO)
                    if "PublicationDateTime" in row or tape is not None:
                        published=datetime.fromisoformat(row.get("PublicationDateTime",""))
                        if not published.tzinfo or published<at or (tape is None and published>cutoff):
                            continue
                    price = float(row["MifidPrice"])
                    qty = float(row["MifidQuantity"])
                except (TypeError, ValueError):
                    continue
                if (at.date() == day and at <= cutoff and 540 <= at.hour*60+at.minute < close(day)
                        and math.isfinite(price) and price > 0 and qty > 0):
                    if not math.isfinite(qty*price):
                        continue
                    if venue!="XOSL":
                        if key not in observations or observations[key]["tid"]<at.isoformat():
                            observations[key]=dict(kurs=price,tid=at.isoformat(),isin=isin)
                        continue
                    if tape is not None:
                        tape.setdefault(key,[]).append((at,price,qty,published.astimezone(OSLO)))
                    m = stats.setdefault(key, dict(volum=0, omsetning=0, handler_i_fil=0,
                                                   maks=price, min=price))
                    m["volum"] += qty
                    m["omsetning"] += qty*price
                    m["handler_i_fil"] += 1
                    m["maks"] = max(m["maks"], price)
                    m["min"] = min(m["min"], price)
                    if key in since and at > since[key]:
                        highs[key] = max(highs.get(key, 0), price)
                    if key not in first or at < first[key][0]:
                        first[key] = (at, price)
                    if key in latest and latest[key]["tid"] > at.isoformat():
                        continue
                    latest[key] = dict(isin=isin, siste_volum=qty, kurs=price, tid=at.isoformat())
    for key, q in latest.items():
        q.update(stats[key])
        if key in highs:
            q["periode_topp"] = highs[key]
        q["forste"] = first[key][1]
        q["forste_tid"] = first[key][0].isoformat()
    return latest


def money(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01")))


def commission(amount):
    return money(max(29, amount * .0015))


def levels(entry, high):
    # Unngå at flyttallsstøy forskyver en eksakt grense med ett kurstrinn.
    entry, high = Decimal(str(entry)), Decimal(str(high))
    if high >= entry * Decimal("1.07"):
        return float(high * Decimal(".98")), float(high * Decimal(".97")), True
    if high >= entry * Decimal("1.04"):
        return float(high * Decimal(".975")), float(high * Decimal(".965")), True
    if high >= entry * Decimal("1.02"):
        return float(high * Decimal(".96")), float(high * Decimal(".95")), True
    return float(entry * Decimal(".97")), float(entry * Decimal(".96")), False


def stop_level(entry, high):
    return levels(entry, high)[0]


def protect(pos, price):
    entry = pos.get("sikringsgrunnlag",pos["inngang"])
    high = max(entry, pos.get("topp", 0), price)
    if pos.get("ordre"):
        pos["topp"] = high
        return
    # Utdelinger skal ikke flytte en posisjon til et annet sikringstrinn.
    paid = pos["inngang"] - entry
    stop, limit, trailing = levels(pos["inngang"], high + paid)
    if paid:
        stop, limit = round(stop-paid,10), round(limit-paid,10)
    pos.update(topp=high, stopp=max(pos.get("stopp", 0), stop),
               salgslimit=max(pos.get("salgslimit", 0), limit), glidende=trailing)


def valid_quote(q, now):
    try:
        price = q["kurs"]
        at = datetime.fromisoformat(q["tid"])
        return (type(price) in (int, float) and math.isfinite(price) and price > 0
                and at.tzinfo and at.astimezone(OSLO).date() == now.date()
                and 540 <= at.astimezone(OSLO).hour*60+at.astimezone(OSLO).minute < close(now.date())
                and now-at >= timedelta(minutes=15))
    except (ValueError, TypeError, KeyError):
        return False


def fill(pos, count, amount, day):
    """Fordel kostpris og utbytte med øreavrunding på restposten."""
    order = pos["ordre"]
    prior = order.get("omsatt", 0) if order.get("gebyrdato") == day else 0
    total = money(prior + amount)
    fee = money(commission(total) - (commission(prior) if prior else 0))
    remaining = pos["antall"] - count
    basis = dict(inngang=pos["inngang"], ordre=deepcopy(order), rest=remaining)
    order.update(omsatt=total, gebyrdato=day)
    for field in ("utdelt", "kostpris", "kjopskurtasje"):
        if field in pos:
            basis[field] = money(pos[field] * count / pos["antall"])
            pos[field] = money(pos[field] - basis[field])
    pos["antall"] = order["antall"] = remaining
    return basis, fee


def sale(pos, now, q, points, change, news_threshold):
    order = pos.get("ordre")
    if order:
        active = datetime.fromisoformat(order.get("justert",order["opprettet"]))
        if datetime.fromisoformat(q["tid"]) <= active:
            return None, "Ventende salgsordre"
        if q["kurs"] >= order["limit"] and q["siste_volum"] >= 1:
            return "Salg", order["grunn"]
        if q["kurs"] < order["limit"]:
            order.setdefault("endringer", []).append(dict(tid=now.isoformat(), fra=order["limit"], observasjon=q["tid"]))
            order.update(limit=q["kurs"], justert=now.isoformat())
            return None, "Justert salgsordre"
        return None, "Ventende salgsordre"
    if q["kurs"] <= pos["stopp"]:
        reason = "Gevinstsikring" if pos["glidende"] else "Stop-loss"
    elif points <= -1.5:
        reason = "Sterkt negativ nyhetsvekt"
    elif points < 0 and change is not None and change <= news_threshold:
        reason = "Fall med negativ nyhetsvekt"
    else:
        return None, "Behold"
    pos["ordre"] = dict(opprettet=now.isoformat(), tid=q["tid"], kurs=q["kurs"],
                        grunn=reason, limit=pos["salgslimit"], grense=pos["stopp"],
                        antall=pos["antall"], poeng=points)
    return None, "Ventende salgsordre · " + reason


def daily_result(value, base):
    if base is None or base <= 0:
        return None, None
    change = money(value - base)
    return change, round(100 * change / base, 6)


def remember_close(p):
    """Ta vare på siste kveldsrapport, også ved overgang fra gammel lagringsform."""
    report = p.get("kveld")
    if not report or "verdi" not in report:
        return
    day = datetime.strptime(report["tid"], "%d.%m.%Y %H:%M").date().isoformat()
    history = p.setdefault("dagshistorikk", {})
    if day in history or any(x.startswith("Eldre verdsetting") for x in report.get("feil", [])):
        return
    if any(not a.get("tid", "").startswith(day) for a in report.get("beholdning", [])):
        return
    base = report.get("dagstart")
    if "dagstart" not in report and report.get("resultat") is not None:
        base = money(report["verdi"] - report["resultat"])
    change, rate = daily_result(report["verdi"], base)
    if report.get("innskudd"):
        change, rate = report["resultat"], report["dagsavkastning"]
    index = report.get("osebx") or {}
    history[day] = dict(justert=report.get("justert", report["verdi"]), verdi=report["verdi"], dagstart=base, resultat=change,
                        avkastning=rate, osebx=index.get("dag") if index.get("dato")==day else None)


def establish_base(p, day, prior, errors):
    """Bruk beholdningen før dagens handler, også ved forsinket kilde."""
    prior_day = previous(day).isoformat()
    if p.get("grunnlagsdato") != prior_day:
        p["grunnlagsdato"] = prior_day
        p["dagstart"] = p.get("dagshistorikk", {}).get(prior_day, {}).get("verdi")
        p.pop("grunnlag", None)
        if p["dagstart"] is None and not any(h.get("tid","").startswith(str(day)) for h in p["handler"]):
            p["grunnlag"] = dict(kontanter=p["kontanter"]+p.get("fordringer",0),
                                 antall={a["ticker"]:a["antall"] for a in p["beholdning"]})
    snapshot = p.get("grunnlag")
    if snapshot and snapshot["antall"].keys() <= prior.keys():
        # Kontantene inkluderer allerede betalt kurtasje.
        p["dagstart"] = money(snapshot["kontanter"] + sum(
            money(n*prior[k]["kurs"]) for k,n in snapshot["antall"].items()))
        # Fyll et hull etter uteblitt kveldsjobb bare med to dokumenterte sluttverdier.
        history = p.setdefault("dagshistorikk", {})
        previous_base = history.get(str(previous(previous(day))), {}).get("verdi")
        if previous_base and prior_day not in history:
            stamp = prior_day + "T23:59:59"
            change, rate = daily_result(kapital.daily_value(p, stamp, p["dagstart"]), previous_base)
            change = money(p["dagstart"] - kapital.today(p, prior_day) - previous_base)
            history[prior_day] = dict(justert=kapital.adjusted(p, stamp, p["dagstart"]), verdi=p["dagstart"], dagstart=previous_base,
                                      resultat=change, avkastning=rate, osebx=None)
        # Oppdater kun gammel verdsetting, aldri dagens handler eller antall.
        for a in p["beholdning"]:
            q = prior.get(a["ticker"])
            if a["ticker"] in p.get("sperret",{}) or any(
                    e["ticker"]==a["ticker"] and e["ex"]==str(day) for e in p.get("hendelsesbok",{}).values()):
                continue
            if q and a.get("tid", "") < q["tid"]:
                a.update(kurs=q["kurs"], tid=q["tid"])
        p.pop("grunnlag")
    if not p.get("dagstart"):
        errors.append("Mangler fullstendig porteføljeverdi ved forrige børsslutt")


def identity(key, q, p):
    code = q.get("isin") or next((i for i,k in SHARES.items() if k==key), key)
    qty = q.get("siste_volum")
    peak = q.get("periode_topp",q["kurs"])
    return (type(peak) in (int,float) and math.isfinite(peak) and isin_ok(code) and SHARES.get(code,code)==key
            and p.get("navn",{}).get(key,{}).get("isin",code)==code
            and type(qty) in (int,float) and math.isfinite(qty) and qty>0)


def process(p, now, prices, trade):
    trade = trade and 540 <= now.hour*60+now.minute < close(now.date())
    positions = {a["ticker"]: a for a in p["beholdning"]}
    for pos in positions.values():
        protect(pos, pos.get("kurs", pos["inngang"]))
    prices = {k:q for k,q in prices.items() if k not in p.get("sperret",{}) and valid_quote(q, now) and identity(k,q,p)
              and (not any(f in q for f in ("min","maks","volum","omsetning","handler_i_fil")) or quality(q))
              and q["kurs"] <= q.get("periode_topp",q["kurs"]) <= q.get("maks",float("inf"))}
    if p.get("_forsok"):
        p["_reserve"]=p.get("_fast") or forsok.reserve(p,prices,now)
    previous_prices = p["kurser"].copy()
    day = now.date().isoformat()
    signals = []
    latest_sale = None
    events = p.get("hendelser", [])

    def priority(key):
        ref = p["referanse"].get(key)
        move = 100*(prices[key]["kurs"]/ref-1) if ref else 0
        return (not positions.get(key, {}).get("ordre"), key not in positions, -(move+score(events, key)), key)

    traded = {h["ticker"] for h in p["handler"] if h.get("tid","")[:10] == str(now.date())}
    for key in sorted(prices, key=priority):
        q = prices[key].copy()
        for field in ("volum", "omsetning", "handler_i_fil", "maks", "min"):
            q.pop(field, None)
        peak = q.pop("periode_topp", q["kurs"])
        price, stamp = q["kurs"], q["tid"]
        previous_quotes = (p["kurser"].get(key), positions.get(key))
        if any(old and old.get("tid") and datetime.fromisoformat(old["tid"]) >= datetime.fromisoformat(stamp)
               for old in previous_quotes):
            continue
        p["kurser"][key] = q
        pos = positions.get(key)
        if pos:
            pos.update(q)
            protect(pos, max(price, peak))
            if p.get("_forsok"):
                forsok.tighten(pos,prices[key])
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
        sources = [x for x in events if x["poeng"] and x["mal"] in ("Marked",key)]
        if pos:
            pending = pos.get("ordre")
            action, reason = sale(pos, now, q, points, change, exit_limit)
            if not pending and pos.get("ordre"):
                pos["ordre"].update(kilder=sources, endring=change)
            elif action == "Salg":
                sources = pending["kilder"]
                points = pending["poeng"]
                change = pending["endring"]
        elif change is not None and entry <= change <= 5 and points > -1.5:
            if key in traded:
                reason = "Allerede handlet i dag"
            else:
                value, blocked = guard(p, positions, now)
                if blocked:
                    reason = blocked
                elif latest_sale and datetime.fromisoformat(stamp) < latest_sale:
                    reason = "Kjøpskurs før siste salg"
                elif len(positions) >= 5:
                    reason = "Fem posisjoner fylt"
                else:
                    count, reason, info = assess(p,key,prices[key],change,points,
                                                previous_prices.get(key),value,p["kontanter"],commission)
                    q["analyse"] = info
                    if count > q["siste_volum"]:
                        reason = "For lite dokumentert volum"
                if reason != "Kjøpssignal":
                    p.setdefault("avvist",{}).setdefault(day,{}).setdefault(key,dict(kurs=price,tid=stamp,grunn=reason))
                else:
                    action = "Kjøp"
                    positions[key] = dict(ticker=key, antall=count, inngang=price,
                                          topp=price, **q)
                    protect(positions[key], price)
        if points <= -1.5 and not pos:
            reason = "Kjøpsstopp ved negative nyheter"
        detail = f" · nyheter {points:+.3f} · kjøp fra {entry:.2f} %"
        if action == "Salg":
            detail = f" · ordre {pending['opprettet']} · salgslimit {pending['limit']} kr"
        elif points < 0:
            detail += f" · nyhetssalg ved {exit_limit:.2f} %"
        if action:
            count = positions[key]["antall"]
            basis = {}
            if action == "Salg":
                latest_sale = max(latest_sale or datetime.fromisoformat(stamp), datetime.fromisoformat(stamp))
                count = min(count, int(q["siste_volum"]))
                if "kostpris" not in pos:
                    buy = next((h for h in reversed(p["handler"]) if h["ticker"] == key and h["type"] == "Kjøp"), None)
                    pos["kostpris"] = money(buy["kurs"]*buy["antall"] if buy else pos["inngang"]*pos["antall"])
                    pos["kjopskurtasje"] = buy.get("kurtasje", 0) if buy else 0
                basis, fee = fill(pos, count, money(price*count), day)
                basis["salgsbelop"] = money(price*count)
                if not pos["antall"]:
                    positions.pop(key)
            cost = money(price*count)
            if action == "Kjøp":
                fee = commission(cost)
            p["kontanter"] = money(p["kontanter"] - fee + (cost if action == "Salg" else -cost))
            p["handler"].append(dict(ticker=key, type=action, grunn=reason, detalj=detail,
                                     antall=count, kurtasje=fee, kontroll=now.isoformat(), poeng=points,
                                     endring=change, kilder=sources, **basis, **q))
        reasons = p.setdefault("vurderinger", {})
        reasons[reason] = reasons.get(reason, 0)+1
        signals.append(dict(ticker=key, endring=round(change, 2) if change is not None else None,
                            signal=reason+detail, **q))
    rotate(p, positions, {s["ticker"]: s for s in signals}, prices, now, trade, previous,
           money, commission, protect, previous_prices)
    guard(p, positions, now)
    for key,a in positions.items():
        order=a.get("ordre")
        if not order:
            a.pop("ordrestatus",None)
            a.pop("siste_hinder",None)
            continue
        q=prices.get(key)
        if key in p.get("sperret",{}):
            status="Avventer selskapsbegivenhet"
        elif not trade:
            status="Utenfor handelsvinduet"
            last=datetime.fromisoformat(order.get("justert",order["opprettet"])).astimezone(OSLO)
            if last.date()==now.date() and last.hour*60+last.minute+15>=close(now.date()):
                status+=" · 15 min forsinkelse ga ingen ny kontroll før stengetid"
            elif a.get("siste_hinder"):
                status+=" · "+a["siste_hinder"]
        elif not q or now-datetime.fromisoformat(q["tid"])>timedelta(minutes=35):
            status="Mangler fersk handel"
        elif order.get("justert")==now.isoformat():
            status="Under limit · ny limit krever en senere handel"
        elif datetime.fromisoformat(q["tid"])<=datetime.fromisoformat(order.get("justert",order["opprettet"])):
            status="Venter på handel etter siste ordreendring"
        elif a.get("tid") == q["tid"] and order.get("omsatt"):
            status=f'{a["antall"]} aksjer igjen · venter på ny handel'
        elif q["siste_volum"]<a["antall"]:
            status=f'Siste volum {q["siste_volum"]} av {a["antall"]} nødvendige aksjer'
        else:
            status="Venter på ny bekreftelse"
        if trade:
            a["siste_hinder"]=status
        a["ordrestatus"]=status
    p["beholdning"] = list(positions.values())
    p["signaler"] = signals
    p["statistikk"] = evaluate(p["handler"])
    value = money(p["kontanter"] + p.get("fordringer",0) + sum(money(x["kurs"]*x["antall"]) for x in positions.values()))
    stamp = now.isoformat()
    change, rate = daily_result(kapital.daily_value(p, stamp, value), p["dagstart"])
    if change is not None:
        change = money(value - kapital.today(p, day) - p["dagstart"])
    p.update(portefoljeverdi=value, dagens_resultat=change, dagsavkastning=rate,
             avkastning=round((kapital.adjusted(p, stamp, value)/p["startkapital"]-1)*100, 3))
    if prices:
        p["historikk"] = (p["historikk"] + [[now.isoformat(), value]])[-2000:]


def apply_index(p, index):
    p["osebx"] = index
    for point in index.get("serie", []):
        if "dag" in point:
            p["dagshistorikk"][point["dato"]]["osebx"] = point["dag"]


def update(p, now, get=fetch, schedule="", index_file=None, archive_dir=None, fund=False):
    # Forsøksflagg lever bare på kopiene i tilbakeblikk.py.
    if p.get("_forsok") or (p.get("kontrollstrategi") or {}).get("_forsok"):
        raise ValueError("Teststrategi er ikke tillatt i ordinær oppdatering")
    day = now.date()
    minute = now.hour*60+now.minute
    end = close(day)
    if not end or minute < 525:
        return False
    def missing(kind):
        return not p.get(kind, {}).get("tid", "").startswith(now.strftime("%d.%m.%Y "))

    if archive_dir is not None and minute < 1050 and missing("morgen"):
        saved = archived(archive_dir, day, "morgen")
        if saved:
            p["morgen"] = saved

    morning = minute < 1050 and missing("morgen")
    evening = minute >= 1050
    if evening and not missing("kveld"):
        # Reservekjøringen kan reparere grafen uten ny rapport, nettverkskall eller handel.
        if index_file and os.getenv("OSEBX_AUTHORIZED") == "1":
            index = comparison(p, now, True, None, close, previous, index_file, archive_dir)
            if index.get("verifisert") and index["serie"] != (p.get("osebx") or {}).get("serie"):
                apply_index(p, index)
                return True
        return False
    if minute < 540 and not morning:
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

    remember_close(p)
    p.setdefault("kurser", {})
    if p.get("dato") != str(day):
        p.update(dato=str(day), dagstart=None, referanse={}, vurderinger={},
                 kurser={x["ticker"]: p["kurser"][x["ticker"]] for x in p["beholdning"]
                         if x["ticker"] in p["kurser"]})
    cutoff = now - timedelta(minutes=15)
    prior = {}
    restored = False
    adjusted = {e["ticker"] for e in p.get("hendelsesbok",{}).values() if e["ex"] == str(day)}
    adjusted.update(p.get("sperret",{}))
    control=p.get("kontrollstrategi")
    def previous_quotes(raw):
        result=quotes(raw,previous(day),cutoff,p["beholdning"])
        if control and control.get("dato")!=str(day):
            history=(result if control["beholdning"]==p["beholdning"] else
                     quotes(raw,previous(day),cutoff,control["beholdning"]))
            for a in control["beholdning"]:
                high=history.get(a["ticker"],{}).get("periode_topp")
                if high and a["ticker"] not in adjusted:
                    protect(a,high)
        return result
    if not p["referanse"] or p.get("grunnlag"):
        prior = load("Forrige børsdag", BASE+"PREVIOUS_TRADING_DAY/OSL",
                     previous_quotes) or {}
        for pos in p["beholdning"]:
            prior_high = prior.get(pos["ticker"], {}).pop("periode_topp", None)
            if prior_high and pos["ticker"] not in adjusted:
                protect(pos, prior_high)
        if prior and not p["referanse"]:
            restored = True
            p["referanse"] = {k: q["kurs"] for k, q in prior.items()}
            p["apning"] = {k: q["forste"] for k, q in prior.items()}
        for key, q in prior.items():
            if key not in adjusted and p["kurser"].get(key, {}).get("tid", "") < q["tid"]:
                p["kurser"][key] = q
    establish_base(p, day, prior, errors)
    if p.get("navnedato") != str(day):
        names = load("DNB · selskapsnavn", DNB, lambda raw: identities(
            raw, SHARES, set(p["kurser"]) | {x["ticker"] for x in p["handler"] + p["beholdning"]}))
        p["navn"] = names or {}
        if names:
            p["navnedato"] = str(day)
    p["radarnavn"]={SHARES.get(code,code):dict(isin=code,ticker=ticker,navn=name,marked=mic)
                    for code,mic,ticker,name in radar.UNIVERSE}
    p["radarnavn"].update(p.get("navn",{}))
    control_events=collect(p, now, get, errors)
    control=p.get("kontrollstrategi")
    if not control:
        fields=("hendelsesbok","sperret","fordringer","kontanter","startkapital","beholdning","handler","historikk","kurser","rotasjon",
                "kjopsstopp","portefoljeverdi")
        control=p["kontrollstrategi"]={k:deepcopy(p[k]) for k in fields if k in p}
        control.update(starttid=now.isoformat(),startverdi=p.get("portefoljeverdi",p["kontanter"]))
    if control.get("dato")!=str(day):
        first=control["starttid"]==now.isoformat()
        control["dato"]=str(day)
        control["dagstart"]=p["dagstart"] if first else control.get("portefoljeverdi")
        if not first:
            control["kurser"]={a["ticker"]:control["kurser"][a["ticker"]] for a in control["beholdning"]
                               if a["ticker"] in control["kurser"]}
            control["kurser"].update(prior)
    if fund:
        for state in (p, control):
            kapital.deposit(state, now)
    book=hendelser.load(now,radar.UNIVERSE)
    if book or p.get("hendelsesbok") or p.get("sperret"):
        for state in (p,control):
            hendelser.apply(state,now,book,SHARES,restored)
        errors.extend(k+" · "+v for k,v in p["sperret"].items())
        for key in p["sperret"]:
            for data in (prior, p["referanse"], p.get("apning",{})):
                data.pop(key,None)
        for e in p["hendelsesbok"].values():
            if e["ex"]==str(day):
                prior.pop(e["ticker"],None)
    control.update(hendelser=control_events,referanse=p["referanse"],navn=p["navn"],kildefeil=p["kildefeil"])
    prices = {}
    control_prices={}
    observations={}
    def both(raw):
        nonlocal control_prices
        actual=quotes(raw,day,cutoff,p["beholdning"],observations)
        control_prices=(actual.copy() if control["beholdning"]==p["beholdning"] else
                        quotes(raw,day,cutoff,control["beholdning"]))
        return actual
    if minute >= 555:
        period = "CURRENT_TRADING_DAY" if evening else "LAST_HOUR"
        prices = load("Dagens kurser", BASE+period+"/OSL",
                      both) or {}
    for key in p.get("sperret",{}):
        prices.pop(key,None)
        observations.pop(key,None)
    for key in control.get("sperret",{}):
        control_prices.pop(key,None)
    p["hendelser"]=radar.rank(p["hendelser"],p.get("verifiserte_tall",{}),prices)
    radar.coverage(p,now,p["radar"]["kilder"],p["hendelser"])
    news_lists(p)
    before=len(p["handler"]),len(control["handler"])
    process(control,now,control_prices,minute<end)
    for field in ("signaler","navn","referanse","hendelser","avvist","vurderinger"):
        control.pop(field,None)
    process(p, now, prices, minute < end)
    for state,start in zip((p,control),before):
        radar.spread_cost(state,start,prices if state is p else control_prices)
    radar.observe(p,now,observations | prices,close)
    if evening and os.environ.get("PERHAI_TRACK_SIGNALS") == "1":
        from pi_signals import record
        record(p,now,prices,close,previous,commission)
    radar.decisions(p,now,prices,control)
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
            dagsavkastning=p["dagsavkastning"], resultat=p["dagens_resultat"], feil=errors, nyheter=p["nyheter"], meldinger=p["meldinger"],
            kurser=p["referanse"] if morning else {k:q["kurs"] for k,q in prices.items()},
            referanse=p.get("apning", {}) if morning else p["referanse"],
            handler=[h for h in p["handler"] if h["tid"][:10] == str(day)])
        report = p["morgen" if morning else "kveld"]
        if p.get("innskudd"):
            report.update(innskudd=p["innskudd"], innskutt=p["innskutt"],
                          justert=kapital.adjusted(p, now.isoformat(), report["verdi"]))
        if p.get("hendelsesbok") or p.get("sperret"):
            report.update(fordringer=p["fordringer"],sperret=p["sperret"].copy(),
                          utdelinger=[deepcopy(e) for e in p["hendelsesbok"].values()
                                      if e["antall"] and str(day) in (e["ex"],e.get("betalt"))])
        report["rotasjon"] = results(p, now, evening, prices, money)
        dashboard(report, p, prior if morning else prices)
        report["bredde"] = breadth(report)
        report["valuta"] = rates(get, day, errors)
        if morning:
            report["dato"] = day.isoformat()
            report["utvalg"] = shortlist(report, prior) if minute < 540 and prior else None
        else:
            report["laering"] = lessons(p, prices, str(day))
            review_day(p, report, day, prices, archive_dir)
            remember_close(p)
        report["osebx"] = comparison(p, now, evening, get, close, previous, index_file, archive_dir)
        apply_index(p, report["osebx"])
    return True


if __name__ == "__main__":
    path = Path("portfolio.json")
    state = json.loads(path.read_text())
    archive(state)
    if update(state, datetime.now(OSLO), fund=True, schedule=os.getenv("SCHEDULE", ""), index_file=Path("osebx.json"),
              archive_dir=Path("rapporter")):
        archive(state)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
