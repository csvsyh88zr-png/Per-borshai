import unittest
from datetime import date, datetime, timedelta
from simulator import close, previous, OSLO, update, process, stop_level


def clock(stamp):
    return datetime.fromisoformat(stamp).astimezone(OSLO)


class TestSimulator(unittest.TestCase):
    def setUp(self):
        self.p = dict(startkapital=20000, kontanter=20000, portefoljeverdi=20000,
                      dagstart=20000, beholdning=[], handler=[], historikk=[],
                      kurser={}, referanse={"NAS": 13.84})

    def test_calendar(self):
        for s in ("2026-12-24", "2026-12-31", "2027-03-25", "2027-05-06",
                  "2027-05-17", "2026-12-13", "2026-05-25"):
            self.assertFalse(close(date.fromisoformat(s)))
        self.assertEqual(previous(date(2027, 3, 30)), date(2027, 3, 24))
        self.assertEqual(close(date(2027, 3, 24)), 790)
        self.assertEqual(close(date(2026, 12, 28)), 990)
        for m, hour in [(1, 7), (7, 6)]:
            self.assertEqual(clock(f"2027-{m:02}-05T0{hour}:45Z").hour, 8)

    def test_reports_and_failure(self):
        def offline(url):
            return b""
        for at, key in [('07:45','morgen'), ('16:30','kveld')]:
            update(self.p, clock('2026-12-11T'+at+'Z'), offline)
            self.assertTrue(self.p[key]['feil'])
            self.assertEqual(self.p[key]['verdi'], 20000)
        self.assertFalse(self.p["handler"])

    def test_closed(self):
        for at in ('2026-12-13T09:30Z','2026-04-01T12:00Z','2026-12-11T07:00Z'):
            self.assertFalse(update(self.p, clock(at), lambda url: self.fail()))

    # Recorded Euronext XOSL executions, 11 December 2026. Isolated tests only.
    def test_buy_and_duplicate(self):
        at = clock("2026-12-11T09:59:56.524579Z")
        q = {"NAS": dict(tid=at.isoformat(), kurs=14.08)}
        for _ in range(2):
            process(self.p, at+timedelta(minutes=16), q, True)
        self.assertEqual(len(self.p["handler"]), 1)
        self.assertEqual(self.p["kontanter"], 16000.44)
        self.assertEqual(self.p["portefoljeverdi"], 19971)

    def test_stale(self):
        at = clock("2026-12-11T09:59:56.524579Z")
        process(self.p, at+timedelta(hours=1), {"NAS": dict(tid=at.isoformat(), kurs=14.08)}, True)
        self.assertFalse(self.p["handler"])

    def test_loss(self):
        self.p.update(kontanter=16154, beholdning=[dict(ticker="EQNR", inngang=384.6,
                                                       antall=10, topp=384.6)])
        at = clock("2026-12-11T15:00:22.449527Z")
        process(self.p, at+timedelta(minutes=16), {"EQNR": dict(tid=at.isoformat(), kurs=366.2)}, True)
        self.assertEqual(self.p["handler"][0]["grunn"], "Stop-loss")
        self.assertEqual(self.p["dagens_resultat"], -213)
        self.assertEqual(self.p["avkastning"], -1.065)
        self.assertFalse(self.p["beholdning"])

    def test_trailing_ratio(self):
        self.assertAlmostEqual(stop_level(1,1.04), 1.04*.98)
        self.assertAlmostEqual(stop_level(1,1.039), .97)
