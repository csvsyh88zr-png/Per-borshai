# Haiens nyhetsradar

**Oppdatert 16. desember kl. 18.20.** [Kildekontroll og test av poLight via MFN](KILDEKONTROLL.md) og [kildekart per ISIN](kildekart.csv) erstatter de tidligere deknings- og tilgangstallene nedenfor. Ett av 280 papirer hadde ordinær nyhetsdekning i testen. Registervarsler inngår aldri i dette tallet.

## Historisk kontroll før utstederintegrasjonen kl. 18.01

[Isolert kveldskjøring kl. 18.01](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49853554280) med den lagrede porteføljen i minnet ga ti hendelser, ett NOK-regnskap, fem fungerende kildekontroller av sju og null handler. [Kildeloggen](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49852405389) viste to hendelser hver fra Norges Bank, SSB, ECB, Federal Reserve og Enhetsregisteret. Ingen løpende pressemeldingsstrøm for enkeltselskaper fungerte. Registervarsler er en smal form for dekning. Kontrollstrategien og radaren startet likt. Ingen meravkastning er påvist.

### Kartlegging

[Se alle 280 rader med ISIN, navn, ticker, kildehull og registrert nettsted](dekning.csv). Registeret bygger på [DNB Carnegie](https://www.dnb.no/en/markets/shares/si-systematic-internaliser) og de tre markedsplassene i [Euronexts forsinkede EQUITIES/OSL-fil](https://marketdata.euronext.com/data-reporting-service/trades-file) for forrige handelsdag. Se [identitetskontrollen](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49851458919) og Euronexts ansvarsfraskrivelse på forsiden. DNB ga 214 identiteter. Handelsfilen ga ytterligere 66 ISIN-er uten verifisert navn.

| Markedsplass | Observerte papirer | Registervarsler | Uten aktiv kilde |
|---|---:|---:|---:|
| Oslo Børs · XOSL | 194 | 123 | 71 |
| Euronext Expand · XOAS | 9 | 5 | 4 |
| Euronext Growth Oslo · MERK | 77 | 6 | 71 |
| Totalt | 280 | 134 | 146 |

Dette er et datert utvalg. Selskaper uten handler kan mangle, flere aksjeklasser kan forekomme og en ISIN er ingen garanti for en unik utsteder. En fullstendig liste over alle noteringer krever et egnet lisensiert instrumentregister. Euronext Live ble ikke brukt til masseuttrekk. Universet i univers.json og koblingene i utstedere.json er låst til denne kontrollen. Den daglige innhentingen oppdaterer status og kontrollerer navn og organisasjonsnummer. Nye identiteter må verifiseres før de legges inn. Kun XOSL kan handles i simulatoren. Andre markeder brukes til å observere kursreaksjon.

[Brønnøysundregistrene](https://data.brreg.no/enhetsregisteret/api/docs/index.html) ga 209 ASA-er. Vi koblet bare norske ISIN-er med entydig navnetreff etter fjerning av avsluttende ASA. Det er en navnekobling, ikke offisiell ISIN-verifikasjon fra registeret. 84 rader inneholder registrert nettsted. En slik adresse dokumenterer verken RSS-støtte eller rett til automatisk gjenbruk. Se [test av register og lisens](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49852018851).

### Tilgang og rettigheter

Den lokale nettverksporten svarte 403 før kontakt med kildene. Tabellen bygger på prosjektets [reelle GitHub Actions-test](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49851275134), [formatkontroll](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49851612806) og lenkene over. HTTP 200 og robots.txt alene gir ingen gjenbruksrett.

| Kilde | Resultat og driftsvalg |
|---|---|
| [Norges Bank](https://www.norges-bank.no/RSS/Pressemeldinger---Norges-Bank/) | RSS 200, fem elementer. Videreført med [kreditering](https://www.norges-bank.no/Opphavsrett/). |
| [SSB](https://www.ssb.no/rss) | RSS 200, 23 elementer. Filtrert makroinnhold og egne analyser under [SSBs lisens](https://www.ssb.no/diverse/lisens), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). |
| [ECB](https://www.ecb.europa.eu/rss/press.html) | RSS 200, 15 elementer. Kun pressemeldinger med uendret tittel, kilde og lenke. Ingen forfatterpublikasjoner. [Vilkår](https://www.ecb.europa.eu/services/disclaimer/html/index.en.html). |
| [Federal Reserve Board](https://www.federalreserve.gov/feeds/press_all.xml) | RSS 200, 20 elementer. Kun styrets pengepolitiske meldinger med kreditering. Ingen logo eller tredjepartsmateriale. [Vilkår](https://www.federalreserve.gov/disclaimer.htm). |
| [Brønnøysundregistrene](https://www.brreg.no/bruke-data-fra-bronnoysundregistrene/apne-data/) | Åpne data under [NLOD](https://data.norge.no/nlod/no/2.0). Daglig ASA-kontroll for konkurs og avvikling. Registreringstid er første observasjon. [Regnskapsprøve](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49853028117) med EQVA i NOK og Equinor i USD. |
| SEC EDGAR | Begge opprinnelige 6-K-endepunkter ga 403 isolert. I drift får første 403 seks timers pause for samme vert, dermed kan FRO vises som satt på vent. Ingen alternativ tilgang forsøkes. |
| GlobeNewswire | /RssFeed ga 403, antatt vilkårsside 404. Verken norsk eller internasjonal distribusjon aktivert. |
| Cision og MFN | Forsidene svarte 200. [Cisions juridiske side](https://www.cision.com/legal/) og [MFN](https://mfn.se/terms) ga ikke bekreftet rett til denne gjenbruken. Begge er av. |
| Utstederes IR-sider | [Equinors vilkår](https://www.equinor.com/about-us/terms-and-conditions) tillater begrensede utdrag for lenking. Automatisk analyse og republisering er ikke avklart. Ingen generell høsting av nettstedene. |
| E24, Finansavisen, DN og Reuters | Kun offentlige robots.txt svarte 200 i teknisk test. Ingen verifisert rett til automatisk gjenbruk. Ingen artikler hentet. |
| NewsWeb | Ingen forespørsel. Driftskoblingen er fjernet og separat testjobb deaktivert. Gammel miljøvariabel aktiverer ingenting. |

APPROVED_IR_RSS er en valgfri GitHub-variabel med et JSON-objekt fra ISIN til én HTTPS-adresse eller en liste med adresser. Kun gratis utstederspesifikke RSS- eller Atom-feeder med dokumentert rett til automatisk lesing, analyse og visning av tittel og lenke skal legges inn. Adapteren gjenkjenner også MFN, GlobeNewswire og Cision. Ingen delte markedsstrømmer, tilgangsnøkler eller betalingskilder. Ulike utstedere kan ikke dele strøm. Lenker må ha samme vert som strømmen. Kildene bruker eksisterende handelsplan. Minst ett sekund mellom kall til samme vert per innhenting, 100 sekunders budsjett før nye kall stanses og vedvarende pause ved HTTP-feil med respekt for Retry-After. Ved strengere kildekrav må adapteren tilpasses før aktivering. Tidsforsinkelse måles fra publisering til første registrerte kontroll. Eldre artikler ved første oppstart påvirker gjennomsnittet.

## Analyse og handel

Regler vurderer kontrakter, ordre, rapporter, resultatvarsler, primærinnsidere, oppkjøp, fusjoner, studier, godkjenninger, aksjonærutbetalinger, kapitalbehov, krisefare og internasjonale makrotema. Et tema uten entydig retning gir null handelsvekt. Eksponering mot land, valuta og råvarer krever selskapsdata før retning kan tilordnes. Ingen automatisk antakelse om at et oppkjøp eller en rentebeslutning er positiv for alle. Ordtreff kan feiltolke kontekst, særlig i lange dokumenter.

Betydning er en regelverdi fra 0 til 100. Retning, risikonivå, usikkerhet og kildetillit er modellanslag. Nyhetsvekten kombinerer styrke, kildetillit, betydning og lineær nedvekting over sju døgn. Makro får faktor 0,4. Positive signaler med minst 2 % medgående kursutslag i et vindu rundt publisering får en firedel av vekten. Samtidig kursbevegelse dokumenterer ingen årsak. Identisk URL og normalisert tittel per utsteder og UTC-dato slås sammen. Oversettelser eller omskrivinger kan fortsatt slippe gjennom. SEC-dokumenter med generisk tittel skilles på lenke.

Ett regnskap per kontroll, først for beholdninger, med 30 dagers intervall per vellykket oppslag. Kun NOK-årsregnskap med samsvarende organisasjonsnummer og kjent kontrolltid før meldingen brukes. Ett eksplisitt NOK-kontraktsbeløp kan sammenholdes med inntekter, positivt driftsresultat og eiendeler. Regnskapsstørrelser angir skala, ikke forventet fortjeneste. Markedsverdi inngår bare når verifisert i verifiserte_tall. Ingen automatisk markedsverdikilde er aktiv. Ingen omregning fra USD.

Reglene fra risikogrensen i PR #19 gjelder fortsatt. Pris, likviditet, volum, bekreftet trend, reserve, gebyrer og spread må bestå egne kontroller. En registerstopp hindrer nye kjøp også etter at selve meldingen er eldre enn sju dager. Manglende data kan forsinke både handel og evaluering.

### Måling fremover

Kontrollstrategien kopierer porteføljen ved første kjøring og viderefører tidligere nyhetsvekting fra Norges Bank, SEC og eventuelle tidligere godkjente IR-kilder. Begge bruker samme forsinkede handelsfil og egne posisjoner, ordrer og kostnader. Sammenligningen viser endring i verdi med faktiske simulerte kurtasjer og fratrekk av estimert halv spread på hvert nytt kjøp og salg. Spreadfratrekket er kun i evalueringen. Daglig differanse lagres i radarhistorikk. Felles kildefeil, endrede strømmer og markedsrisiko gjør dette til en prospektiv sammenligning, ikke et kontrollert bevis på årsak.

radarlogg låser første retningssignal per selskapshendelse. Første ferske handel etter signalet senest neste børsdag er basis. Første tilgjengelige handel fra målet til 30 minutter etterpå måles ved én klokktime og samme lokaltid etter 1, 5 og 20 børsdager. Ingen utfylling hvis markedet er stengt eller observasjonen mangler. Rapporterte kursreaksjoner er før kostnader og uten utbyttejustering. Signalene kan overlappe. Ingen automatisk parameteroptimalisering.

### KI og tester

Lokal kvantisert språkmodell via llama.cpp er teknisk mulig uten API-abonnement. Ingen modell, llama.cpp, Ollama, Transformers eller Torch ble funnet i arbeidsmiljøet. Modellisens, minne, nedlastingstid i kortlivede Actions-jobber og nøyaktighet på norske finansmeldinger må vurderes før eventuell bruk. Ingen ekstern KI-tjeneste mottar data. En eventuell kandidat bør først testes uten handel mot et separat sett historiske meldinger.

Kjør python -m unittest, python historisk_kontroll.py, node --check app.js og node --check rapport.js. Kjør python kildetest.py separat med nettverk for en lesetest. Den lagrer ingen portefølje. 90 enhetstester besto etter oppdateringen. Chromium viste eksisterende rapporter og forside ved 320, 375, 390 og 430 piksler. Et separat forsøk med alle radardetaljer åpne og syntetiske meldinger viste tre farger og ingen horisontal overflyt i de fire breddene eller ved 1024 piksler.
