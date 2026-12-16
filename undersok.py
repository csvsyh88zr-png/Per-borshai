import json, urllib.request, time,re
from simulator import fetch, BASE
from zipfile import ZipFile
import io
ids=json.load(open("utstedere.json"))
for query in ("publication-date >= 20261210 AND winner-country = NOR","publication-date >= 20260916 AND winner-identifier IN ("+",".join(ids)+")"):
    payload=dict(query=query,fields=["publication-number","winner-identifier","winner-name","publication-date","notice-type","tender-value","tender-value-cur"],limit=250,page=1)
    try:
        req=urllib.request.Request("https://api.ted.europa.eu/v3/notices/search",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","User-Agent":"Per-BorsHai/1.0 github.com/csvsyh88zr-png/Per-borshai"})
        with urllib.request.urlopen(req,timeout=25) as f:
            d=json.load(f)
            print("PROBE count",d.get("totalNoticeCount"))
            for row in d["notices"]:
                r={k:v for k,v in row.items() if k!="links"}
                if row==d["notices"][0] or any(re.sub(r"\D","",i) in ids for i in row.get("winner-identifier",[])):
                    print("PROBE row",str(r)[:460])
    except urllib.error.HTTPError as exc:
        print("PROBE",exc.code,exc.read(300))
        if exc.code in (403,429):break
    except Exception as exc:print("PROBE",exc)
    time.sleep(1)
