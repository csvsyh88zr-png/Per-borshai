from simulator import fetch,BASE
from zipfile import ZipFile
import io,json,re,html
from concurrent.futures import ThreadPoolExecutor

def inspect(pair):
    name,url=pair
    try:
        raw=fetch(url)
        if name.startswith("trades"):
            with ZipFile(io.BytesIO(raw)) as z:
                with z.open('Trades_Equities.csv') as f:
                    print("PROBE",name,len(raw),f.readline()[:90],f.readline()[:440],re.findall(rb'2026-\d\d-\d\d',f.readline())[:2])
        elif name.startswith("model"):
            d=json.loads(raw)
            print("PROBE",name,d.get('sha'),d.get("cardData",{}).get("license"),[x["rfilename"] for x in d['siblings'] if 'quantized' in x['rfilename'] or 'tokenizer.json' in x['rfilename']][:5])
        elif name.startswith("json"):
            d=json.loads(raw)
            print("PROBE",name,list(d)[:7],str(d.get("info",{}))[:380])
        else:
            body=raw.decode(errors='replace')
            desc=' '.join(html.unescape(re.sub('<[^>]+>',' ',re.sub(r'<(script|style).*?</\1>',' ',body,flags=re.I|re.S))).split())
            print("PROBE",name,len(raw),desc[:60],re.findall(r'.{0,45}(?:NLOD|CC BY|copyright|lisens|reuse|re-use|opphavsrett|gjenbruk|redistribut|attribution|automated|public domain).{0,100}',desc,re.I)[:4],re.findall(r'href="([^"]*(?:opyright|egal-notice|vilkar|lisens|bruksvilk|rss|opphavsrett)[^"]*)"',body,re.I)[:4])
    except Exception as exc:print("PROBE",name,str(exc)[:100])

sources=dict(jsonFDA1="https://api.fda.gov/device/recall.json?limit=1",
 tedapi="https://docs.ted.europa.eu/api/latest/index.html",
 eu="https://commission.europa.eu/legal-notice_en", ted="https://docs.ted.europa.eu/api/latest/search.html",
 gov="https://www.find-tender.service.gov.uk/Developer/Documentation",
 gov2="https://www.find-tender.service.gov.uk/TermsAndConditions",
 gov3="https://www.contractsfinder.service.gov.uk/apidocumentation",
 us="https://www.usaspending.gov/about",
 ntb="https://kommunikasjon.ntb.no/om-oss",
 konkurranse="https://konkurransetilsynet.no/",rss="https://konkurransetilsynet.no/feed/",
 er="https://konkurransetilsynet.no/om-nettstedet/",
 cd="https://competition-policy.ec.europa.eu/mergers/cases_en",
 fdar="https://open.fda.gov/apis/device/recall/",
 fda2="https://open.fda.gov/apis/device/510k/",
 fda3="https://open.fda.gov/terms/",
 model4="https://huggingface.co/api/models/intfloat/multilingual-e5-small")
list(ThreadPoolExecutor(4).map(inspect,sources.items()))
for path in ["device/recall","device/510k","drug/enforcement"]:
    try:
        d=json.loads(fetch("https://api.fda.gov/"+path+".json?limit=1"))
        print("PROBE",path,list(d["results"][0]),d["meta"]["last_updated"])
    except Exception as e: print("PROBE",path,str(e))
