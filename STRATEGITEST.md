# Strategitest, ordreoppfølging og nyhetskilder

## Beslutning 16. desember 2026

**Behold den gjeldende strategien.** Kandidaten tapte 232,69 kr mindre i to dager, men brukte 290 kr mer i kurtasje. Den dynamiske reserven valgte 20 % ved alle 60 handelskontrollene. Dette utvalget dokumenterer ingen fordel ved å redusere reserven. De ordinære reglene for kontantreserve, posisjonsgrenser, kjøpsstopp og gevinstsikring er videreført. Det finnes ingen automatisk parameterendring.

### Historisk sammenligning

Start ved børsslutt 14. desember, 20 080,20 kr i den lagrede simuleringen. Resultater for 15. og 16. desember. Alle kronebeløp er i NOK. Prosentene er avrundet.

| Variant | Netto | Avkastning | Lønnsomme salg | Handler | Kurtasje | Anslått spreadkostnad | Største fall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gjeldende | −424,53 | −2,11 % | 0/4 (0 %) | 7 | 203 | 61,32 | 3,31 % |
| Dynamisk kandidat | −191,84 | −0,96 % | 4/9 (44,4 %) | 17 | 493 | 140,94 | 2,90 % |
| Kandidat med 10 % | −328,68 | −1,64 % | 4/10 (40 %) | 19 | 551 | 155,18 | 3,57 % |
| Kandidat med 15 % | −191,84 | −0,96 % | 4/9 (44,4 %) | 17 | 493 | 140,94 | 2,90 % |
| Kandidat med 20 % | −191,84 | −0,96 % | 4/9 (44,4 %) | 17 | 493 | 140,94 | 2,90 % |

[Endelig gjenspilling](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49909810546) og [uavhengig ny kjøring av samme regler](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49908941449) ga identiske resultater. Appen viser [tallgrunnlaget](strategitest.js) under «Historisk strategitest».

