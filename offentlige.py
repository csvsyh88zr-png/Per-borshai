"""Publiserte anskaffelser og regulatoriske meldinger. Ingen ny handelspåvirkning."""
import html
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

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
        for org in ids & FIRMS.keys():
            firm=FIRMS[org]
            if normal(firm["navn"]) not in names:
                continue
            item=notice(firm["key"],"Offentlig kontrakt · "+number,
                        "https://ted.europa.eu/en/notice/-/detail/"+number+"#"+org,
                        published,now,"EU · TED","Kontrakt",1)
            item["varsel"]="TED-"+number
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
    firms={normal(v["navn"]):v["key"] for v in FIRMS.values()}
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


def collect(p,now,get,cache,status,errors):
    checks=p.setdefault("offentlig_sjekk",{})
    feeds=[("EU · TED",TED,None)]
    feeds.extend(("openFDA · "+path,fda_url(path,now.date()),path) for path in FDA)
    for label,url,path in feeds:
        last=checks.get(label)
        if last and now.timestamp()<last["neste"]:
            status[label]=last["status"]
            continue
        result=dict(ok=False,keys=[],tid=now.isoformat())
        try:
            data=json.loads(get(url))
            entries=list(fda(data,path,now) if path else awards(data,now))
            for x in entries:
                old=cache.get(x["url"])
                if old and old.get("datofelt")==x["datofelt"]:
                    x.update(tid=old["tid"],hentet=old["hentet"])
                cache[x["url"]]=x
            result.update(ok=True,keys=sorted({x["mal"] for x in entries}))
        except Exception as exc:
            result["feil"]=str(getattr(exc,"code",type(exc).__name__))
            errors.append(label+" · kildefeil")
        status[label]=result
        checks[label]=dict(status=result,neste=now.timestamp()+(21600 if path else 3600))
