"""Les historiske Git-objekter i minnet. Ingen nedlasting, tilpasning eller handel."""
import json
import subprocess
from datetime import datetime, timedelta
from simulator import money, stop_level
from risiko import guard, lessons


def snapshot(rev):
    return json.loads(subprocess.check_output(["git","show",rev+":portfolio.json"]))


def replay():
    revisions = subprocess.check_output(
        ["git","rev-list","--reverse","77d4b98..7528953","--","portfolio.json"],text=True)
    checks = {}
    for rev in revisions.split():
        p = snapshot(rev)
        now = datetime.fromisoformat(p["historikk"][-1][0])
        day = now.date().isoformat()
        checks.setdefault(day, [0,0,0])
        positions = {a["ticker"]:a for a in p["beholdning"]}
        value, blocked = guard(p,positions,now)
        assert value == p["portefoljeverdi"], rev
        for a in positions.values():
            if not timedelta(minutes=15) <= now-datetime.fromisoformat(a["tid"]) <= timedelta(minutes=35):
                continue
            entry, high = a["inngang"], a.get("topp",a["kurs"])
            checks[day][0] += 1
            checks[day][1] += a["kurs"] <= (high*.96 if high >= entry*1.04 else entry*.97)
            checks[day][2] += a["kurs"] <= stop_level(entry,high)
    print("Dato / ferske posisjonsobservasjoner / gammel og ny stopp nådd",checks)
    assert blocked == "Dagstap minst 2 %"
    assert money(value-p["dagstart"]) == -742.97
    for h in p["handler"][-4:]:
        if h["type"]=="Kjøp":
            # Kontantsaldo etter dette kjøpet før neste salg.
            later = p["handler"][p["handler"].index(h)+1:]
            cash = money(p["kontanter"]-sum((1 if x["type"]=="Salg" else -1)*
                         money(x["antall"]*x["kurs"])-x["kurtasje"] for x in later))
            assert cash < .2*next(v for t,v in p["historikk"] if t==h["kontroll"])
            print(h["ticker"],cash,"kr etter kjøp · avvist av reservekravet")
    print(*lessons(p,p["kurser"],day),sep="\n")


if __name__ == "__main__":
    replay()
