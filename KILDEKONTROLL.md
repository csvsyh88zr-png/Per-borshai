# Selskapsmeldinger i PR #20

## Faktisk dekning 16. desember 2026

[Integrasjonstesten kl. 18.20 norsk tid](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49857860542) ga én ordinær selskapsmelding for **ett av 280 observerte papirer** siste sju døgn, altså 0,36 %. 279 hadde ingen meldinger i utvalget. Registerkontroll av 134 papirer og makronyheter rapporteres separat. Seks vellykkede kildekontroller inkluderer fire makrokilder og én registerkilde. SEC var fortsatt utilgjengelig. En kilde som svarer uten ferske meldinger gir ingen nyhetsdekning.

I appen viser «Nyhetsdekning og forsinkelse per selskap» antall mottatte meldinger, publiseringstid, første kontroll med treff, forsinkelse for siste melding og kildefeil. Søk på ticker, navn, ISIN eller marked. Tiden måles til starten av kontrollen, med noen sekunders usikkerhet for selve nettverkskallet. Ved ny innlesing av samme melding beholdes første kontroll. Hvis en kilde svikter senere, vises feilen sammen med eventuelle allerede mottatte meldinger i perioden.

## Hva ble undersøkt?

[Kildekartet](kildekart.csv) viser alle 280 ISIN-er. [Det tidligere uttrekket](dekning.csv) er historisk grunnlag fra før denne gjennomgangen. Lenker er kandidater, og kan være utdaterte eller peke til en underseksjon. En nettstatus på OK betyr svar på en nettside. Det bekrefter verken eierskap, utstederkobling eller bruksrett. Ingen domeneantakelse brukes som handelssignal.

- [Alle 84 registrerte adresser](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49855461273) ble kontrollert enkeltvis. Første runde ga 69 svar, åtte HTTP 403, én 404, én 429, fire nettverksfeil og én robots-avvisning. Alternative selskapsdomener ga tre nye treff. Blant de 84 har kartet 58 med mulige IR-lenker, 64 med nyhets- eller presselenker og 22 med RSS-kandidater.
- [109 andre domenekandidater og ISIN-søk i Wikidata](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49855637137), [ni Wikidata-kandidater og strømtester](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49856034983) og [oppfølging av banker og selskapsdomener](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49857390076) ga totalt 218 individuelt undersøkte ISIN-er. 189 fikk en side som svarte. To andre aksjeklasser henviser til samme utsteder. 60 ISIN-er står uten nettsted. Wikidata-koblingene er foreløpige og brukes ikke til handel.
- 40 utstederstrømmer ble kontrollert for format og metadata. 38 kunne leses, hvorav åtte var tomme. To hadde XML- eller tilgangsfeil. Tittel og dato i en strøm er ingen bekreftelse på at den dekker alle børsmeldinger. En utviklerside hos Pexip og WordPress oEmbed-lenker ga ingen bekreftet fri nyhets-API. Ingen uannonserte API-er ble prøvd.
- Kartleggingen var en engangskontroll av offentlige lenker, RSS-metadata og tilgjengelige vilkår. Den er ikke en løpende nettsideskraper. Skriptene kan leses via de lenkede kontrollenes Git-versjoner. Ingen omgåelse av betalingsmurer, sperrer eller autentisering.

## Tillatelser og avgrensning

