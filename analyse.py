"""Etterprøvbare regler. Ingen språkmodell eller ordretilgang."""
import radar
import utstedernytt
import offentlige
import html
import os
from kilder import NEWSWEB, announcements
import json
import re
import time
from urllib.error import HTTPError
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

BANK = "https://www.norges-bank.no/RSS/Pressemeldinger---Norges-Bank/"
ISSUERS = {"EQNR": "0001140625", "FRO": "0000913290"}
MARKET = "https://marketdata.euronext.com/data-reporting-service/trades-file"
RULES = {
    "Marked": [
        ("Rentekutt", 2, r"styringsrent\w* (?:blir |er |ble )?(?:satt ned|sett ned|settes ned|redusert|senkes)"),
        ("Renteøkning", -2, r"styringsrent\w* (?:blir |er |ble )?(?:satt opp|sett opp|settes opp|heves|økes)"),
        ("Svakere vekst", -1, r"svakere vekst|svakare vekst|lavere vekst"),
        ("Sterkere vekst", 1, r"sterkere vekst|sterkare vekst|høyere vekst"),
        ("Stabilitetsrisiko", -2, r"økt risiko.{0,60}finansiell stabilitet"),
    ],
    "SEC": [
        ("Resultatvarsel", -3, r"resultatvarsel|nedjusterer guidingen|profit warning|lowers (?:its )?(?:full.year )?guidance"),
        ("Oppjustering", 3, r"oppjusterer guidingen|raises (?:its )?(?:full.year )?guidance"),
        ("Utbyttekutt", -2, r"(?:cuts|suspends|reduces) (?:its )?dividend"),
        ("Utbytteøkning", 2, r"increases (?:its )?(?:quarterly )?dividend"),
        ("Tilbakekjøp", 1, r"share buy[ -]?back"),
        ("Produksjonsstans", -3, r"production halted|suspends production|unplanned shutdown"),
        ("Kontrakt", 2, r"tildelt kontrakt|vinner kontrakt|wins (?:a |an )?(?:new |major )?contract|awarded a contract"),
    ]
}


DANGER = re.compile(
    r"konkurs|bankrupt|insolven|chapter 11|betalingsstans|payment (?:default|suspension)|"
    r"suspension of payments|restrukturering|restructuring|rekonstruksjon|gjeldskonverter|"
    r"debt[- ](?:to[- ])?equity|conversion of debt|(?:kraftig|betydelig|vesentlig) utvanning|"
    r"(?:massive|significant|substantial|material|severe) dilution", re.I)


def event(target, title, link, stamp, body):
    bank = target == "Marked"
    hits = [(label, weight) for label, weight, pattern in RULES["Marked" if bank else "SEC"]
            if re.search(pattern, body, re.I)]
    # Motstridende funn og uttrykkelig negasjon gir ingen retning.
    mixed = len({w > 0 for _, w in hits}) > 1
    uncertain = re.search(r"\b(?:not|never|no|may|might|ikke|kan)\b.{0,32}(?:share buy.back|awarded a contract|svakere vekst|sterkere vekst)", body, re.I)
    strength = 0 if mixed or uncertain or (not bank and re.search(r"\b(?:ikke|not|may|kan)\b", title, re.I)) else max((w for _, w in hits), key=abs, default=0)
    return dict(**radar.features(title,body), mal=target, tittel=title, url=link, tid=stamp.isoformat(),
                kilde="Norges Bank" if bank else "SEC · utsteder", tillit=1 if bank else .8,
                fare=not bank and bool(DANGER.search(title+" "+body)), styrke=strength, treff=[label for label, _ in hits])


def weighted(items, now):
    unique = {}
    for x in items:
        age = (now-datetime.fromisoformat(x["tid"])).total_seconds()/86400
        if x.get("datofelt"):
            age=max(age,(now.date()-datetime.fromisoformat(x["datofelt"]).date()).days)
        if age < 0 or age >= 7:
            continue
        decay = round(1-age/7, 4)
        points = x["styrke"]*x["tillit"]*decay
        if x["mal"] == "Marked":
            points *= .4
        unique[x["url"]] = dict(x, aktualitet=decay, poeng=0 if x.get("kun_radar") else round(points, 3))
    return sorted(unique.values(), key=lambda x: x["tid"], reverse=True)


