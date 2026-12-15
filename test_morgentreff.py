"""Isolerte rapportkjøringer. Ingen endringer i den virkelige porteføljen."""
import json
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from analyse import archive, event
from rapport import follow_up, recover_accuracy, review_day
from simulator import OSLO, update


def cycle(folder):
    # Observerte kurser fra arkivet. Hendelser og klokkeslett er kun testinnganger.
    keys = ["NAS", "NO0010890965", "KIT"]
    morning, evening = [json.loads(Path(f"rapporter/2026-12-14-{kind}.json").read_text())
                        for kind in ("morgen", "kveld")]
    prior = {k: dict(kurs=morning["kurser"][k], forste=morning["referanse"][k],
                     tid="2026-12-11T16:20:00+01:00") for k in keys}
    prices = {k: dict(kurs=evening["kurser"][k], tid="2026-12-14T16:20:00+01:00")
              for k in keys[:2]}
    at = datetime(2026, 12, 14, 8, 45, tzinfo=OSLO)
    p = dict(startkapital=20000, kontanter=20000, portefoljeverdi=20000, beholdning=[],
             handler=[], historikk=[], navn=evening["navn"], navnedato=str(at.date()),
             hendelser=[event(k, "Test", "https://example.org/"+k, at, "vinner kontrakt")
                        for k in keys])
    def run(stamp):
        return update(p, stamp, lambda url: b"", archive_dir=folder)

    with patch("simulator.quotes", side_effect=[prior, prices]), patch("simulator.rates", return_value=[]):
        assert not run(at.replace(minute=44))
        assert run(at)
        archive(p, folder)
        assert not run(at.replace(minute=52))
        # Ny prosess uten den aktive morgenrapporten. Kun datert arkiv er igjen.
        p = json.loads(json.dumps(p))
        del p["morgen"]
        assert run(at.replace(hour=17, minute=30))
        archive(p, folder)
        assert not run(at.replace(hour=17, minute=52))
    return p


class MorningReview(TestCase):
    def test_cycle(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            p = cycle(folder)
            path = folder/"2026-12-14-morgen.json"
            original = path.read_bytes()
            morning = json.loads(original)
            self.assertEqual((morning["dato"], morning["tid"]), ("2026-12-14", "14.12.2026 08:45"))
            self.assertEqual(len(morning["utvalg"]), 3)
            for pick in morning["utvalg"]:
                self.assertEqual(pick["retning"], "opp")
                self.assertEqual(pick["kurs"], morning["kurser"][pick["key"]])
            evening = json.loads((folder/"2026-12-14-kveld.json").read_text())
            self.assertEqual(evening["tid"], "14.12.2026 17:30")
            result = evening["oppfolging"]
            self.assertEqual(result["prosent"], 50)
            self.assertEqual({x["aksje"]["ticker"]:x["treff"] for x in result["resultater"]},
                             {"NAS":True, "BEWI":False, "KIT":None})
            self.assertEqual(evening["samlet_morgentreff"], dict(treff=1, antall=2, prosent=50))
            self.assertEqual(p["handler"], [])
            self.assertEqual(p["kontanter"], 20000)
            p["morgen"]["utvalg"] = []
            p["arkiv"] = []
            archive(p, folder)
            self.assertEqual(path.read_bytes(), original)

            # Gjenopprett én dag fra filparet og mål en ny dag uten dobbelttelling.
            state = {"morgen":dict(tid="15.12.2026 08:45", utvalg=[
                dict(key="NAS", kurs=14.295, retning="ned")])}
            prices = {"NAS":dict(kurs=14.2, tid="2026-12-15T16:20:00+01:00")}
            today = {}
            for _ in range(2):
                review_day(state, today, date(2026,12,15), prices, folder)
            self.assertEqual(today["samlet_morgentreff"], dict(treff=2, antall=3, prosent=66.67))

    def test_missing_flat_and_invalid(self):
        m = dict(tid="14.12.2026 08:45", utvalg=[dict(key="NAS", kurs=14.2, retning="opp")])
        for price, hit in [(14.2,False), (None,None), (0,None)]:
            q = dict(kurs=price, tid="2026-12-14T16:20:00+01:00")
            result = follow_up(m, date(2026,12,14), {"NAS":q})
            self.assertIs(result["resultater"][0]["treff"], hit)
            self.assertEqual(result["prosent"], None if hit is None else 0)

    def test_missing_prediction_and_wrong_day(self):
        m = dict(dato="2026-12-14", tid="14.12.2026 08:45", utvalg=[dict(key="NAS", kurs=14.2)])
        q = dict(kurs=14.295, tid="2026-12-14T16:20:00+01:00")
        self.assertIsNone(follow_up(m, date(2026,12,14), {"NAS":q})["prosent"])
        m["dato"] = "2026-12-15"
        self.assertIsNone(follow_up(m, date(2026,12,14), {"NAS":q}))

    def test_late_history(self):
        history = {}
        recover_accuracy(history, Path("rapporter"), date(2026,12,16))
        self.assertFalse(history)
