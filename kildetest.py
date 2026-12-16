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
    list(ThreadPoolExecutor(3).map(probe,URLS.items()))