def score(items, key):
    total = sum(x["poeng"] for x in items if x["mal"] in ("Marked", key))
    return round(max(-3, min(3, total)), 3)


def bank_events(data):
    for item in ET.fromstring(data).findall("./channel/item"):
        link = item.findtext("link") or ""
        title = item.findtext("title") or ""
        if link.startswith("https://www.norges-bank.no/") and title:
            stamp = parsedate_to_datetime(item.findtext("pubDate"))
            if stamp.tzinfo:
                yield event("Marked", title, link, stamp, title)


def filing_text(data):
    parts = re.findall(r"<DOCUMENT>(.*?)</DOCUMENT>", data.decode("utf-8", "replace"), re.S | re.I)
    selected = [part for part in parts if re.match(r"\s*<TYPE>(6-K|EX-\d+)", part, re.I)]
    if not selected:
        raise ValueError("Uleselig SEC-melding")
    return " ".join(
        " ".join(html.unescape(re.sub("<[^>]*>", " ", part[:150000])).split())[:3500]
        for part in selected[:4])


def collect_newsweb(p, now, get, errors, cache):
    if os.getenv("NEWSWEB_AUTHORIZED") == "1":
        try:
            if now.timestamp() < p.get("newsweb_etter", 0):
                errors.append("NewsWeb · venter på neste tillatte uttrekk")
                return
            p["newsweb_etter"] = now.timestamp() + 120
            raw = get(NEWSWEB)
            messages = list(announcements(raw, p.get("navn", {}), event))
            cache.update({x["url"]: x for x in messages})
            if not messages:
                errors.append("NewsWeb · ingen entydige treff blant opptil fem meldinger")
            if json.loads(raw)["data"]["truncated"]:
                errors.append("NewsWeb · begrenset til fem meldinger per kontroll")
        except HTTPError as exc:
            if exc.code == 429:
                retry = exc.headers.get("Retry-After", "900")
                try:
                    until = now.timestamp()+int(retry) if retry.isdigit() else parsedate_to_datetime(retry).timestamp()
                except (ValueError, TypeError, OverflowError):
                    until = now.timestamp()+900
                p["newsweb_etter"] = max(p["newsweb_etter"], until)
            errors.append(f"NewsWeb · HTTP {exc.code}")
        except Exception:
            errors.append("NewsWeb · uttrekk mislyktes")
    else:
        for link in list(cache):
            if link.startswith("https://newsweb.oslobors.no/"):
                del cache[link]
        errors.append("NewsWeb deaktivert · bruksrett uavklart")


