"""Etterprøvbare hypoteser. Ingen tekst sendes til en modell."""
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

UNIVERSE = json.loads(Path(__file__).with_name("univers.json").read_text())
RULES = [
    ("Resultatvarsel", -3, r"earnings warning|cuts? (?:its )?guidance|profit warning|resultatvarsel|nedjusterer (?:utsiktene|guidingen)"),
    ("Tilbakekjøp", 1, r"buy back own shares|tilbakekjøp av (?:egne )?aksjer|share repurchase"),
    ("Utbytteøkning", 2, r"øker utbyttet|dividend increase"),
    ("Utbyttekutt", -2, r"kutter utbyttet|dividend cut"),
    ("Kontrakt", 2, r"signs? (?:an? )?(?:nre )?framework agreement|awarded a contract|tildelt kontrakt|vinner kontrakt|kontraktstildeling|ordreinngang.{0,15}økte|ordre på|contract award|order intake increased"),
    ("Tapt kontrakt", -2, r"mistet kontrakt|contract terminat|order cancel"),
    ("Kvartalsrapport", 0, r"quarterly results|kvartalsrapport|[qQ][1-4] (?:20|results)"),
    ("Innsidekjøp", 1, r"innsidekjøp|primary insider.{0,40}(?:bought|purchase)"),
    ("Innsidesalg", -1, r"innsidesalg|primary insider.{0,40}(?:sold|sale)"),
    ("Primærinnsider · retning ukjent", 0, r"mandatory notifications? of trade|meldepliktig handel"),
    ("Oppkjøp eller fusjon", 0, r"oppkjøp|fusjon|acquisition|merger|takeover"),
    ("Forskning", 0, r"forskningsresultat|clinical trial|studieresultat"),
    ("Godkjenning", 2, r"myndighetsgodkjenning mottatt|(?:fda|ema) (?:approves|grants approval)"),
    ("Negativt studieresultat", -3, r"failed to meet.{0,30}endpoint|avslag på godkjenning"),
    ("Finansiering", 0, r"finansiering|financing|refinancing"),
    ("Emisjon", -1, r"emisjon|private placement|rights issue|subsequent offering|share capital increase"),
    ("Utbytte", 0, r"utbytte|dividend"),
    ("Råvarer", 0, r"brent|crude oil|oljepris|commodity|naturgass"),
    ("Renter eller inflasjon", 0, r"inflation|inflasjon|rente|interest rate|monetary policy|konsumpris"),
    ("Valuta", 0, r"exchange rate|kronekurs|valuta"),
    ("Internasjonal risiko", 0, r"tariff|tollsatser|sanctions|sanksjoner|geopolit"),
]


def features(title, body):
    text = title+" "+body
    hits = [(name,w) for name,w,pattern in RULES if re.search(pattern,text,re.I)]
    uncertain = bool(re.search(r"\b(may|might|rumour|kan|mulig|ikke|not|no|denies|avviser)\b",title,re.I))
    amount = re.search(r"\bNOK\s*([\d]{1,9}(?:[.,]\d{1,2})?)\s*(millioner|million|milliarder|billion|mill|mn|bn)\b",text,re.I)
    value = None
    if amount and len(re.findall(r"\bNOK\s*\d",text,re.I))==1 and "Kontrakt" in dict(hits) and not uncertain:
        value = float(amount[1].replace(",","."))*(1e9 if amount[2].lower() in ("milliarder","billion","bn") else 1e6)
    return dict(tema=hits, uklar=uncertain, belop=value)


def relative(item, facts):
    """Kun eksplisitt kontrollerte NOK-tall tilgjengelige før publisering."""
    if not item.get("belop") or not facts.get("kilde","").startswith("https://"):
        return {}
    try:
        published = datetime.fromisoformat(item.get("datofelt") or item["tid"]).date()
        if facts.get("periode") and not 0 <= (published-datetime.fromisoformat(facts["periode"]).date()).days <= 550:
            return {}
        if item.get("datofelt") and facts["verifisert"][:10]>=item["datofelt"]:
            return {}
        age = datetime.fromisoformat(item["tid"])-datetime.fromisoformat(facts["verifisert"])
        if not timedelta() <= age <= timedelta(days=370):
            return {}
    except (KeyError,ValueError,TypeError):
        return {}
    return {key:round(100*item["belop"]/base,2) for key in
            ("omsetning","markedsverdi","driftsresultat","eiendeler")
            if isinstance((base:=facts.get(key)),(float,int)) and math.isfinite(base) and base>0}


