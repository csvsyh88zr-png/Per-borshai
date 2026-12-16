import html,re,time,json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from simulator import fetch

sources={
"YAR":"https://www.yara.com/privacy-and-legal/",
"regj":"https://www.regjeringen.no/no/om-nettstedet/hjelp/rss/id476715/",
"uk":"https://www.gov.uk/search/news-and-communications.atom",
"ft":"https://www.find-tender.service.gov.uk/Developer/Documentation",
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
        print("PROBE",k, re.findall(r'.{0,135}(?:rss|terms of use|OCDS|developer|download).{0,85}',body,re.I)[:20])
        if k=="uk":
            from xml.etree import ElementTree as ET
            entries=ET.fromstring(body).findall("{*}entry")
            print("PROBE uk",len(entries),[x.tag for x in entries[0]],entries[0].find("{*}link").attrib)
    except Exception as e:print("PROBE",k,str(e)[:100])
from concurrent.futures import ThreadPoolExecutor
list(ThreadPoolExecutor(4).map(check,sources.items()))

