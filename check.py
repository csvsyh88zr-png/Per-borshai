from simulator import fetch
import json,os,re,html
out=[]
for k,u in [('vilkar','https://www.norges-bank.no/Opphavsrett/'),('terms','https://www.ecb.europa.eu/services/disclaimer/html/index.en.html')]:
 try:
  raw=fetch(u).decode('utf-8-sig')
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',re.sub('<script.*?</script>','',raw,flags=re.S))).split())
  s=t[-1950:] if k=='vilkar' else t[t.find("another website's frame")-1200:t.find("another website's frame")+50]
  out.extend(k+str(i)+' '+s[i:i+220] for i in range(0,len(s),220))
 except Exception as e:out.append(k+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
