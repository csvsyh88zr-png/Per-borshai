import re,html
from simulator import fetch
for url in ['https://data.europa.eu/api/hub/search/search?q=OSEBX&filter=dataset','https://data.norge.no/datasets?search=OSEBX','https://data.ssb.no/api/pxwebapi/v2/tables?lang=no&pageSize=10000','https://data.norges-bank.no/api/dataflow','https://www.euronext.com/en/market-data/market-data-agreements','https://www.euronext.com/en/market-data/indices','https://live.euronext.com/en/product/indices/NO0007035327-XOSL']:
    try:
        raw=fetch(url).decode("utf-8-sig")
        body=" ".join(html.unescape(re.sub('<[^>]*>', ' ',re.sub('<(script|style).*?</\\1>', ' ', raw,flags=re.S))).split())
        print(url,len(raw),body[:120])
        print(re.findall('.{0,45}(?:OSEBX|oslo børs|aksjeindeks|stock market|equity index|end.of.day|delayed data|redistribution|non.commercial|free of charge).{0,125}',body,re.I)[-8:])
        print(set(re.findall('href="([^"]*(?:terms-of|disclaimer|legal-information|delayed-data|index-data)[^"]*)"',raw)))
    except Exception as e:print(url,str(e))
