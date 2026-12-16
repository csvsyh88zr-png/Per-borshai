import html,re,time,json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from simulator import fetch

sources={
"YAR":"https://www.yara.com/news-and-media/",
"regj":"https://www.regjeringen.no/no/id4/",
"konk":"https://konkurransetilsynet.no/",
"uk":"https://www.api.gov.uk/gds/search-api/",
"fin":"https://www.finanstilsynet.no/",
"stat":"https://www.statnett.no/rss/",
"kart":"https://www.kartverket.no/om-kartverket/vilkar-og-lisenser",
"envip":"https://www.envipco.com/legal-notice",
"us":"https://clinicaltrials.gov/about-site/terms-conditions",
"nytt":"https://www.nve.no/nytt-fra-nve/nyheter/",
"nor":"https://www.norad.no/",
"ted":"https://ted.europa.eu/en/legal-notice"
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
        print("PROBE",k,len(body),desc[:45],re.findall(r'.{0,45}(?:NLOD|CC BY|copyright|lisens|reuse|re-use|opphavsrett|gjenbruk|redistribut|attribution|automated|public domain|rss|rettigheter|personal use|permitted|material|privacy|disclaimer|bruk av|vilkår|creative commons|open government|fritt).{0,90}',desc,re.I)[:3])
        print("PROBE",k,re.findall(r'href="([^"]*(?:opyright|egal-notice|vilkar|lisens|bruksvilk|rss|opphavsrett|java[^"]*feed|terms|privacy|disclaimer|rettighet|/feed|om-nettstedet)[^"]*)"',body,re.I)[:10])
    except Exception as e:print("PROBE",k,str(e)[:100])
from concurrent.futures import ThreadPoolExecutor
list(ThreadPoolExecutor(4).map(check,sources.items()))
