# Per-BørsHai.cunt

Gratis, offentlig simulator for ti Oslo Børs-aksjer. Ingen meglerintegrasjon.
Startkapital 20 000 NOK. Valgte regler er eksempler og er ikke validert for lønnsomhet.

## Drift

GitHub Actions kjører på main med Europe/Oslo. Planlagt kl. 08.45, hvert kvarter 09.00–16.30 og 17.30 på hverdager. Python filtrerer fridager og onsdag før påske (slutt 13.10). Kalenderen følger ordinære regler og må kontrolleres årlig mot [Euronext](https://live.euronext.com/en/resources/trading-hours-holidays). Ekstraordinære stengninger er ikke modellert. GitHub kan forsinke eller hoppe over jobber. Kontroller Actions ved manglende data, særlig etter lang inaktivitet. Jobben trenger skrivetilgang til portfolio.json på main. På github.io leses filen fra offentlig main siden bot-commits ikke automatisk bygger Pages på nytt.

## Datakilder og avgrensninger

- [Euronext MiFID II](https://marketdata.euronext.com/data-reporting-service/trades-file), EQUITIES / OSL. Vilkår punkt 5–8 om kildeangivelse, ansvarsfraskrivelse og gratis distribusjon. Behold teksten på alle sider. Kommersiell bruk eller betalt distribusjon krever ny vurdering og eventuelt avtale. Siste observerte ordinære XOSL-handel i NOK, minst 15 minutter forsinket. Dette er ikke en offisiell sluttkurs. Identifikatorer kontrollert mot [DNB Carnegie](https://www.dnb.no/en/markets/shares/si-systematic-internaliser).
- [Norges Bank RSS](https://www.norges-bank.no/RSS/) gir finansnyheter med [kildeangivelse](https://www.norges-bank.no/Opphavsrett/).
- [SEC EDGAR](https://data.sec.gov/) gir dato og lenker til Equinors 6-K og 20-F. Ingen komplett NewsWeb-strøm. Kun kurser påvirker signalene.
- Åpne posisjoner verdsettes til siste observasjon. Ingen utførelse på gamle eller gjentatte priser. Ved manglende data kan også stoppsignaler utebli. Ingen handler etter stengetid. Sluttverdier oppdateres i kveldsrapporten.
- Kjøp ved +1 til +5 % mot forrige børsdag, maks 4 000 kr per kjøp og fem posisjoner. Ingen gjenkjøp samme dag. Salg ved −2 % mot forrige børsdag, −3 % fra inngang eller 2 % under observert topp etter minst 4 % oppgang. Hele aksjer uten utbytte, splitter, skatt eller kostnader. Grafen viser siste 2 000 målinger.

## Lokal test

Python 3.11 eller nyere. Kjør `python3 -m unittest` og `python3 -m http.server`. Åpne http://localhost:8000/. Kjør `python3 simulator.py` for å oppdatere lokal tilstand på en børsdag. Testene bruker isolert tilstand og historiske kursobservasjoner fra Euronext 11. desember 2026.