def rank(events, facts, prices):
    unique = {}
    for raw in events:
        x = raw.copy()
        key = x["mal"]
        tags = x.get("tema",[])
        labels = list(dict.fromkeys(x["treff"]+[a for a,b in tags]))
        weights = [w for a,w in tags if w]+([x["styrke"]] if x["styrke"] else [])
        conflict = len({w>0 for w in weights})>1
        danger = x.get("fare",False)
        unclear = x.get("uklar") or conflict
        weight = 0 if unclear else max(weights,key=abs,default=0)
        if danger:
            labels.insert(0,"Mulig finansiell krise")
            weight = 0 if unclear else -3
        rel = relative(x,facts.get(key,{}))
        importance = min(100, (95 if danger else 15+25*abs(weight) if weight else 35 if labels else 10)
                         + min(15,int(rel.get("omsetning",0))))
        important=any(a in {"Kontrakt","Tapt kontrakt","Resultatvarsel","Oppkjøp eller fusjon",
                            "Innsidekjøp","Innsidesalg","Primærinnsider · retning ukjent"} for a in labels)
        if important:
            importance=max(importance,60)
        important = important or bool({"Finansiering","Emisjon"}.intersection(labels))
        x["prioritet"]=bool(key!="Marked" and (important or danger) and x["aktualitet"]>=5/7)
        q = prices.get(key,{})
        reaction = x.get("reaksjon")
        if not x.get("datofelt") and q.get("forste_tid") and (datetime.fromisoformat(q["forste_tid"]) < datetime.fromisoformat(x["tid"])
                                   <= datetime.fromisoformat(q["tid"])) and q.get("forste",0)>0:
            reaction = round(100*(q["kurs"]/q["forste"]-1),2)
        priced = bool(weight and reaction is not None and reaction*(1 if weight>0 else -1)>=2)
        factor = .4 if key=="Marked" else 1
        points = weight*x["tillit"]*x["aktualitet"]*factor*min(1,importance/65)
        if not x.get("datofelt") and q.get("tid") and datetime.fromisoformat(q["tid"])<datetime.fromisoformat(x["tid"]):
            points=0
            labels.append("Venter på handel etter publisering")
        if priced and weight>0:
            points *= .25
        x.update(poeng=round(points,3), betydning=importance, relativ=rel,
                 risiko="Høy" if danger or weight<0 else "Uavklart" if not weight else "Moderat",
                 usikkerhet="Høy" if unclear or not weight else "Moderat",
                 innpriset="Mulig" if priced else "Uavklart", reaksjon=reaction,
                 vurdering=", ".join(labels) or "Ingen entydig kursdriver",
                 retning="Positiv" if weight>0 else "Negativ" if weight<0 else "Nøytral")
        if x.get("kun_radar"):
            x["analysevekt"],x["poeng"]=x["poeng"],0
        if unclear:
            x["vurdering"]+=" · forbehold eller motstridende signaler"
        if rel:
            x["tallkilde"]=facts[key]["kilde"]
            x["regnskapsdato"]=facts[key].get("periode")
        title = re.sub(r"[^\w]+"," ",x["tittel"].casefold()).strip()
        if "6-K" in x["tittel"]:
            title=x["url"]
        token=(key,x.get("varsel",title),x.get("datofelt") or datetime.fromisoformat(x["tid"]).astimezone(timezone.utc).date().isoformat())
        x["id"]=hashlib.sha256(json.dumps(token).encode()).hexdigest()[:24]
        old=unique.get(token)
        if old is None or (danger,x["tillit"],importance)>(old.get("fare",False),old["tillit"],old["betydning"]):
            unique[token]=x
    return sorted(unique.values(),key=lambda x:(x["prioritet"],datetime.fromisoformat(x["tid"])),reverse=True)

# Offisielle RSS-lenker fra sodir.no/aktuelt/nyheter/rss/ og sec.gov/about/rss-feeds.
# Disse vises kun i radaren og får ingen handelsvekt.
NEWS_ONLY = {
    "Sokkeldirektoratet · leteboring": ("https://www.sodir.no/aktuelt/nyheter/rss/resultat-av-leteboring/", "/"),
    "Sokkeldirektoratet · produksjon": ("https://www.sodir.no/aktuelt/nyheter/rss/produksjonstall/", "/"),
    "SEC · pressemeldinger": ("https://www.sec.gov/news/pressreleases.rss", "/news/"),
}

