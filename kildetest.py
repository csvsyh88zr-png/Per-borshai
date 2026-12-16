"""Isolert integrasjonstest. Leser bare fra disk og aktiverte åpne kilder."""
from datetime import datetime
from pathlib import Path
import json
from analyse import collect
from radar import UNIVERSE, rank
from simulator import fetch, OSLO, SHARES, update


def check():
    now=datetime.now(OSLO)
    p={"radarnavn":{SHARES.get(code,code):dict(isin=code) for code,*_ in UNIVERSE}}
    errors=[]
    collect(p,now,fetch,errors)
    events=rank(p["hendelser"],{}, {})
    for source,row in p["radar"]["kilder"].items():
        print("RESULT",source,row["ok"],row.get("feil",""),len(row["keys"]),
              sum(x["kilde"]==source for x in events))
    print("RESULT",len(p["radar"]["aktive"]),len(p["radar"]["mangler"]),errors)
    json.dumps(events,allow_nan=False)


if __name__=="__main__":
    now=datetime.now(OSLO)
    state=json.loads(Path("portfolio.json").read_text())
    if now.hour>=18 and state.get("dato")==str(now.date()) and update(state,now):
        r=state["radar"]
        print("RESULT",r["fungerer"],len(r["aktive"]),r["kontroll"],state["feil"])
        print("RESULT",len(state["hendelser"]),len(state.get("verifiserte_tall",{})),len(state["signaler"]))
        json.dumps(state,allow_nan=False)
    else:
        check()
