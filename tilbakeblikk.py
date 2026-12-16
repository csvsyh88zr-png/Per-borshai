"""Isolert, kronologisk gjenspilling. Bruk arkiverte originalfiler eller offentlig OSL-uttrekk."""
import argparse
import hashlib
import json
from bisect import bisect_left, bisect_right
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from analyse import weighted
from radar import rank
from forsok import execution
from historisk_kontroll import snapshot
from risiko import estimated_spread
from simulator import BASE, OSLO, fetch, money, process, quotes, results

DAYS=("2026-12-15","2026-12-16")
START="48bbaf5"
VARIANTS={"Gjeldende":None,"Dynamisk":0,"Fast 10 %":.10,"Fast 15 %":.15,"Fast 20 %":.20}


def session(raw,day):
    end=datetime.fromisoformat(day+"T17:30").replace(tzinfo=OSLO)
    tape={}
    quotes(raw,end.date(),end,tape=tape)
    if not tape:
        raise ValueError("Feil handelsdag eller manglende fil: "+day)
    for values in tape.values():
        values.sort(key=lambda x:x[0])
    return tape


def windows(tape,now,final):
    cutoff=now-timedelta(minutes=15)
    first=now.replace(hour=9,minute=0) if final else now-timedelta(hours=1)
    for key,prints in tape.items():
        left=bisect_left(prints,first,key=lambda x:x[0])
        right=bisect_right(prints,cutoff,key=lambda x:x[0])
        seen=[(t,v,n) for t,v,n,pub in prints[left:right] if t<=pub<=cutoff]
        if seen:
            yield key,seen


def summary(rows):
    t,v,n=rows[-1]
    return dict(kurs=v,tid=t.isoformat(),siste_volum=n,forste=rows[0][1],forste_tid=rows[0][0].isoformat(),
                maks=max(r[1] for r in rows),min=min(r[1] for r in rows),handler_i_fil=len(rows),
                omsetning=sum(p*q for _,p,q in rows),volum=sum(q for _,_,q in rows))


def observed(p,now,market,prints,final):
    prices=market.copy()
    for a in p["beholdning"]:
        k=a["ticker"]
        if k not in market:
            continue
        rows=prints[k]
        q=prices[k]=market[k].copy()
        fill=execution(a,rows,now) if p.get("_forsok") and not final else None
        if fill:
            t,v,n=fill
            # Utførelsen er låst til første tilstrekkelige handel. Senere handler er
            # kun med i markedsstatistikk på kontrolltidspunktet.
            q.update(kurs=v,tid=t.isoformat(),siste_volum=n)
        last=datetime.fromisoformat(a["tid"])
        q["periode_topp"]=max([q["kurs"]]+[v for t,v,n in rows if last<t<=datetime.fromisoformat(q["tid"])])
    return prices


class Replay:
    def __init__(self,start,reserve):
        self.p=deepcopy(start)
        if reserve is not None:
            self.p["_forsok"]=True
            self.p["_fast"]=reserve
        self.start=self.high=start["portefoljeverdi"]
        self.cost=self.spread=self.draw=self.count=0
        self.outcomes=[]
        self.basis={a["ticker"]:money(a["antall"]*a["kurs"]) for a in start["beholdning"]}
        self.daily=[]
        self.reserves=Counter()

    def step(self,now,market,prints,final,events):
        p=self.p
        day=now.date().isoformat()
        if p["dato"]!=day:
            p.update(dato=day,kurser={},dagstart=p["portefoljeverdi"],referanse=p["kveld"]["kurser"])
        p["hendelser"]=events
        before=len(p["handler"])
        prices=observed(p,now,market,prints,final)
        process(p,now,prices,not final)
        if not final:
            self.reserves[round(p.get("_reserve",.2)*100)]+=1
        for h in p["handler"][before:]:
            k=h["ticker"]
            gross=money(h["antall"]*h["kurs"])
            half=gross*estimated_spread(market[k])/2
            self.cost+=h["kurtasje"]
            self.spread+=half
            self.count+=1
            if h["type"]=="Salg":
                self.outcomes.append(gross-h["kurtasje"]-half-self.basis.pop(k))
            else:
                self.basis[k]=gross+h["kurtasje"]+half
        value=p["portefoljeverdi"]-self.spread
        self.high=max(self.high,value)
        self.draw=max(self.draw,100*(1-value/self.high))
        if final:
            if any(a["ticker"] not in market for a in p["beholdning"]):
                raise ValueError("Ufullstendig sluttverdsetting")
            results(p,now,True,market,money)
            p["kveld"]={"kurser":{k:x["kurs"] for k,x in market.items()}}
            self.daily.append(money(value))

    def report(self):
        wins=sum(x>0 for x in self.outcomes)
        n=len(self.outcomes)
        return dict(slutt=self.daily,netto=money(self.daily[-1]-self.start),
                    prosent=round(100*(self.daily[-1]/self.start-1),4),handler=self.count,
                    salg=n,vinnere=wins,treff=round(100*wins/n,1) if n else None,
                    kurtasje=money(self.cost),spread=money(self.spread),fall=round(self.draw,4),
                    reserve=dict(self.reserves))


