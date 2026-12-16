import html,re,time,json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from simulator import fetch

sources={
"YAR":"https://www.yara.com/privacy-and-legal/",
"regj":"https://www.regjeringen.no/no/om-nettstedet/hjelp/rss/id476715/",

"ft":"https://www.find-tender.service.gov.uk/apidocumentation/1.0/GET-ocdsReleasePackages",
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
        if k=="ft":
            print("PROBE ft",desc[:2100])
        if k in ("YAR","regj"):
            links=re.findall(r'<a [^>]*?href="([^"]+)"[^>]*?>(.{0,140}?)</a>',body,re.S|re.I)
            print("PROBE",k,[(u,c.strip()[:45]) for u,c in links if "listeside" in c or "terms" in c.lower() or "learn more" in c.lower() or "rss" in u.lower()][:18])
            for u,c in links:
                if (k=="YAR" and ("terms" in u.lower() or "terms" in c.lower()) or k=="regj" and "listeside" in c) and u.startswith("/") and not u.startswith("//"):
                    link='https://'+urlsplit(url).netloc+html.unescape(u)
                    if not robots.can_fetch("Per-BorsHai",link): continue
                    time.sleep(2)
                    result=fetch(link).decode(errors="replace")
                    desc=' '.join(html.unescape(re.sub('<[^>]+>',' ',re.sub(r'<(script|style).*?</\1>',' ',result,flags=re.I|re.S))).split())
                    print("PROBE",link,re.findall(r'.{0,45}(?:download|copy|personal|redistribut|automated|commercial|intellectual|reproduct|gjenbruk|abonner).{0,140}',desc,re.I)[:8],re.findall(r'href="([^"]*(?:rss|feed)[^"]*)"',result,re.I)[-9:])
                    break
    except Exception as e:print("PROBE",k,str(e)[:100])
from concurrent.futures import ThreadPoolExecutor
list(ThreadPoolExecutor(4).map(check,sources.items()))

