import json,os,urllib.request,re,html
out=[]
for key,url in [('nw','https://allemannsdata.com/wiki/api/v1/kilder/newsweb/search_announcements?market=XOSL&limit=5&offset=0'),('terms','https://allemannsdata.com/vilkar?lang=en'),('dnb','https://www.dnb.no/en/markets/shares/si-systematic-internaliser')]:
 try:
  raw=urllib.request.urlopen(url,timeout=12).read().decode()
  if key=='nw':
   d=json.loads(raw)
   def schema(x):
    if isinstance(x,list):return [schema(x[0])] if x else []
    if isinstance(x,dict):return {k:schema(v) for k,v in x.items()}
    return str(x)[:28] if isinstance(x,str) and re.match('^20..-',x) else type(x).__name__
   s=str(d['_meta']['sources'])+str([{k:x[k] for k in ('issuer_sign','issuer','markets','url','id')} for x in d['data']['announcements'][:2]])
  else:
   t=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
   s=t[:3600] if key=='terms' else t[t.find('NO00')-80:t.find('NO00')+200]
  out.extend(key+str(i)+s[i:i+210] for i in range(0,min(len(s),3600),210))
 except Exception as e:out.append(key+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
