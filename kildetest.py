"""Les reelle kilder med driftskoden. Verken portefølje eller logger skrives."""
from datetime import datetime
import json
from analyse import collect
from radar import UNIVERSE, rank
from simulator import fetch, OSLO, SHARES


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
    check()
