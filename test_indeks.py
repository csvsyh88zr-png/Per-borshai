"""Kun numeriske testverdier. Ingen markedsdata lagres."""
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import os

from indeks import comparison, verified, ISIN
from simulator import OSLO, close, previous


class Index(TestCase):
    def setUp(self):
        self.now = datetime(2026,12,15,17,30,tzinfo=OSLO)
        self.state = dict(startkapital=20000,handler=[dict(tid="2026-12-14T10:51:42+01:00")],
                          dagshistorikk={"2026-12-14":dict(verdi=20100),"2026-12-15":dict(verdi=20400)})
        levels={"2026-12-11":100,"2026-12-14":110,"2026-12-15":121}
        self.data=dict(symbol="OSEBX",isin=ISIN,currency="NOK",closes=levels,
                       timestamps={day:day+"T16:30:00+01:00" for day in levels})

    def load(self,evening=True):
        with patch.dict(os.environ,OSEBX_URL="https://example.org/data",OSEBX_AUTHORIZED="1"):
            return comparison(self.state,self.now,evening,lambda url:json.dumps(self.data),close,previous)

    def test_common_start(self):
        result=self.load()
        self.assertEqual(result["fra"],"2026-12-11")
        self.assertAlmostEqual(result["dag"],10)
        self.assertAlmostEqual(result["total"],21)
        self.assertEqual(result["serie"][0]["indeksprosent"], 0)
        self.assertEqual(result["serie"][-1]["indeksprosent"], result["total"])
        for point in result["serie"][1:]:
            self.assertAlmostEqual(point["dag"], 10)
        self.assertEqual([(x["verdi"],x["indeks"]) for x in result["serie"]],
                         [(20000,20000),(20100,22000),(20400,24200)])

    def test_no_interpolation(self):
        del self.data["closes"]["2026-12-14"]
        result=self.load()
        self.assertIsNone(result["dag"])
        self.assertIsNone(result["serie"][1]["indeks"])
        self.assertIsNone(result["serie"][1]["indeksprosent"])
        self.assertTrue(all("dag" not in point for point in result["serie"]))
        del self.data["closes"]["2026-12-11"]
        result=self.load()
        self.assertIsNone(result["total"])
        self.assertTrue(all(p["indeksprosent"] is None for p in result["serie"]))
        self.assertTrue(all(x["indeks"] is None for x in result["serie"]))

    def test_evening_cache_and_read_only_morning(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, OSEBX_AUTHORIZED="1",
                                                       OSEBX_URL="https://example.org/data"):
            path = Path(tmp) / "osebx.json"
            path.write_text("{}")
            def read(evening, get=self.fail):
                return comparison(self.state, self.now, evening, get, close, previous, path)
            self.assertIsNone(read(False)["total"])
            previous_closes = self.data["closes"].copy()
            today = str(self.now.date())
            latest = {today: previous_closes.pop(today)}
            self.now -= timedelta(days=1)
            read(True, lambda url: json.dumps(dict(self.data, closes=previous_closes)))
            self.assertEqual(json.loads(path.read_text())["closes"], previous_closes)
            self.now += timedelta(days=1)
            read(True, lambda url: json.dumps(dict(self.data, closes=latest)))
            self.assertEqual(json.loads(path.read_text())["closes"], self.data["closes"])
            self.assertAlmostEqual(read(True)["total"], 21)
            result = read(False)
            self.assertAlmostEqual(result["total"], 10)
            self.now = self.now.replace(day=16)
            failed = read(True, lambda url: b"")
            self.assertIsNone(failed["total"])
            self.assertEqual(failed["serie"][-2]["indeks"], 24200)
            self.assertEqual(json.loads(path.read_text())["closes"], self.data["closes"])
        self.assertEqual(result["dato"],"2026-12-14")
        self.assertEqual(len(result["serie"]),2)

    def test_identity_and_timestamps(self):
        for key in ("symbol","currency","isin"):
            with self.assertRaises(ValueError):
                verified(dict(self.data,**{key:"wrong"}),self.now,close)
        for stamp in ("2026-12-15T18:00:00+01:00","2026-12-15T09:30:00+01:00",
                      "2026-12-14T16:30:00+01:00","2026-12-15T16:30:00"):
            self.data["timestamps"]["2026-12-15"]=stamp
            self.assertNotIn("tid",self.load())

    def test_requires_permission(self):
        with patch.dict(os.environ,OSEBX_URL="https://example.org/data",OSEBX_AUTHORIZED="0"):
            result=comparison(self.state,self.now,True,self.fail,close,previous)
            self.assertIsNone(result["total"])
            self.assertIsNone(result["dag"])
