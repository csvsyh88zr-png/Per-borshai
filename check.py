from simulator import fetch
import json,os,re,html,urllib.parse
out=[]
u="https://www.euronext.com/en/market-data/market-data-agreements"
urls=set(urllib.parse.urljoin(u,x) for x in re.findall('href="([^"]+)"',fetch(u).decode()) if any(k in x for k in ['index-licens','index-data','indices-data']) and '/en/' in x)
for u in sorted(urls)[:5]:
 try:
  raw=fetch(u).decode()
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',re.sub('<script.*?</script>','',raw,flags=re.S))).split())
  s=u+' '+' '.join(re.findall('.{0,65}(?:free of charge|public display|non-commercial|redistribution|licence is|license is|prior permission|licence agreement|licensing agreement|internal use|external use).{0,110}',t,re.I)[-5:])
  out.extend(str(i)+' '+s[i:i+210] for i in range(0,min(len(s),840),210))
 except Exception as e:out.append(str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out or ['none']),file=f)
