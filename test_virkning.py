"""Isolert sensitivitetskontroll med syntetiske kurser og innlest nyhet."""
from datetime import timedelta
from simulator import process
from utstedernytt import PLT


def scenario(now,events):
    # Et isolert grensetilfelle. Ingen priser fra denne testen går til appen.
    at=now.replace(hour=13,minute=30,second=0,microsecond=0)
    stamp=lambda minutes:(at-timedelta(minutes=minutes)).isoformat()
    p=dict(handler=[],historikk=[],startkapital=20000,kontanter=20000,dagstart=20000,
           beholdning=[],kurser={PLT:dict(tid=stamp(30),kurs=99)},referanse={PLT:100},hendelser=events)
    q=dict(tid=stamp(16),isin=PLT,siste_volum=500,kurs=100.75,forste=97.5,forste_tid=stamp(46),
           min=97.5,maks=100.75,volum=20000,omsetning=1980000,handler_i_fil=90)
    process(p,at,{PLT:q},True)
    return p["signaler"][0]["signal"],len(p["handler"])
