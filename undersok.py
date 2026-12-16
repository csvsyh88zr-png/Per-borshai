import html,re,time,json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from simulator import fetch

sources={
"YAR":"https://www.yara.com/privacy-and-legal/",
"regj":"https://www.regjeringen.no/no/om-nettstedet/hjelp/rss/id476715/",
"uk":"https://www.gov.uk/search/news-and-communications.atom",
"ft":"https://www.find-tender.service.gov.uk/Developer/Documentation",
"ftlicense":"https://www.find-tender.service.gov.uk/Home/Notice",
"ted":"https://data.europa.eu/en/legal-notice",
"ssb":"https://www.ssb.no/omssb/bruk-av-ssbs-statistikk-og-data",
"eu":"https://docs.ted.europa.eu/api/latest/search.html"
}
def check(pair):
    k,url=pair
    try:
        robots=RobotFileParser('https://'+urlsplit(url).netloc+'/robots.txt')
        try:
            robots.parse(fetch(robots.url).decode().splitlines())
            if not robots.can_fetch("Per-BorsHai",url):raise ValueError("robots")
            time.sleep(max(1,robots.crawl_delay("Per-BorsHai") or 0))
        except Exception as e:
            if getattr(e,'code',0)!=404: raise
        body=fetch(url).decode(errors="replace")
        desc=' '.join(html.unescape(re.sub('<[^>]+>',' ',re.sub(r'<(script|style).*?</\1>',' ',body,flags=re.I|re.S))).split())
        print("PROBE",k,len(body),desc[:45],re.findall(r'.{0,45}(?:NLOD|CC BY|copyright|lisens|reuse|re-use|opphavsrett|gjenbruk|redistribut|attribution|automated|public domain|rss|rettigheter|personal use|permitted|material|privacy|disclaimer|bruk av|vilkår|download|commercial|licence|database|reproduce|creative commons|open government|fritt).{0,90}',desc,re.I)[:6])
        print("PROBE",k,re.findall(r'href="([^"]*(?:opyright|egal-notice|vilkar|lisens|bruksvilk|rss|opphavsrett|java[^"]*feed|terms|privacy|disclaimer|rettighet|/feed|om-nettstedet)[^"]*)"',body,re.I)[:10])
    except Exception as e:print("PROBE",k,str(e)[:100])
from concurrent.futures import ThreadPoolExecutor
list(ThreadPoolExecutor(4).map(check,sources.items()))

from simulator import OSLO
from datetime import datetime
def ted():
    import offentlige
    data=json.loads(fetch(offentlige.TED))
    print("PROBE TED",data["totalNoticeCount"])
    for r in data["notices"]:
        if any(x.replace(" ","") in offentlige.FIRMS for x in r.get("winner-identifier",[])):
            print("PROBE",r["publication-number"],len(r.get("winner-identifier",[])),len(set(x for v in r.get("winner-name",{}).values() for x in v)),r["publication-date"],len(r.get("tender-value",[])))
ted()
