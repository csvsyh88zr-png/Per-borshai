import json,os,urllib.request,re,html
out=[]
for key,url in [('eu','https://www.euronext.com/en/terms-use'),('web','https://newsweb.oslobors.no/'),('sec','https://data.sec.gov/submissions/CIK0001140625.json'),('dnb','https://www.dnb.no/en/markets/shares/si-systematic-internaliser')]:
 try:
  raw=urllib.request.urlopen(url,timeout=12).read().decode()
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
  if key=='dnb':
   from kilder import identities
   import collections
   names=identities(raw.encode(),{},collections.defaultdict() if False else {i for i in re.findall("[A-Z]{2}[A-Z0-9]{9}[0-9]",raw)})
   out.append(str(len(names)))
   s=str(names.get('NO0010096985'))
  elif key=='eu':s=t[t.find('ad hoc basis')-60:t.find('ad hoc basis')+610]
  else:s=t[:170]
  out.extend(key+str(i)+s[i:i+210] for i in range(0,min(len(s),1450),210))
 except Exception as e:out.append(key+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
