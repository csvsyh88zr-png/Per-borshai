import html,re,time,json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from simulator import fetch

sources={
"YAR":"https://www.yara.com/privacy-and-legal/",
"regj":"https://www.regjeringen.no/no/rss/Rss/2581966/",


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
        if k=="regj":
            from xml.etree import ElementTree as ET
            entries=ET.fromstring(body).findall("./channel/item")
            print("PROBE regj",len(entries),[x.tag for x in entries[0]],entries[0].findtext("link"),entries[0].findtext("pubDate"))
            return
        if k in ("YAR","regj"):
            links=re.findall(r'<a [^>]*?href="([^"]+)"[^>]*?>(.{0,140}?)</a>',body,re.S|re.I)
            print("PROBE",k,[(u,c.strip()[:45]) for u,c in links if "listeside" in c or "terms" in c.lower() or "learn more" in c.lower() or "rss" in u.lower()][:18])
            for u,c in links:
                if (k=="YAR" and (u in re.findall(r"terms of use that regulate your access and use of this website.{0,900}?href=\"([^\"]+)",body,re.S)) or k=="regj" and "listeside" in c) and u.startswith("/") and not u.startswith("//"):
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


d=json.loads(fetch("https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages?updatedFrom=2026-12-16T14:00:00&updatedTo=2026-12-16T15:00:00&stages=award"))
print("PROBE",d.keys(),len(d["releases"]),str(d.get("links"))[:160],d.get("license"))
for r in d["releases"][:3]:
    print("PROBE",r.keys(),r["id"],r["date"],r["tag"],[(a.get("status"),list(a.keys())) for a in r.get("awards",[])][:2])
    print("PROBE",[(list(a.keys()),list(a.get("identifier",{}).keys())) for a in r.get("parties",[])][:4])
