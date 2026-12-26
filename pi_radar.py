"""Privat, separat nyhetsarkiv. Ingen kobling til ordre."""
import json
import re
from datetime import datetime
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from defusedxml import ElementTree

NORDNET = "Nordnet · markedskommentarer"
FEEDS = {
    NORDNET: ("https://www.nordnet.no/blogg", "https://www.nordnet.no/blogg/"),
    "poLight · MFN": ("https://mfn.se/all/a/polight.rss", "https://mfn.se/a/polight/"),
    "Norges Bank": ("https://www.norges-bank.no/RSS/Pressemeldinger---Norges-Bank/",
                    "https://www.norges-bank.no/"),
    "Federal Reserve · pressemeldinger": ("https://www.federalreserve.gov/feeds/press_all.xml",
                                         "https://www.federalreserve.gov/newsevents/pressreleases/"),
    "Federal Reserve · taler": ("https://www.federalreserve.gov/feeds/speeches.xml",
                                "https://www.federalreserve.gov/newsevents/speech/"),
    "EIA · energi": ("https://www.eia.gov/rss/todayinenergy.xml",
                     "https://www.eia.gov/todayinenergy/"),
}


def nordnet(raw, prefix, now):
    result = set()
    for block in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
                            raw.decode(), re.S):
        pending = [json.loads(block)]
        while pending:
            node = pending.pop()
            if isinstance(node, list):
                pending.extend(node)
            elif isinstance(node, dict):
                pending.extend(node.values())
                if node.get("@type") != "BlogPosting":
                    continue
                url = node["url"]
                title = " ".join(node["headline"].split())
                stamp = datetime.fromisoformat(node["datePublished"])
                if stamp.tzinfo and stamp.timestamp() <= now and url.startswith(prefix) and title:
                    result.add((url, title, int(stamp.timestamp())))
    if not result:
        raise ValueError("Ingen offentlige blogginnlegg")
    return sorted(result)


def parse(raw, prefix, now):
    if len(raw) > 2000000:
        raise ValueError("For stor strøm")
    if prefix == FEEDS[NORDNET][1]:
        return nordnet(raw, prefix, now)
    if prefix == FEEDS["poLight · MFN"][1]:
        prefix = (prefix, "https://mfn.se/ob/a/polight/")
    rows = set()
    for item in ElementTree.fromstring(raw).findall("./channel/item"):
        url = (item.findtext("link") or "").strip()
        title = " ".join((item.findtext("title") or "").split())
        stamp = parsedate_to_datetime(item.findtext("pubDate"))
        if not stamp.tzinfo or stamp.timestamp() > now or not title or not url.startswith(prefix):
            raise ValueError("Dato, tittel eller lenke avvist")
        rows.add((url, title, int(stamp.timestamp())))
    if not rows:
        raise ValueError("Tom kilde")
    return sorted(rows)


def probe():
    try:
        r = subprocess.run(["hailortcli", "fw-control", "identify"], capture_output=True,
                           timeout=6, text=True)
        return r.returncode == 0 and "HAILO10H" in r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def run(root):
    os.umask(0o077)
    os.chdir(root)
    now = int(time.time())
    temp = int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
    free = shutil.disk_usage(".").free
    data = dict(ts=now, cpu=temp, free=free, sources={}, hailo=None)
    if temp >= 75 or free < 2**30:
        Path("pause").touch()
    if Path("pause").exists() and temp < 65 and free >= 2**30:
        Path("pause").unlink()
    data["paused"] = Path("pause").exists()
    if not data["paused"]:
        data["hailo"] = probe()
        import pi_index
        try:
            pi_index.refresh()
        except Exception as error:
            print("OSEBX", type(error).__name__, file=sys.stderr)
            data["sources"]["OSEBX"] = type(error).__name__
        with sqlite3.connect("news.sqlite") as db:
            db.execute("""CREATE TABLE IF NOT EXISTS news(
                source, url, title, published INTEGER, seen INTEGER,
                PRIMARY KEY(source,url,title,published))""")
            db.execute("CREATE TABLE IF NOT EXISTS checks(source PRIMARY KEY, checked, result)")
            for name, (url, prefix) in FEEDS.items():
                last = db.execute("SELECT checked,result FROM checks WHERE source=?", (name,)).fetchone()
                interval = 900 if name == NORDNET or "EIA" in name else 300
                if last and last[1] == "HTTP429":
                    interval = 86400
                if last and 0 <= now-last[0] < interval-10:
                    data["sources"][name] = last[1]
                    continue
                try:
                    with urlopen(Request(url, headers={"User-Agent": "PerBorsHai/1.0 RSS reader"} if "eia.gov" not in url else {}), timeout=10) as response:
                        if response.url != url:
                            raise ValueError("Omdirigering")
                        raw = response.read(2000001)
                    seen = int(time.time())
                    rows = parse(raw, prefix, seen)
                    with db:
                        db.executemany("INSERT OR IGNORE INTO news VALUES(?,?,?,?,?)",
                                       [(name, *row, seen) for row in rows])
                    data["sources"][name] = len(rows)
                except Exception as error:
                    data["sources"][name] = type(error).__name__ + str(getattr(error, "code", ""))
                    if getattr(error, "code", None) == 429:
                        data["sources"][name] = "HTTP429"
                    print(name, type(error).__name__, file=sys.stderr)
                with db:
                    db.execute("INSERT OR REPLACE INTO checks VALUES(?,?,?)",
                               (name, now, data["sources"][name]))
            db.row_factory = sqlite3.Row
            data["items"] = [dict(row) for row in db.execute(
                "SELECT source,url,title,published,seen FROM (SELECT *,row_number() OVER (PARTITION BY source ORDER BY published DESC) AS rn FROM news) WHERE rn<=3 ORDER BY published DESC")]
    Path("radar.tmp").write_text(json.dumps(data))
    os.replace("radar.tmp", "radar.json")


if __name__ == "__main__":
    run(sys.argv[1])