def issuer_feeds(p, now, get, errors, cache, status=None):
    """Kun eksplisitt godkjente, gratis RSS-strømmer fra utstedere."""
    from urllib.parse import urlsplit
    try:
        feeds = json.loads(os.getenv("APPROVED_IR_RSS") or "{}")
        if not isinstance(feeds,dict):
            raise ValueError
    except ValueError:
        errors.append("IR · ugyldig konfigurasjon")
        p["kildefeil"].extend(p.get("navn",{}))
        return
    if status is None:
        status={}
    urls={}
    for code, configured in feeds.items():
        for url in configured if isinstance(configured,list) else [configured]:
            if isinstance(url,str):
                urls.setdefault(url,set()).add(code)
    names=p.get("radarnavn",p.get("navn",{}))
    for i,(url,codes) in enumerate(urls.items()):
        keys=[k for k,v in names.items() if v.get("isin") in codes]
        if len(keys)!=1 or len(codes)!=1:
            errors.append("IR · strømmen må tilhøre nøyaktig én ISIN")
            continue
        key=keys[0]
        code=next(iter(codes))
        label=f"IR {code} · {i+1}"
        status[label]=dict(ok=False,keys=[key])
        try:
            origin=urlsplit(url)
            if origin.scheme!="https" or not origin.hostname or origin.username or "newsweb" in url.lower():
                raise ValueError
            provider=next((name for host,name in (("cision.com","Cision"),("globenewswire.com","GlobeNewswire"),
                ("mfn.se","MFN")) if origin.hostname==host or origin.hostname.endswith("."+host)), "Utsteder")
            root=ET.fromstring(get(url))
            items=root.findall("./channel/item") or root.findall("{*}entry")
            valid=0
            for row in items[:50]:
                title=row.findtext("{*}title") or ""
                anchor=row.find("{*}link")
                if anchor is None or not title.strip():
                    continue
                link=anchor.get("href") or anchor.text or ""
                target=urlsplit(link)
                if target.scheme!="https" or target.netloc!=origin.netloc:
                    continue
                try:
                    stamp=row.findtext("pubDate")
                    at=parsedate_to_datetime(stamp) if stamp else datetime.fromisoformat(
                        row.findtext("{*}published") or row.findtext("{*}updated"))
                    if not at.tzinfo or at>now:
                        continue
                except (ValueError,TypeError):
                    continue
                valid+=1
                if now-at>=timedelta(days=7):
                    continue
                body=row.findtext("description") or row.findtext("{*}summary") or ""
                item=event(key,title,link,at,html.unescape(re.sub("<[^>]*>"," ",body)))
                item.update(kilde=provider+" · "+origin.hostname,hentet=now.isoformat())
                cache[link]=item
            if not valid:
                raise ValueError
            status[label]["ok"]=True
        except Exception as exc:
            status[label]["feil"]=str(getattr(exc,"code",type(exc).__name__))
            p["kildefeil"].append(key)
            errors.append("IR · sjekk kilde "+code)


def collect(p, now, get, errors):
    get=radar.monitor(p,now,get)
    status={"Norges Bank":dict(ok=False,keys=[])}
    prior={x["url"]:x for x in p.get("hendelser",[])}
    cache = {x["url"]: x for x in p.get("hendelser", [])}
    try:
        entries = list(bank_events(get(BANK)))
        if not entries:
            raise ValueError
        cache.update({x["url"]: x for x in entries})
        status["Norges Bank"]["ok"]=True
    except Exception:
        errors.append("Norges Bank · sjekk kildedato")
    # NewsWeb er sperret også ved gammel miljøvariabel.
    cache={url:x for url,x in cache.items() if not url.startswith("https://newsweb.oslobors.no/")}
    for label,(url,_) in radar.MACRO.items():
        try:
            items=list(radar.macro(label,get(url),now,event))
            cache.update({x["url"]:x for x in items})
            status[label]=dict(ok=True,keys=[])
        except Exception as exc:
            status[label]=dict(ok=False,keys=[],feil=str(getattr(exc,"code",type(exc).__name__)))
            errors.append(label+" · kildefeil")
    old_stops=p.get("registerstopp",[])
    p["registerstopp"]=[]
    try:
        radar.register(p,now,get,event,cache,status)
    except Exception:
        p["registerstopp"]=old_stops
        status["Brønnøysundregistrene"]=dict(ok=False,keys=[])
        errors.append("Brønnøysundregistrene · register utilgjengelig")
    radar.refresh_facts(p,now,get,errors)
    p["kildefeil"] = []
    issuer_feeds(p, now, get, errors, cache,status)
    # Skyggeporteføljen skal ikke få den nye abonnementsstrømmen.
    utstedernytt.receive(p,now,get,event,cache,status,errors)
    for key, cik in ISSUERS.items():
        status["SEC "+key]=dict(ok=False,keys=[key])
        try:
            data = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik}.json"))
            if int(data["cik"]) != int(cik):
                raise ValueError
            rows = data["filings"]["recent"]
            for form, stamp, num in zip(rows["form"], rows["acceptanceDateTime"], rows["accessionNumber"]):
                at = datetime.fromisoformat(stamp)
                if (form != "6-K" or not timedelta() <= now-at < timedelta(days=7)
                        or not re.fullmatch(r"\d{10}-\d{2}-\d{6}", num)):
                    continue
                root = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{num.replace('-', '')}/{num}"
                link = root+"-index.htm"
                if link in cache and "fare" in cache[link]:
                    continue
                time.sleep(.25)
                try:
                    body = filing_text(get(root+".txt"))
                    cache[link] = event(key, f"{key} · 6-K · {at.date()}", link, at, body)
                except Exception:
                    p["kildefeil"].append(key)
                    errors.append(f"{key} · dokument ikke lest {num}")
        except Exception as exc:
            status["SEC "+key]["feil"]=str(getattr(exc,"code",type(exc).__name__))
            p["kildefeil"].append(key)
            errors.append(f"SEC {key} · sjekk kildedato")
        status["SEC "+key]["ok"]=key not in p["kildefeil"]
    offentlige.collect(p,now,get,cache,status,errors)
    for item in cache.values():
        old=prior.get(item["url"],{})
        if old.get("tid")==item["tid"]:
            item["hentet"]=old.get("hentet") or item.get("hentet") or now.isoformat()
            item["reaksjon"]=old.get("reaksjon")
        else:
            item.setdefault("hentet",now.isoformat())
        if item["mal"] != "Marked" and DANGER.search(item["tittel"]):
            item["fare"] = True
    p["hendelser"] = weighted(cache.values(), now)
    if "radarnavn" not in p:
        p["radarnavn"]=p.get("navn",{})
    radar.coverage(p,now,status,p["hendelser"])
    return [x for x in p["hendelser"] if not x.get("kun_radar") and not x.get("abonnement") and x["kilde"] not in (*radar.MACRO,"Brønnøysundregistrene")]


