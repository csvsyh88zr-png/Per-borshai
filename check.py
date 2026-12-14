from simulator import fetch, datetime, OSLO
from valuta import rates
import os,json
errors=[]
data=rates(fetch,datetime.now(OSLO).date(),errors)
with open(os.environ['GITHUB_OUTPUT'],'a') as f:
    print('info='+json.dumps(errors+[x['valuta']+str(x['verdier']) for x in data]),file=f)
assert len(data)==2
