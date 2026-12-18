# Per-BørsHai.cunt

Gratis, offentlig simulator for observerte XOSL-aksjer. Ingen meglerintegrasjon.
Startkapital 20 000 NOK. Valgte regler er eksempler og er ikke validert for lønnsomhet. Første ordinære oppdatering etter oppgraderingen registrerer 20 000 kr ekstra i feltet innskudd, med tidspunkt og verdi før innskudd. Samlet innskutt kapital blir 40 000 kr. Kontrollstrategien får samme forutsetninger. Ved senere kjøringer hindrer den lagrede posten gjentakelse.

## Strategitest og selskapsbegivenheter

[Resultater, ordregjennomgang, kildevilkår og testmåte](STRATEGITEST.md) · [målt dekning per ISIN](dekning-2026-12-16.csv). Den aktive simuleringen beholder minst 20 % kontanter ved nye kjøp. Variablene for lavere reserve, annen gevinstsikring og alternativ utførelse brukes bare i historikktesten. Nye åpne myndighetskilder vises i radaren. Ingen av de to testede språkmodellene er aktivert.

## Drift

GitHub Actions kjører på main med Europe/Oslo. Planlagt kl. 08.45 og 08.52, deretter hvert kvarter 09.04–16.34 og kl. 17.30 og 17.52 på hverdager. Python filtrerer fridager og onsdag før påske (slutt 13.10). Kalenderen følger ordinære regler og må kontrolleres årlig mot [Euronext](https://live.euronext.com/en/resources/trading-hours-holidays). Ekstraordinære stengninger er ikke modellert. GitHub kan forsinke eller hoppe over jobber. Kontroller Actions ved manglende data, særlig etter lang inaktivitet. Jobben trenger skrivetilgang til portfolio.json og rapporter/ på main. På github.io leses filen fra offentlig main siden bot-commits ikke automatisk bygger Pages på nytt.

## Oppdateringsknapp

Pilen øverst til høyre henter siste publiserte `portfolio.json` med kurser, beholdning, rapporter, arkivliste og grafdata. Den starter ingen GitHub Actions-jobb og skriver ingenting til porteføljen. «Sist hentet» er lokal tid i nettleseren. «Siste kontroll» i porteføljekortet viser når simulatoren sist kontrollerte markedet. Prisene kan derfor være uendret etter vellykket henting.

Ved trykk sammenlignes HTML, JavaScript, stilark og manifest med publiserte filer. Nettleseren oppdaterer mellomlagrede appfiler og sjekker service workeren når den støttes. Ved endring i hovedfilene lastes siden på nytt. En åpen TradingView-graf lastes på nytt ved manuell dataoppdatering. Den vanlige minuttkontrollen fortsetter uten full versjonssjekk.

Kjør `python3 oppdateringstest.py` med Playwright og Chromium for å teste oppdatering, nettverksfeil og ny app- og service worker-versjon i en midlertidig lokal kopi.

## Haiens nyhetsradar

[Driftsvalg, kildevilkår, analyser og målemetode](NYHETSRADAR.md) · [Nyhetsdekning og reelle tester](KILDEKONTROLL.md) · [Kildekart per ISIN](kildekart.csv). Dette erstatter tidligere beskrivelser av nyhetsmotoren nedenfor.

## Datakilder og avgrensninger

- [Euronext MiFID II](https://marketdata.euronext.com/data-reporting-service/trades-file), EQUITIES / OSL. Vilkår punkt 5–8 om kildeangivelse, ansvarsfraskrivelse og gratis distribusjon. Behold teksten på alle sider. Kommersiell bruk eller betalt distribusjon krever ny vurdering og eventuelt avtale. Siste observerte ordinære XOSL-handel i NOK, minst 15 minutter forsinket. Dette er ikke en offisiell sluttkurs. Identifikatorer kontrollert mot [DNB Carnegie](https://www.dnb.no/en/markets/shares/si-systematic-internaliser).
- [Norges Bank RSS](https://www.norges-bank.no/RSS/) gir finansnyheter med [kildeangivelse](https://www.norges-bank.no/Opphavsrett/).
- [SEC EDGAR](https://www.sec.gov/about/developer-resources) gir 6-K fra Equinor og Frontline. Vi leser inntil 3 500 tegn fra hver av de første fire relevante dokumentdelene, mellomlagrer treff og lenker tilbake. Se begrensninger for NewsWeb nedenfor.
- Alle gyldige ISIN med ordinære NOK-handler på XOSL i filen inngår. Uten kjent kortnavn vises ISIN med lenke til Euronext. Papirer uten handler, andre handelsplasser og andre valutaer faller utenfor. Siste time brukes underveis og hele dagen ved kveldsrapporten.

## Beslutninger og rapporter

Regelbasert analyse uten betalt tjeneste eller språkmodell. Norges Banks overskrifter får kildevekt 1 og markedsvekt 0,4. Selskapsmeldinger får kildevekt 0,8 og gjelder bare utstederen. Styrken er den største entydige regelvekten (−3 til +3). Motstridende treff gir null. Aktualitet avtar lineært til null etter sju dager. Samme URL telles én gang. Usikre formuleringer, fravær av dekning og gamle hendelser i nye dokumenter kan gi feil. Kildevektene er valg i modellen, ikke målte sannsynligheter.

Samlet poeng P begrenses til ±3. Kjøpsintervallet er maks(0,25, 1−P) til 5 prosent opp fra forrige børsdag. Ved negativ P utløser fall til min(−0,25, −2−P) prosent en salgsordre. Ved P ≤ −1,5 legges en salgsordre inn og nye kjøp sperres ved neste gyldige observasjon. Åpne posisjoner prioriteres før kandidater sortert etter kursendring pluss P. Maks 4 000 kr per kjøp og fem posisjoner, ingen gjenkjøp samme dag. Ved nøytral eller positiv nyhetsvekt brukes bare salgsgrensene nedenfor. Ingen utførelse uten ny kurs med alder 15–35 minutter i åpningstiden. Modellen bruker volum og omsetning som likviditetsmål. Den ignorerer valutaveksling, splitter og utbytte.

Treffsikkerhet er andelen par av avsluttede kjøp og salg med positivt resultat. Grafen viser siste 2 000 målinger. Første lagrede rapport per dato og type arkiveres som JSON i rapporter/. Tidligere rapporter som fortsatt finnes i portfolio.json importeres ved kjøring. Manglende historikk rekonstrueres ikke.

## Lokal test

Python 3.11 eller nyere. Kjør `python3 -m unittest` og `python3 -m http.server`. Åpne http://localhost:8000/. Kjør `python3 simulator.py` for å oppdatere lokal tilstand på en børsdag. Testene bruker isolert tilstand og historiske kursobservasjoner fra Euronext 11. desember 2026.

## Kontroll 14. desember 2026

- [Nordnet Mini](https://www.nordnet.no/no/kundeservice/prisliste) for Norden er 0,15 % med minimum 29 NOK per ordre. Nye kjøp holder seg innenfor 4 000 kr inkludert gebyr. Salg belastes separat. Treffsikkerhet bruker registrerte kostnader på begge sider. Eldre handler etterberegnes ikke.
- [Allemannsdata](https://allemannsdata.com/vilkar?lang=en) gir gratis tilgang til åpne kilder, men viser til utgivers vilkår. NewsWeb oppgir ingen lisens og et udokumentert grensesnitt. [Euronext](https://www.euronext.com/en/terms-use) begrenser viderebruk. Vi har ikke bekreftet tillatelse til automatisk bruk i offentlig simulator. Integrasjonen er sperret i drift og i testjobben. En miljøvariabel alene er ikke tilstrekkelig. Ingen nøkkel eller abonnement.
- Den frakoblede adapteren kunne lese opptil fem XOSL-meldinger per kontroll fra data.announcements, respekterer 120 sekunders mellomlager og Retry-After. Den krever entydig issuer_sign, marked, tidssone og samsvar mellom ID og lenke. Den beholder kilde, hentetid, lenke og regelutslag fra tittel med vekt 0,9. Ingen meldingstekst publiseres. Meldinger kan falle mellom uttrekk. Samme nyhet hos flere utgivere kan telles flere ganger.
- DNB-tabellen kobles på ISIN og XOSL uten å endre beholdningsnøkler. Kandidater trenger navn, 1–5 % oppgang, minst ett samlet poeng og positiv selskapsmelding uten negativt selskapstreff. Inntil fem rangeres på oppgang i prosent pluss poeng. Søket er lokalt og regelbasert.
- Morgenrapporten 14.12 ble opprettet kl. 11.04. Actions viste start kl. 11.04, 11.15, 13.13 og 15.06 norsk tid, med 10–15 sekunders kjøretid. Dette peker mot forsinket eller uteblitt oppstart. Eksakt køårsak er ukjent. Første kjøring på dagtid tar igjen manglende morgenrapport med faktisk tidspunkt og vanlig kurskontroll. Reserveforsøk erstatter ikke en allerede lagret rapport. Ingen garanti for leveringstid.

## Testresultater

18 enhetstester bestått og node --check app.js godkjent. Playwright med Chromium i mobilmodus på 320, 375, 390 og 430 CSS-piksler testet forsiden, søk, morgenrapport, arkiv og kveldsrapport med utilgjengelige kilder i minnet. Ingen sideveis overløp eller JavaScript-feil. Ingen fysisk iPhone eller Safari-test.

[Format og priser](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49311001122), [lisensmetadata](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49311088038) og [isolert kildetest](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49311633015) ble kjørt i GitHub Actions. I testtilstanden var det 192 papirer, 169 navnekoblinger, 190 referanser og to hendelser. SEC feilet for begge selskaper og 18 referanser manglet ny kurs. Ingen NewsWeb-handel ble aktivert. Testene endret ikke porteføljefilen.

## Morgenanalyse og kveldsevaluering

Rapportene bruker regelbasert norsk tekst og lagrer vurderingsgrunnlaget med hver rapport. Markedsbredden teller alle observerte papirer med sammenlignbare kurser likt. Medianen er ingen indeksavkastning. Kursene er siste observerte ordinære handler.

Morgenanalysen er planlagt kl. 08.45 norsk tid med reserveforsøk kl. 08.52. Ved forsinkelser lagres faktisk tidspunkt. Den første rapporten lagres i `rapporter/ÅÅÅÅ-MM-DD-morgen.json` med dato, tid og feltet `utvalg`. Hver kandidat har identitet, referansekurs, observasjonstid og forventet retning. Den eksisterende modellen velger kun kandidater for videre oppgang. En sen rapport fra kl. 09.00 gir ingen forhåndsprognose.

Kl. 17.30 bruker kveldsrapporten morgenfilen fra samme børsdag. Hvis filen mangler, kan den bruke en datert analyse i porteføljen fra før åpning. Feltet `oppfolging` viser utfallet per aksje. `morgentreff` i porteføljen inneholder ett resultat per analysert dag, og `samlet_morgentreff` i hver nye kveldsrapport viser antall treff delt på antall målbare vurderinger til og med den dagen. Tomt grunnlag gir ingen prosent. Tidligere resultater kan gjenopprettes fra daterte rapportpar med lagrede forhåndsvalg og dagskurser. Rapportene 14. og 15. desember 2026 ble opprettet etter åpning, kl. 11.04 og 10.11. De inneholder ingen forhåndsvalg og teller ikke med.

Morgenutvalget fryses ved første rapport før kl. 09.00 norsk tid. Ingen utvelgelse i ettertid. For hvert papir kreves bekreftet navn, siste kurs fra forrige børsdag, 1–5 % oppgang fra dagens første observasjon den børsdagen, pris innen kjøpsbudsjettet, positiv selskapsmelding, ingen negativ selskapsmelding og minst ett samlet nyhetspoeng. Inntil fem rangeres etter prosentvis endring pluss nyhetspoeng. Handelssimulatoren vurderer fortsatt hele universet.

Signalrisiko er en enkel vurdering av tre forhold. Oppgang på minst 4 %, bare én positiv selskapslenke og negativ samlet markedsvekt teller én hver. Grønn betyr null, gul én og rød minst to. Fargene er ingen beregnet sannsynlighet for tap. Kvelden sammenligner hvert utvalgt papir med den låste referansen. Positiv kursendring teller som treff, null og fall som bom. Manglende dagskurs teller verken i teller eller nevner. Simulerte handelsresultater med registrert kurtasje vises separat.

### Valutakilder

To gratis, maskinlesbare kilder er kontrollert 14.12.2026. [Norges Bank](https://www.norges-bank.no/Opphavsrett/) leverer USD/NOK via sitt åpne API. [ECB](https://www.ecb.europa.eu/services/disclaimer/html/index.en.html) leverer EUR/NOK via XML. Begge oppgis med lenke og observasjonsdato. Retningen på kroneendringen er appens egen sammenligning. Kursene brukes kun som bakgrunn. [Vilkårskontroll](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49317171472) og [test av begge parserne](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49317326372). NewsWeb er fortsatt avslått som standard.

### Test og eksempler

Kjør python3 -m unittest og node --check på app.js og rapport.js. Start python3 -m http.server 8061 --bind 127.0.0.1 og kjør python3 mobiltest.py /tmp/eksempler i et annet terminalvindu med Python Playwright og Chromium. Dette lager frittstående HTML-filer og skjermbilder uten å endre arkivet. Ved manglende kveldsrapport brukes et tydelig merket foreløpig eksempel fra siste måling.

24 enhetstester bestått. Chromium i mobilmodus på 320, 375, 390 og 430 CSS-piksler testet forsiden med søk, morgen, arkiv og foreløpig kveld, inkludert åpning av rådata. Ingen fysisk iPhone- eller Safari-test. Det forelå ikke en reell rangert morgenliste i arkivet. Oppfølgingsreglene ble testet isolert.

## Simulerte salgsordrer

- Salgsgrensen er 97 % av kjøpskurs og salgslimiten 96 %. Ved 2, 4 og 7 % oppgang følger stopp og limit toppen med henholdsvis 4 og 5 %, 2,5 og 3,5 % samt 2 og 3 % avstand. Ingen øvre gevinstgrense. Eksisterende høyere stopp beholdes.
- Toppkursen inkluderer også handler mellom kontrollene som finnes i uttrekket etter siste registrerte kurs. Manglende intervaller rekonstrueres ikke. Utløsning og utførelse vurderes på den siste gyldige kursen per kontroll i åpningstiden. Midlertidige fall og oppganger kan derfor gå tapt.
- Stoppsignal eller negativt nyhetssignal lagrer én ventende ordre på posisjonen. En ny, fersk handel under limit etter siste ordreendring senker limiten til observert kurs og starter en ny ventetid. Toppkursen følges fortsatt. Ordren står over natten og ved databrudd.
- Ventende salgsordrer behandles først. En ny handel 15–35 minutter gammel etter siste ordreendring på eller over limit kan fylle inntil siste dokumenterte enkeltvolum i hele aksjer. Resten venter på neste handel. Modellen kjenner ikke køplass eller ordrebok.
- Simulatoren beregner kurtasje av akkumulert salgsbeløp per ordre per børsdag og trekker kun økningen ved delsalg. Kostpris, kjøpsgebyr og utdeling fordeles forholdsmessig. Restposten beholder avrundingsdifferansen. Treff telles først når posisjonen er lukket.

## Dashboard og PDF

Begge rapporter bruker samme daterte arkivdata på skjerm og i PDF. GitHub Actions skriver opptil fire manglende PDF-er per kjøring med Chrome og Playwright. Eksporten har en egen tidsgrense. Ved feil lagres fortsatt simulering og JSON-arkiv, og neste jobb prøver PDF-eksport på nytt. Knappen «Skriv ut / PDF» virker også uten ferdig fil. «Del PDF» bruker telefonens delingsmeny når fildeling støttes. Ellers deles eller kopieres den daterte lenken.

Resultat siden start er verdi minus samlet innskutt kapital. Realisert netto omfatter salg og delsalg etter registrert kurtasje. Urealisert resultat er før kurtasje. Nye rapporter viser også akkumulert kurtasje. Eldre filer beholder opprinnelige data. Der det mangler salgslimit, indeks eller morgenutvalg vises ingen konstruerte historiske verdier.

Kveldsrapportens søyler måler prosentvis endring fra første observerte ordinære handel i dagens fulle fil til siste observerte handel. Begge tidspunkter oppgis. Det er ikke nødvendigvis offisiell åpningsauksjon. Morgenanalysens treffprosent måles fortsatt mot den låste referansekursen.

### OSEBX

#### Registrering og CSV

Velg **Registrer eller importer OSEBX** under grafen. Bruk kontrollert sluttverdi i indekspoeng for OSEBX GR, ISIN NO0007035327. Start med 11.12.2026. Datoene følger de avsluttede børsdagene i appens sammenligningsserie. Appen validerer dato og tallformat. Du må selv kontrollere at verdien er en offisiell sluttverdi.

- Skriv én verdi, eller importer UTF-8 CSV med to kolonner. Bruk `dato;sluttverdi` med desimalkomma eller `Date,Close` med desimalpunkt. Tillatte datoformater er `ÅÅÅÅ-MM-DD` og `DD.MM.ÅÅÅÅ`. Unngå tusenskilletegn. En feil eller motstridende dublett stopper hele importen.
- Lokale verdier lagres i nettleseren, brukes straks på forsiden og beholdes ved oppdatering. De sendes ikke til GitHub eller til rapportjobben. Velg **Eksporter CSV** for en sikkerhetskopi. Sletting av nettstedsdata eller avsluttet privat økt kan fjerne lokale verdier. Importer sikkerhetskopien for å gjenopprette dem eller flytte dem til en annen enhet.
- For varig felles historikk kan en redaktør med publiseringsrettigheter legge til kontrollerte rader i [osebx-manuell.csv](osebx-manuell.csv) på hovedgrenen. Behold tidligere rader. Filen og avledede data blir offentlige. Rapportjobben leser filen ved neste morgen- eller kveldsrapport. Eksisterende rapporter endres ikke.
- Godkjent automatisk kilde har prioritet, deretter den felles CSV-filen og til slutt lokale verdier. Manuelle data får ikke konstruerte klokkeslett og skrives aldri til den automatiske kildens mellomlager.

#### Sammenligningsgraf og kilder

Den innebygde SVG-grafen viser Per-BørsHai i grønt og OSEBX GR i gult på én prosentakse når en automatisk eller manuelt registrert serie har en datert sluttverdi 11.12.2026 og begge seriene har sammenlignbare observasjoner to børsdager på rad. Begge starter på 0 %. For hver serie er avkastningen 100 × (sluttverdi / startverdi − 1). Indeksens prosent beregnes før avrunding til kroner. Tegnforklaringen og differansen i prosentpoeng bruker siste dato med begge sluttverdier. Linjene brytes ved manglende kurser.

[Euronexts avtaleoversikt](https://www.euronext.com/en/data/pricing-specs-agreements/data-agreements-types) skiller mellom intern bruk og videreformidling. [Kontrollen av bruksvilkår](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49657161653) bekreftet ingen gratis publiseringsrett. Kontakt databyeuronext@euronext.com for å avklare om de eller en [godkjent distributør](https://connect2.euronext.com/data/market-data-agreements) tilbyr én offisiell sluttverdi per børsdag for OSEBX GR (NO0007035327) fra 11.12.2026. Be om skriftlig avklaring av automatisk nedlasting, lagring i et offentlig GitHub-repo og visning av avkastning på GitHub Pages, inkludert krav til kildeangivelse og eventuelle kostnader.

Når sammenligningsserien mangler, velg **OSEBX** i tegnforklaringen for å vise [TradingViews offisielle grafmodul](https://www.tradingview.com/widget-docs/widgets/charts/advanced-chart/) for [OSL:OSEBX](https://www.tradingview.com/symbols/OSL-OSEBX/). Velg **Per-BørsHai** for å gå tilbake i samme grafområde. TradingView lastes først ved valg av OSEBX. Modulen har egen tidsskala og viser forsinkede dagskurser. [Nettlesertesten](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49648850053) viste 15 minutters forsinkelse. Ingen verdier kopieres fra modulen til historikk, avkastningstabell eller rapporter.

Ingen kilde med bekreftet tillatelse til offentlig visning av en gratis OSEBX-serie er tilkoblet. [Kildekontroll](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49584723740) omfattet SSB, Norges Bank og [Euronext](https://live.euronext.com/en/product/indices/NO0007035327-XOSL). [Euronexts lisensinformasjon](https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking) gir ikke i seg selv tillatelse til publisering her.

[Kildekontroll i GitHub Actions 15.12.2026](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49646491527) for daglige sluttkurser fra 11.12.2026

- Yahoo Finance svarte HTTP 429 på HEAD for både historikksiden og dagsendepunktet for `OSEBX.OL`. Symboldekning og kurser ble ikke bekreftet. [Yahoos europeiske vilkår](https://legal.yahoo.com/ie/en/yahoo/terms/otos/index.html) krever uttrykkelig forhåndstillatelse til automatisk innhenting.
- Euronexts to Oslo-filer for aksjehandler (`CURRENT_TRADING_DAY` og `PREVIOUS_TRADING_DAY`) hadde ingen treff på NO0007035327. GitHub Actions nådde [den separate indekssiden for OSEBX GR](https://live.euronext.com/en/product/indices/NO0007035327-XOSL). [Lisensdokumentet](https://www.euronext.com/media/9268/download) gjelder varemerkebruk ved markedsføring av fond. Det bekrefter ingen rett til gratis henting og offentlig visning av sluttkurser i simulatoren. Se [vilkårskontrollen](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49646658252).

Bare ved dokumentert tillatelse til automatisk bruk, beregning og offentlig visning kan repository-variabelen OSEBX_AUTHORIZED settes til 1. OSEBX_URL må da være en offentlig HTTPS-adresse uten påloggingsinfo, spørring eller fragment. Den publiseres i rapporten. Kilden må levere JSON med symbol OSEBX, isin NO0007035327, currency NOK og objektene closes og timestamps. Begge bruker ISO-datoer som nøkler, med henholdsvis positive sluttverdier og ISO-tidsstempler med tidssone som verdier. Første innhenting må dekke perioden fra 11.12.2026. Senere kan kilden levere bare dagens sluttverdi eller hele serien. Feil indeks, fremtidige observasjoner og ugyldige tidspunkter avvises. Kildens rettigheter og autentisitet må bekreftes uavhengig av skjemavalideringen.

Kveldsrapporten kl. 17.30 har ingen uavhengig indekskilde i handelsfilene for aksjer. Den kan hente én sluttverdi fra en godkjent kilde hvis dagens verdi mangler. Rapportene 14. og 15. desember 2026 inneholder ingen verifisert OSEBX-sluttverdi.

Når en godkjent kilde er konfigurert, kan manglende verdier gjenopprettes fra arkiverte kveldsrapporter eller siste kveldsrapport i porteføljen. Kildeadressen må fortsatt være godkjent og identisk. Rapportens OSEBX-felt må ha verifiseringsmerke, symbol, ISIN, valuta, dato, positiv sluttverdi og tidssonefestet tidspunkt mellom børsslutt og rapporttid. Det samme gjelder tidligere automatiske observasjoner i rapportserien. Manuelle rader holdes utenfor. Reservekjøringen kl. 17.52 kan oppdatere grafen uten ny handel, nytt kildeoppslag eller endringer i arkiverte rapporter. Uten verifisert startnivå beregnes ingen samlet indeksavkastning fra en enkelt dagsverdi.

Kveldsjobben lagrer godkjente observasjoner i `osebx.json` med dato som nøkkel i `closes` og `timestamps`. Filen er tom inntil en kilde er godkjent. Morgenrapporten bruker samme fil uten nettverksoppslag. Historikken gjenbrukes bare med samme godkjente kilde. Simulatoren leverer grafserien gjennom `portfolio.json` som før. GitHub Actions lagrer begge filene i samme commit.

Ved begge rapportkjøringer etterfylles også OSEBX-avkastningen i dagshistorikken der kilden har sluttverdier for to påfølgende børsdager. Manglende data overskriver ikke tidligere registrert dagsavkastning.

For å kontrollere en godkjent kilde etter dagens kveldsrapport, start `python3 -m http.server 8061 --bind 127.0.0.1` i prosjektmappen. Kjør `python3 sjekk_osebx.py` i en annen terminal med Playwright og Chromium. Testen sammenholder lagrede sluttverdier med grafserien og kontrollerer gullkurven, samlet indeksavkastning og meravkastning i nettleseren. Ved tom fil kontrollerer den at gullkurven mangler og avslutter uten å godkjenne datatesten.

Ved morgen- og kveldskjøring lagres en datert serie i rapporten og til forsiden. Startkapitalen var 20 000 kr ved børsslutt før første simulerte kjøp (11.12.2026). OSEBX-verdien i kroner er startkapital ganger sluttindeks delt på startindeks. Manglende startindeks gir ingen gullkurve. Hull i data forbindes ikke. Simulatorens verdi ved børsslutt bygger på siste observerte handler i dagsfilen. Morgenrapporten og forsiden før kveldsoppdateringen viser siste sammenlignbare sluttperiode separat. Dagens indeksendring krever sluttkurs for både dagens og forrige børsdag. Differanser i prosentpoeng krever at datoene samsvarer. Grafen viser dagsverdier, ikke sanntid.

### Delbare dashboardrapporter

GitHub Actions lager nå både en A4-PDF og et JPEG-bilde av hele rapporten med samme datostempel som JSON-filen. Bildet kan lagres fra «Lagre bilde» og deles fra telefonens filer. «Del PDF» bruker systemets delingsmeny når nettleseren støtter det. Børsbygget er en illustrasjon.

Søylene viser morgenutvalgets utvikling fra første observerte ordinære handel i kveldsrapporten, og forrige børsdags kursendring for kandidatene i morgenrapporten. Uten en lagret kandidatliste vises en separat graf over åpne posisjoner siden kjøp hvis det finnes beholdninger. Denne grafen inngår aldri i målingen av morgentreff. Eldre rapporter uten salgslimit eller status for gevinstsikring merkes med manglende data.

Ved lokal test brukes python3 eksport.py og python3 mobiltest.py /tmp/eksempler med lokal server som beskrevet ovenfor. Testen kontrollerer også at nedlastede PDF- og JPEG-filer samsvarer med datert arkiv.

## Dagsavkastning

Dagens resultat i kroner trekker fra forrige sluttverdi og dagens innskudd. Prosentavkastningen kjeder sammen utviklingen før og etter innskuddet. Grafene viser hva den opprinnelige kapitalen ville vært verdt med samme avkastning. Fra innskuddet skaleres verdien med forholdet mellom porteføljeverdien rett før og rett etter innskuddet. Faktiske verdier beholdes i historikken.

Simulatoren bruker kveldsverdien fra forrige børsdag, inkludert alle åpne posisjoner. Sluttverdien bygger på siste observerte ordinære handler i dagsfilen. Ved manglende kveldsrapport forsøker den å rekonstruere verdien med forrige børsdags kurser og beholdningen før dagens handler. Uten tilstrekkelig grunnlag vises manglende data. Eldre rapporter kan vise prosent fra lagret verdi og dagsresultat.

Feltet dagshistorikk i portfolio.json bruker børsdato som nøkkel og lagrer verdi, dagstart, resultat, avkastning i prosent og eventuell OSEBX-endring. Det er én observasjon per avsluttet børsdag. Den eksisterende intradagshistorikken er uendret. OSEBX vises kun ved tilgjengelig indeksavkastning på samme dato. Forskjellen uttrykkes i prosentpoeng.

## Simulert porteføljerotasjon

GitHub Actions er planlagt hvert kvarter i handelstiden. Forsinkelse eller uteblitte jobber kan gi færre vurderinger. Vi spiller ikke av uteblitte handler i ettertid. Den ordinære strategien fyller ledige plasser. Kjøp og salg samme dag er mulig, men en solgt aksje kjøpes ikke tilbake samme dag.

Ved full portefølje sammenlignes nye observasjoner fra Euronext LAST_HOUR. Vi krever minst tre handler over minst fem minutter og minst 100 000 kr omsatt for hvert av de to papirene. Hver del av poengsummen avgrenses mellom null og oppgitt maksimum.

| Faktor | Maks | Beregning |
|---|---:|---|
| Kurs | 20 | 10 + 2 × prosentendring fra forrige børsdag |
| Momentum | 20 | 10 + 5 × prosentendring fra første observasjon i uttrekket |
| Nyheter og børsmeldinger | 20 | 10 + 10/3 × eksisterende nyhetsvekt. Uten dokumenterte signaler er bidraget nøytralt. NewsWeb krever fortsatt autorisasjon |
| Volum | 10 | Antall omsatte enheter delt på 1 000 |
| Likviditet | 10 | 10 × minste av omsetning delt på 500 000 kr og antall handler delt på 30 |
| Risiko | 20 | 20 − 4 × prosentvis spenn fra laveste til høyeste kurs |

Likviditet er en indikator, og vi kjenner ikke ordrebok eller faktisk gjennomførbar pris. Ved positivt momentum og ordinært kjøpssignal kreves minst 70 poeng og 20 poengs forsprang. Etter to sammenhengende børsdager med absolutt dagsendring på høyst 0,5 % hver senkes kravet til 15 poeng. Vi bruker kun dokumenterte kveldsobservasjoner på dager uten handel i posten.

Forskjellen i observert dagsutvikling på reinvestert beløp må overstige begge kurtasjer pluss 0,5 prosentpoeng. Det er et kostnadsfilter og gir ingen prognose. Maksimalt ett bytte per børsdag. Neste kontroll må bekrefte paret med nye handler 15–35 minutter gamle etter ordretidspunktet. Kjøpsobservasjonen må være samtidig med eller høyst fem minutter etter salgsobservasjonen. Bare netto salgsproveny opp til 4 000 kr brukes. Bytteordren avbrytes ved bortfalt signal, ved avsluttet handel eller etter en time. Ordinære beskyttelsesordrer har prioritet og kan justeres.

Rapportene summerer forskjellen i kroner mellom ny post med restkontanter og uendret gammel post ved siste observerte handler på byttedagen. Ved tidlig salg brukes netto salgsproveny. Manglende senere kurser gir ingen måling. Dette er en kortsiktig sammenligning uten modellering av alternativ stop-loss, markedspåvirkning eller langsiktig rentes rente.

## Risikokontroll og etterprøving

Se [tapsanalyse, regler, kilder og tester](RISIKO.md) for oppgraderingen 16. desember 2026.
