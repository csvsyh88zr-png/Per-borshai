"""Syntetiske vilkår og beløp brukes kun i minnet."""
from datetime import datetime, timedelta
import json
import unittest
from unittest.mock import patch
import hendelser
import simulator
from simulator import OSLO, process, SHARES, update
from risiko import guard


class Events(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,16,11,tzinfo=OSLO)
        self.code = "NO0010096985"
        self.event = dict(id="TEST", isin=self.code, ex="2026-12-16", type="utbytte",
                          nok=5, betaling="2026-12-18", kontrollert="2026-12-14T12:00+01:00",
                          kilder=["https://www.equinor.com/test", "https://live.euronext.com/test"])
        self.stamp = "2026-12-15T16:22:00+01:00"
        a = dict(ticker="EQNR", inngang=100, antall=10, kurs=100, topp=100, stopp=97,
                 salgslimit=96, tid=self.stamp)
        self.buy = dict(ticker="EQNR", type="Kjøp", antall=10, kurs=100, kurtasje=29, tid=self.stamp)
        self.p = dict(startkapital=20000, portefoljeverdi=20000, dagstart=20000, kontanter=19000,
                      beholdning=[a], handler=[self.buy.copy()], historikk=[], kurser={},
                      referanse={"EQNR":100}, apning={"EQNR":99}, dato="2026-12-16")

    def post(self, day=0, restored=False):
        now = self.now + timedelta(days=day)
        rows = hendelser.verified([self.event], now, {self.code})
        hendelser.apply(self.p, now, rows, SHARES, restored)

    def tick(self, price, minute=0, volume=100):
        now = self.now + timedelta(minutes=minute)
        q = dict(kurs=price, tid=(now-timedelta(minutes=16)).isoformat(), siste_volum=volume)
        process(self.p, now, {"EQNR":q}, True)

    def test_payment_after_sale_and_restart(self):
        self.post()
        self.tick(95)
        a = self.p["beholdning"][0]
        self.assertEqual((a["inngang"], a["sikringsgrunnlag"]), (100,95))
        self.assertNotIn("ordre", a)
        self.assertEqual(guard(self.p, {"EQNR":a}, self.now), (20000,None))
        self.assertEqual(self.p["kontanter"],19000)
        self.assertEqual(self.p["portefoljeverdi"],20000)
        self.assertEqual(self.p["fordringer"],50)
        self.assertEqual(self.p["signaler"][0]["endring"],0)
        self.tick(91,20)
        self.tick(92,40)
        self.assertFalse(self.p["beholdning"])
        self.assertEqual(self.p["statistikk"]["netto"],-88)
        self.assertEqual(self.p["kontanter"],19891)
        self.p = json.loads(json.dumps(self.p))
        for day in [1,2,2,3]:
            self.post(day)
        self.assertEqual(self.p["kontanter"],19941)
        self.assertEqual(self.p["fordringer"],0)
        self.assertEqual(self.p["handler"][0],self.buy)

    def test_split_reverse_split_and_sale(self):
        for old,new in [(1,2),(2,1)]:
            self.setUp()
            self.event.update(type="splitt" if new>old else "spleis", gamle=old, nye=new)
            self.p["beholdning"][0]["ordre"] = {"limit":96}
            self.p["rotasjon"] = {"ordre":{"ut":"EQNR"}}
            self.p["radarlogg"] = {"A":{"ticker":"EQNR","start":self.stamp}}
            self.post()
            self.post()
            a = self.p["beholdning"][0]
            self.assertEqual(a["antall"], 10*new//old)
            self.assertEqual(a["inngang"], 100*old/new)
            self.assertNotIn("ordre",a)
            self.assertIn("kansellert", self.p["hendelsesbok"]["TEST"])
            self.assertNotIn("ordre",self.p["rotasjon"])
            self.assertIn("avbrutt",self.p["radarlogg"]["A"])
            self.tick(100*old/new)
            self.assertEqual(self.p["portefoljeverdi"],20000)
            self.assertEqual(self.p["signaler"][0]["endring"],0)
            self.assertEqual(self.p["handler"],[self.buy])
            self.tick(97*old/new,20)
            self.tick(98*old/new,40)
            self.assertEqual(self.p["statistikk"]["netto"],-78)

    def test_block_uncertain_events(self):
        for params in [dict(type="spleis",gamle=3,nye=1),dict(type="fusjon"),
                       dict(nok=float("nan")),dict(nok=99),dict(ex="2026-12-15"),
                       dict(betaling="2026-12-15")]:
            self.setUp()
            self.event.update(params)
            self.post()
            self.tick(50)
            self.assertIn("EQNR",self.p["sperret"])
            self.assertFalse(self.p["signaler"])
            self.assertEqual(self.p["kontanter"],19000)
            self.assertEqual(self.p["beholdning"][0]["kurs"],100)
            self.assertIsNotNone(guard(self.p,{"EQNR":self.p["beholdning"][0]},self.now)[1])

    def test_dividend_does_not_cross_trailing_threshold(self):
        a=self.p["beholdning"][0]
        a.update(topp=101.95,kurs=101.95)
        self.post()
        self.tick(96.95)
        self.assertFalse(a["glidende"])
        self.assertEqual(a["stopp"],92)

    def test_source_and_duplicates(self):
        for fields in [dict(isin="NO0010096984"),dict(kilder=[]),
                       dict(kilder=["https://www.equinor.com.fake.test/link",self.event["kilder"][1]]),
                       dict(kontrollert="2026-12-16T12:00+01:00"),dict(kontrollert="2026-12-14")]:
            with self.assertRaises(ValueError):
                hendelser.verified([{**self.event,**fields}],self.now,{self.code})
        with self.assertRaises(ValueError):
            hendelser.verified([self.event,dict(self.event,id="TEST2")],self.now,{self.code})

    def test_late_reference_and_correction(self):
        self.p["referanse"] = {}
        self.event.update(type="kapitalutdeling")
        self.post()
        self.p.update(referanse={"EQNR":100},apning={"EQNR":99})
        self.post(restored=True)
        self.assertEqual(self.p["referanse"]["EQNR"],95)
        self.assertEqual(self.p["beholdning"][0]["kurs"],95)
        self.event["nok"] = 8
        self.post(2)
        self.assertIn("EQNR",self.p["sperret"])
        self.assertEqual(self.p["kontanter"],19000)

    def test_update_with_control_and_reports(self):
        self.p.update(dato="2026-12-15",navn={},navnedato="2026-12-16",hendelser=[],kildefeil=[],radar={"kilder":{}})
        prior = {"EQNR":dict(kurs=100,forste=98,tid=self.stamp)}
        current = {"EQNR":dict(kurs=95,tid="2026-12-16T16:20:00+01:00",siste_volum=20)}
        with (patch.object(hendelser,"load",return_value=[self.event]),
              patch.object(simulator,"collect",return_value=[]),patch.object(simulator,"rates",return_value=[]),
              patch.object(simulator,"quotes",side_effect=[prior,current])):
            self.assertTrue(update(self.p,self.now.replace(hour=8,minute=45),lambda url:b""))
            self.p = json.loads(json.dumps(self.p))
            self.assertTrue(update(self.p,self.now.replace(hour=17,minute=30),lambda url:b""))
        for state in [self.p,self.p["kontrollstrategi"]]:
            self.assertEqual(state["fordringer"],50)
            self.assertEqual(state["portefoljeverdi"],20000)
            self.assertEqual(state["dagens_resultat"],0)
            self.assertEqual(state["handler"],[self.buy])
        self.assertFalse(self.p["morgen"]["utvalg"])
        self.assertEqual(self.p["kveld"]["utdelinger"][0]["krav"],50)
