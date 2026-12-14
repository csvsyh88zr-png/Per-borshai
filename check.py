import json,os,urllib.request,re,html
out=[]
for key,url in [('dnb','https://www.dnb.no/en/markets/shares/si-systematic-internaliser')]:
 try:
  raw=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Per-BorsHai/1.0 github.com/csvsyh88zr-png/Per-borshai"}),timeout=12).read().decode()
  t=' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
  if key=='dnb':
   s=str([[re.sub("<[^>]*>","",c) for c in re.findall(r"<td[^>]*>(.*?)</td>",row,re.S)] for row in re.findall(r"<tr[^>]*>(.*?)</tr>",raw,re.S) if "NO0010096985" in row][:1])
  elif key=='eu':s=t[t.find('ad hoc basis')-60:t.find('ad hoc basis')+610]
  else:s=t[:170]
  out.extend(key+str(i)+s[i:i+210] for i in range(0,min(len(s),1450),210))
 except Exception as e:out.append(key+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(out),file=f)
