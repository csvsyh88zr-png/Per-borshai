from concurrent.futures import ThreadPoolExecutor
import re,html,urllib.request
def inspect(url):
 try:
  with urllib.request.urlopen(url,timeout=14) as r:
   page=r.read().decode(errors='replace')
   body=" ".join(html.unescape(re.sub('<[^>]+>',' ',re.sub('<(script|style).*?</\\1>',' ',page,flags=re.S))).split())
   print(r.url,body[:60],re.findall('.{0,45}(?:historical index|index levels|index values|end.of.day|redistribut|free of charge|display licence|external display|index closing|indices data|index data service|web services|licensing agreement).{0,108}',body,re.I)[-7:],sorted(set(re.findall('href="([^"]*(?:market-data-agreement|index-data|eod|web-services|redistribution|licensing|index-level|index-feed)[^"]*)"',page)))[:12])
 except Exception as e:print(url,str(e)[:100])
with ThreadPoolExecutor(4) as pool:
 list(pool.map(inspect,['https://www.euronext.com/en/euronext-indices/index-data','https://www.euronext.com/en/data/market-data/market-data-agreements','https://www.euronext.com/en/data/market-data/euronext-web-services','https://connect2.euronext.com/en/data/market-data','https://www.euronext.com/en/data/market-data/historical-data','https://www.euronext.com/en/data/market-data/market-data-licensing','https://www.euronext.com/en/market-data/euronext-web-services']))
