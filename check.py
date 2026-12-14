import json,os,urllib.request,re,html
out=[]
for key,url in [('eu','https://www.euronext.com/en/terms-use'),('web','https://newsweb.oslobors.no/'),('sec','https://data.sec.gov/submissions/CIK0001140625.json'),('dnb','https://www.dnb.no/en/markets/shares/si-systematic-internaliser')]:
 try:
  raw=urllib.request.urlopen(url,timeout=12).read().decode()
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
  if key=='dnb':
   i=raw.find('NO0010096985')
   s=' '.join(raw[i-280:i+120].split())+' '+t[t.find('NO0010096985')-115:t.find('NO0010096985')+50]
  elif key=='eu':s=' '.join(re.findall('.{0,65}(?:automat|redistribut|personal use|scrap|non-commercial).{0,150}',t,re.I))
  else:s=t[:170]
  out.extend(key+str(i)+s[i:i+210] for i in range(0,min(len(s),1450),210))
 except Exception as e:out.append(key+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
