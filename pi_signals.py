"""Frys positive signaler i forkant. Ingen ordre, ingen gjenbruk av fremtidige hendelser."""
from datetime import datetime
from risiko import estimated_spread, quality


def record(p, now, prices, close, previous, commission):
    book = p.setdefault("pi_signaler", {})
    day = now.date()
    prior = str(previous(day))
    blocked = set(p.get("sperret", {})) | set(p.get("kildefeil", []))
    signals = [x for x in p["hendelser"] if x.get("poeng", 0)>0 and not x.get("kun_radar")
               and not x.get("fare") and x["mal"]!="Marked" and x.get("hentet")]
    for key, q in prices.items():
        if key in blocked or not quality(q):
            continue
        at = datetime.fromisoformat(q["tid"]).astimezone(now.tzinfo)
        if at.date()!=day or not close(day)-10 <= at.hour*60+at.minute < close(day):
            continue
        price = q["kurs"]
        spread = estimated_spread(q)
        if spread > .01 or q["omsetning"] < 100000:
            continue
        old = book.get(prior, {}).get(key)
        if old and "net" not in old and old["qty"] <= q["siste_volum"]:
            gross = old["qty"]*price*(1-spread/2)
            old.update(end=str(day), net=100*((gross-commission(gross))/old["cost"]-1))
        for item in signals:
            if item["mal"] != key:
                continue
            seen = datetime.fromisoformat(item["hentet"])
            issued = datetime.fromisoformat(item["tid"])
            if not issued <= seen < at or (at-issued).total_seconds() > 86400:
                continue
            buy = price*(1+spread/2)
            qty = int(min(4000//buy,q["siste_volum"]))
            if qty:
                book.setdefault(str(day), {}).setdefault(key, dict(
                    qty=qty, cost=qty*buy+commission(qty*buy), url=item["url"],
                    signal=seen.isoformat(), quote=at.isoformat()))


def evaluate(book, levels):
    results = []
    for day, rows in book.items():
        for row in rows.values():
            if day in levels and row.get("end") in levels:
                results.append(row["net"]-100*(levels[row["end"]]/levels[day]-1))
    return dict(n=len(results), wins=sum(v>0 for v in results),
                mean=sum(results)/len(results) if results else None)
