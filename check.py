from simulator import fetch
import json,os,re,html
out=[]
for k,u in [('nb','https://data.norges-bank.no/api/dataflow'),('ssb','https://data.ssb.no/api/pxwebapi/v2/tables?lang=no&pageSize=10000'),('oslo','https://live.euronext.com/en/product/indices/NO0007035327-XOSL'),('terms','https://www.euronext.com/en/market-data/market-data-agreements')]:
 try:
  raw=fetch(u).decode('utf-8-sig')
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',re.sub('<script.*?</script>','',raw,flags=re.S))).split())
  matches=re.findall('.{0,35}(?:OSEBX|aksjeindeks|oslo børs|stock market|equity index|index data|free of charge|redistribution).{0,95}',t,re.I)
  s=str(len(raw))+' '+t[:65]+' '+str(matches[:5])
  out.extend(k+str(i)+' '+s[i:i+220] for i in range(0,min(len(s),880),220))
 except Exception as e:out.append(k+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out),file=f)
