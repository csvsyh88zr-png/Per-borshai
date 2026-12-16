from datetime import datetime
from simulator import OSLO, update,fetch
from historisk_kontroll import snapshot
from pathlib import Path
import json
from test_virkning import scenario
from analyse import score
from utstedernytt import PLT
now=datetime.now(OSLO)
p=snapshot("7528953")
# Unngå ny forespørsel til SEC etter dagens 403
p["radar_vent"]={"data.sec.gov":now.timestamp()+6*3600}
balance=(p["kontanter"],p["startkapital"],len(p["handler"]))
assert now.date().isoformat()==p["dato"] and now.hour>=18
assert update(p,now,fetch)
assert balance==(p["kontanter"],p["startkapital"],len(p["handler"]))
json.dumps(p,allow_nan=False)
for source,row in p["radar"]["kilder"].items():
    print("PROBE",source,row["ok"],row.get("feil",""),len(row["keys"]),sum(x["kilde"]==source for x in p["hendelser"]))
print("PROBE",p["radar"]["aktive"],p["radar"]["kontroll"],p["feil"])
print("PROBE",len(p["hendelser"]),len(p["signaler"]),len(p["kurser"]),balance)
for x in p["hendelser"]:
    if x.get("kun_radar"):
        assert x["poeng"]==0 and x["beslutning"]=="Kun informasjon"
        print("PROBE",x["mal"],x.get("datofelt"),x["tittel"],x.get("oppgitt"),x["analysevekt"])
    if x.get("abonnement"):
        assert x["mal"]==PLT and score([x],"EQNR")==0
        print("PROBE",x["mal"],x["tid"],x["vurdering"],x["poeng"],x.get("belop"),scenario(now,[]),scenario(now,[x]))
from tilbakeblikk import run
result=run()
expected=json.loads(Path("strategitest.js").read_text().split("window.strategitest=")[1])
assert json.loads(json.dumps(result["resultater"]))==expected["resultater"]
print("PROBE","BACKTEST VERIFIED",result["filer"])
