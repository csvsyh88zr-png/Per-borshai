import os,json
from simulator import update,datetime,OSLO
p=json.load(open('portfolio.json'))
p['referanse']={}
update(p,datetime.now(OSLO))
summary=[str(len(p.get('navn',{})))+' navn / '+str(len(p['kurser']))+' kurser / '+str(len(p['referanse']))+' referanser / '+str(len(p['hendelser']))+' hendelser',str(p['feil'])[:200]]
with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('info='+json.dumps(summary),file=f)
