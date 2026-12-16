"""Lokale kontraktsprøver med syntetiske meldinger. Ingen nettverkstrafikk."""
from datetime import datetime, timedelta
from io import BytesIO
from urllib.error import HTTPError
from unittest import TestCase
from unittest.mock import Mock
import json
import offentlige as api
import radar
from analyse import weighted, score, event
from simulator import OSLO


class Feeds(TestCase):
    def setUp(self):
        self.now=datetime(2026,12,16,13,tzinfo=OSLO)
        self.row={"publication-date":"2026-12-16+01:00","publication-number":"1-2026",
                  "winner-name":{"nor":["Equinor ASA"]},"winner-identifier":["923609016"],
                  "notice-type":"can-standard","tender-value":[1000],"tender-value-cur":["NOK"]}

    def items(self, **kwargs):
        return list(api.awards(dict(totalNoticeCount=1,notices=[{**self.row,**kwargs}]),self.now))

    def test_ted_identity_date_and_amount(self):
        for field, value in [("winner-name",{"nor":["Equinor"]}),("winner-identifier",["123456789"]),
                             ("notice-type","cn-standard"),("publication-date","2026-12-09"),
                             ("publication-date","2026-12-17"),("publication-number","bad/link")]:
            self.assertFalse(self.items(**{field:value}))
        self.assertEqual(self.items()[0]["mal"],"EQNR")
        self.assertNotIn("belop",self.items(**{"winner-identifier":["923609016","985279721"]})[0])
        self.assertNotIn("belop",self.items(**{"tender-value-cur":["DKK"]})[0])
        self.assertNotIn("belop",self.items(**{"tender-value":[10,50]})[0])
        self.assertEqual(self.items()[0]["belop"],1000)
        with self.assertRaises(ValueError):
            list(api.awards(dict(totalNoticeCount=2,notices=[self.row]),self.now))

    def test_date_only_and_no_trade(self):
        item=self.items()[0]
        facts={"EQNR":dict(kilde="https://example.org",omsetning=1e5,verifisert="2026-12-15T12:00:00+01:00")}
        prices={"EQNR":dict(forste_tid="2026-12-16T09:00:00+01:00",forste=100,kurs=104,tid=self.now.isoformat())}
        batch=weighted([item],self.now)
        self.assertEqual(score(batch,"EQNR"),0)
        events=radar.rank(batch*2,facts,prices)
        self.assertEqual(len(events),1)
        row=events[0]
        self.assertEqual(row["relativ"]["omsetning"],1)
        self.assertTrue(row["prioritet"])
        self.assertIsNone(row["reaksjon"])
        self.assertGreater(row["analysevekt"],0)
        self.assertEqual(score(events,"EQNR"),0)
        facts["EQNR"]["verifisert"]="2026-12-16T08:00:00+01:00"
        self.assertFalse(radar.rank(batch,facts,prices)[0]["relativ"])
        p={"radarnavn":{"EQNR":{"isin":"NO0010096985"}}}
        radar.coverage(p,self.now,{},events)
        self.assertEqual(p["radar"]["aktive"],["NO0010096985"])
        self.assertIsNone(p["radar"]["forsinkelse"])
        self.assertIsNone(p["radar"]["selskap"]["NO0010096985"]["forsinkelse"])
        self.assertFalse(weighted(events,self.now+timedelta(days=7)))

    def test_fda_name_status_and_404(self):
        row=dict(applicant="Equinor ASA",decision_date="20261216",k_number="K12345",decision_code="SESE")
        def items(**fields):
            return list(api.fda({"meta":{"results":{"total":1}},"results":[dict(row,**fields)]},
                                "device/510k",self.now))
        self.assertEqual(items()[0]["mal"],"EQNR")
        self.assertFalse(items(applicant="Equinor subsidiary"))
        self.assertFalse(items(decision_code="DENY"))
        self.assertFalse(items(decision_date="20261217"))
        url=api.fda_url("device/510k",self.now.date())
        exc=HTTPError(url,404,"Not found",{},BytesIO(b'{"error":{"message":"No matches found!"}}'))
        result=radar.monitor({},self.now,Mock(side_effect=exc))(url)
        self.assertEqual(json.loads(result)["results"],[])

    def test_tender_identity_and_license(self):
        supplier={"id":"test","name":"Equinor ASA"}
        row=dict(date="2026-12-16T09:00:00Z",id="000001-2026",tag=["award"],
                 parties=[dict(id="test",roles=["supplier"],identifier={"legalName":"Equinor ASA"})],
                 awards=[dict(status="active",suppliers=[supplier])])
        package=dict(license="http://"+api.OGL+"/",releases=[row])
        self.assertEqual(next(api.tenders(package,self.now))["mal"],"EQNR")
        supplier["id"]="another"
        self.assertFalse(list(api.tenders(package,self.now)))
        for change in [dict(license="https://example.org"),dict(links={"next":"https://example.org"})]:
            with self.assertRaises(ValueError):
                list(api.tenders(dict(package,**change),self.now))

    def test_ministry_and_atom(self):
        raw="""<rss><channel><item><title>Equinor får finansiering</title>
            <link>https://www.regjeringen.no/no/aktuelt/test/</link>
            <pubDate>Wed, 16 Dec 2026 11:00:00 +0100</pubDate></item></channel></rss>"""
        def read(doc):
            return list(api.press(doc,"Regjeringen",self.now))
        item=read(raw)[0]
        self.assertNotIn("datofelt",item)
        self.assertTrue(item["kun_radar"])
        self.assertNotIn("Equinor får",str(item))
        for replace in [("Equinor","Equinor og Aker BP"), ("Equinor","EquinorX"),
                        ("regjeringen.no","regjeringen.no.example.org"),("11:00:00","14:00:00")]:
            self.assertFalse(read(raw.replace(*replace)))
        atom="""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
            <title>Equinor wins contract award</title>
            <link href="https://www.gov.uk/government/news/test"/>
            <updated>2026-12-16T09:00:00Z</updated></entry></feed>"""
        message=next(api.press(atom,"GOV.UK",self.now))
        self.assertEqual(message["datofelt"],"2026-12-16")
        self.assertEqual(message["mal"],"EQNR")

    def test_cache_keeps_first_seen(self):
        result=json.dumps(dict(totalNoticeCount=1,notices=[self.row]))
        get=Mock(side_effect=lambda url:result if url==api.TED else b"{}")
        cache,p,status={},{},{}
        api.collect(p,self.now,get,cache,status,[])
        n=get.call_count
        api.collect(p,self.now+timedelta(minutes=10),get,cache,status,[])
        self.assertEqual(n,get.call_count)
        api.collect(p,self.now+timedelta(hours=1),get,cache,status,[])
        self.assertEqual(n+4,get.call_count)
        self.assertEqual(len(cache),1)
        self.assertEqual(next(iter(cache.values()))["hentet"],self.now.isoformat())

    def test_financing_prioritized_without_guessing_direction(self):
        e=event("EQNR","Finansiering","https://example.org",self.now,"")
        row=radar.rank(weighted([e],self.now),{}, {})[0]
        self.assertTrue(row["prioritet"])
        self.assertEqual(row["poeng"],0)
