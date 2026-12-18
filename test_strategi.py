"""Test låste kandidater og tidsrekkefølge, uten å lese eller skrive brukerens tilstand."""
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from simulator import OSLO, process, protect, quotes, update
from forsok import execution, reserve, tighten
from tilbakeblikk import Replay, windows, observed, summary


class Candidate(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,16,12,tzinfo=OSLO)
        self.p=dict(dato="2026-12-16", startkapital=20000,portefoljeverdi=20000,dagstart=20000,
                    kontanter=19000,beholdning=[],handler=[],historikk=[],kurser={},referanse={})

    def ago(self,n):
        return self.now-timedelta(minutes=n)

    def test_reserve(self):
        keys=list("ABCDEFGHIJ")
        p=self.p
        p["referanse"]=dict.fromkeys(keys,100)
        q=summary([(self.ago(45-i),99+i/10,2500) for i in range(29)]+[(self.ago(16),102,2500)])
        prices=dict.fromkeys(keys,q)
        self.assertEqual(reserve(p,prices,self.now),.10)
        p["beholdning"]=[dict(ticker=k) for k in keys[:9]]
        self.assertEqual(reserve(p,prices,self.now),.15)
        p["beholdning"].append(dict(ticker=keys[-1]))
        self.assertEqual(reserve(p,prices,self.now),.20)
        p["beholdning"]=[]
        p["portefoljeverdi"]=19799
        self.assertEqual(reserve(p,prices,self.now),.20)
        p["portefoljeverdi"]=20000
        p["hendelser"]=[dict(mal="Marked",poeng=-1)]
        self.assertEqual(reserve(p,prices,self.now),.20)
        p["hendelser"]=[]
        self.assertEqual(reserve(p,prices,self.now+timedelta(hours=1)),.20)
        self.assertNotIn("_forsok",p)

    def test_protection_never_falls(self):
        a=dict(inngang=100)
        protect(a,102)
        old=a["stopp"]
        tighten(a,dict(maks=102,min=101,handler_i_fil=90,omsetning=1e6))
        self.assertGreater(a["stopp"],old)
        self.assertGreaterEqual(a["stopp"],100)
        floor=a["stopp"]
        tighten(a,dict(maks=102,min=97,handler_i_fil=10,omsetning=1e5))
        self.assertGreaterEqual(a["stopp"],floor)

    def test_delayed_publication(self):
        tape={"EQNR":[(self.ago(45),101,500,self.ago(10)),
                      (self.ago(42),102,500,self.ago(43)),
                      (self.ago(25),103,500,self.ago(20)),
                      (self.ago(12),104,500,self.ago(10))]}
        self.assertEqual(dict(windows(tape,self.now,False))["EQNR"],[(self.ago(25),103,500)])

    def test_order_time_volume_and_real_price(self):
        p=self.p
        a=dict(ticker="EQNR",inngang=100,antall=10,kurs=97,tid=self.ago(55).isoformat(),
               ordre=dict(opprettet=self.ago(45).isoformat(),justert=self.ago(30).isoformat(),
                          limit=96,grunn="Stop-loss",kilder=[],poeng=0,endring=-3))
        p["beholdning"]=[a]
        rows=[(self.ago(n),price,vol) for n,price,vol in
              [(40,100,40),(30,99,50),(28,95,50),(26,99,9),(23,96.1,10),(21,98,20),(17,97,2)]]
        self.assertIsNone(execution(a,rows[:4],self.now))
        self.assertEqual(execution(a,rows,self.now),rows[4])
        market={"EQNR":summary(rows)}
        old,trial=Replay(p,None),Replay(p,0)
        for state in [old,trial]:
            state.step(self.now,market,{"EQNR":rows},False,[])
        self.assertEqual(old.p["handler"][0]["antall"], 2)
        self.assertEqual(old.p["beholdning"][0]["ordre"]["antall"], 8)
        self.assertEqual(trial.p["handler"][0]["kurs"],96.1)
        self.assertEqual(trial.p["handler"][0]["tid"],self.ago(23).isoformat())
        self.assertEqual(market["EQNR"]["kurs"],97)
        self.assertNotIn("_forsok",p)
        self.assertFalse(p["handler"])
        self.assertEqual(observed(trial.p,self.now,market,{"EQNR":rows},True),market)

    def test_late_publication_in_ordinary_feed(self):
        from io import BytesIO
        from zipfile import ZipFile
        data=BytesIO()
        header=("meta\nMifidInstrumentID,Venue,MifidCurrency,MifidPriceNotation,"
                "MmtModificationIndicator,MmtMarketMechanism,TradingDateTime,MifidPrice,MifidQuantity,PublicationDateTime\n")
        rows=[f"NO0010096985,XOSL,NOK,MONE,-,1,{self.ago(30).isoformat()},{price},10,{stamp}\n"
              for price,stamp in [(100,self.ago(25).isoformat()),(112,self.ago(10).isoformat()),
                                  (150,self.ago(35).isoformat()),(175,"")]]
        with ZipFile(data,"w") as archive:
            archive.writestr("Trades_Equities.csv",header+"".join(rows))
        q=quotes(data.getvalue(),self.now.date(),self.ago(15))["EQNR"]
        self.assertEqual((q["kurs"],q["handler_i_fil"]),(100,1))

    def test_never_activate_trial(self):
        with self.assertRaises(ValueError):
            update(dict(self.p,_forsok=True),self.now,get=self.fail)

    def test_published_metrics(self):
        data=json.loads(Path("strategitest.js").read_text().split("window.strategitest=")[1])
        self.assertEqual(sum(x["handler"] for x in data["filer"].values()),225174)
        self.assertEqual(len(data["resultater"]),5)
        for result in data["resultater"].values():
            self.assertEqual(round(result["slutt"][-1]-data["start"],2),result["netto"])
            self.assertEqual(round(100*result["netto"]/data["start"],4),result["prosent"])
            self.assertEqual(round(100*result["vinnere"]/result["salg"],1),result["treff"])
            self.assertEqual(sum(result["reserve"].values()),60)
