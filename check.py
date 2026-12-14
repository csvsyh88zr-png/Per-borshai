from simulator import fetch
import json,os,re,html
out=[]
for k,u in [('NB','https://data.norges-bank.no/api/data/EXR/B.USD.NOK.SP?format=csv&lastNObservations=2'),('ECB','https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml'),('vilkar','https://www.norges-bank.no/Opphavsrett/'),('terms','https://www.ecb.europa.eu/services/disclaimer/html/index.en.html')]:
 try:
  raw=fetch(u).decode('utf-8-sig')
  s=raw[:450] if k in ['NB','ECB'] else ' '.join(re.findall('.{0,60}(?:gjengis|gjenbruk|lisens|viderebruk|reproduction|re-use|reuse|redistrib).{0,160}',' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split()),re.I))
  out.extend(k+str(i)+' '+s[i:i+220] for i in range(0,min(len(s),880),220))
 except Exception as e:out.append(k+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
