"""Les offentlige lenker med begrenset dybde. Ingen artikler eller abonnementsdata."""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

AGENT="Per-BorsHai/1.0 (+https://github.com/csvsyh88zr-png/Per-borshai)"
PATTERNS=dict(ir=r"investor|aksjonær|aksjonar|aksjeinformasjon|/ir/?$",
              news=r"news|press|nyhet|børsmelding|meldinger|media centre|media center|aktuelt|stock.exchange",
              feed=r"\brss|atom\+xml|/feed/?$|\.rss|\.atom",
              api=r"api documentation|api-docs|/api/?$|developer portal|json\+oembed|rel.api",
              terms=r"terms|vilkår|disclaimer|copyright|legal notice|opphavsrett|bruksrett|licen[sc]e")


class Links(HTMLParser):
    def __init__(self,base):
        super().__init__()
        self.base=base
        self.link=None
        self.found={}

    def handle_starttag(self,tag,attrs):
        if tag in ("a","link"):
            a=dict(attrs)
            self.link=a.get("href")
            self.handle_data(" ".join(a.get(k) or "" for k in ("type","title","rel","aria-label")))
            if tag=="link":
                self.link=None

    def handle_endtag(self,tag):
        if tag=="a":
            self.link=None

    def handle_data(self,data):
        if not self.link or self.link.startswith("#"):
            return
        url=urljoin(self.base,self.link).split("#")[0]
        if not url.startswith("https://") or len(url)>210 or ".pdf" in url.lower():
            return
        for key,pattern in PATTERNS.items():
            if re.search(pattern,data+" "+self.link,re.I):
                links=self.found.setdefault(key,[])
                if url not in links and len(links)<4:
                    links.append(url)


def read(url):
    with urlopen(Request(url,headers={"User-Agent":AGENT}),timeout=8) as r:
        return r.url,r.read(2000000).decode("utf8","replace")


def survey(pair):
    code,site=pair
    out=dict(site=site)
    try:
        start="https://"+site
        rules=RobotFileParser()
        try:
            final,raw=read(urljoin(start,"/robots.txt"))
            rules.parse(raw.splitlines())
            start=urljoin(final,urlsplit(start).path or "/")
        except HTTPError as e:
            if e.code not in (404,410):
                raise
            rules.parse([])
        pause=max(1,rules.crawl_delay(AGENT) or 0)
        if pause>8 or not rules.can_fetch(AGENT,start):
            raise PermissionError
        time.sleep(pause)
        base,raw=read(start)
        out.update(base=base,status="OK")
        parser=Links(base)
        parser.feed(raw)
        out.update(parser.found)
        for category in ("ir","news","terms"):
            url=next((u for u in out.get(category,[]) if urlsplit(u).netloc==urlsplit(base).netloc
                      and u!=base and rules.can_fetch(AGENT,u) and not re.search(r"/20\d\d/|\.pdf|\?",u)),None)
            if not url:
                continue
            time.sleep(pause)
            try:
                page,raw=read(url)
                out[category+"_checked"]=page
                if category=="terms":
                    plain=" ".join(re.sub("<[^>]+>"," ",raw).split())
                    out["rights"]=list(set(re.findall(r"creative commons|CC BY|automated|scraping|personal use|non-commercial|permission|samtykke|privat bruk|automatisert",plain,re.I)))
                else:
                    sub=Links(page)
                    sub.feed(raw)
                    for name,links in sub.found.items():
                        out[name]=list(dict.fromkeys(out.get(name,[])+links))[:5]
            except Exception as e:
                out[category+"_error"]=str(getattr(e,"code",type(e).__name__))
                if getattr(e,"code",0) in (403,429):
                    break
    except Exception as e:
        out["status"]=str(getattr(e,"code",type(e).__name__))
    print("SITE",code,json.dumps(out,ensure_ascii=False),flush=True)


def check_feed(pair):
    from xml.etree import ElementTree as ET
    from html import unescape
    code,url=pair
    try:
        try:
            _,raw=read(urljoin(url,"/robots.txt"))
        except HTTPError as e:
            if e.code not in (404,410):
                raise
            raw=""
        rules=RobotFileParser()
        rules.parse(raw.splitlines())
        if not rules.can_fetch(AGENT,url):
            raise PermissionError
        time.sleep(max(rules.crawl_delay(AGENT) or 0,2))
        final,text=read(url)
        if code.startswith("INFO"):
            plain=" ".join(unescape(re.sub("<[^>]+>"," ",re.sub(r"<(script|style).*?</\1>","",text,flags=re.S|re.I))).split())
            print("TERMS",code,final,json.dumps(re.findall(r".{0,70}(?:rss|fritt|fri bruk|deling|viderebruk|permission|reproduction|redistribution|commercial use|automated|royalty.free|creative commons|gjenbruk|opphavsrett|terms of use|bruksvilkår).{0,105}",plain,re.I)[:7],ensure_ascii=False))
            return
        root=ET.fromstring(text)
        items=root.findall("./channel/item") or root.findall("{*}entry")
        first=items[0] if items else ET.Element("x")
        print("FEED",code,json.dumps(dict(url=final,count=len(items),issuer=root.findtext("./channel/title"),
              rights=root.findtext("./channel/copyright"),fields=list({x.tag for x in first}),
              date=first.findtext("pubDate"),link=first.findtext("link")),ensure_ascii=False),flush=True)
    except Exception as e:
        print("FEED",code,json.dumps(dict(url=url,error=str(getattr(e,"code",type(e).__name__)))),flush=True)


if __name__=="__main__":
    sources=json.load(open("strommer.json"))
    list(ThreadPoolExecutor(7).map(check_feed,sources.items()))
    sites={"BMG4209G2077":"www.gulfkeystone.com","NO0010759988":"romsdalsbanken.no","NO0013256180":"www.borgestad.com","NO0006001601":"aurskog-sparebank.no","NO0006001908":"melhusbanken.no","NO0013696799":"www.havilavoyages.com","NO0013209858":"flekkefjordsparebank.no","NO0010887110":"68nord.no","NO0013601245":"www.eam.no"}
    list(ThreadPoolExecutor(5).map(survey,sites.items()))
