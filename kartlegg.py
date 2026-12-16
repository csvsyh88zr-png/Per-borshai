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
            if re.search(pattern,data+" "+urlsplit(self.link).path,re.I) and not re.search(r"\.css|oembed|/plugins/|\.js\?",url):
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
            if "sparebank1.no" in site:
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


def inspect_source(pair):
    key,url=pair
    try:
        try:
            _,robots=read(urljoin(url,"/robots.txt"))
        except HTTPError as e:
            if e.code!=404:
                raise
            robots=""
        rules=RobotFileParser()
        rules.parse(robots.splitlines())
        if not rules.can_fetch(AGENT,url):
            raise PermissionError
        time.sleep(max(2,rules.crawl_delay(AGENT) or 0))
        final,raw=read(url)
        if key.startswith("model"):
            data=json.loads(raw)
            print("DETAIL",key,data["id"],data.get("cardData",{}).get("license"),data.get("pipeline_tag"),data.get("safetensors",{}).get("total"))
            return
        from html import unescape
        body=" ".join(unescape(re.sub("<[^>]+>"," ",re.sub(r"<(script|style).*?</\1>","",raw,flags=re.S|re.I))).split())
        links=re.findall(r'href=["\x27]([^"\x27]+)["\x27]',raw)
        candidates=list(dict.fromkeys(x for x in links if re.search(r"rss|\.xml|legal|copyright|terms|disclaimer|license|vilk|/feed/|atom|syndicat|policy",x,re.I) and not re.search(r"css|\.js|/press-release/",x)))[:12]
        print("DETAIL",key,final,candidates,body[body.find("Terms of Use – Online")+1200:][:1600] if key=="Gentian" else re.findall(r".{0,30}(?:RSS feed|freely|permitted|free to use|permission|restrictions|prohibited|authorized|re-use|purposes|redistribution|copyright|CC BY|reproduce|Creative Commons).{0,60}",body,re.I)[:3])
    except Exception as exc:
        print("DETAIL",key,type(exc).__name__,str(exc)[:60])


if __name__=="__main__":
    page={"PHO":"www.photocure.com","TGS":"www.tgs.com","GSF":"griegseafood.com",
          "AFK":"arendalsfossekompani.no","NORSE":"flynorse.com",
          "CAPT":"www.capitaltankers.com","STST":"www.stainlesstankers.com",
          "KLDVK":"www.kaldvik.is","MDATA":"www.magnoradatacenter.com",
          "JACK":"www.jacktel.no","SOMA":"www.solstadmaritime.com",
          "OUTLT":"www.outletgroup.no","AQUA":"www.aqualis.no"}
    ids={ticker:c for c,m,ticker,n in json.load(open("univers.json"))}
    list(ThreadPoolExecutor(5).map(survey,[(ids[t],s) for t,s in page.items()]))
    banks=dict(HELG="helgeland",MING="smn",NONG="nord-norge",RING="ringerike-hadeland",
               SB1NO="sor-norge",SNOR="nordmore",SOAG="ostfold-akershus",SPOL="ostlandet")
    root="https://www.sparebank1.no/"
    try:
        robot=RobotFileParser()
        robot.parse(read(root+"robots.txt")[1].splitlines())
        for t,region in banks.items():
            url=root+"nb/"+region+"/privat.html"
            if robot.can_fetch(AGENT,url):
                time.sleep(max(2,robot.crawl_delay(AGENT) or 0))
                try:
                    base,raw=read(url)
                except HTTPError as exc:
                    if exc.code==404:
                        continue
                    raise
                parser=Links(base)
                parser.feed(raw)
                print("SITE",ids[t],json.dumps(dict(site=url[8:],base=base,status="OK",**parser.found)))
    except Exception as exc:
        print("BANK",type(exc).__name__)
