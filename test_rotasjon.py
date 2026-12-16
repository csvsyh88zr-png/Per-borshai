"""Isolerte testverdier, ingen kontakt med porteføljefilen."""
import json
import unittest
from datetime import datetime, timedelta
from simulator import OSLO, process, results, money


class Rotation(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch
        ids = patch("simulator.identity", return_value=True)  # Syntetiske A–G
        ids.start()
        self.addCleanup(ids.stop)
        self.now = datetime(2026,12,15,11,tzinfo=OSLO)
        self.p = dict(kontanter=5200, startkapital=25200, dagstart=25200,
                      beholdning=[dict(ticker=k, antall=40, inngang=100, kurs=100)
                                  for k in "ABCDE"], handler=[], kurser={}, historikk=[],
                      referanse=dict.fromkeys("ABCDEF",100))

    def tick(self, old=99, new=104, age=16, volume=10000, lag=0):
        for a in self.p["beholdning"]:
            if a["ticker"] in "BCDE":
                a["tid"]=(self.now-timedelta(minutes=16)).isoformat()
        self.p["kurser"].setdefault("F",dict(kurs=103,tid=(self.now-timedelta(minutes=30)).isoformat()))
        def quote(price, first, delay):
            return dict(siste_volum=1000,tid=(self.now-timedelta(minutes=age+delay)).isoformat(), kurs=price,
                        volum=volume, omsetning=volume*price, handler_i_fil=50,
                        forste=first, maks=max(first,price), min=min(first,price),
                        forste_tid=(self.now-timedelta(minutes=age+30)).isoformat())
        q = dict(A=quote(old,101,0), F=quote(new,101,lag))
        process(self.p,self.now,q,True)
        self.now += timedelta(minutes=20)
        return q

    def test_candidate_flat_and_costs(self):
        self.p["_forsok"]=True
        self.tick(old=99.6,new=104.7)
        self.assertNotIn("ordre",self.p["rotasjon"])
        self.p["beholdning"][0]["dagsendringer"]={"2026-12-11":.2,"2026-12-14":-.4}
        self.tick(old=99.6,new=104.7)
        self.assertIn("ordre",self.p["rotasjon"])
        self.tick(old=99.6,new=104.7)
        self.assertEqual([h["type"] for h in self.p["handler"]],["Salg","Kjøp"])

    def test_candidate_marginal_switch(self):
        self.p["_forsok"]=True
        self.tick()
        self.assertNotIn("ordre",self.p["rotasjon"])
        self.assertFalse(self.p["handler"])

    def test_pair_and_comparison(self):
        self.tick()
        self.assertFalse(self.p["handler"])
        self.p=json.loads(json.dumps(self.p))
        self.tick()
        self.assertEqual([h["type"] for h in self.p["handler"]],["Salg","Kjøp"])
        self.assertEqual(self.p["kontanter"],5254)
        self.assertEqual(self.p["portefoljeverdi"],25102)
        self.assertIn("A → F",self.p["handler"][1]["grunn"])
        self.assertEqual(self.p["beholdning"][-1]["stopp"],100.88)
        self.assertIsNone(results(self.p,self.now,True,{},money)["netto"])
        q = self.tick(100,108)
        stats = results(self.p,self.now,True,q,money)
        self.assertEqual(stats["netto"],37*108+54-4000)
        self.assertEqual(results(self.p,self.now,False,{},money)["malt"],1)

    def test_timeout_and_wrong_sequence(self):
        self.tick()
        self.tick(lag=1)
        self.assertFalse(self.p["handler"])
        self.assertIn("ordre",self.p["rotasjon"])
        self.now += timedelta(minutes=20)
        process(self.p,self.now,{},True)
        self.assertNotIn("ordre",self.p["rotasjon"])
        self.assertFalse(self.p["handler"])

    def test_stop_has_priority(self):
        self.tick()
        self.tick(old=94)
        self.assertNotIn("ordre",self.p["rotasjon"])
        self.assertEqual(self.p["beholdning"][0]["ordre"]["limit"],96)
        self.assertFalse(self.p["handler"])

    def test_quality_and_fees(self):
        self.tick(age=36)
        self.tick(volume=0)
        self.p["beholdning"][0]["antall"]=5
        self.tick()
        self.assertNotIn("ordre",self.p["rotasjon"])

    def test_stagnation(self):
        self.tick(old=100)
        g = {s["ticker"]:s["rangering"]["sum"] for s in self.p["signaler"]}
        self.assertTrue(15 <= g["F"]-g["A"] < 20, g)
        self.assertNotIn("ordre", self.p["rotasjon"])
        self.p["beholdning"][0]["dagsendringer"]={"2026-12-11":.2,"2026-12-14":-.4}
        self.tick(old=100)
        self.assertIn("ordre",self.p["rotasjon"])

    def test_day_trade(self):
        self.tick()
        self.tick()
        self.tick(new=100)
        self.tick(new=100)
        self.assertEqual(self.p["handler"][-1]["grunn"],"Stop-loss")
        self.assertEqual(len(self.p["handler"]),3)

    def test_news_reversal_cancels(self):
        self.tick()
        self.p["hendelser"] = [dict(mal="F", poeng=-2)]
        self.tick()
        self.assertFalse(self.p["handler"])
        self.assertIn("sist_avbrutt",self.p["rotasjon"])

    def test_daily_cap(self):
        self.tick()
        self.tick()
        self.p["referanse"]["G"]=100
        q=self.tick()
        process(self.p,self.now,{"B":q["A"], "G":q["F"]},True)
        self.assertNotIn("ordre",self.p["rotasjon"])
        self.assertEqual(len(self.p["handler"]),2)

    def test_early_sale_includes_third_fee(self):
        self.tick()
        self.tick()
        self.tick(new=100)
        self.tick(new=100)
        q=self.tick(old=100,new=110)
        stats=results(self.p,self.now,True,q,money)
        self.assertEqual(stats["netto"],54+3700-29-4000)
