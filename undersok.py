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

sources=dict(trades15=BASE+"PREVIOUS_TRADING_DAY/OSL",trades16=BASE+"CURRENT_TRADING_DAY/OSL",
 model1="https://huggingface.co/api/models/Xenova/paraphrase-multilingual-MiniLM-L12-v2",
 model2="https://huggingface.co/api/models/Xenova/multilingual-e5-small",
 model3="https://huggingface.co/api/models/Xenova/finbert",
 ted="https://ted.europa.eu/en/legal-notice",jsonTED="https://api.ted.europa.eu/v3/api-docs",
 konkurranse="https://konkurransetilsynet.no/foretakssammenslutninger/",
 konkurranse2="https://konkurransetilsynet.no/",
 reg="https://www.regjeringen.no/no/om-nettstedet/id450834/",
 fda="https://open.fda.gov/terms/",
 jsonFDA="https://api.fda.gov/device/recall.json?limit=1",
 finn="https://www.finanstilsynet.no/",
 norge="https://data.norge.no/nb",
 euronext="https://live.euronext.com/en/products/indices/NO0007035327-XOSL",
 ecb="https://data.ecb.europa.eu/",
 eu="https://competition-cases.ec.europa.eu/",
 doffin="https://www.doffin.no/",
 ir="https://www.sparebank1.no/nb/smn/om-oss/investor.html",
 einnsyn="https://einnsyn.no/",
 euopendata="https://data.europa.eu/en/legal-notice")
list(ThreadPoolExecutor(4).map(inspect,sources.items()))
