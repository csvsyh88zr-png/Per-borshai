from simulator import fetch
import json,os,re,html,urllib.parse
out=[]
u="https://www.euronext.com/en/market-data/market-data-agreements"
urls=set(urllib.parse.urljoin(u,x) for x in re.findall('href="([^"]+)"',fetch(u).decode()) if any(k in x for k in ['index-licens','index-data','indices-data']) and '/en/' in x)
for u in sorted(urls)[:2]:
 try:
  raw=fetch(u).decode()
  raw=raw.split("<main")[-1].split("</main>")[0]
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',re.sub('<script.*?</script>','',raw,flags=re.S))).split())
  s=u+" "+t[:1500]
  out.extend(str(i)+' '+s[i:i+210] for i in range(0,min(len(s),2100),210))
 except Exception as e:out.append(str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out or ['none']),file=f)
