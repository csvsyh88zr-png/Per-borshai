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


if __name__=="__main__":
    codes={t:c for c,m,t,n in json.load(open("univers.json")) if t}
    sites={codes[t]:host for t,host in (line.split() for line in open("kandidater.txt"))}
    sites.update(CisionFeed="feed.cision.com",MFNfeed="feed.mfn.se",GlobeInfo="www.globenewswire.com/NewsRoom",
                 NTBinfo="www.ntb.no",CisionInfo="www.cision.no",MFNinfo="mfn.se/coverage")
    list(ThreadPoolExecutor(12).map(survey,sites.items()))
    from urllib.parse import urlencode
    ids=[c for c,m,t,n in json.load(open("univers.json")) if not t]
    q='SELECT ?isin ?company ?name ?site WHERE { VALUES ?isin { '+" ".join(json.dumps(i) for i in ids)+' } ?company wdt:P946 ?isin . OPTIONAL { ?company wdt:P856 ?site } OPTIONAL { ?company rdfs:label ?name FILTER(LANG(?name)="en") } }'
    try:
        data=json.loads(read("https://query.wikidata.org/sparql?"+urlencode(dict(query=q,format="json")))[1])
        for row in data["results"]["bindings"]:
            print("WIKI",json.dumps({k:v["value"] for k,v in row.items()}))
    except Exception as e:
        print("WIKI",str(e))
