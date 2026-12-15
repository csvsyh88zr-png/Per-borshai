from simulator import fetch
import json,os,re,urllib.parse,subprocess
u='https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking'
raw=fetch(u).decode().split("<main")[-1].split("</main>")[0]
out=[x for x in re.findall('href="([^"]+)"',raw) if "pdf" in x or "policy" in x][:4]
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out or ['none']),file=f)
