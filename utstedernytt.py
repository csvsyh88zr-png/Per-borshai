"""Sortér varsler fra utsteders egen RSS-abonnementslenke. Ingen artikkeltekst."""
import hashlib
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

# https://www.polight.com/investors/contact/rss-2/ → /rss/pressrelease.aspx
# Endelig adresse kontrollert i Actions 49856505227. Ingen generell MFN-strøm.
PLT = "NO0012535832"
URL = "https://mfn.se/all/a/polight.rss"
LABEL = "poLight · MFN RSS"


def notices(raw, now, event):
    channel=ET.fromstring(raw).find("channel")
    if channel is None or channel.findtext("title","").strip()!="MFN":
        raise ValueError("Ukjent kanal")
    valid=False
    seen=set()
    for row in channel.findall("item")[:60]:
        link=(row.findtext("link") or "").strip()
        target=urlsplit(link)
        title=(row.findtext("title") or "").strip()
        if (target.scheme!="https" or target.netloc!="mfn.se"
                or not re.fullmatch(r"/a/polight/[a-zA-Z0-9_-]+",target.path)
                or not re.search(r"\bpolight\b",title,re.I)):
            continue
        try:
            stamp=parsedate_to_datetime(row.findtext("pubDate"))
            if not stamp.tzinfo or stamp>now:
                continue
        except (TypeError,ValueError,OverflowError):
            continue
        valid=True
        if now-stamp>=timedelta(days=7):
            continue
        notice=row.findtext("{*}newsId") or target.path
        if notice in seen:
            continue
        seen.add(notice)
        item=event(PLT,title,"https://mfn.se"+target.path,stamp,"")
        tags=list(dict.fromkeys(item["treff"]+[label for label,_ in item["tema"]]))
        item.update(kilde=LABEL,tillit=.85,abonnement=True,
                    tittel="poLight · "+(", ".join(tags) or "Selskapsmelding"),
                    varsel=hashlib.sha256(notice.encode()).hexdigest()[:24])
        yield item
    if not valid:
        raise ValueError("Ingen verifiserte meldinger")


def receive(p,now,get,event,cache,status,errors):
    instrument=p.get("radarnavn",{}).get(PLT,{})
    if instrument.get("isin")!=PLT or instrument.get("ticker")!="PLT":
        return
    row=status[LABEL]=dict(keys=[PLT],ok=False)
    try:
        batch=list(notices(get(URL),now,event))
        row.update(ok=True,antall=len(batch))
        for item in batch:
            cache[item["url"]]=item
    except Exception as exc:
        row["feil"]=str(getattr(exc,"code",type(exc).__name__))
        errors.append(LABEL+" · "+row["feil"])