[poLight beskriver automatisk RSS-abonnement](https://www.polight.com/investors/contact/rss-2/) og lenker selv til [strømmen for pressemeldinger](https://www.polight.com/rss/pressrelease.aspx). [Lenkekontrollen](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49856505227) viste at denne peker til https://mfn.se/all/a/polight.rss. Vi tolker invitasjonen til RSS-abonnement som adgang til å motta og sortere disse varslene lokalt. Det foreligger ingen særskilt avtale om generell MFN-analyse. Bare varselets overskrift klassifiseres i minnet. Publisert visning bruker egen kategori, fakta, tidsstempel og lenke. Artikkeltekst og original overskrift lagres ikke av denne adapteren. Ingen andre MFN-utstedere aktiveres på dette grunnlaget.

Koblingen krever PLT, NO0012535832, forventet kanal, HTTPS-vert, utstederspesifikk lenkesti, navn i overskriften og gyldig tidssone. MFN-identifikatoren brukes til å fjerne duplikater. Prioriterte kontrakter, resultatvarsler, oppkjøp og innsidemeldinger vises først i 48 timer. Ukjent retning for en innsidehandel eller et oppkjøp gir ingen automatisk positiv vekt.

[Distributørkontroller](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49855982375) og [kontroll av lenker og rettigheter](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49856337844) ga følgende begrensninger.

| Kilde | Beslutning |
|---|---|
| GlobeNewswire | NewsRoom svarte. Generell RSS ga tidligere 403. Ingen bekreftet åpen utstederkanal med rett til automatisk analyse. |
| Cision | Newsroom nevner personlige RSS-abonnementer. Feed-verten ga nettverksfeil. Ingen godkjent selskapsstrøm fra den redaksjonelle siden. |
| MFN | Bare poLights egen abonnementslenke. Generelt uttrekk og andre selskapsstrømmer forblir av. |
| NTB Kommunikasjon | RSS for børsmeldinger og pressemeldinger svarte med 25 elementer hver. Siste børsmelding i testen var fra 26. november. Automatisk analyse og viderebruk er ikke avklart. |
| Andre IR-kilder | Blant annet Northern Ocean, Soiltech og Gentian hadde ferske RSS-elementer. Automatisk analyse var ikke tilstrekkelig avklart. Gentian advarer mot uautorisert bruk. [TGS og Capital Tankers](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49857627068) har begrensninger på bruk og kopiering. |
| NewsWeb | Fortsatt sperret, også i separat testjobb. |

## Reell melding og isolert beslutningstest

[poLights melding om en NRE-rammeavtale](https://mfn.se/a/polight/polight-asa-signs-nre-framework-agreement-worth-approximately-nok-9-3-million-to-support-development-of-twedge-r) ble publisert 15. desember kl. 08.23 norsk tid. Motoren identifiserte kontrakt og ca. 9,3 millioner kroner. En rammeavtale garanterer ikke slike inntekter. [Første isolerte kontroll](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49856882567) fant den 16. desember kl. 18.16. Ved ny test fra samme uendrede grunnlag kl. 18.20 var alderen 2 037,8 minutter. Dette er alderen på et historisk treff ved oppstart, ikke et målt gjennomsnitt for fremtidig levering.

Ved siste kontroll var vekten +1,356 for PLT og 0 for EQNR. Med identiske syntetiske kurser og 0,75 % dagsoppgang i en isolert fremtidig handelsøkt skiftet vurderingen fra «Avvent» til «Kjøpssignal». Kjøpsgrensen gikk fra 1,00 til 0,25 %. Begge testene brukte samme volum, trend og kostnadsregler. Den faktiske kveldsporteføljen fikk ingen handler. Testen sier ingenting om faktisk gjennomføringspris eller meravkastning.

## Kostnadsfrie modeller

[Modellkortene ble kontrollert direkte](https://github.com/csvsyh88zr-png/Per-borshai/actions/runs/49856337844). Ingen vekter ble lastet ned og ingen meldinger sendt til noen modell.

| Modell | Lisens oppgitt i kortet | Vurdering |
|---|---|---|
| [ProsusAI/finbert](https://huggingface.co/ProsusAI/finbert) | CC BY-NC-SA 4.0 | 109 millioner parametere. Kandidat for engelsk finanssentiment ved forenlig ikke-kommersiell bruk. |
| [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) | Apache 2.0 | 494 millioner parametere. Første kandidat for en lokal test av strukturert hendelsesklassifisering. Norsk presisjon må måles. |
| [NbAiLab/nb-bert-base](https://huggingface.co/NbAiLab/nb-bert-base) | CC BY 4.0 | 179 millioner parametere. Norsk maskert språkmodell som trenger en klassifikator og validerte eksempler. |

Ingen KI-tjeneste eller betalt løsning er aktivert. Før eventuell bruk bør en lokal modell testes parallelt på tidligere usette norske og engelske meldinger med særlig vekt på feilkobling av selskaper, negasjoner, feil retning og kjøretid.

## Reproduksjon

Kjør `python -m unittest`, `python historisk_kontroll.py`, `node --check app.js`, `node --check rapport.js` og `python oppdateringstest.py`. Med lokal HTTP-server på port 8061 kjøres `python mobiltest.py ../work/mobile`. `python kildetest.py` bruker nettverk og et isolert minnebilde. Senere resultater kan endres når meldinger passerer sjudagersgrensen. Kildekontrollen oppretter ingen ordre hos megler og skriver ikke til porteføljen.
