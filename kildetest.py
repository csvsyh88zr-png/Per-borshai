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


def accounts_test():
    import re
    for url in ("https://data.brreg.no/regnskapsregisteret/regnskap/923609016",
                "https://data.brreg.no/regnskapsregisteret/regnskap/aarsregnskap/documentation",
                "https://data.brreg.no/regnskapsregisteret/regnskap/swagger-ui/index.html",
                "https://data.brreg.no/regnskapsregisteret/regnskap/v3/api-docs"):
        try:
            raw=fetch(url)
            if url.endswith("016"):
                x=json.loads(raw)[0]
                print("RESULT",url,list(x),list(x["resultatregnskapResultat"]),list(x.get("eiendeler",{})),x["regnskapsperiode"])
            else:
                print("RESULT",url,len(raw),re.findall(r".{0,30}(?:NLOD|lisens|per sekund|per minutt|license).{0,90}",raw.decode("utf-8","replace"),re.I)[:3])
        except Exception as e:
            print("RESULT",url,str(e))


if __name__=="__main__":
    accounts_test()
