import json,os,urllib.request,re,html
out=[]
for key,url in [('nw','https://allemannsdata.com/wiki/api/v1/kilder/newsweb/search_announcements?market=XOSL&limit=5&offset=0'),('wiki','https://allemannsdata.com/wiki/'),('nn','https://www.nordnet.no/no/kundeservice/prisliste')]:
 try:
  raw=urllib.request.urlopen(url,timeout=12).read().decode()
  if key=='nw':
   d=json.loads(raw)
   def schema(x):
    if isinstance(x,list):return [schema(x[0])] if x else []
    if isinstance(x,dict):return {k:schema(v) for k,v in x.items()}
    return str(x)[:28] if isinstance(x,str) and re.match('^20..-',x) else type(x).__name__
   s=str(schema(d))
  else:
   t=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
   s=' '.join(re.findall('.{0,45}(?:vilkår|lisens|begrensning|Mini |0,15 %).{0,150}',t,re.I)[:5])+str(re.findall('href="([^"]*(?:terms|vilkar|lisens)[^"]*)"',raw))
  out.extend(key+str(i)+s[i:i+210] for i in range(0,min(len(s),1050),210))
 except Exception as e:out.append(key+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
