# Per-BørsHai.cunt

Gratis, offentlig simulator for observerte XOSL-aksjer. Ingen meglerintegrasjon.
Startkapital 20 000 NOK. Valgte regler er eksempler og er ikke validert for lønnsomhet.

## Drift

GitHub Actions kjører på main med Europe/Oslo. Planlagt kl. 08.45, hvert kvarter 09.00–16.30 og 17.30 på hverdager. Python filtrerer fridager og onsdag før påske (slutt 13.10). Kalenderen følger ordinære regler og må kontrolleres årlig mot [Euronext](https://live.euronext.com/en/resources/trading-hours-holidays). Ekstraordinære stengninger er ikke modellert. GitHub kan forsinke eller hoppe over jobber. Kontroller Actions ved manglende data, særlig etter lang inaktivitet. Jobben trenger skrivetilgang til portfolio.json og rapporter/ på main. På github.io leses filen fra offentlig main siden bot-commits ikke automatisk bygger Pages på nytt.

## Datakilder og avgrensninger

- [Euronext MiFID II](https://marketdata.euronext.com/data-reporting-service/trades-file), EQUITIES / OSL. Vilkår punkt 5–8 om kildeangivelse, ansvarsfraskrivelse og gratis distribusjon. Behold teksten på alle sider. Kommersiell bruk eller betalt distribusjon krever ny vurdering og eventuelt avtale. Siste observerte ordinære XOSL-handel i NOK, minst 15 minutter forsinket. Dette er ikke en offisiell sluttkurs. Identifikatorer kontrollert mot [DNB Carnegie](https://www.dnb.no/en/markets/shares/si-systematic-internaliser).
- [Norges Bank RSS](https://www.norges-bank.no/RSS/) gir finansnyheter med [kildeangivelse](https://www.norges-bank.no/Opphavsrett/).
- [SEC EDGAR](https://www.sec.gov/about/developer-resources) gir 6-K fra Equinor og Frontline. Vi leser inntil 3 500 tegn fra hver av de første fire relevante dokumentdelene, mellomlagrer treff og lenker tilbake. Det er ingen automatisk NewsWeb-strøm.
- Alle gyldige ISIN med ordinære NOK-handler på XOSL i filen inngår. Uten kjent kortnavn vises ISIN med lenke til Euronext. Papirer uten handler, andre handelsplasser og andre valutaer faller utenfor. Siste time brukes underveis og hele dagen ved kveldsrapporten.

## Beslutninger og rapporter

Regelbasert analyse uten betalt tjeneste eller språkmodell. Norges Banks overskrifter får kildevekt 1 og markedsvekt 0,4. Selskapsmeldinger får kildevekt 0,8 og gjelder bare utstederen. Styrken er den største entydige regelvekten (−3 til +3). Motstridende treff gir null. Aktualitet avtar lineært til null etter sju dager. Samme URL telles én gang. Usikre formuleringer, fravær av dekning og gamle hendelser i nye dokumenter kan gi feil. Kildevektene er valg i modellen, ikke målte sannsynligheter.

Samlet poeng P begrenses til ±3. Kjøpsintervallet er maks(0,25, 1−P) til 5 prosent opp fra forrige børsdag. Salgsgrensen er min(−0,25, −2−P) prosent. Ved P ≤ −1,5 selges beholdningen og nye kjøp sperres ved neste gyldige observasjon. Åpne posisjoner prioriteres før kandidater sortert etter kursendring pluss P. Maks 4 000 kr per kjøp og fem posisjoner, ingen gjenkjøp samme dag. Stop-loss på 3 prosent og etter 4 prosent oppgang en stopp 2 prosent under observert topp. Ingen utførelse uten ny kurs med alder 15–35 minutter i åpningstiden. Modellen ignorerer likviditet, kostnader, splitter og utbytte.

Treffsikkerhet er andelen par av avsluttede kjøp og salg med positivt resultat. Grafen viser siste 2 000 målinger. Første lagrede rapport per dato og type arkiveres som JSON i rapporter/. Tidligere rapporter som fortsatt finnes i portfolio.json importeres ved kjøring. Manglende historikk rekonstrueres ikke.

## Lokal test

Python 3.11 eller nyere. Kjør `python3 -m unittest` og `python3 -m http.server`. Åpne http://localhost:8000/. Kjør `python3 simulator.py` for å oppdatere lokal tilstand på en børsdag. Testene bruker isolert tilstand og historiske kursobservasjoner fra Euronext 11. desember 2026.

## Spør Per-BørsHai

Søket kjører lokalt i nettleseren uten API-nøkler. Faste norske spørsmålsmønstre velger oppslag i den innlastede porteføljefilen. Ved utydelig formulering kan tekstlikhet mellom grupper av tre tegn foreslå et spørsmål brukeren må velge. Ingen språkmodell genererer svar. Det gjøres ingen nettsøk. Søk påvirker aldri handler.

Prøv «Portefølje», «Kurs Equinor», «Hvorfor kjøpte du DNB?», «Nyheter om Frontline», «Treffsikkerhet» eller et ISIN fra kurslisten. Kontrolltid er tidspunktet i porteføljefilen. En gammel observasjon kan vises med opprinnelig kurstid. Avkastning kontrolleres mot startkapitalen og verdi mot kontanter pluss åpne posisjoner. Kontrollene kan ikke avsløre alle feil i kildedataene. Ingen fremtidsprognoser.

Kjør `node --test test_spor.js` med nyere Node.js. Ingen pakker kreves.
