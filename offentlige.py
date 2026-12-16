"""Publiserte anskaffelser og regulatoriske meldinger. Ingen ny handelspåvirkning."""
import html
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from datetime import timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree
from radar import UNIVERSE, features

TED="https://api.ted.europa.eu/v3/notices/search"
FIRMS=json.loads(Path(__file__).with_name("utstedere.json").read_text())
FDA={
    "device/510k":("decision_date","applicant"),
    "device/recall":("event_date_posted","recalling_firm"),
    "food/enforcement":("report_date","recalling_firm"),
    "drug/enforcement":("report_date","recalling_firm"),
}


def ted_body(day):
    query=f"publication-date >= {day-timedelta(days=6):%Y%m%d} AND winner-country = NOR"
    fields=["publication-number","winner-identifier","winner-name","publication-date",
            "notice-type","tender-value","tender-value-cur"]
    return json.dumps(dict(query=query,fields=fields,limit=250,page=1)).encode()


def normal(name):
    return " ".join(html.unescape(name).casefold().split())


def notice(key,title,url,day,now,source,category,weight):
    return dict(mal=key,tittel=title,url=url,tid=now.isoformat(),datofelt=str(day),
                hentet=now.isoformat(),kilde=source,tillit=.95,styrke=weight,
                treff=[category],tema=[],fare=False,kun_radar=True)


def awards(data,now):
    rows=data["notices"]
    if len(rows)!=data["totalNoticeCount"]:
        raise ValueError("Ufullstendig TED-svar")
    for row in rows:
        if row.get("notice-type") not in ("can-standard","can-social","can-desg","can-tran"):
            continue
        number=row["publication-number"]
        if not re.fullmatch(r"\d{1,8}-\d{4}",number):
            continue
        published=date.fromisoformat(row["publication-date"][:10])
        if not 0<=(now.date()-published).days<7:
            continue
        names={normal(n) for values in row.get("winner-name",{}).values() for n in values}
        ids={str(code).replace(" ","") for code in row.get("winner-identifier",[])}
        for org in sorted(ids & FIRMS.keys()):
            firm=FIRMS[org]
            if normal(firm["navn"]) not in names:
                continue
            item=notice(firm["key"],"Offentlig kontrakt · "+number,
                        "https://ted.europa.eu/en/notice/-/detail/"+number+"#"+org,
                        published,now,"EU · TED","Kontrakt",1)
            item["varsel"]="TED-"+number
            if len(ids)>1 or len(names)>1:
                item["treff"].append("Flere mottakere eller navnevarianter, andel ukjent")
            values=row.get("tender-value") or []
            units=row.get("tender-value-cur") or []
            if len(ids)==len(names)==len(values)==len(units)==1 and re.fullmatch(r"[A-Z]{3}",units[0]):
                if re.fullmatch(r"\d{1,15}(?:\.\d{1,2})?",str(values[0])) and float(values[0])>0:
                    item["oppgitt"]=str(values[0])+" "+units[0]
                    if units[0]=="NOK":
                        item["belop"]=float(values[0])
            yield item


def fda_url(path,day):
    field=FDA[path][0]
    search=f"{field}:[{day-timedelta(days=6):%Y%m%d} TO {day:%Y%m%d}]"
    return "https://api.fda.gov/"+path+".json?"+urlencode(dict(search=search,limit=1000))


def fda(data,path,now):
    field,company=FDA[path]
    if data["meta"]["results"]["total"]!=len(data["results"]):
        raise ValueError("Ufullstendig FDA-svar")
    firms=LEGAL_NAMES
    for row in data["results"]:
        key=firms.get(normal(row.get(company,"")))
        if not key:
            continue
        day=datetime.strptime(row[field],"%Y%m%d").date()
        if not 0<=(now.date()-day).days<7:
            continue
        code=next((k for k in ("k_number","product_res_number","recall_number") if row.get(k)),None)
        if not code or not re.fullmatch("[A-Za-z0-9-]{3,40}",row[code]):
            continue
        cleared=code=="k_number"
        if cleared and row.get("decision_code")!="SESE":
            continue
        title="FDA · 510(k)-klarering" if cleared else "FDA · tilbakekalling"
        link="https://api.fda.gov/"+path+".json?"+urlencode(dict(search=code+':"'+row[code]+'"'))
        yield notice(key,title+" · "+row[code],link,day,now,"openFDA",title,1 if cleared else -2)


GOV = "https://www.gov.uk/search/news-and-communications.atom"
REGJ = "https://www.regjeringen.no/no/rss/Rss/2581966/"
TENDER = "https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages"
OGL = "www.nationalarchives.gov.uk/doc/open-government-licence/version/3"
CHANNELS = {"Regjeringen": REGJ, "GOV.UK": GOV}


def legal_names():
    names = {}
    for firm in FIRMS.values():
        names.setdefault(normal(firm["navn"]), set()).add(firm["key"])
    # Ta bare med øvrige papirer med entydig navn og juridisk selskapsform.
    local = {f["isin"] for f in FIRMS.values()}
    for isin, _, ticker, name in UNIVERSE:
        if (isin not in local and ticker and re.search(r" (?:ASA|PLC|LIMITED|LTD\.?|A/S|N\.V\.)$", name, re.I)):
            names.setdefault(normal(name), set()).add("FRO" if isin=="CY0200352116" else isin)
    return {name:next(iter(keys)) for name,keys in names.items() if len(keys)==1}


