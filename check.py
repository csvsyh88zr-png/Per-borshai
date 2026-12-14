from simulator import fetch
from kilder import identities,DNB
import json,os
keys={x["ticker"] for x in json.load(open('portfolio.json'))['handler']}
names=identities(fetch(DNB),{},keys)
with open(os.environ['GITHUB_OUTPUT'],'a') as f:
 print('info='+json.dumps([k+' '+str(names.get(k)) for k in keys]),file=f)
