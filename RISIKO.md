# Risikoanalyse 16. desember 2026

## Avstemming kl. 16.41 norsk tid

Grunnlaget er Git-versjonene fra da3e81c til 7528953, inkludert handler, beholdninger, ordre, signaler og vurderingstellere. Kontrollen kl. 16.41 brukte forsinkede handler rundt kl. 16.25–16.26. Fra 20 106,52 kr ved forrige slutt til 19 363,55 kr inkludert 120,33 kr kontant ble endringen −742,97 kr (−3,6952 %). Startkapitalen er fortsatt 20 000 kr.

| Aksje | Antall | Forrige slutt eller kjøp → salg eller siste kurs | Dagsbidrag før kurtasje |
|---|---:|---:|---:|
| NOM | 14 182 | 0,285 → 0,2625 | −319,09 |
| HPUR | 1 714 | 2,23 → 2,11 | −205,68 |
| EQVA | 2 106 | 1,885 → 1,825 | −126,36 |
| NRC | 425 | 9,65 → 9,41 | −102,00 |
| MEDI | 11 | 344 → 341 | −33,00 |
| PHO | 88 | 45,35 → 46,15 | +70,40 |
| TRMED | 1 268 | 3,20 → 3,27 | +88,76 |
| Fire kurtasjer | | 4 × 29 | −116,00 |
| **Sum** | | | **−742,97** |

Beløpene følger avrunding av hver posisjonsverdi. Dagens bidrag for MEDI og TRMED regnes fra forrige slutt, ikke historisk inngang.

* Kl. 10.50 solgte modellen MEDI og kjøpte HPUR etter 4,69 % oppgang. HPUR-kursen var fra 10.22, før MEDI-kursen kl. 10.33. Dette var samme simuleringsrunde. Den nye kontrollen avviser kjøpskurser fra før siste salg i runden. Kl. 15.22 ble TRMED solgt og EQVA kjøpt etter 4,14 % oppgang. Kontantene falt til henholdsvis 1,78 og 120,33 kr. Begge opprinnelige ordrestørrelsene bryter reservekravet. Kjøpene tapte samlet 390,04 kr inkludert kjøpskurtasje.
* HPUR fikk stoppordre 12.30. Kursene 2,21, 2,16, 2,19 og 2,15 oversteg limit 2,1408, men var over 35 minutter gamle da de ble lest. Kl. 16.41 var kursen 2,11. NOM nådde 0,31 og utløste gevinstsikring 16.17 ved 0,2805, under limit 0,2945. Begge ordrene sto åpne. NRC ventet også på salg. EQVA var under stopp ved siste kontroll etter stengetid.
* Porteføljen nådde 20 623,06 kl. 11.48 og falt 1 259,51 derfra. Kl. 16.17 var dagstapet 297,78 kr. Første registrerte brudd på 2 % kom etter stengetid kl. 16.41. Kjøpsstoppen alene ville derfor ikke ha hindret dagens kjøp.
* Ingen selskapsmelding i siste logg forklarer kursfallene. NewsWeb var deaktivert og begge SEC-kildene meldte feil. Den svake negative markedsvekten fra Norges Bank bidro til NRC-ordren. Det finnes ikke belegg for å tilskrive tapene en bestemt restrukturering eller annen oversett melding.

## Regler og begrensninger

Kjøp og bytter krever minst 20 % kontanter og maks 20 % i den nye posisjonen inkludert sikkerhetsmargin for kurtasje. Eksisterende overvekt etter kursbevegelse tvangsselges ikke. Ukjent dagstart eller gammel verdsetting sperrer kjøp. Tap på minst 2 % låser kjøp ut dagen, også etter innhenting. Beskyttelsessalg kan fortsatt skje.

Kandidater må ha minst 65 poeng, 10 handler, 100 000 kr omsatt og høyst 6 % spenn. Modellen krever positivt moment, kurs minst lik volumvektet snitt og bekreftelse fra en tidligere kontroll minst fem minutter tilbake. Hopp over 2,5 % siden bekreftelsen avvises. Nettoanslaget viderefører periodemomentum med tak 4 %, trekker fra to kurtasjer og ved bytte også salgskurtasje på gammel posisjon. Spread anslås som den største av 0,30 %, relativt kursspenn delt på kvadratroten av antall handler og et omsetningstillegg på inntil 0,50 %. Dette er en usikker modell uten observerte bud og tilbud. Signaler lagrer estimatet når det beregnes.

Bare dokumenterte handler med tilstrekkelig enkeltvolum brukes som simulerte utførelser. Ny salgsgrense og limit er beskrevet i README. En limitendring kan aldri fylles av samme observasjon. Ingen ordrebok, køplass, delutførelse eller garantert pris. Gjennomførte kjøp bruker fortsatt den forsinkede observasjonen ved kontroll. Historiske handler skrives aldri om.

Norges Bank og utstedernes SEC 6-K med vedlegg for EQNR og FRO videreføres. NewsWeb krever fortsatt særskilt bruksrett. GitHub-variabelen APPROVED_IR_RSS kan inneholde et JSON-objekt med ISIN som nøkkel og godkjent gratis HTTPS-adresse til selskapets RSS som verdi. Ingen nye nettadresser aktiveres uten avklart rett. Tom variabel gir ingen direkte RSS-dekning. Kun entydig identitet og lenker på samme vert brukes. Feil i konfigurerte strømmer sperrer berørte kjøp. Fravær av en strøm gir ikke full nyhetsdekning. Fareord på norsk og engelsk sperrer kjøp uavhengig av sentiment i inntil syv dager. Tekstsøk kan gi falske treff og overse hendelser.

Kveldsrapporten undersøker tapskjøp, åpne ordre og salg med over 35 minutters ventetid, negative meldinger publisert før kjøpskontrollen utenfor beslutningsgrunnlaget og avviste kandidater med over 2,5 % senere oppgang før kostnader. Analysen er begrenset til lagrede observasjoner og innleste meldinger.

## Verifikasjon

Kjør `python -m unittest`, `node --check rapport.js` og med full Git-historikk `python historisk_kontroll.py`. 72 tester besto. Chromium viste den nye seksjonen uten horisontal overflyt ved 320, 375 og 430 piksler. PDF og JPEG ble generert lokalt med en testkopi av kveldsrapporten fra 15. desember og analyse fra den 16. Overskriften ble bekreftet i PDF.

| Dato | Ferske posisjonsobservasjoner | Gammel stopp nådd | Ny stopp nådd |
|---|---:|---:|---:|
| 14.12 | 13 | 0 | 0 |
| 15.12 | 22 | 0 | 0 |
| 16.12 | 40 | 8 | 14 |

Kontrollen avstemmer historiske verdier og vurderer grensene på samme observerte beholdning. Flere treff kan gjelde samme ordre. Gamle uttrekk mangler siste enkeltvolum og komplett ordrebok. Det finnes derfor ikke grunnlag for å beregne alternativ avkastning. Ingen automatisk parameterendring er aktivert. Tre dager er utilstrekkelig for kalibrering. Før eventuell automatisering må faste kandidater testes kronologisk med separat urørt testperiode, kostnader, flere markedsregimer og sammenligning av nettoresultat og største fall. Den 16. er en kjent regresjonstest og kan ikke brukes som uavhengig validering.