MACRO = {
    **NEWS_ONLY,
    "SSB": ("https://www.ssb.no/rss","/"),
    "Federal Reserve": ("https://www.federalreserve.gov/feeds/press_all.xml","/newsevents/pressreleases/monetary"),
    "ECB": ("https://www.ecb.europa.eu/rss/press.html","/press/pr/"),
}


def macro(name, raw, now, event):
    url,path=MACRO[name]
    if name in NEWS_ONLY:
        if len(raw)>2_000_000 or (b"<!DOCTYPE" if isinstance(raw,bytes) else "<!DOCTYPE") in raw:
            raise ValueError("Uventet RSS-format")
    rows=ET.fromstring(raw).findall("./channel/item")
    if not rows:
        raise ValueError("Tom RSS")
    valid=False
    for item in rows:
        link=(item.findtext("link") or "").strip()
        title=(item.findtext("title") or "").strip()
        try:
            target=urlsplit(link)
            stamp=parsedate_to_datetime(item.findtext("pubDate") or "")
        except (ValueError,TypeError,OverflowError):
            continue
        if (target.scheme!="https" or target.netloc!=urlsplit(url).netloc
                or not ("/"+target.path.lstrip("/")).startswith(path) or not title):
            continue
        if not stamp.tzinfo or stamp>now or not target.path.strip("/") or any(c.isspace() for c in link):
            continue
        valid=True
        if now-stamp>=timedelta(days=7):
            continue
        x=event("Marked",title,link,stamp,title)
        if name=="SSB" and not x["tema"] and not re.search("BNP|arbeidsledighet|eksport|import|produksjon|prisindeks",title,re.I):
            continue
        x.update(kilde=name,tillit=.95)
        if name in NEWS_ONLY:
            x.update(kun_radar=True, styrke=0)
        yield x
    if name in NEWS_ONLY and not valid:
        raise ValueError("Ingen gyldige RSS-poster")


class SourcePaused(TimeoutError):
    pass


def monitor(p,now,get):
    """Ikke gjenta en forespørsel i karantene, heller ikke etter omstart."""
    from urllib.error import HTTPError
    import time
    waits=p.setdefault("radar_vent",{})
    last={}
    started=time.monotonic()
    def request(url):
        domain=urlsplit(url).hostname
        if now.timestamp()<waits.get(domain,0):
            raise SourcePaused("Kilde i karantene")
        if time.monotonic()-started>100:
            raise SourcePaused("Tidsbudsjett brukt")
        if domain in last:
            time.sleep(max(0,1-(time.monotonic()-last[domain])))
        last[domain]=time.monotonic()
        try:
            return get(url)
        except HTTPError as exc:
            if domain=="api.fda.gov" and exc.code==404 and exc.fp:
                try:
                    message=json.loads(exc.read(4096))["error"]["message"]
                except (KeyError, ValueError, TypeError):
                    message=None
                if message=="No matches found!" and not (exc.headers or {}).get("Retry-After"):
                    return b'{"meta":{"results":{"total":0}},"results":[]}'
            retry=exc.headers.get("Retry-After","") if exc.headers else ""
            until=now.timestamp()+(21600 if exc.code==403 else 900)
            if retry:
                try:
                    until=max(until,now.timestamp()+int(retry) if retry.isdigit()
                              else parsedate_to_datetime(retry).timestamp())
                except (TypeError,ValueError,OverflowError):
                    pass
            waits[domain]=until
            raise
    return request


