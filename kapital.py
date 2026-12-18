"""Én ekstern kontantstrøm, verdsatt rett før neste kursoppdatering."""


def deposit(p, now):
    if p.get("innskudd"):
        return
    before = p["portefoljeverdi"]
    if p["startkapital"] != 20000 or before <= 0:
        raise ValueError("Uventet kapitalgrunnlag")
    p["innskudd"] = dict(tid=now.isoformat(), belop=20000, verdi_for=before)
    p["kontanter"] = round(p["kontanter"] + 20000, 2)
    p["portefoljeverdi"] = round(before + 20000, 2)
    p["innskutt"] = 40000


def adjusted(p, stamp, value):
    flow = p.get("innskudd")
    if flow and stamp >= flow["tid"]:
        before = flow["verdi_for"]
        return value * before / (before + flow["belop"])
    return value


def today(p, day):
    flow = p.get("innskudd")
    return flow["belop"] if flow and flow["tid"][:10] == day else 0


def daily_value(p, stamp, value):
    return adjusted(p, stamp, value) if today(p, stamp[:10]) else value
