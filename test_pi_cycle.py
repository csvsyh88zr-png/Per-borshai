import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from pi_cycle import OSLO, cycle
from pi_risk import paired


class PiTest(TestCase):
    def test_private_cycle(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            source = Path(__file__).with_name("portfolio.json")
            before = source.read_bytes()
            state = json.loads(before)
            now = datetime(2026,12,28,8,45,tzinfo=OSLO)
            def keep(p, stamp, **kwargs):
                self.assertFalse(kwargs["fund"])
                return True
            self.assertTrue(cycle(root, source, now, keep))
            self.assertEqual(state["handler"],json.loads((root/"current").read_text())["handler"])
            self.assertEqual(source.read_bytes(),before)
            self.assertFalse(cycle(root, source, now.replace(day=26),keep))
            def damage(p, stamp, **kwargs):
                p["handler"].clear()
                return True
            with self.assertRaises(ValueError):
                cycle(root, source, now, damage)

    def test_gaps(self):
        points=json.loads(Path(__file__).with_name("portfolio.json").read_text())["osebx"]["serie"]
        self.assertIsNone(paired([dict(x,slutt=None) for x in points]))

    def test_no_return_without_two_closes(self):
        from pi_signals import evaluate
        levels = {}
        self.assertEqual(evaluate({}, levels)["n"],0)
        self.assertIsNone(evaluate({"a":{"x":{"end":"b","net":0}}}, levels)["mean"])

    def test_private_index_rejects_other_identifier(self):
        from pi_index import parse_csv
        with self.assertRaises(ValueError):
            parse_csv(b'Historical Data\nperiod\nwrong\n',datetime.now(OSLO).date())
