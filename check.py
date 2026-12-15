from simulator import fetch
import json,os,re,urllib.parse,subprocess
u='https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking'
raw=fetch(u).decode().split("<main")[-1].split("</main>")[0]
out=[x[:215] for x in re.findall(".{0,175}Download benchmarking.{0,35}",raw,re.I)] or re.findall("href=.([^ ]{5,160})",raw)[:3]
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out or ['none']),file=f)
