import json, urllib.request, time
from simulator import fetch

for query,fields in [
 ("publication-date >= 20261210 AND winner-country = NOR",["publication-number","winner-identifier","winner-name","publication-date","notice-type"]),
 ("publication-date >= 20261210 AND buyer-country = NOR",["publication-number","winner-name","winner-identifier","publication-date"]),
 ("publication-date >= 20261210 AND CY = NOR",["publication-number","organisation-identifier","organisation-name","publication-date"])]:
    payload=dict(query=query,fields=fields,limit=5,page=1)
    try:
        req=urllib.request.Request("https://api.ted.europa.eu/v3/notices/search",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","User-Agent":"Per-BorsHai/1.0 github.com/csvsyh88zr-png/Per-borshai"})
        with urllib.request.urlopen(req,timeout=15) as f:
            d=json.load(f)
            print("PROBE",query,d.get("totalNoticeCount"),str(d["notices"][:1])[:780])
    except urllib.error.HTTPError as exc:
        print("PROBE",exc.code,exc.read(300))
        if exc.code in (403,429):break
    except Exception as exc:print("PROBE",exc)
    time.sleep(1)
