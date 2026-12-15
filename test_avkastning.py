import unittest
from datetime import date, datetime
from simulator import OSLO, daily_result, establish_base, remember_close, update


class DailyReturn(unittest.TestCase):
    def test_positive_negative_and_flat(self):
        self.assertEqual(daily_result(20200, 20000), (200, 1))
        self.assertEqual(daily_result(19800, 20000), (-200, -1))
        self.assertEqual(daily_result(20000, 20000), (0, 0))
        self.assertEqual(daily_result(19971, 20000), (-29, -.145))
        for base in [None, 0]:
            self.assertEqual(daily_result(20000, base), (None, None))

    def test_archive_values(self):
        self.assertEqual(daily_result(20319.85, 20080.20)[0], 239.65)
        self.assertAlmostEqual(daily_result(20319.85, 20080.20)[1], 239.65/20080.20*100, 6)

    def test_weekend_and_reports(self):
        p = dict(startkapital=20000, kontanter=19971, portefoljeverdi=19971,
                 handler=[], beholdning=[], historikk=[], dato="2026-12-11",
                 kveld=dict(tid="11.12.2026 17:30", verdi=19971, resultat=-29))
        for hour,kind in [(8,"morgen"),(17,"kveld")]:
            now = datetime(2026,12,14,hour,45 if kind=="morgen" else 37,tzinfo=OSLO)
            update(p,now,lambda url:b"")
            self.assertEqual(p[kind]["dagstart"], 19971)
            self.assertEqual(p[kind]["dagsavkastning"], 0)
            self.assertEqual(p[kind]["avkastning"], -.145)
        remember_close(p)
        self.assertEqual(len(p["dagshistorikk"]),2)
        self.assertEqual(p["dagshistorikk"]["2026-12-11"]["avkastning"], -.145)
        self.assertEqual(p["dagshistorikk"]["2026-12-14"]["avkastning"], 0)

    def test_missing_close_recovery_keeps_original_cash_and_shares(self):
        day=date(2026,12,14)
        p=dict(handler=[],kontanter=16000.44,beholdning=[dict(ticker="NAS",antall=282)],
               portefoljeverdi=19000)
        errors=[]
        establish_base(p,day,{},errors)
        self.assertIsNone(p["dagstart"])
        self.assertTrue(errors)
        p.update(kontanter=19800,beholdning=[])
        establish_base(p,day,{"NAS":dict(kurs=14.08)},[])
        self.assertEqual(p["dagstart"],19971)
        establish_base(p,day,{},[])
        self.assertEqual(p["dagstart"],19971)

    def test_old_index_and_stale_holdings(self):
        p=dict(kveld=dict(tid="14.12.2026 17:39",verdi=20080.2,resultat=80.2,
                          feil=["Eldre verdsetting NAS"],osebx=dict(dato="2026-12-11",dag=1)))
        remember_close(p)
        self.assertFalse(p["dagshistorikk"])
        p["kveld"]["feil"]=[]
        remember_close(p)
        self.assertIsNone(p["dagshistorikk"]["2026-12-14"]["osebx"])

    def test_missed_evening_rebuilt_only_with_verified_base(self):
        p=dict(handler=[],kontanter=19971,beholdning=[],
               dagshistorikk={"2026-12-10":dict(verdi=20000)})
        establish_base(p,date(2026,12,14),{},[])
        self.assertEqual(p["dagshistorikk"]["2026-12-11"]["avkastning"], -.145)
