"""Etterprøvbare hypoteser. Ingen tekst sendes til en modell."""
import hashlib
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

UNIVERSE = json.loads(Path(__file__).with_name("univers.json").read_text())
RULES = [
    ("Kontrakt", 2, r"kontraktstildeling|ordreinngang.{0,15}økte|ordre på|contract award|order intake increased"),
    ("Tapt kontrakt", -2, r"mistet kontrakt|contract terminat|order cancel"),
    ("Kvartalsrapport", 0, r"quarterly results|kvartalsrapport|[qQ][1-4] (?:20|results)"),
    ("Innsidekjøp", 1, r"innsidekjøp|primary insider.{0,40}(?:bought|purchase)"),
    ("Innsidesalg", -1, r"innsidesalg|primary insider.{0,40}(?:sold|sale)"),
    ("Oppkjøp eller fusjon", 0, r"oppkjøp|fusjon|acquisition|merger|takeover"),
    ("Forskning", 0, r"forskningsresultat|clinical trial|studieresultat"),
    ("Godkjenning", 2, r"myndighetsgodkjenning mottatt|(?:fda|ema) (?:approves|grants approval)"),
    ("Negativt studieresultat", -3, r"failed to meet.{0,30}endpoint|avslag på godkjenning"),
    ("Finansiering", 0, r"finansiering|financing|refinancing"),
    ("Emisjon", -1, r"emisjon|private placement|rights issue"),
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
    amount = re.search(r"\bNOK\s*([\d]+(?:[.,]\d{1,2})?)\s*(millioner|million|milliarder|billion|mill|mn|bn)\b",text,re.I)
    value = None
    if amount and "Kontrakt" in dict(hits) and not uncertain:
        value = float(amount[1].replace(",","."))*(1e9 if amount[2].lower() in ("milliarder","billion","bn") else 1e6)
    return dict(tema=hits, uklar=uncertain, belop=value)


def relative(item, facts):
    """Kun eksplisitt kontrollerte NOK-tall tilgjengelige før publisering."""
    if not item.get("belop") or not facts.get("kilde","").startswith("https://"):
        return {}
    try:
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
        q = prices.get(key,{})
        reaction = None
        if q.get("forste_tid") and (datetime.fromisoformat(q["forste_tid"]) < datetime.fromisoformat(x["tid"])
                                   <= datetime.fromisoformat(q["tid"])) and q.get("forste",0)>0:
            reaction = round(100*(q["kurs"]/q["forste"]-1),2)
        priced = bool(weight and reaction is not None and reaction*(1 if weight>0 else -1)>=2)
        factor = .4 if key=="Marked" else 1
        points = weight*x["tillit"]*x["aktualitet"]*factor*min(1,importance/65)
        if priced and weight>0:
            points *= .25
        x.update(poeng=round(points,3), betydning=importance, relativ=rel,
                 risiko="Høy" if danger or weight<0 else "Uavklart" if not weight else "Moderat",
                 usikkerhet="Høy" if unclear or not weight else "Moderat",
                 innpriset="Mulig" if priced else "Uavklart", reaksjon=reaction,
                 vurdering=", ".join(labels) or "Ingen entydig kursdriver",
                 retning="Positiv" if weight>0 else "Negativ" if weight<0 else "Nøytral")
        if unclear:
            x["vurdering"]+=" · forbehold eller motstridende signaler"
        if rel:
            x["tallkilde"]=facts[key]["kilde"]
        title = re.sub(r"[^\w]+"," ",x["tittel"].casefold()).strip()
        if "6-K" in x["tittel"]:
            title=x["url"]
        token=(key,title,x["tid"][:10])
        old=unique.get(token)
        if old is None or (danger,x["tillit"],importance)>(old.get("fare",False),old["tillit"],old["betydning"]):
            unique[token]=x
    return sorted(unique.values(),key=lambda x:datetime.fromisoformat(x["tid"]),reverse=True)

MACRO = {
    "Federal Reserve": ("https://www.federalreserve.gov/feeds/press_all.xml","/newsevents/pressreleases/monetary"),
    "ECB": ("https://www.ecb.europa.eu/rss/press.html","/press/pr/"),
}


def macro(name, raw, now, event):
    url,path=MACRO[name]
    rows=ET.fromstring(raw).findall("./channel/item")
    if not rows:
        raise ValueError("Tom RSS")
    for item in rows:
        link=item.findtext("link") or ""
        title=item.findtext("title") or ""
        target=urlsplit(link)
        if (target.scheme!="https" or target.netloc!=urlsplit(url).netloc
                or not ("/"+target.path.lstrip("/")).startswith(path) or not title):
            continue
        stamp=parsedate_to_datetime(item.findtext("pubDate"))
        if not timedelta()<=now-stamp<timedelta(days=7):
            continue
        x=event("Marked",title,link,stamp,title)
        if name=="SSB" and not x["tema"] and not re.search("BNP|arbeidsledighet|eksport|import|produksjon|prisindeks",title,re.I):
            continue
        x.update(kilde=name,tillit=.95)
        yield x


def monitor(p,now,get):
    """Ikke gjenta en forespørsel i karantene, heller ikke etter omstart."""
    from urllib.error import HTTPError
    waits=p.setdefault("radar_vent",{})
    def request(url):
        domain=urlsplit(url).hostname
        if now.timestamp()<waits.get(domain,0):
            raise TimeoutError("Kilde i karantene")
        try:
            return get(url)
        except HTTPError as exc:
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
    active={key for row in status.values() if row["ok"] for key in row["keys"]}
    delay=[(datetime.fromisoformat(x["hentet"])-datetime.fromisoformat(x["tid"])).total_seconds()/60
           for x in events if x.get("hentet")]
    universe={code for code,_,_,_ in UNIVERSE}
    covered={p["radarnavn"].get(k,{}).get("isin",k) for k in active} & universe
    p["radar"]=dict(kilder=status,tid=now.isoformat(),fungerer=sum(x["ok"] for x in status.values()),
                    antall=len(universe),aktive=sorted(covered),mangler=sorted(universe-covered),
                    forsinkelse=round(sum(delay)/len(delay),1) if delay else None)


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
        if x["mal"]=="Marked" or not x.get("hentet") or not x["poeng"]:
            continue
        token=hashlib.sha256((x["mal"]+x["url"]).encode()).hexdigest()[:24]
        records.setdefault(token,dict(ticker=x["mal"],url=x["url"],signal=now.isoformat(),
                                      poeng=x["poeng"],resultat={}))
    for r in records.values():
        if len(r["resultat"])==4:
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

MACRO["SSB"]=("https://www.ssb.no/rss","/")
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


def decisions(p,now,prices,control):
    signals={x["ticker"]:x["signal"] for x in p["signaler"]}
    for x in p["hendelser"]:
        if x["mal"]=="Marked":
            x["beslutning"]="Markedsvekt" if x["poeng"] else "Kun informasjon"
        elif x["poeng"] or x.get("fare"):
            x["beslutning"]=signals.get(x["mal"],"Ingen ny handelsvurdering")
        else:
            x["beslutning"]="Kun informasjon"
    comparable=bool(prices) and all(a["ticker"] in prices and a.get("tid")==prices[a["ticker"]]["tid"]
                                    for state in (p,control) for a in state["beholdning"])
    base=control["startverdi"]
    diff=round(p["portefoljeverdi"]-control["portefoljeverdi"],2) if comparable else None
    p["radar"]["kontroll"]=dict(start=control["starttid"],differanse=diff,
        radar=round(p["portefoljeverdi"]-base,2) if comparable else None,
        tidligere=round(control["portefoljeverdi"]-base,2) if comparable else None)
    if comparable:
        p.setdefault("radarhistorikk",{})[str(now.date())]=dict(p["radar"]["kontroll"],tid=now.isoformat())
