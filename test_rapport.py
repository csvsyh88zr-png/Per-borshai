from datetime import date
from unittest import TestCase
from rapport import breadth, follow_up, shortlist
from valuta import rates, usd


class Rapport(TestCase):
    day = date(2026, 12, 14)

    def test_breadth(self):
        self.assertIsNone(breadth(dict(kurser={"NAS":14.2}, referanse={})))
        b = breadth(dict(kurser={"NAS":14.2,"EQNR":366.2}, referanse={"NAS":13.84,"EQNR":384.6}))
        self.assertEqual((b["opp"], b["ned"]), (1, 1))
        self.assertLess(b["median"], 0)

    def test_no_retroactive_selection(self):
        for stamp in ["14.12.2026 11:04", "11.12.2026 08:45"]:
            self.assertIsNone(follow_up(dict(tid=stamp,utvalg=[]), self.day, {}))
        self.assertIsNone(follow_up(dict(tid="14.12.2026 08:45"), self.day, {}))

    def test_no_padding(self):
        r = dict(hendelser=[], kurser={"NAS":14.2}, referanse={"NAS":13.84},
                 navn={"NAS":{"ticker":"NAS"}}, forrige="2026-12-11")
        self.assertFalse(shortlist(r, {"NAS":dict(kurs=14.2,tid="2026-12-11")}))

    def test_numeric_thresholds_only(self):
        r = dict(hendelser=[dict(mal="NAS",poeng=1,url="")], kurser={"NAS":14.2},
                 referanse={"NAS":13.84}, navn={"NAS":{"ticker":"NAS"}}, forrige="2026-12-11")
        quotes = {"NAS":dict(kurs=14.2,tid="2026-12-11")}
        self.assertEqual(shortlist(r, quotes)[0]["risiko"], "Gul")
        r["hendelser"][0]["poeng"] = .999
        self.assertFalse(shortlist(r, quotes))

    def test_outcome_excludes_missing_and_old(self):
        m = dict(tid="14.12.2026 08:37", utvalg=[dict(key=k,kurs=v) for k,v in
                 [("NAS",14.2), ("FRO",448.4), ("EQNR",366.2), ("KIT",91.5)]])
        prices = {"NAS":dict(kurs=14.46,tid="2026-12-14T14:49:08+01:00"),
                  "FRO":dict(kurs=439.4,tid="2026-12-14T14:51:24+01:00"),
                  "EQNR":dict(kurs=366.2,tid="2026-12-11T15:00:22Z")}
        f = follow_up(m, self.day, prices)
        self.assertEqual((f["treff"],f["antall"]), (1,2))
        self.assertEqual(len(f["resultater"]),4)

    def test_rates(self):
        csv = b"BASE_CUR;QUOTE_CUR;UNIT_MULT;TIME_PERIOD;OBS_VALUE\nUSD;NOK;0;2026-12-11;9.9131\nUSD;NOK;0;2026-12-14;10.0144"
        self.assertEqual(list(usd(csv))[-1][1],10.0144)
        errors = []
        self.assertEqual(len(rates(lambda url:csv, self.day, errors)),1)
        self.assertEqual(len(errors),1)
        self.assertFalse(rates(lambda url:csv, date(2026,12,22), []))

    def test_benchmark_returns(self):
        from rapport import benchmark
        fixture = dict(symbol="OSEBX", currency="NOK", closes={"start":100,"prev":110,"day":121})
        result = benchmark(fixture,"day","prev","start")
        self.assertAlmostEqual(result["dag"], 10)
        self.assertAlmostEqual(result["total"],21)

    def test_no_substitution_for_missing_index(self):
        from rapport import benchmark
        fixture = dict(symbol="OSEBX", currency="NOK", closes={"day":100})
        self.assertIsNone(benchmark(fixture,"day","prev","start")["total"])
        self.assertIsNone(benchmark(fixture,"tomorrow","prev","start"))
        for value in (0,-1,None,float("nan")):
            fixture["closes"]["day"]=value
            self.assertIsNone(benchmark(fixture,"day","prev","start"))
        self.assertIsNone(benchmark(dict(symbol="OBX"),"day","prev","start"))
