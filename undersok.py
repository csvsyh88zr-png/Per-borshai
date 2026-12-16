from simulator import OSLO,fetch
from datetime import datetime
import offentlige
from radar import monitor
now=datetime.now(OSLO)
p={}
cache={}
status={}
errors=[]
offentlige.collect(p,now,monitor(p,now,fetch),cache,status,errors)
print("PROBE",status,errors)
for item in cache.values():print("PROBE",item["mal"],item["tittel"],item.get("oppgitt"))
import kildetest; kildetest.check()
