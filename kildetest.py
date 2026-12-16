"""Isolert integrasjonstest. Leser bare fra disk og aktiverte åpne kilder."""
from datetime import datetime
from pathlib import Path
import json
from analyse import collect
from radar import UNIVERSE, rank
from simulator import fetch, OSLO, SHARES, update


def check():
    now=datetime.now(OSLO)
    p={"radarnavn":{SHARES.get(code,code):dict(isin=code,ticker=t) for code,_,t,_ in UNIVERSE}}
    errors=[]
    collect(p,now,fetch,errors)
    events=rank(p["hendelser"],{}, {})
    for source,row in p["radar"]["kilder"].items():
        print("RESULT",source,row["ok"],row.get("feil",""),len(row["keys"]),
              sum(x["kilde"]==source for x in events))
    print("RESULT",len(p["radar"]["aktive"]),len(p["radar"]["mangler"]),errors)
    json.dumps(events,allow_nan=False)
    return events


if __name__=="__main__":
    now=datetime.now(OSLO)
    state=json.loads(Path("portfolio.json").read_text())
    if now.hour>=18 and state.get("dato")==str(now.date()) and update(state,now):
        r=state["radar"]
        print("RESULT",r["fungerer"],len(r["aktive"]),r["kontroll"],state["feil"])
        print("RESULT",len(state["hendelser"]),len(state.get("verifiserte_tall",{})),len(state["signaler"]))
        json.dumps(state,allow_nan=False)
        events=state["hendelser"]
    else:
        events=check()
    from test_virkning import scenario
    from utstedernytt import PLT
    from analyse import score
    for x in events:
        if x.get("abonnement"):
            assert x["mal"]==PLT and score([x],"EQNR")==0
            print("LIVE",x["mal"],x["tid"],x["vurdering"],x["poeng"],x.get("belop"),x["url"])
            lag=(datetime.fromisoformat(x["hentet"])-datetime.fromisoformat(x["tid"])).total_seconds()/60
            print("FIRST OBSERVATION",round(lag,1),"min")
            print("SENSITIVITY",scenario(now,[]),scenario(now,[x]))