- Fem separate kopier av Git-versjon `48bbaf5` fikk de samme 115 687 og 109 487 observerte XOSL-handlene i NOK fra [Euronext MiFID II](https://marketdata.euronext.com/data-reporting-service/trades-file). En handel måtte både være gjennomført og publisert minst 15 minutter før kontrollen. Kontroller fra 09.19 hvert kvarter til 16.19, en siste kl. 16.29 og sluttverdsetting kl. 17.30. Etter stengetid tillates ingen utførelse.
- Første dag bruker forrige kveldsrapport som referanse. Deretter brukes siste observerte handel fra foregående handelsdag. Bare nyheter som var lagret ved start er inkludert, med fallende vekt. Arkivet mangler en komplett tidsserie over senere publiseringer, hentedatoer, kildefeil og ordrebok. Resultatet måler handelsregler på samme grunnlag. Det isolerer ikke meravkastning av nye nyheter og er ingen rekonstruksjon av de faktiske kontrolltidene.
- Kostnad per handel er minst 29 kr eller 0,15 % og halv anslått spread. Spreaden estimeres fra prisintervall, antall handler og omsetning, med gulv på 0,3 % for hel spread. Spread trekkes i resultatmålingen, uten bokføring på kontoen. Treffsikkerhet måles for avsluttede posisjoner etter påløpte kostnader i perioden. Åpningsbeholdninger måles fra startverdien. Største fall måles fra høyeste verdi til senere bunn ved kontrollene.
- For OSEBX GR mangler verifiserte sluttverdier for 14. og 16. desember. Ingen erstatningsindeks eller estimat er brukt. Appen beregner 100 × (slutt/start − 1) og viser differanse i prosentpoeng for hver variant når begge datoene finnes i [tilkoblet eller manuelt kontrollert serie](README.md#osebx). Manuelle verdier merkes. Ingen automatisk indekslisens er aktivert.
- To dager med kjente tap er et skjevt utvalg. Det ble ikke søkt etter optimale parametere. Før et eventuelt skifte bør låste regler evalueres på nye, adskilte perioder med både stigende og fallende marked, perioder med lav likviditet, kostnadsfølsomhet og sammenlignbar indeks. En forbedring som bare skyldes enkeltposisjoner bør ikke utløse et skifte.

`python3 tilbakeblikk.py --folder /sti/til/egne-filer --verify` krever full Git-historikk og de tillatte originalfilene `2026-12-15.zip` og `2026-12-16.zip` med Trades_Equities.csv. Kontrollen sammenligner SHA-256 av normaliserte tidsordnede observasjoner og alle strategimål. Selve ZIP-pakkene kan ha ulike kontrollsummer. Rådata distribueres ikke. Uten mappe brukes rullerende dagsfiler bare dersom de faktisk dekker disse datoene. Etter at vinduet flytter seg, må man ha arkiverte filer for å gjenta forsøket.

## Hvorfor lå salgene fortsatt åpne?

[Kontrollpunktet kl. 16.41](https://github.com/csvsyh88zr-png/Per-borshai/commit/7528953) viste −742,97 kr mot forrige kveld. [Tapsanalysen](RISIKO.md) og `python3 historisk_kontroll.py` knytter blant annet −234,68 kr til HPUR og −155,36 kr til EQVA. Dette er deler av dagstapet. Gjenspillingen ovenfor starter tidligere og bruker andre kontrolltidspunkter.

| Ordre | Antall | Opprettet | Limit | Senere handler | På eller over limit | Også nok volum i én handel |
|---|---:|---:|---:|---:|---:|---:|
| NRC | 425 | 16.17 | 9,291 | 15 | 15 | 2 |
| NOM | 14 182 | 16.17 | 0,2945 | 5 | 0 | 0 |
| HPUR | 1 714 | 12.30 | 2,1408 | 11 | 10 | 1 |

NRC og NOM fikk ordre kl. 16.17.06. En ny handel etter ordren kunne tidligst være synlig etter kl. 16.32, etter ordinær stengetid 16.30. Neste lagrede kontroll var 16.41. NOM nådde heller ikke limiten. For HPUR var det lange opphold mellom kontrollene og få store handler. Kun én enkeltobservasjon oppfylte begge pris- og volumkravene. Det dokumenterer ingen tilgjengelig kjøper ved en gyldig kontroll. Ingen salg er etterført.

Appen viser årsaken til venting etter neste kontroll, blant annet for gammel observasjon, for lite volum eller behov for en ny handel etter limitendring. Ordinær simulering krever fortsatt en nyere gyldig handel. Kandidaten prøver første tilstrekkelige enkeltobservasjon i kontrollvinduet etter opprettelse eller siste justering, med alder 15–35 minutter. Verken toppkurs, stoppris eller limit er i seg selv en utførelsespris. Faktisk køplass, kjøpsdybde og prisglidning er ukjent.

I kandidaten strammes stop-loss og glidende sikring ut fra observert svingning og spread. Ordinær beskyttelse er gulv. Ved bytte må utgående aksje være svak med fallende moment eller ha beveget seg høyst 0,5 % begge foregående børsdager. Ny kandidat må ha klart bedre rangering, tilstrekkelig volum og forventet fordel etter kostnader. To nye, tidsmessig sammenfallende bekreftelser kreves før et bytte. Høy risiko, lav markedsbredde eller manglende muligheter gir 20 % reserve. Lavere reserve krever kvalifiserte kjøpsmuligheter. 10 % krever minst tre og medianoppgang på minst 0,5 %.

## Kilder og faktisk dekning

[Isolert kjøring 16. desember kl. 22.26 norsk tid](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49908941449) ga 14 meldinger totalt, inkludert makro og register. **2 av 280 observerte papirer hadde selskapsmeldinger** (0,71 %). Begge var på Oslo Børs (2/194). Expand (0/9) og Growth Oslo (0/77) hadde ingen bekreftede treff. [Full liste med 278 uten treff](dekning-2026-12-16.csv). Universet er det identifiserte utvalget, ingen garanti for komplett børsdekning. 14 av 16 kildekontroller svarte. De omfatter også tomme søk, makro og register. Brønnøysundregistrenes 134 registerkontroller inngår ikke i meldingsdekningen.

| Kanal | Kontroll og bruksgrunnlag |
|---|---|
| [EU · TED](https://docs.ted.europa.eu/api/latest/search.html) | Åpent API for analyse og gjenbruk. Fem tildelingsmeldinger med både organisasjonsnummer og juridisk navn for Protector. [869078-2026](https://ted.europa.eu/en/notice/-/detail/869078-2026) oppga 49 177 615 DKK. Ingen omregning eller inntektsprognose. Det vises ikke samlet beløp ved flere mottakere eller summer. Bare dato er kjent. |
| [Find a Tender](https://www.find-tender.service.gov.uk/Developer/Documentation) | Britiske kunngjøringer, [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Aktiv tildeling, leverandør-ID og samsvarende juridisk navn kreves. [Test av faktiske svar](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49908517030). Ingen sikre treff for aksjene i sluttkontrollen. |
| [Regjeringen](https://www.regjeringen.no/no/om-nettstedet/hjelp/rss/id476715/) og [GOV.UK](https://www.gov.uk/help/terms-conditions) | Offisiell RSS for abonnement og britisk Atom under OGL. Matching av overskrift i minnet, kun egen kategori og lenke lagres. Flere selskaper i samme overskrift eller uklart tema gir ingen tilordning. Oppdateringstid gir ingen antatt publiseringsforsinkelse. Begge svarte, ingen relevante treff. |
| [openFDA](https://open.fda.gov/terms/) | Åpne data fra FDA, CC0. Fire spørringer om 510(k) og tilbakekallinger innen utstyr, mat og legemidler. Alle svarte, ingen bekreftede treff. Kun eksplisitt svar om manglende treff regnes som tomt søk ved HTTP 404. |
| [poLight](https://www.polight.com/investors/contact/rss-2/) | Én [rammeavtale via MFN](https://mfn.se/a/polight/polight-asa-signs-nre-framework-agreement-worth-approximately-nok-9-3-million-to-support-development-of-twedge-r) publisert 15. desember kl. 08.23. 9,3 mill. NOK er omtalt beløp. Avstand til første kontroll i denne testen var 2 283,7 minutter. Det er alderen ved oppstart. Med samme syntetiske PLT-kurser og 0,75 % oppgang endret eksisterende nyhetsregel «Avvent» til «Kjøpssignal». EQNR fikk null vekt fra meldingen. |
| Andre kanaler | [IR-kartlegging](KILDEKONTROLL.md), [ny kontroll av AutoStore, Northern Ocean, Frontline, Soiltech, Envipco og Yara](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49907308304) og [Yaras vilkår](https://www.yara.com/link/3a6d30e74fe24a49ae10dbb5fb22f35c.aspx). Ingen ytterligere klar automatisk analyserett. SEC svarte [403](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49862831156) og ble holdt i pause i sluttkontrollen. NewsWeb er deaktivert. Ingen generell åpning av MFN, Cision, GlobeNewswire eller betalte nyhetsmedier. |

Nye kanaler brukes til visning og måling, med null handelsvekt. Kun verifiserte sammenligningstall i samme valuta fra før meldingen brukes for økonomisk størrelse. Betydning, risiko og mulig innprising er regelbaserte anslag. Regnskapstall som mangler og kurser uten målevindu gir ingen antatt reaksjon. Tildelinger kan være rammeavtaler. Ingen automatisk tilordning fra datterselskap til morselskap.

Pressefeedene leses tidligst hvert kvarter, kontrakter hver time og FDA hver sjette time, bare når simuleringen kjører. Begrensede feedvinduer, pauser mellom børsdager, tidsbudsjett, ufullstendige svar og manglende selskapsidentifikatorer gir hull. TED omfatter norske vinnere i sju kalenderdager, maks 250 treff. Find a Tender søker to timer bakover, med grense 100. For store uttrekk rapporteres som kildefeil. Det deles ingen forespørsler for å omgå grenser. Kildestatus og faktisk antall mottatte meldinger vises separat.

## Lokale modeller

[CPU-test med 16 faste norske og engelske setninger](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49861692900) målte kategorisering ved likhet med seks faste kategorier. Kvantiserte MiniLM-L12-v2 (Apache 2.0) fikk 8/16 på 0,34 s, multilingual-e5-small (MIT) 9/16 på 0,33 s. Hver modell krevde omtrent 118 MB vekter. Tiden omfatter modellstart og kjøring, uten nedlasting. Begge tolket «No new contracts were signed» som kontrakt. Ingen av dem er aktiv i appen. Ingen portefølje eller nyhetstekst ble sendt til en ekstern modell. `modelltest.py` kan kjøres separat med pakkene i den manuelle, lesetilgangsbegrensede jobben «Isolert strategitest».

## Selskapsbegivenheter

[selskapshendelser.json](selskapshendelser.json) er tom ved levering. Ingen uverifiserte vilkår er lagt inn for historiske eller nåværende posisjoner. Bokføringen er automatisk etter manuell kildekontroll. Det finnes ingen komplett automatisk leverandør av verifiserte selskapsbegivenheter.

En redaktør kontrollerer vedtak og datoer mot utsteder og separat børs- eller myndighetsmelding før eksdato og legger inn en versjonert rad. To HTTPS-lenker i `kilder` kreves i denne rekkefølgen. Bruk registrert eller kontrollert IR-domene for utstederen, så Euronext eller SEC. Domenekontroll alene bekrefter ikke vilkårene. Nye domener må vurderes før de tillates. Ingen lenker hentes automatisk. Bruk stabil `id`, gyldig `isin`, `type`, `ex` (ÅÅÅÅ-MM-DD) og `kontrollert` (ISO-tid med tidssone). Behold tidligere rader.

- `utbytte` og `kapitalutdeling` har `nok` per aksje og `betaling`. Retten fastsettes på eksdato før handel. Fordringen inngår i verdien, uten å gi kjøpskraft før første kontroll på eller etter betalingsdagen. Den følger kontoen selv om aksjen er solgt. Kun brutto NOK støttes.
- `splitt` og `spleis` bruker positive heltall `gamle` og `nye`. Antall og kurser endres motsatt. Kursreferanser og sikringsgrunnlag korrigeres, og ordrer på gammelt grunnlag annulleres med spor i hendelsesboken. Opprinnelige handler beholdes. Målevinduer på tvers av en hendelse avbrytes.
- Forsinkede hendelser, brøkaksjer, uavklarte fusjoner og vilkår som må avstemmes sperrer papiret. Nye kjøp blokkeres når en sperret posisjon gjør verdsettingen usikker. Andre risikoreduserende salg kan fortsatt gå gjennom. Ugyldige kilder og doble rader avvises før bokføring. Udekkede hendelser kan fortsatt gi feil kursutslag.

## Kontroll

Kjør `python3 -m unittest`, `python3 historisk_kontroll.py`, `python3 oppdateringstest.py` og `python3 mobiltest.py /sti/til/testmappe` med lokal HTTP-server på 127.0.0.1 port 8061 for mobiltesten. 114 automatiske tester besto. Historikkontrollen gjenskapte dagstapet og viste at de to siste kjøpene ville brutt reservekravet. Playwright med Chromium testet berøringsvisninger på 320, 375, 390 og 430 piksler, rapporter, arkiv, nyhetsradar, kostnader, OSEBX-import, søk og oppdatering. Oppdatering og indeks ble også prøvd på 1280 piksler. Dette er nettleseremulering. Fysiske telefoner og Safari ble ikke testet.

Ingen endring i portfolio.json, de seks rapportene med PDF og bilde, startkapital, handler eller manuelle indeksfiler. Ingen meglertilgang, betalt API eller ny planlagt jobb.