def digest(tape):
    # ZIP-metadata kan endres selv når observasjonsrekkefølgen er den samme.
    h=hashlib.sha256()
    for key,records in sorted(tape.items()):
        for trade,price,qty,published in records:
            h.update(f"{key}|{trade.isoformat()}|{price}|{qty}|{published.isoformat()}\n".encode())
    return h.hexdigest()


def run(folder=None):
    start=snapshot(START)
    states={key:Replay(start,r) for key,r in VARIANTS.items()}
    files={}
    for day,period in zip(DAYS,("PREVIOUS_TRADING_DAY","CURRENT_TRADING_DAY")):
        raw=(folder/(day+".zip")).read_bytes() if folder else fetch(BASE+period+"/OSL")
        tape=session(raw,day)
        files[day]=dict(sha256=hashlib.sha256(raw).hexdigest(),observasjoner=digest(tape),handler=sum(map(len,tape.values())))
        # Bare nyheter i arkivet ved start får inngå. Samme opplysninger for alle.
        for minute in [*range(559,990,15),989,1050]:
            now=datetime.fromisoformat(day).replace(tzinfo=OSLO)+timedelta(minutes=minute)
            final=minute==1050
            rows=dict(windows(tape,now,final))
            market={k:summary(r) for k,r in rows.items()}
            events=rank(weighted(start["hendelser"],now),{},market)
            for state in states.values():
                state.step(now,market,rows,final,events)
        if day==DAYS[-1]:
            diagnose(tape,snapshot("7528953"))
    return dict(start=start["portefoljeverdi"],fra=start["dato"],dager=DAYS,filer=files,
                resultater={k:v.report() for k,v in states.items()})


def diagnose(tape,p):
    for a in p["beholdning"]:
        if not a.get("ordre"):
            continue
        order=a["ordre"]
        active=datetime.fromisoformat(order["opprettet"])
        later=[r for r in tape.get(a["ticker"],[]) if r[0]>active]
        above=[r for r in later if r[1]>=order["limit"]]
        enough=[r for r in above if r[2]>=a["antall"]]
        print("ORDRE",a["ticker"],len(later),len(above),len(enough))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--verify",action="store_true",help="Sammenlign med publisert prøve")
    args=parser.parse_args()
    result=run(args.folder)
    print("BACKTEST",json.dumps(result,ensure_ascii=False))
    if args.verify:
        path=Path(__file__).with_name("strategitest.js")
        expected=json.loads(path.read_text().split("window.strategitest=")[1])
        for day in DAYS:
            if result["filer"][day]["observasjoner"]!=expected["filer"][day]["observasjoner"]:
                raise SystemExit("Avvik i handelsgrunnlaget for "+day)
        if json.loads(json.dumps(result["resultater"]))!=expected["resultater"]:
            raise SystemExit("Strategiresultatene avviker")
