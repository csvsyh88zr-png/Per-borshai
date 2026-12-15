from simulator import fetch
import json,os,re,urllib.parse,subprocess
u='https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking'
out=[]
for link in set(re.findall('href="([^"]+\\.pdf)"',fetch(u).decode())):
 if 'benchmark' not in link.lower(): continue
 url=urllib.parse.urljoin(u,link)
 out.append(url)
 if urllib.parse.urlsplit(url).hostname=='www.euronext.com':
  t=' '.join(subprocess.check_output(['pdftotext','-','-'],input=fetch(url)).decode().split())
  s=' '.join(re.findall('.{0,75}(?:personal|free of charge|non-commercial|private investor|individual|public display|exempt|not required).{0,105}',t,re.I))
  out.extend(str(i)+' '+s[i:i+210] for i in range(0,min(len(s),1260),210))
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out or ['none']),file=f)
