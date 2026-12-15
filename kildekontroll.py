import re,html
from simulator import fetch
for url in ['https://www.euronext.com/en/euronext-indices/index-data','https://www.euronext.com/en/legal','https://live.euronext.com/en/legal']:

    try:
        raw=fetch(url).decode("utf-8-sig")
        body=" ".join(html.unescape(re.sub('<[^>]*>', ' ',re.sub('<(script|style).*?</\\1>', ' ', raw,flags=re.S))).split())
        print(url,len(raw),body[:120])
        print(re.findall('.{0,45}(?:OSEBX|oslo børs|aksjeindeks|stock market|equity index|end.of.day|delayed data|redistribution|non.commercial|free of charge|licen[cs]e|personal use|automated|reproduction|historical data).{0,125}',body,re.I)[-16:])
        print(set(re.findall('href="([^"]*(?:terms-of|disclaimer|legal-information|delayed-data|index-data)[^"]*)"',raw)))
    except Exception as e:print(url,str(e))