def coverage(p,now,status,events):
    """Vellykket kildekontroll og mottatt melding er to ulike måltall."""
    companies={code:dict(marked=mic,antall=0,kilder=[],feil=[],register=False)
               for code,mic,_,_ in UNIVERSE}
    names=p.get("radarnavn",{})
    def company(key):
        return companies.get(names.get(key,{}).get("isin",key))

    for label,source in status.items():
        for key in source["keys"]:
            row=company(key)
            if row is None:
                continue
            if label=="Brønnøysundregistrene":
                row["register"]=source["ok"]
            elif source["ok"]:
                row["kilder"].append(label)
            else:
                row["feil"].append(label+" · "+source.get("feil","kilde utilgjengelig"))
    delays=[]
    seen=set()
    for event in events:
        row=company(event["mal"])
        if (row is None or event.get("observert") or event.get("kilde")=="Brønnøysundregistrene"
                or not event.get("hentet") or not event.get("tid")):
            continue
        stamp=datetime.fromisoformat(event["tid"])
        received=datetime.fromisoformat(event["hentet"])
        if not stamp<=received<=now or now-stamp>=timedelta(days=7):
            continue
        identity=event.get("id") or (event["mal"],event["url"])
        if identity in seen:
            continue
        seen.add(identity)
        delay=(received-stamp).total_seconds()/60
        if not event.get("datofelt"):
            delays.append(delay)
        row["antall"]+=1
        if "siste" not in row or stamp>datetime.fromisoformat(row["siste"]):
            row.update(siste=event["tid"],hentet=event["hentet"],datofelt=event.get("datofelt"),forsinkelse=None if event.get("datofelt") else round(delay,1),
                       kilde=event["kilde"],url=event["url"])
    active=sorted(code for code,x in companies.items() if x["antall"])
    p["radar"]=dict(kilder=status,tid=now.isoformat(),fungerer=sum(x["ok"] for x in status.values()),
                    antall=len(companies),aktive=active,mangler=sorted(companies.keys()-set(active)),
                    selskap=companies,register=sum(x["register"] for x in companies.values()),
                    forsinkelse=round(sum(delays)/len(delays),1) if delays else None)


def due(start,n,close):
    day=start
    while n:
        day+=timedelta(days=1)
        if close(day.date()):
            n-=1
    return day


def observe(p,now,prices,close):
    records=p.setdefault("radarlogg",{})
    for x in p["hendelser"]:
        if x["mal"]=="Marked" or not x.get("hentet") or not x.get("analysevekt",x["poeng"]):
            continue
        token=x["id"]
        records.setdefault(token,dict(ticker=x["mal"],url=x["url"],signal=now.isoformat(),
                                      poeng=x.get("analysevekt",x["poeng"]),resultat={}))
    for r in records.values():
        if r.get("avbrutt") or len(r["resultat"])==4:
            continue
        q=prices.get(r["ticker"])
        if not q or not math.isfinite(q["kurs"]) or q["kurs"]<=0:
            continue
        stamp=datetime.fromisoformat(q["tid"])
        signal=datetime.fromisoformat(r["signal"])
        if stamp<=signal or not timedelta(minutes=15)<=now-stamp<=timedelta(minutes=35):
            continue
        if "start" not in r:
            if stamp.date()<=due(signal,1,close).date():
                r.update(start=q["tid"],kurs=q["kurs"])
            continue
        start=datetime.fromisoformat(r["start"])
        targets={"1t":start+timedelta(hours=1)}
        targets.update({f"{n}d":due(start,n,close) for n in (1,5,20)})
        for label,target in targets.items():
            if stamp.date()==target.date() and timedelta()<=stamp-target<=timedelta(minutes=30):
                r["resultat"].setdefault(label,dict(tid=q["tid"],kurs=q["kurs"],
                    prosent=round(100*(q["kurs"]/r["kurs"]-1),3)))

REGISTER="https://data.brreg.no/enhetsregisteret/api/enheter?organisasjonsform=ASA&size=1000"


def register(p,now,get,event,cache,status):
    ids=json.loads(Path(__file__).with_name("utstedere.json").read_text())
    label="Brønnøysundregistrene"
    previous=p.setdefault("register",{})
    if previous.get("dato")!=str(now.date()):
        data=json.loads(get(REGISTER))
        if data["page"]["totalPages"]!=1 or len(data["_embedded"]["enheter"])!=data["page"]["totalElements"]:
            raise ValueError("Ufullstendig register")
        found={}
        for row in data["_embedded"]["enheter"]:
            org=row["organisasjonsnummer"]
            if org not in ids or row["navn"]!=ids[org]["navn"]:
                continue
            state=[text for field,text in (("konkurs","Konkurs"),("underAvvikling","Under avvikling"),
                ("underTvangsavviklingEllerTvangsopplosning","Tvangsavvikling")) if row.get(field)]
            old=previous.get("enheter",{}).get(org,{})
            found[org]=dict(status=state,tid=old["tid"] if old.get("status")==state else now.isoformat())
        if not found:
            raise ValueError("Ingen entydige registertreff")
        previous.update(dato=str(now.date()),enheter=found)
    covered=[]
    for org,entry in previous["enheter"].items():
        if org not in ids:
            continue
        key=ids[org]["key"]
        covered.append(key)
        link="https://virksomhet.brreg.no/nb/oppslag/enheter/"+org
        cache.pop(link,None)
        if entry["status"]:
            title=", ".join(entry["status"])
            item=event(key,title,link,datetime.fromisoformat(entry["tid"]),title)
            item.update(fare=True,kilde=label,tillit=1,observert=True,hentet=entry["tid"])
            cache[link]=item
            p["registerstopp"].append(key)
    status[label]=dict(ok=True,keys=covered)


