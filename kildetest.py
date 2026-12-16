"""Enkeltstående kontroll av offentlig metadata og vilkår. Ingen aktivering."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import html
import re
import json
import xml.etree.ElementTree as ET
from analyse import BANK
from kilder import DNB

URLS = dict(
    dnb=DNB, bank=BANK,
    ssb="https://www.ssb.no/rss",
    ssblic="https://www.ssb.no/omssb/vilkar-for-bruk-av-materiale-fra-ssb",
    ecb="https://www.ecb.europa.eu/rss/press.html",
    ecblic="https://www.ecb.europa.eu/services/disclaimer/html/index.en.html",
    fed="https://www.federalreserve.gov/feeds/press_all.xml",
    fedlic="https://www.federalreserve.gov/disclaimer.htm",
    sec="https://data.sec.gov/submissions/CIK0001140625.json",
    fro="https://data.sec.gov/submissions/CIK0000913290.json",
    globe="https://www.globenewswire.com/RssFeed",
    cision="https://news.cision.com/",
    mfn="https://mfn.se/",
    e24="https://e24.no/robots.txt",
    fa="https://www.finansavisen.no/robots.txt",
    dn="https://www.dn.no/robots.txt",
    reuters="https://www.reuters.com/robots.txt",
    equinor="https://www.equinor.com/news",
    oslo="https://live.euronext.com/en/markets/oslo/equities/list")


def probe(pair):
    name,url=pair
    try:
        req=Request(url,headers={"User-Agent":"Per-BorsHai/1.0 github.com/csvsyh88zr-png/Per-borshai"})
        with urlopen(req,timeout=18) as r:
            raw=r.read(8000000)
            info=[name,r.status,r.headers.get_content_type(),len(raw)]
        data=raw.decode("utf-8","replace")
        if name in ("sec","fro"):
            info.append(json.loads(raw)["cik"])
        elif name in ("bank","ecb","fed","ssb"):
            root=ET.fromstring(raw)
            info.extend([root.tag,len(root.findall(".//item"))])
        elif name.endswith("lic"):
            text=" ".join(html.unescape(re.sub("<[^>]*>"," ",data)).split())
            info.extend(re.findall(r".{0,50}(?:reproduc|permission|gjenbruk|lisens|copyright|public domain).{0,160}",text,re.I)[:6])
        elif name=="dnb":
            from collections import Counter
            info.append(Counter(re.findall(r"\b(XOSL|XOAS|MERK|XOSM)\b",data)))
        else:
            info.extend([x[:140] for x in re.findall(r'href=["\x27]([^"\x27 ]*(?:terms|vilkar|rss|legal|disclaimer)[^"\x27 ]*)',data,re.I)[:5]])
        print("RESULT",*info,flush=True)
    except HTTPError as exc:
        print("RESULT",name,exc.code,flush=True)
    except Exception as exc:
        print("RESULT",name,type(exc).__name__,flush=True)


if __name__=="__main__":
    pass


def mapping():
    import csv,io,zipfile
    from simulator import fetch,BASE
    from collections import defaultdict
    names={}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",fetch(DNB).decode(),re.S|re.I):
        c=[" ".join(html.unescape(re.sub("<[^>]+>","",x)).split())
           for x in re.findall(r"<td\b[^>]*>(.*?)</td>",row,re.S|re.I)]
        if len(c)==6 and c[-1] in ("XOSL","MERK","XOAS"):
            names[c[3]]=(c[-1],c[0],c[2])
    venues=defaultdict(set)
    with zipfile.ZipFile(io.BytesIO(fetch(BASE+"PREVIOUS_TRADING_DAY/OSL"))) as z:
        with io.TextIOWrapper(z.open("Trades_Equities.csv"),encoding="utf-8-sig") as f:
            next(f)
            for row in csv.DictReader(f):
                venues[row["Venue"]].add(row["MifidInstrumentID"])
    print("RESULT venues",{k:len(v) for k,v in venues.items()},len(names))
    for isin,data in sorted(names.items()):
        print("MAP",json.dumps([isin,*data],ensure_ascii=False))
    for mic,ids in venues.items():
        if mic in ("MERK","XOAS","XOSL"):
            print("MISSING",mic," ".join(sorted(ids-names.keys())))


def terms():
    from simulator import fetch
    for url in ("https://www.ssb.no","https://www.ssb.no/omssb/bruk-av-ssbs-materiale",
                URLS["ecblic"],"https://www.equinor.com/about-us/terms-and-conditions",
                "https://www.euronext.com/terms-use","https://www.cision.com/legal/terms-of-use/",
                "https://mfn.se/terms"):
        try:
            raw=fetch(url).decode("utf-8","replace")
            body=" ".join(html.unescape(re.sub("<[^>]*>"," ",raw)).split())
            print("RESULT",url,re.findall(r'href="([^"]*(?:vilk|lisens|bruk-av)[^"]*)"',raw)[:5],
                  re.findall(r".{0,50}(?:may freely|exception below|except for|redistribut|gjenbruk|lisens|automated|scrap|non-commercial|re-use|creative commons).{0,220}",body,re.I)[:5])
        except Exception as e:
            print("RESULT",url,str(e))


if __name__=="__main__":
    from simulator import fetch
    for url in ("https://www.ssb.no/diverse/lisens",URLS["ecblic"],"https://www.cision.com/legal/","https://mfn.se/terms",
                "https://www.globenewswire.com/TermsAndConditions","https://www.brreg.no/bruke-data-fra-bronnoysundregistrene/",
                "https://data.brreg.no/enhetsregisteret/api/enheter?navn=Equinor%20ASA&size=1",
                "https://www.sec.gov/files/company_tickers_exchange.json"):
        try:
            raw=fetch(url).decode("utf-8","replace")
            body=" ".join(html.unescape(re.sub("<[^>]*>"," ",raw)).split())
            pos=body.find("Subject to the exception")
            if pos>=0:
                print("RESULT",url,body[pos:pos+1300])
            else:
                print("RESULT",url,len(body),re.findall(r".{0,60}(?:NLOD|lisen[sc]|permission|terms of use|creative commons|copyright|automatisk).{0,180}",body,re.I)[:4])
        except Exception as e:
            print("RESULT",url,str(e))
    for name in ("ssb","ecb","fed"):
        item=ET.fromstring(fetch(URLS[name])).find(".//item")
        print("RESULT",name,[x.tag for x in item],item.findtext("link"),item.findtext("pubDate"))
