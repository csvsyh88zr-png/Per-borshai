"""Isolert sensitivitetskontroll med syntetiske kurser og innlest nyhet."""
import unittest
from datetime import datetime, timedelta
from simulator import OSLO, process, close
from analyse import event, weighted, score
from radar import rank, coverage
from utstedernytt import notices, receive, LABEL, PLT


def scenario(now,events):
    # Et isolert grensetilfelle. Ingen priser fra denne testen går til appen.
    at=now.replace(hour=13,minute=30,second=0,microsecond=0)
    while at<=now or close(at.date())<=810:
        at+=timedelta(days=1)
    stamp=lambda minutes:(at-timedelta(minutes=minutes)).isoformat()
    p=dict(handler=[],historikk=[],startkapital=20000,kontanter=20000,dagstart=20000,
           beholdning=[],kurser={PLT:dict(tid=stamp(30),kurs=99)},referanse={PLT:100},hendelser=events)
    q=dict(tid=stamp(16),isin=PLT,siste_volum=500,kurs=100.75,forste=97.5,forste_tid=stamp(46),
           min=97.5,maks=100.75,volum=20000,omsetning=1980000,handler_i_fil=90)
    process(p,at,{PLT:q},True)
    return p["signaler"][0]["signal"],len(p["handler"])


class Varsler(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,16,18,16,tzinfo=OSLO)
        self.xml="""<rss><channel><title>MFN</title>
        <item><title>poLight signs NRE framework agreement worth approximately NOK 9.3 million</title>
        <pubDate>Tue, 15 Dec 2026 07:23:00 GMT</pubDate>
        <link>https://mfn.se/a/polight/example</link><newsId>42</newsId></item></channel></rss>"""
        self.p={"radarnavn":{PLT:dict(isin=PLT,ticker="PLT")}}

    def test_wrong_issuer_domain_future_and_unknown_feed(self):
        for old,new in [("/polight/","/other/"),("mfn.se","mfn.se.example.org"),
                        ("poLight signs","Company signs"),("15 Dec","17 Dec"),("MFN","Unknown")]:
            with self.assertRaises(ValueError):
                list(notices(self.xml.replace(old,new),self.now,event))

    def test_duplicate(self):
        second=self.xml[self.xml.index("<item>"):self.xml.index("</channel>")]
        raw=self.xml.replace("</channel>",second.replace("example","example-no")+"</channel>")
        rows=list(notices(raw,self.now,event))
        self.assertEqual(len(rows),1)
        self.assertNotIn("framework",str(rows))
        self.assertEqual(rows[0]["belop"],9300000)

    def test_priority_scope_and_trade(self):
        company=next(notices(self.xml,self.now,event))
        other=event("EQNR","Quarterly results","https://example.org",self.now,"")
        items=rank(weighted([other,company],self.now),{}, {})
        self.assertEqual(items[0]["mal"],PLT)
        self.assertEqual(score(items,"EQNR"),0)
        self.assertEqual(scenario(self.now,[])[1],0)
        self.assertEqual(scenario(self.now,items)[1],1)

    def test_registration_does_not_count(self):
        register={"mal":PLT,"observert":True,"tid":self.now.isoformat(),"hentet":self.now.isoformat()}
        status={"Brønnøysundregistrene":dict(ok=True,keys=[PLT]),LABEL:dict(ok=True,keys=[PLT])}
        coverage(self.p,self.now,status,[register])
        self.assertFalse(self.p["radar"]["aktive"])
        self.assertEqual(self.p["radar"]["register"],1)
        self.assertIsNone(self.p["radar"]["forsinkelse"])
        item=next(notices(self.xml,self.now,event))
        item["hentet"]=self.now.isoformat()
        coverage(self.p,self.now,status,[register,item,item])
        row=self.p["radar"]["selskap"][PLT]
        self.assertEqual(row["antall"],1)
        self.assertEqual(row["forsinkelse"],2033)
        self.assertEqual(self.p["radar"]["aktive"],[PLT])
        coverage(self.p,self.now+timedelta(days=7),status,[item])
        self.assertFalse(self.p["radar"]["aktive"])

    def test_no_instrument_match(self):
        self.p["radarnavn"][PLT]["ticker"]="OTHER"
        cache={}
        receive(self.p,self.now,lambda url:self.fail(),event,cache,{},[])
        self.assertFalse(cache)

    def test_categories(self):
        for headline,category in (("Earnings warning","Resultatvarsel"),("Takeover offer","Oppkjøp eller fusjon"),
                ("Innsidekjøp","Innsidekjøp"),("Primary insider sold shares","Innsidesalg")):
            row=event(PLT,headline,"https://example.org",self.now,"")
            x=rank(weighted([row],self.now),{}, {})[0]
            self.assertTrue(x["prioritet"])
            self.assertIn(category,x["vurdering"])
