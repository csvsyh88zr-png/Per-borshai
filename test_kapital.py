import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta
from kapital import deposit
from simulator import OSLO, process, update
from indeks import series


class Capital(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,15,10,0,tzinfo=OSLO)
        self.p = dict(startkapital=20000, portefoljeverdi=19800, kontanter=19800,
                      dagstart=20000, beholdning=[], handler=[], kurser={}, referanse={},
                      historikk=[["2026-12-15T09:45:00+01:00",19800]])

    def test_reload_and_returns(self):
        deposit(self.p, self.now)
        p = json.loads(json.dumps(self.p))
        deposit(p, self.now+timedelta(minutes=20))
        process(p,self.now,{},False)
        self.assertEqual((p["innskutt"],p["kontanter"],p["avkastning"]),(40000,39800,-1))
        self.assertEqual((p["dagens_resultat"],p["dagsavkastning"]),(-200,-1))
        self.assertNotIn("kjopsstopp",p)
        p["kontanter"] += 398
        process(p,self.now,{},False)
        self.assertEqual((p["dagens_resultat"],p["dagsavkastning"],p["avkastning"]),(198,-.01,-.01))

    @patch("time.sleep")
    def test_reports_and_index(self, sleep):
        p = self.p
        p.update(dato="2026-12-14", dagshistorikk={"2026-12-14":dict(verdi=19800)})
        for hour in (8,17):
            update(p,self.now.replace(hour=hour,minute=45),lambda url:b"",fund=True)
        for r in (p["morgen"],p["kveld"]):
            self.assertEqual((r["verdi"],r["resultat"],r["avkastning"]),(39800,0,-1))
        self.assertEqual(p["kontrollstrategi"]["kontanter"],39800)
        day = self.now.date()
        points = series(p["dagshistorikk"],{},day-timedelta(days=1),day,20000,lambda d:1)
        self.assertEqual(points[-1]["verdi"],19800)
        self.assertEqual(p["dagshistorikk"][str(day)]["verdi"],39800)
        update(p,self.now.replace(hour=8,minute=45)+timedelta(days=1),lambda url:b"",fund=True)
        self.assertEqual((p["dagstart"],p["dagsavkastning"]),(39800,0))

    def test_partial_replay_and_overnight(self):
        p = self.p
        p.update(kontanter=18771, beholdning=[dict(ticker="EQNR",antall=10,inngang=100,kurs=100)],
                 handler=[dict(type="Kjøp",ticker="EQNR",antall=10,kurs=100,kurtasje=29,
                               tid="2026-12-14T11:30:00+01:00")])
        def tick(minutes,qty):
            now = self.now + timedelta(minutes=minutes)
            q = dict(kurs=97,siste_volum=qty,tid=(now-timedelta(minutes=16)).isoformat())
            process(p,now,{"EQNR":q},True)
        tick(0,10)
        tick(20,3.8)
        tick(20,3.8)
        self.assertEqual(p["statistikk"]["netto"],-46.7)
        self.assertEqual(p["statistikk"]["antall"],0)
        self.assertEqual(p["beholdning"][0]["antall"],7)
        p = json.loads(json.dumps(p))
        tick(40,2)
        tick(1440,20)
        self.assertEqual([h["kurtasje"] for h in p["handler"]],[29,29,0,29])
        self.assertEqual(p["statistikk"]["netto"],-117)
        self.assertEqual(p["statistikk"]["antall"],1)
        self.assertEqual(p["kontanter"],19683)
