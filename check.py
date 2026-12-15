from simulator import fetch
import json,os,re,urllib.parse,subprocess
u='https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking'
out=[]
for link in ["/media/9268/download"]:
 url=urllib.parse.urljoin(u,link)
 out.append(url)
 if urllib.parse.urlsplit(url).hostname=='www.euronext.com':
  import pypdf,io
  t=' '.join(' '.join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(fetch(url))).pages).split())
  s=" ".join(re.findall(".{0,65}(?:personal|free of charge|non-commercial|private investor|individual|public display|exempt|not required|licence is|reporting|distribut).{0,110}",t,re.I)) or t[:700]
  out.extend(str(i)+' '+s[i:i+210] for i in range(0,min(len(s),1260),210))
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out or ['none']),file=f)
