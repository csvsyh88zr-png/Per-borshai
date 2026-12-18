import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from analyse import event, issuer_feeds
from risiko import assess, guard, lessons, quality, isin_ok
from simulator import OSLO, commission, process


class Risk(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,16,14,0,tzinfo=OSLO)
        self.q = dict(kurs=104, tid=self.stamp(16), forste=101, forste_tid=self.stamp(46),
                      volum=12000, omsetning=1230000, handler_i_fil=50, maks=104, min=101,
                      siste_volum=1000, isin="NO0010096985")
        self.old = dict(kurs=103,tid=self.stamp(36))
        self.p = dict(startkapital=20000,dagstart=20000,kontanter=20000,beholdning=[],
                      historikk=[],handler=[],kurser={"EQNR":self.old},referanse={"EQNR":100})

    def stamp(self, minutes):
        return (self.now-timedelta(minutes=minutes)).isoformat()

    def buy(self,cash=20000,value=20000):
        return assess(self.p,"EQNR",self.q,4,0,self.old,value,cash,commission)

    def test_size_after_costs(self):
        for cash,value in [(40000,40000),(11700,40000),(8000,20000),(15000,15000),(6500,18000)]:
            n,reason,info = self.buy(cash,value)
            self.assertGreater(n,0,reason)
            self.assertGreater(info["netto"],0)
            self.assertGreaterEqual(cash-n*104-29,.2*(value-29))
            self.assertLessEqual(n*104+29,4000)
            self.assertLessEqual(n*104,.2*(value-29))
        self.assertFalse(self.buy(4000)[0])
        self.assertLess(self.buy(5000)[2]["netto"],0)

    def test_trend_spike_and_volume(self):
        self.old["kurs"]=101
        self.assertFalse(self.buy()[0])
        self.old["kurs"]=103
        self.q["handler_i_fil"]=3
        self.assertFalse(self.buy()[0])
        self.q["volum"]=1
        self.assertFalse(quality(self.q))

    def test_latch_and_recovery(self):
        self.p["kontanter"]=19600
        self.assertTrue(guard(self.p,{},self.now)[1])
        self.p["kontanter"]=20000
        process(self.p,self.now,{"EQNR":self.q},True)
        self.assertFalse(self.p["handler"])
        self.assertIsNone(guard(self.p,{},self.now+timedelta(days=1))[1])

    def test_identity(self):
        self.assertFalse(isin_ok("NO0010096986"))
        self.q["isin"]="NO0010196140"
        process(self.p,self.now,{"EQNR":self.q},True)
        self.assertFalse(self.p["handler"])

    def test_distress_overrides_sentiment(self):
        for term in ("konkursfare","betalingsstans","restrukturering","gjeldskonvertering",
                     "kraftig utvanning","debt-to-equity","significant dilution"):
            self.p["hendelser"]=[event("EQNR",term,"test",self.now,"awarded a contract")]
            self.assertFalse(self.buy()[0],term)

    def test_press(self):
        self.p["navn"]={"EQNR":{"isin":self.q["isin"]}}
        rss = b"""<rss><channel><item><title>Restructuring</title>
        <link>https://example.org/news</link><pubDate>Wed, 16 Dec 2026 10:00:00 GMT</pubDate>
        </item></channel></rss>"""
        cache = {}
        with patch.dict("os.environ", APPROVED_IR_RSS='{"NO0010096985":"https://example.org/rss"}'):
            issuer_feeds(self.p,self.now,lambda url:rss,[],cache)
        self.assertTrue(cache["https://example.org/news"]["fare"])

    def test_gap_volume_and_loss_lock(self):
        self.p.update(kontanter=16000,beholdning=[dict(ticker="EQNR",antall=40,kurs=100,inngang=100)])
        for price,volume in [(90,50),(88,50),(88,1),(89,50)]:
            q = dict(kurs=price,tid=self.stamp(16),siste_volum=volume)
            process(self.p,self.now,{"EQNR":q},True)
            if volume==50 and price!=89:
                self.assertFalse(self.p["handler"])
            self.now+=timedelta(minutes=20)
        self.assertEqual(self.p["kjopsstopp"],"2026-12-16")
        self.assertEqual([(h["antall"], h["kurs"], h["kurtasje"]) for h in self.p["handler"]],
                         [(1,88,29),(39,89,0)])
        self.assertFalse(self.p["beholdning"])
        self.assertEqual(self.p["handler"][0]["ordre"]["limit"],88)

    def test_sale_cannot_fund_earlier_print(self):
        # Samme tidsrekkefølge som MEDI og HPUR 16. desember.
        pending = dict(opprettet=self.stamp(45),limit=98,grunn="Stop-loss",
                       kilder=[],poeng=0,endring=-3)
        self.p.update(kontanter=16000,beholdning=[dict(ticker="NAS",antall=40,
                      kurs=100,inngang=100,ordre=pending)])
        sale = dict(kurs=99,siste_volum=100,tid=self.stamp(15))
        process(self.p,self.now,{"EQNR":self.q,"NAS":sale},True)
        self.assertEqual([h["type"] for h in self.p["handler"]],["Salg"])
        self.assertIn("Kjøpskurs før siste salg",self.p["vurderinger"])

    def test_review(self):
        process(self.p,self.now,{"EQNR":self.q},True)
        self.assertEqual(len(self.p["handler"]),1)
        self.p["hendelser"]=[dict(mal="EQNR",fare=True,tid=self.stamp(30),tittel="Fare",url="test")]
        day="2026-12-16"
        self.p["avvist"]={day:{"NAS":dict(kurs=10,tid=self.stamp(30),grunn="Reserve")}}
        marks={"EQNR":dict(kurs=99,tid=self.stamp(10)),"NAS":dict(kurs=11,tid=self.stamp(10))}
        lines=lessons(self.p,marks,day)
        self.assertIn("EQNR",lines[0])
        self.assertIn("Fare",lines[2])
        self.assertIn("NAS",lines[3])
