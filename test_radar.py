import json
import unittest
from datetime import datetime, timedelta
from unittest.mock import Mock,patch
from urllib.error import HTTPError
from pathlib import Path
import radar
from analyse import collect, event, weighted
from simulator import OSLO, close, SHARES
from risiko import isin_ok


class Radar(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,16,10,tzinfo=OSLO)

    def news(self,title,body="",url="https://example.org/1"):
        return event("EQNR",title,url,self.now,body)

    def ranked(self,*items,prices=None,facts=None):
        return radar.rank(weighted(items,self.now),facts or {},prices or {})

    def test_duplicates_and_uncertainty(self):
        a=self.news("Stor kontraktstildeling")
        b=self.news("STOR KONTRAKTSTILDELING!",url="https://example.org/2")
        self.assertEqual(len(self.ranked(a,b)),1)
        for title in ("Mulig kontraktstildeling","Innsidekjøp og innsidesalg","Fusjon"):
            self.assertEqual(self.ranked(self.news(title))[0]["poeng"],0)
        for title in ("Profit warning","Emisjon","Konkursfare","Innsidesalg"):
            self.assertLess(self.ranked(self.news(title))[0]["poeng"],0,title)

    def test_relative_without_lookahead(self):
        item=self.news("Ordre på NOK 15 millioner")
        facts={"EQNR":dict(kilde="https://example.org",omsetning=100000000,
                          verifisert=(self.now+timedelta(days=1)).isoformat())}
        self.assertFalse(self.ranked(item,facts=facts)[0]["relativ"])
        facts["EQNR"]["verifisert"]=self.now.isoformat()
        self.assertEqual(self.ranked(item,facts=facts)[0]["relativ"]["omsetning"],15)

    def test_reaction(self):
        item=self.news("Innsidekjøp")
        q=dict(forste_tid=(self.now-timedelta(minutes=2)).isoformat(),forste=100,
               tid=(self.now+timedelta(minutes=1)).isoformat(),kurs=104)
        result=self.ranked(item,prices={"EQNR":q})[0]
        self.assertEqual(result["innpriset"],"Mulig")
        self.assertLess(result["poeng"],self.ranked(item)[0]["poeng"])

    def test_backoff(self):
        get=Mock(side_effect=HTTPError("",429, "",{"Retry-After":"3600"},None))
        state={}
        for minutes in [0,20,61]:
            with self.assertRaises(OSError):
                radar.monitor(state,self.now+timedelta(minutes=minutes),get)("https://example.org/feed")
        self.assertEqual(get.call_count,2)

    def test_universe(self):
        codes=[row[0] for row in radar.UNIVERSE]
        self.assertEqual(len(codes),len(set(codes)))
        self.assertTrue(all(map(isin_ok,codes)))
        for row in json.loads(Path("utstedere.json").read_text()).values():
            self.assertIn(row["isin"],codes)
            self.assertEqual(SHARES.get(row["isin"],row["isin"]),row["key"])

    def test_horizons(self):
        item=self.ranked(self.news("Innsidekjøp"))[0]
        item["hentet"]=self.now.isoformat()
        p=dict(hendelser=[item])
        def tick(stamp,price):
            q=dict(tid=stamp.isoformat(),kurs=price)
            radar.observe(p,stamp+timedelta(minutes=16),{"EQNR":q},close)
        tick(self.now-timedelta(minutes=10),99)
        row=next(iter(p["radarlogg"].values()))
        self.assertNotIn("start",row)
        start=self.now+timedelta(minutes=30)
        tick(start,100)
        tick(start+timedelta(hours=1),101)
        tick(start+timedelta(minutes=75),105)
        for n in [1,5,20]:
            tick(radar.due(start,n,close),100+n)
        self.assertEqual(len(row["resultat"]),4)
        self.assertEqual(row["resultat"]["1t"]["prosent"],1)
        self.assertEqual(row["resultat"]["20d"]["prosent"],20)
        self.assertEqual(radar.due(start,7,close).date().isoformat(),"2026-12-29")

    def test_sources_and_first_seen(self):
        rss=b"""<rss><channel><item><title>Inflasjon</title><link>https://www.ssb.no/test</link>
            <pubDate>Wed, 16 Dec 2026 08:00:00 GMT</pubDate></item></channel></rss>"""
        p=dict(radarnavn={})
        calls=[]
        def get(url):
            calls.append(url)
            if url==radar.MACRO["SSB"][0]:
                return rss
            raise ValueError
        with patch.dict("os.environ",NEWSWEB_AUTHORIZED="1"):
            collect(p,self.now,get,[])
            collect(p,self.now+timedelta(minutes=15),get,[])
        self.assertFalse(any("newsweb" in u for u in calls))
        self.assertEqual(p["radar"]["fungerer"],1)
        self.assertEqual(p["hendelser"][0]["hentet"],self.now.isoformat())
        self.assertEqual(p["radar"]["aktive"],[])

    def test_issuer_atom_and_rss(self):
        from analyse import issuer_feeds
        p={"navn":{"EQNR":{"isin":"NO0010096985"}},"kildefeil":[]}
        feeds={"NO0010096985":["https://mfn.se/a","https://mfn.se/b"]}
        atom=b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
            <title>Innsidekjop</title><link href="https://mfn.se/1"/>
            <published>2026-12-16T08:00:00Z</published></entry></feed>"""
        rss=b"""<rss><channel><item><title>Innsidekjop</title><link>https://mfn.se/2</link>
            <pubDate>Wed, 16 Dec 2026 08:00:00 GMT</pubDate></item></channel></rss>"""
        cache={}
        with patch.dict("os.environ",APPROVED_IR_RSS=json.dumps(feeds)):
            issuer_feeds(p,self.now,Mock(side_effect=[atom,rss]),[],cache)
        self.assertEqual(len(cache),2)
        self.assertEqual(len(self.ranked(*cache.values())),1)

    def test_register_is_separate(self):
        data={"page":{"totalPages":1,"totalElements":1},"_embedded":{"enheter":[
            dict(organisasjonsnummer="923609016",navn="EQUINOR ASA",konkurs=True)]}}
        p={"registerstopp":[]}
        get=Mock(return_value=json.dumps(data))
        cache={}
        status={}
        radar.register(p,self.now,get,event,cache,status)
        self.assertEqual(p["registerstopp"],["EQNR"])
        self.assertTrue(next(iter(cache.values()))["observert"])
        radar.register(p,self.now,get,event,cache,status)
        self.assertEqual(get.call_count,1)

    def test_accounts(self):
        row=dict(virksomhet=dict(organisasjonsnummer="123"),regnskapsperiode=dict(
            fraDato="2025-01-01",tilDato="2025-12-31"),valuta="USD",regnskapstype="KONSERN",
            resultatregnskapResultat=dict(driftsresultat=dict(driftsinntekter=dict(sumDriftsinntekter=100))),
            eiendeler=dict(sumEiendeler=900))
        self.assertIsNone(radar.financials([row],"123",self.now))
        row["valuta"]="NOK"
        self.assertIsNone(radar.financials([row],"124",self.now))
        self.assertEqual(radar.financials([row],"123",self.now)["omsetning"],100)

    def test_comparison_credits_only_new_trades(self):
        p=dict(portefoljeverdi=10000,beholdning=[],handler=[{},dict(ticker="X",kurs=100,antall=20)],
               signaler=[],hendelser=[],radar={})
        q=dict(maks=101,min=100,omsetning=500000,handler_i_fil=100)
        radar.spread_cost(p,1,{"X":q})
        self.assertEqual(p["radar_spread"],5)
        control=dict(startverdi=10000,starttid=self.now.isoformat(),portefoljeverdi=9990,beholdning=[])
        radar.decisions(p,self.now,{"X":q},control)
        self.assertEqual(p["radar"]["kontroll"]["differanse"],5)
        radar.decisions(p,self.now,{},control)
        self.assertIsNone(p["radar"]["kontroll"]["differanse"])

    def test_other_markets_never_traded(self):
        from io import BytesIO
        from zipfile import ZipFile
        from simulator import quotes
        raw=BytesIO()
        with ZipFile(raw,"w") as f:
            f.writestr("Trades_Equities.csv",
                "meta\nMifidInstrumentID,Venue,MifidCurrency,MifidPriceNotation,"
                "MmtModificationIndicator,MmtMarketMechanism,TradingDateTime,MifidPrice,MifidQuantity\n"
                "BMG4209G2077,MERK,NOK,MONE,-,1,2026-12-16T09:30:00+01:00,100,50\n")
        side={}
        tradable=quotes(raw.getvalue(),self.now.date(),self.now,observations=side)
        self.assertFalse(tradable)
        self.assertIn("BMG4209G2077",side)