def spread_cost(state,start,prices):
    from risiko import estimated_spread
    cost=state.get("radar_spread",0)
    for h in state["handler"][start:]:
        q=prices[h["ticker"]]
        cost+=estimated_spread(q)*h["antall"]*h["kurs"]/2
    state["radar_spread"]=round(cost,4)


def decisions(p,now,prices,control):
    signals={x["ticker"]:x["signal"] for x in p["signaler"]}
    for x in p["hendelser"]:
        if x.get("kun_radar"):
            x["beslutning"]="Kun informasjon"
        elif x["mal"]=="Marked":
            x["beslutning"]="Markedsvekt" if x["poeng"] else "Kun informasjon"
        elif x["poeng"] or x.get("fare"):
            x["beslutning"]=signals.get(x["mal"],"Ingen ny handelsvurdering")
        else:
            x["beslutning"]="Kun informasjon"
    comparable=bool(prices) and all(a["ticker"] in prices and a.get("tid")==prices[a["ticker"]]["tid"]
                                    and (now.hour>=17 or now-datetime.fromisoformat(a["tid"])<=timedelta(minutes=35))
                                    for state in (p,control) for a in state["beholdning"])
    base=control["startverdi"] + control.get("innskudd", {}).get("belop", 0)
    active=p["portefoljeverdi"]-base-p.get("radar_spread",0)
    previous=control["portefoljeverdi"]-base-control.get("radar_spread",0)
    diff=round(active-previous,2) if comparable else None
    p["radar"]["kontroll"]=dict(start=control["starttid"],differanse=diff,
        radar=round(active,2) if comparable else None,
        tidligere=round(previous,2) if comparable else None)
    if comparable:
        p.setdefault("radarhistorikk",{})[str(now.date())]=dict(p["radar"]["kontroll"],tid=now.isoformat())


ACCOUNTS="https://data.brreg.no/regnskapsregisteret/regnskap/"


def financials(data,org,now):
    eligible=[]
    for row in data:
        period=row["regnskapsperiode"]
        end=datetime.fromisoformat(period["tilDato"]).date()
        days=(end-datetime.fromisoformat(period["fraDato"]).date()).days
        if (row["virksomhet"]["organisasjonsnummer"]==org and row["valuta"]=="NOK"
                and not row.get("avviklingsregnskap") and 360<=days<=370
                and 0<(now.date()-end).days<=550):
            eligible.append(row)
    if not eligible:
        return None
    x=max(eligible,key=lambda r:(r["regnskapsperiode"]["tilDato"],r["regnskapstype"]=="KONSERN"))
    result=x["resultatregnskapResultat"]["driftsresultat"]
    facts=dict(omsetning=result["driftsinntekter"].get("sumDriftsinntekter"),
               driftsresultat=result.get("driftsresultat"),eiendeler=x["eiendeler"].get("sumEiendeler"))
    return dict(**facts,kilde=ACCOUNTS+org,verifisert=now.isoformat(),
                periode=x["regnskapsperiode"]["tilDato"],type=x["regnskapstype"])


def refresh_facts(p,now,get,errors):
    # Én forespørsel per kjøring. Tidligere kjente tall beholdes ved kildefeil.
    issuers=json.loads(Path(__file__).with_name("utstedere.json").read_text())
    checked=p.setdefault("regnskap_sjekket",{})
    held={a["ticker"] for a in p.get("beholdning",[])}
    facts=p.setdefault("verifiserte_tall",{})
    available=p.get("register",{}).get("enheter",{})
    for org in sorted(available,key=lambda i:(issuers.get(i,{}).get("key") not in held,checked.get(i,""))):
        if org not in issuers or (org in checked and now-datetime.fromisoformat(checked[org])<timedelta(days=30)):
            continue
        key=issuers[org]["key"]
        try:
            row=financials(json.loads(get(ACCOUNTS+org)),org,now)
            if row and row.get("periode")!=facts.get(key,{}).get("periode"):
                facts[key]=row
            checked[org]=now.isoformat()
        except Exception:
            errors.append("Regnskapsregisteret · "+org)
        break
