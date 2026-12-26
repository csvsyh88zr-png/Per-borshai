# Lokal analyse på Pi

Bruk en separat privat datakatalog med modus 0700 utenfor Git og webroten. Kjør med umask 077. Sett opp defusedxml i miljøet for pi_radar.py. Kjør aldri HTTP-tjeneste direkte i datakatalogen.

- pi_cycle.py tar katalogen og stien til original portefølje. Den eksisterende simulatoren leser siste versjon, unngår nye innskudd og skriver en egen datert fil. Før publisering kontrolleres historikk, kontanter og beholdning. Pekeren current byttes atomisk. Kjør fra prosjektroten i tidssonen Europe/Oslo. Timeren på Pi starter klokken 08.45, hvert kvarter i børsøkten og 17.30 med reserveforsøk. Det er starttider. Henting tar tid.
- PERHAI_TRACK_SIGNALS=1 gir en separat etterkontroll av positive signaler med publisering og oppdagelse før sluttobservasjonen. Maksimalt 4 000 kr før gebyrer per hypotetisk observasjon. Estimert halv spread på hver side og simulatorens kurtasje. Bare tilstrekkelig likvide observasjoner fra de siste ti minuttene sammenlignes med neste handelsdag og OSEBX. Dette er en indikativ måling med risiko for utvalgsskjevhet, ikke faktisk ordreutførelse. Utbytte og splitt er ikke fullt korrigert.
- pi_radar.py tar katalogen. Overskrifter, kilde, lenke og tidsstempler lagres i SQLite. Første innlasting må holdes utenfor måling av oppdagelsestid. Nordnet er markedskommentarer uten handelsvekt.
- pi_index.py leser den offisielle OSEBX GR-eksporten for NO0007035327. Brukes bare privat der datavilkår tillater det. Dagens uferdige rad utelates. Bare porteføljens datoer kobles, uten interpolering. Prosentlinjene har felles start og akse. Siste dag, uke, 30 og 365 dager tilbys ved tilstrekkelig historikk.
- pi_text.py tar katalogen. CPU-regler og valgfri HailoRT 5.1.1 med lokal Qwen2-1.5B-Instruct.hef klassifiserer overskrifter separat, 32 per kjøring. Gyldig format er ingen garanti for riktig tema. Modellutdata brukes ikke i handler. Modell, telemetri og kildedata skal aldri legges i Git.
- pi_view.py bygger private svar for portfolio.json og radar.json. Vertens tilgangskontrollerte tjeneste laster pi-radar.js med elementet pi-radar. Offentlig statisk visning har ikke tilgang til lokale kilder eller lokal portefølje.

Tilbakerulling gjøres ved å stoppe egne timere og velge forrige dataversjon og kodeversjon. Unngå to samtidige hovedsimuleringer. Behold alle versjoner.
