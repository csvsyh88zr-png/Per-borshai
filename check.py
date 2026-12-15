from simulator import fetch
import json,os
out=[]
for q in ["OSEBX","aksjeindeks","børsindeks"]:
 try:
  d=json.loads(fetch("https://data.ssb.no/api/pxwebapi/v2/tables?lang=no&query="+__import__('urllib.parse').parse.quote(q)))
  out.append(q+' '+str([(r.get('id'),r.get('label'),r.get('timeUnit')) for r in d['tables']])[:200])
 except Exception as e:out.append(q+str(e))
with open(os.environ['GITHUB_OUTPUT'],'a') as f: print('info='+json.dumps(out),file=f)