LEGAL_NAMES = legal_names()
# Ingen søk på ticker eller delord. Kortnavn tas bare med etter særskilt kontroll.
ALIASES = {**LEGAL_NAMES, "equinor":"EQNR", "aker bp":"AKRBP", "norsk hydro":"NHY",
           "yara international":"NO0010208051", "kongsberg gruppen":"NO0013536151",
           "protector forsikring":"NO0010209331", "nordic mining":"NO0013162693"}
PATTERNS = [(re.compile(r"(?<!\w)"+re.escape(name)+r"(?![\w-])"),key)
            for name,key in ALIASES.items() if len(name)>=6]


def press(raw, source, now):
    atom = source=="GOV.UK"
    root = ElementTree.fromstring(raw)
    rows = root.findall("{*}entry" if atom else "./channel/item")
    if not rows:
        raise ValueError("Mangler pressefeed")
    for row in rows:
        title = row.findtext("{*}title") or ""
        matches = {key for pattern,key in PATTERNS if pattern.search(normal(title))}
        if len(matches)!=1:
            continue
        if atom:
            link = row.find("{*}link")
            if link is None:
                continue
            url = link.get("href","")
            stamp = datetime.fromisoformat(row.findtext("{*}updated"))
        else:
            url = row.findtext("link") or ""
            stamp = parsedate_to_datetime(row.findtext("pubDate"))
        target = urlsplit(url)
        if (target.scheme!="https" or target.netloc!=urlsplit(CHANNELS[source]).netloc
                or not target.path.startswith("/government/news/" if atom else "/no/aktuelt/")
                or not stamp.tzinfo or not timedelta()<=now-stamp<timedelta(days=7)):
            continue
        info = features(title,"")
        categories = [tag for tag,_ in info["tema"]]
        if not categories:
            continue
        # En omtale gir ikke grunnlag for å anta selskapets rolle i en transaksjon.
        item = notice(matches.pop(),source+" · "+", ".join(categories),
                      target._replace(query="",fragment="").geturl(),stamp.date(),now,
                      source,"Myndighetsomtale",0)
        item.update(treff=categories,uklar=True,varsel=item["url"])
        if atom:  # Oppdateringsdato er ikke nødvendigvis publisering.
            item["oppdatert"] = stamp.isoformat()
        else:
            del item["datofelt"]
            item["tid"] = stamp.isoformat()
        yield item


def tender_url(now):
    end = now.astimezone(timezone.utc)
    fmt = "%Y-%m-%dT%H:%M:%S"
    return TENDER+"?"+urlencode(dict(updatedFrom=(end-timedelta(hours=2)).strftime(fmt),
                                    updatedTo=end.strftime(fmt),stages="award"))


def tenders(data, now):
    license_url = urlsplit(data["license"])
    if (license_url.netloc+license_url.path).rstrip("/") != OGL:
        raise ValueError("Ukjent lisens")
    if data.get("links",{}).get("next") or len(data["releases"])>=100:
        raise ValueError("Ufullstendig uttrekk")
    for row in data["releases"]:
        number = row["id"]
        stamp = datetime.fromisoformat(row["date"])
        if ("award" not in row["tag"] or not re.fullmatch(r"\d{6}-\d{4}",number)
                or not stamp.tzinfo or not timedelta()<=now-stamp<timedelta(days=7)):
            continue
        parties = {x["id"]:x for x in row["parties"] if "supplier" in x.get("roles",[])}
        for award in row.get("awards",[]):
            if award.get("status")!="active":
                continue
            for supplier in award.get("suppliers",[]):
                party = parties.get(supplier.get("id"),{})
                legal = normal(party.get("identifier",{}).get("legalName",""))
                key = LEGAL_NAMES.get(legal)
                if not key or normal(supplier.get("name",""))!=legal:
                    continue
                item=notice(key,"Britisk kontrakt · "+number,
                            "https://www.find-tender.service.gov.uk/Notice/"+number+"#"+key,
                            stamp.date(),now,"Find a Tender","Kontrakt",1)
                del item["datofelt"]
                item.update(tid=stamp.isoformat(),varsel="FT-"+number)
                yield item


def collect(p,now,get,cache,status,errors):
    checks=p.setdefault("offentlig_sjekk",{})
    feeds=[("EU · TED",TED,3600),("Find a Tender",tender_url(now),3600)]
    feeds.extend((source,url,900) for source,url in CHANNELS.items())
    feeds.extend(("openFDA · "+path,fda_url(path,now.date()),21600) for path in FDA)
    for label,url,interval in feeds:
        last=checks.get(label)
        if last and now.timestamp()<last["neste"]:
            status[label]=last["status"]
            continue
        result=dict(ok=False,keys=[],tid=now.isoformat())
        try:
            raw=get(url)
            if label in CHANNELS:
                batch=press(raw,label,now)
            elif url==TED:
                batch=awards(json.loads(raw),now)
            elif label=="Find a Tender":
                batch=tenders(json.loads(raw),now)
            else:
                batch=fda(json.loads(raw),label.split(" · ")[-1],now)
            entries=list(batch)
            for x in entries:
                old=cache.get(x["url"])
                if old and x.get("datofelt") and old.get("datofelt")==x["datofelt"]:
                    x.update(tid=old["tid"],hentet=old["hentet"])
                cache[x["url"]]=x
            result.update(ok=True,keys=sorted({x["mal"] for x in entries}))
        except Exception as exc:
            result["feil"]=str(getattr(exc,"code",type(exc).__name__))
            errors.append(label+" · kildefeil")
        status[label]=result
        checks[label]=dict(status=result,neste=now.timestamp()+interval)