def news_lists(p):
    for name, bank in [("nyheter", True), ("meldinger", False)]:
        p[name] = [[x["tittel"], x["url"]] for x in p["hendelser"] if (x["mal"] == "Marked") == bank]


def evaluate(trades):
    opened, results, partial = {}, [], {}
    for h in trades:
        key = h.get("ticker")
        if h.get("type") == "Kjøp":
            opened[key] = h
            partial[key] = 0
        elif h.get("type") == "Salg" and key in opened:
            if "kostpris" in h:
                proceeds = h["salgsbelop"] + h.get("utdelt", 0)
                partial[key] += proceeds - h["kostpris"] - h["kjopskurtasje"] - h["kurtasje"]
                if not h["rest"]:
                    results.append(round(partial.pop(key), 2))
                    opened.pop(key)
                continue
            buy = opened.pop(key)
            if buy["antall"] == h["antall"] or "utdelt" in h:
                gross = h.get("utdelt",0) + round(h["kurs"]*h["antall"], 2) - round(buy["kurs"]*buy["antall"], 2)
                results.append(round(gross - buy.get("kurtasje", 0) - h.get("kurtasje", 0), 2))
    n = len(results)
    wins = sum(v > 0 for v in results)
    return dict(antall=n, vunnet=wins, tap=sum(v < 0 for v in results),
                treff=round(100*wins/n, 1) if n else None, netto=round(sum(results) + sum(partial.values()), 2))


def archive(p, directory=Path("rapporter")):
    index = set(p.get("arkiv", []))
    for kind in ("morgen", "kveld"):
        r = p.get(kind)
        if not r:
            continue
        day = datetime.strptime(r["tid"], "%d.%m.%Y %H:%M").date()
        name = f"{day}-{kind}.json"
        path = directory/name
        if not path.exists():
            directory.mkdir(exist_ok=True)
            data = json.dumps(r, ensure_ascii=False, allow_nan=False)
            try:
                with path.open("x") as output:
                    output.write(data)
            except FileExistsError:
                pass
        index.add(name)
    p["arkiv"] = sorted(index, reverse=True)
