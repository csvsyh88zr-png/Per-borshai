"""Isolerte grenseverdier, aldri produksjonsdata."""
import json
import unittest
from datetime import datetime, timedelta
from simulator import OSLO, process


class Orders(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,12,15,10,0,tzinfo=OSLO)
        self.p = dict(startkapital=20000, kontanter=19000, dagstart=20000,
                      beholdning=[dict(ticker="EQNR", antall=10, inngang=100,
                                       kurs=100, topp=100, stopp=97)],
                      handler=[], kurser={}, referanse={"EQNR":100}, historikk=[])

    @property
    def pos(self):
        return self.p["beholdning"][0]

    def tick(self, price, age=16, trade=True, **extra):
        stamp = self.now-timedelta(minutes=age)
        process(self.p,self.now,{"EQNR":dict(siste_volum=100,kurs=price,tid=stamp.isoformat(),**extra)},trade)
        self.now += timedelta(minutes=20)

    def test_gap_and_recovery(self):
        self.tick(98)
        self.assertNotIn("ordre",self.pos)
        self.tick(97)
        order = self.pos["ordre"].copy()
        self.assertEqual(order["limit"],96)
        self.p=json.loads(json.dumps(self.p))
        self.tick(90)
        self.assertEqual(self.pos["ordre"]["limit"],90)
        self.assertEqual(self.pos["ordre"]["endringer"][0]["fra"],order["limit"])
        order=self.pos["ordre"].copy()
        self.assertEqual(self.pos["ordre"],order)
        self.assertEqual(self.p["kontanter"],19000)
        self.assertFalse(self.p["handler"])
        self.tick(96)
        self.assertEqual(self.p["kontanter"],19931)
        self.assertEqual(self.p["handler"][0]["kurtasje"],29)
        self.assertEqual(self.p["handler"][0]["ordre"],order)
        self.assertFalse(self.p["beholdning"])
        self.tick(96)
        self.assertEqual(len(self.p["handler"]),1)

    def test_missing_invalid_stale_and_closed(self):
        self.tick(94)
        for bad in [None,{},dict(kurs=100),dict(tid="ugyldig",kurs=100)]:
            process(self.p,self.now,{"EQNR":bad},True)
        process(self.p,self.now,{},True)
        for price in [0,None,float("nan"),float("inf"),-1]:
            self.tick(price)
        self.tick(96,age=36)
        self.tick(96,age=5)
        self.tick(96,trade=False)
        self.assertIn("ordre",self.pos)
        self.assertFalse(self.p["handler"])

    def test_trailing_and_no_cap(self):
        self.tick(101.99)
        self.assertEqual(self.pos["stopp"],97)
        self.tick(104)
        self.assertEqual((self.pos["stopp"],self.pos["salgslimit"]),(101.4,100.36))
        self.tick(10000)
        self.tick(9801)
        self.assertEqual((self.pos["topp"],self.pos["stopp"],self.pos["salgslimit"]),(10000,9800,9700))
        self.tick(9800)
        self.assertEqual(self.pos["ordre"]["grunn"],"Gevinstsikring")
        self.tick(9499)
        self.assertFalse(self.p["handler"])
        self.tick(9700)
        self.assertEqual(self.p["handler"][0]["kurtasje"],145.5)

    def test_high_between_checks(self):
        self.tick(110,periode_topp=120)
        self.assertEqual(self.pos["topp"],120)
        self.assertEqual(self.pos["ordre"]["limit"],116.4)

    def test_pre_order_quote_and_overnight(self):
        self.tick(97)
        self.tick(99,age=25)
        self.assertFalse(self.p["handler"])
        self.now+=timedelta(days=1)
        self.tick(98)
        self.assertEqual(self.p["handler"][0]["kurs"],98)

    def test_explain_pending(self):
        self.tick(96)
        self.tick(90)
        self.assertIn("Under limit",self.pos["ordrestatus"])
        self.tick(95,age=42)
        self.assertIn("fersk",self.pos["ordrestatus"])
        self.now=self.now.replace(hour=16,minute=17)
        self.tick(80)
        self.tick(89)
        self.assertIn("før stengetid",self.pos["ordrestatus"])
        self.assertFalse(self.p["handler"])

    def test_existing_stop_never_lowered(self):
        self.pos.update(topp=120,stopp=118.0)
        self.tick(119)
        self.assertEqual(self.pos["stopp"],118.0)

    def test_file_peak_excludes_pre_position_and_future(self):
        from io import BytesIO
        from zipfile import ZipFile
        from simulator import quotes
        data = BytesIO()
        header = ("meta\nMifidInstrumentID,Venue,MifidCurrency,MifidPriceNotation,"
                  "MmtModificationIndicator,MmtMarketMechanism,TradingDateTime,MifidPrice,MifidQuantity\n")
        rows = [f"NO0010096985,XOSL,NOK,MONE,-,1,2026-12-15T09:{minute}:00+01:00,{price},1\n"
                for minute, price in [(42,110),(10,180),(35,120),(55,130)]]
        with ZipFile(data,'w') as archive:
            archive.writestr("Trades_Equities.csv",header+"".join(rows))
        prices = quotes(data.getvalue(),self.now.date(),self.now-timedelta(minutes=15),
                        [dict(ticker="EQNR",tid="2026-12-15T09:20:00+01:00")])
        self.assertEqual(prices["EQNR"]["volum"],3)
        self.assertEqual(prices["EQNR"]["omsetning"],410)
        self.assertEqual(prices["EQNR"]["kurs"],110)
        self.assertEqual(prices["EQNR"]["periode_topp"],120)
