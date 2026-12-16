import html,re,time,json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from simulator import fetch

sources={
"YAR":"https://www.yara.com/rss-news/",
"AUTO":"https://www.autostoresystem.com/investors",
"NOL":"https://www.northernocean.no/subscribe-to-press-releases/",
"FRO":"https://www.frontlineplc.cy/subscribe-press-releases/",
"STECH":"https://soiltech.no/investor/",
"ENVIP":"https://www.envipco.com/legal-notice",
"regj":"https://www.regjeringen.no/no/om-nettstedet/id450834/",
"konk":"https://konkurransetilsynet.no/foretakssammenslutninger/",
"sokk":"https://www.sodir.no/om-oss/om-nettstedet/",
"nr":"https://www.gov.uk/help/terms-conditions",
"fin":"https://www.finanstilsynet.no/om-finanstilsynet/om-nettstedet/",
"nb":"https://www.nbim.no/en/investments/voting/annual-shareholder-meetings/",
"off":"https://data.norge.no/nb/nlod/2.0",
"stat":"https://www.statnett.no/om-statnett/nyheter-og-pressemeldinger/",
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
        print("PROBE",k,len(body),desc[:45],re.findall(r'.{0,45}(?:NLOD|CC BY|copyright|lisens|reuse|re-use|opphavsrett|gjenbruk|redistribut|attribution|automated|public domain|rss|creative commons|open government|fritt).{0,90}',desc,re.I)[:3])
        print("PROBE",k,re.findall(r'href="([^"]*(?:opyright|egal-notice|vilkar|lisens|bruksvilk|rss|opphavsrett|terms|rettighet|/feed|om-nettstedet)[^"]*)"',body,re.I)[:5])
    except Exception as e:print("PROBE",k,str(e)[:100])
from concurrent.futures import ThreadPoolExecutor
list(ThreadPoolExecutor(4).map(check,sources.items()))
from tilbakeblikk import run
print("BACKTEST",json.dumps(run()))
