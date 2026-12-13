import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from analyse import archive, evaluate, event, score, weighted
from simulator import process, OSLO


class Analyse(unittest.TestCase):
    def setUp(self):
        self.at = datetime.fromisoformat("2026-12-11T09:59:56.524579Z").astimezone(OSLO)
        self.now = self.at+timedelta(minutes=16)
        self.p = dict(startkapital=20000, kontanter=20000, portefoljeverdi=20000,
                      dagstart=20000, beholdning=[], handler=[], historikk=[],
                      kurser={}, referanse={"NAS": 13.84})
        self.q = {"NAS": dict(tid=self.at.isoformat(), kurs=14.08)}

    def test_real_headline(self):
        title = "Regionalt nettverk: Utsikter til litt svakere vekst"
        at = datetime.fromisoformat("2026-12-10T09:00:00Z")
        item = event("Marked", title, "https://www.norges-bank.no/RSS/", at, title)
        self.assertEqual(score(weighted([item,item], at), "NAS"), -.4)
        self.assertGreater(score(weighted([item], self.now), "NAS"), -.4)
        self.assertEqual(weighted([item], at-timedelta(seconds=1)), [])
        self.assertEqual(weighted([item], at+timedelta(days=7)), [])

    def test_scope_and_credibility(self):
        item = event("EQNR", "6-K", "https://www.sec.gov/Archives/edgar/data/1140625/"
                     "000117184326007949/0001171843-26-007949-index.htm",
                     datetime.fromisoformat("2026-12-08T11:05:06Z"), "Share buy-back")
        self.assertGreater(score(weighted([item], self.now), "EQNR"), 0)
        self.assertEqual(score(weighted([item], self.now), "FRO"), 0)

    # Isoler numeriske terskler uten å lage nyhetsartikler eller markedskurser.
    def test_news_blocks_entry(self):
        self.p["hendelser"] = [dict(mal="Marked",poeng=-.8)]
        process(self.p,self.now,self.q,True)
        self.assertFalse(self.p["handler"])
        self.assertIn("hever",self.p["signaler"][0]["signal"])

    def test_positive_weight_lowers_threshold(self):
        from copy import deepcopy
        self.p["referanse"]["NAS"] = 14.00
        neutral = deepcopy(self.p)
        process(neutral,self.now,self.q,True)
        self.assertFalse(neutral["handler"])
        self.p["hendelser"] = [dict(mal="Marked",poeng=.5)]
        process(self.p,self.now,self.q,True)
        self.assertIn("0.50",self.p["handler"][0]["detalj"])

    def test_sale_and_stats(self):
        self.p.update(kontanter=18616, beholdning=[dict(ticker="NAS", inngang=13.84,
                      antall=100, topp=13.84)], handler=[dict(ticker="NAS",type="Kjøp",
                      kurs=13.84,antall=100)], hendelser=[dict(mal="NAS",poeng=-1.6)])
        process(self.p,self.now,self.q,True)
        self.assertEqual(self.p["handler"][-1]["type"],"Salg")
        self.assertEqual(self.p["statistikk"]["treff"],100)
        self.assertEqual(self.p["statistikk"]["netto"],24)
        self.assertIsNone(evaluate(self.p["handler"][:1])["treff"])

    def test_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            state = {"morgen":{"tid":"11.12.2026 08:45"}}
            archive(state,Path(folder))
            state["morgen"]["tid"]="11.12.2026 08:52"
            archive(state,Path(folder))
            self.assertIn("08:45",(Path(folder)/state["arkiv"][0]).read_text())
            state["morgen"]["tid"]="14.12.2026 08:45"
            archive(state,Path(folder))
            self.assertEqual(len(state["arkiv"]),2)
