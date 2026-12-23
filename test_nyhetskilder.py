"""Syntetiske RSS-fixturer. Ingen testmeldinger skrives til appen."""
from datetime import datetime, timezone
from unittest import TestCase
from urllib.parse import urlsplit
from analyse import event, weighted
from radar import NEWS_ONLY, macro


class NewsTest(TestCase):
    now = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)

    def parse(self, name, *items):
        xml = '<rss><channel>' + ''.join(items) + '</channel></rss>'
        return list(macro(name, xml.encode(), self.now, event))

    def item(self, link, stamp="Wed, 23 Dec 2026 08:00:00 GMT"):
        return f"<item><title>Test &amp; kontroll</title><link>{link}</link><pubDate>{stamp}</pubDate></item>"

    def test_news_only(self):
        for name, (feed, _) in NEWS_ONLY.items():
            link = "https://" + urlsplit(feed).netloc + "/news/test"
            rows = self.parse(name, self.item(link,"ugyldig"), self.item(link))
            self.assertEqual(len(rows), 1)
            x = weighted(rows, self.now)[0]
            self.assertEqual((x["kilde"],x["url"],x["tittel"]), (name,link,"Test & kontroll"))
            self.assertTrue(x["kun_radar"])
            self.assertEqual(x["poeng"],0)
            self.assertEqual(self.parse(name,self.item(link,"Tue, 01 Dec 2026 08:00:00 GMT")), [])

    def test_reject(self):
        name = next(iter(NEWS_ONLY))
        link = "https://www.sodir.no/test"
        for item in ["",self.item("https://www.sodir.no.example.org/test"),
                     self.item("http://www.sodir.no/test"),self.item(link,""),
                     self.item(link,"Thu, 24 Dec 2026 08:00:00 GMT"),
                     self.item(link).replace("Test &amp; kontroll","")]:
            with self.assertRaises(ValueError):
                self.parse(name,item)
