from unittest.mock import patch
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
        q = {"NAS": dict(siste_volum=1000,tid=at.isoformat(), kurs=14.08)}
        # Syntetisk bekreftelse og volum for isolert kjøpstest.
        q["NAS"].update(volum=20000, omsetning=278000, handler_i_fil=50,
                         forste=13.72,min=13.72,maks=14.08,
                         forste_tid=(at-timedelta(minutes=25)).isoformat())
        self.p["kurser"]["NAS"]=dict(kurs=13.9,tid=(at-timedelta(minutes=10)).isoformat())
        for _ in range(2):
            process(self.p, at+timedelta(minutes=16), q, True)
        self.assertEqual(len(self.p["handler"]), 1)
        self.assertEqual(self.p["kontanter"], 16000.44)
        self.assertEqual(self.p["portefoljeverdi"], 19971)
        self.assertEqual(self.p["dagsavkastning"], -.145)

    def test_stale(self):
        at = clock("2026-12-11T09:59:56.524579Z")
        process(self.p, at+timedelta(hours=1), {"NAS": dict(siste_volum=1000,tid=at.isoformat(), kurs=14.08)}, True)
        self.assertFalse(self.p["handler"])

    def test_loss(self):
        self.p.update(kontanter=16154, beholdning=[dict(ticker="EQNR", inngang=384.6,
                                                       antall=10, topp=384.6)])
        at = clock("2026-12-11T15:00:22.449527Z")
        process(self.p, at+timedelta(minutes=16), {"EQNR": dict(siste_volum=1000,tid=at.isoformat(), kurs=366.2)}, True)
        self.assertFalse(self.p["handler"])
        self.assertEqual(self.p["beholdning"][0]["ordre"]["grunn"], "Stop-loss")
        self.assertEqual(self.p["kontanter"], 16154)
        self.assertEqual(self.p["dagens_resultat"], -184)

    def test_trailing_ratio(self):
        self.assertAlmostEqual(stop_level(1,1.04), 1.04*.975)
        self.assertAlmostEqual(stop_level(1,1.039), 1.039*.96)

    def test_commission(self):
        from simulator import commission
        self.assertEqual(commission(4000), 29)
        self.assertEqual(commission(30000), 45)

    @patch.dict("os.environ", NEWSWEB_AUTHORIZED="0")
    def test_late_morning_and_backup(self):
        now = clock("2026-12-14T10:04:02Z")
        urls = []
        update(self.p, now, lambda u: urls.append(u) or b"")
        self.assertTrue(self.p["morgen"]["forsinket"])
        self.assertTrue(any("LAST_HOUR" in u for u in urls))
        self.assertFalse(any("newsweb" in u for u in urls))
        update(self.p, now+timedelta(minutes=15), lambda u: b"")
        self.assertEqual(self.p["morgen"]["tid"], "14.12.2026 11:04")

    def test_xosl_mapping(self):
        from kilder import identities
        from simulator import SHARES
        cells = ["EQNR", "EQNR NO Equity", "EQUINOR", "NO0010096985", "NOK", "XOSL"]
        row = ("<tr>"+"".join(f"<td>{x}</td>" for x in cells)+"</tr>").encode()
        self.assertEqual(identities(row, SHARES, {"EQNR"})["EQNR"]["navn"], "EQUINOR")
        with self.assertRaises(ValueError):
            identities(row.replace(b"XOSL", b"MERK"), SHARES, {"EQNR"})
