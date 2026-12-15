"""Kun numeriske testverdier. Ingen markedsdata lagres."""
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import os

from indeks import comparison, manual_closes, verified, ISIN
from simulator import OSLO, close, previous, update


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

    @patch.dict(os.environ, OSEBX_URL="https://example.org/data", OSEBX_AUTHORIZED="1")
    def from_archive(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            report = dict(tid="15.12.2026 17:30", osebx=self.load())
            (directory/"2026-12-15-kveld.json").write_text(json.dumps(report))
            return comparison(self.state, self.now, True, self.fail, close, previous,
                              directory/"osebx.json", directory)

    @patch.dict(os.environ, OSEBX_URL="https://example.org/data", OSEBX_AUTHORIZED="1")
    def test_single_close_never_implies_a_start_level(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"osebx.json"
            latest = self.load()
            del latest["serie"]
            self.state["kveld"] = dict(tid="15.12.2026 17:30", osebx=latest)
            result = comparison(self.state,self.now,True,self.fail,close,previous,path)
            self.assertEqual(json.loads(path.read_text())["closes"], {"2026-12-15":121})
            self.assertIsNone(result["total"])
            self.assertIsNone(result["dag"])
            self.assertTrue(all(x["indeksprosent"] is None for x in result["serie"]))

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

    def test_manual_and_automatic_closes(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, OSEBX_AUTHORIZED="0"):
            cache = Path(tmp)/"osebx.json"
            cache.write_text("{}")
            manual = Path(tmp)/"osebx-manuell.csv"
            manual.write_text("\ufeffdato;sluttverdi\n11.12.2026;100,0\n2026-12-14;110\n")
            result = comparison(self.state,self.now,True,self.fail,close,previous,cache)
            self.assertTrue(result["manuell"])
            self.assertAlmostEqual(result["serie"][1]["indeksprosent"],10)
            self.assertIsNone(result["serie"][1]["tid"])
            self.assertIsNone(result["total"])
            self.assertEqual(cache.read_text(),"{}")
            with patch.dict(os.environ, OSEBX_AUTHORIZED="1", OSEBX_URL="https://example.org/data"):
                latest = dict(self.data, closes={"2026-12-15":121})
                combined = comparison(self.state,self.now,True,lambda url:json.dumps(latest),close,previous,cache)
                self.assertAlmostEqual(combined["total"],21)
                self.assertAlmostEqual(combined["dag"],10)
                self.assertFalse(combined["serie"][-1]["manuell"])
                self.assertEqual(json.loads(cache.read_text())["closes"],latest["closes"])
                manual.write_text("Date,Close\n2026-12-11,100\n2026-12-15,110\n")
                result = comparison(self.state,self.now,True,self.fail,close,previous,cache)
                self.assertEqual(result["slutt"],121)
                self.assertIsNone(result["dag"])

    def test_invalid_manual_rows(self):
        with TemporaryDirectory() as tmp:
            csv = Path(tmp)/"osebx-manuell.csv"
            for row in ("2026-12-12;110", "2026-12-16;100", "2026-12-10;100",
                        "2026-12-11;0", "2026-12-11;nan", "2026-12-11;100\n2026-12-11;110"):
                csv.write_text("dato;sluttverdi\n"+row)
                with self.assertRaises(ValueError):
                    manual_closes(csv, self.now.date().replace(day=11), self.now, close)

    @patch.dict(os.environ, OSEBX_URL="https://example.org/data", OSEBX_AUTHORIZED="1")
    def test_evening_archive_restores_history_without_trading(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory/"osebx.json"
            report = dict(tid="15.12.2026 17:30", osebx=self.load())
            self.assertTrue(report["osebx"]["verifisert"])
            file = directory/"2026-12-15-kveld.json"
            original = json.dumps(report)
            file.write_text(original)
            # Test også reservekjøringen med tapt aktiv graf og bare arkivert indeks.
            self.state["kveld"] = dict(tid=report["tid"])
            before = json.dumps(self.state["handler"])
            def retry():
                return update(self.state, self.now.replace(minute=52), self.fail,
                              index_file=path, archive_dir=directory)
            self.assertTrue(retry())
            saved = path.read_bytes()
            self.assertEqual(json.loads(saved)["closes"], self.data["closes"])
            self.assertEqual(self.state["osebx"]["serie"], report["osebx"]["serie"])
            self.assertAlmostEqual(self.state["osebx"]["total"], 21)
            self.assertAlmostEqual(self.state["dagshistorikk"]["2026-12-15"]["osebx"], 10)
            self.assertFalse(retry())
            self.assertEqual(path.read_bytes(), saved)
            self.assertEqual(file.read_text(), original)
            self.assertEqual(json.dumps(self.state["handler"]), before)

    @patch.dict(os.environ, OSEBX_URL="https://example.org/data", OSEBX_AUTHORIZED="1")
    def test_no_unverified_evening_import(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"osebx.json"
            def read(data, stamp="15.12.2026 17:30"):
                self.state["kveld"] = dict(tid=stamp,osebx=data)
                return comparison(self.state,self.now,True,None,close,previous,path)
            original = self.load()
            for invalid in (dict(verifisert=False), dict(slutt=None), dict(tid=""),
                            dict(kilde="https://example.org/other"), dict(dato="2026-12-14"),
                            dict(tid=None), dict(tid="2026-12-15T15:00:00+01:00"),
                            dict(tid="2026-12-15T17:31:00+01:00"), dict(slutt=0),
                            dict(isin="other"), dict(symbol="OBX"), dict(currency="USD")):
                self.assertIsNone(read(dict(original, **invalid))["total"])
            self.assertIsNone(read(original, "15.12.2026 08:45")["total"])
            with patch.dict(os.environ, OSEBX_AUTHORIZED="0"):
                self.assertIsNone(read(original)["total"])
            self.assertFalse(path.exists())

    @patch.dict(os.environ, OSEBX_URL="https://example.org/data", OSEBX_AUTHORIZED="1")
    def test_manual_rows_are_never_promoted_by_evening_report(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"osebx.json"
            manual = Path(tmp)/"osebx-manuell.csv"
            manual.write_text("dato;sluttverdi\n2026-12-11;100\n")
            latest = dict(self.data, closes={"2026-12-15":121})
            index = comparison(self.state,self.now,True,lambda url:json.dumps(latest),close,previous,path)
            self.state["kveld"] = dict(tid="15.12.2026 17:30",osebx=index)
            path.write_text("{}")
            result = comparison(self.state,self.now,True,self.fail,close,previous,path)
            self.assertAlmostEqual(result["total"],21)
            self.assertEqual(json.loads(path.read_text())["closes"],latest["closes"])
            self.assertEqual(manual.read_text(),"dato;sluttverdi\n2026-12-11;100\n")

    def test_requires_permission(self):
        with patch.dict(os.environ,OSEBX_URL="https://example.org/data",OSEBX_AUTHORIZED="0"):
            result=comparison(self.state,self.now,True,self.fail,close,previous)
            self.assertIsNone(result["total"])
            self.assertIsNone(result["dag"])
