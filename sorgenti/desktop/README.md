# Interfaccia

`ipadui` è l'interfaccia a tocco: Home, app del sistema, tastiera, centro di controllo, sospensione. È in C, statica, senza libreria C (`../nolibc`) e senza
server grafico: disegna su `/dev/fb0`.

## Come disegna

Il framebuffer è lento: copiarlo tutto costa circa 50 ms. Per questo ogni modifica segna un rettangolo (`inval`), si ridisegna solo quello in una copia in RAM
e si scrivono sullo schermo solo i pixel cambiati. Copie, riempimenti e sfumature usano NEON (`neon.h`): scorrere un elenco è passato da 57 a 14 ms a
fotogramma, misurati sull'iPad.

`W` e `H` sono variabili: girando l'iPad, `set_orient()` le cambia e ogni schermata si ridispone.

Se l'interfaccia si blocca, un allarme di 20 secondi la chiude e `/bin/ui-run` la rilancia.

## I file

Tutto è incluso da `ipadui.c`: si compila un file solo.

| | |
|---|---|
| `ipadui.c` | disegno, tocco, tastiera, Home |
| `apps.h`, `web.h`, `tabs.h`, `down.h`, `wifi.h`, `clock.h`, `store.h`, `google.h` | File, Note, Rete; Internet, schede e file scaricati; Wi-Fi; Orologio; AppStorEight; l'account Google nelle app |
| `leggi.h`, `bookix.h` | il lettore di testi a pagine, con indice e ricerca: "Leggi" di Internet, la Guida, le app |
| `find.h`, `recent.h`, `torna.h` | Cerca; app recenti; che cosa fa "Indietro" fra un'app e l'altra |
| `cc.h`, `lock.h`, `codice.h`, `sleep.h`, `power.h`, `panel.h`, `sens.h` | centro di controllo; blocco; il codice per sbloccare; sospensione; tasti; pannello; luce e rotazione |
| `form.h`, `sugg.h`, `clip.h`, `copy.h`, `zoom.h` | campi di testo; parole suggerite; copia e incolla; ingrandire con due dita |
| `sistema.h` | Sistema e Aspetto |
| `sfondo.h`, `shot.h`, `check.h` | sfondo; istantanea (Accensione e Home insieme); collaudo guidato |
| `app.h`, `mod.h`, `carica.h`, `servizi.h`, `guasti.h`, `gabbia.h` | le app: vedi sotto |
| `tema.h`, `tema_dati.h`, `tinte.py`, `pezzi.h` | i colori, e i pezzi che si ripetono: vedi "L'aspetto" |
| `font_*.h`, `icone.h`, `simboli.txt`, `genfont.c`, `genera.sh` | caratteri, simboli e icone già disegnati, l'elenco dei simboli e i programmi che li fanno |
| `fbdesk.c` | il desktop di riserva, se `ipadui` non riesce a partire |

## L'aspetto

Segue Material Design 3: chiaro e scuro, un colore principale fra 25, caratteri Roboto, simboli Material Symbols.

- **I colori hanno un ruolo**, mai un numero nel codice: `C(SURFACE)` il fondo, `C(CARD)` i riquadri, `C(ON_SURFACE)` quello che ci si scrive sopra, `C(PRIMARY)` e
  `C(ON_PRIMARY)` il pulsante principale, `C(ACCENT)` scritte e simboli colorati, `C(ERROR)` quello che è andato storto. L'elenco è in cima a `tema_dati.h`.
- `tinte.py` calcola tutte le tavolozze dal colore di partenza e le scrive in `tema_dati.h`. `tinte.py prova` controlla il contrasto di ogni coppia: almeno 4,5:1 per le
  scritte e 3:1 per simboli e contorni.
- **I simboli** sono caratteri come gli altri: `SY_delete " Elimina"` è una scritta col cestino davanti. L'elenco è in `simboli.txt`. Se ne aggiungono solo in fondo: il
  numero di ognuno è il suo posto nell'elenco, ed è scritto dentro le app già installate.
- **I pezzi pronti** (`pezzi.h`): `card`, `line`, `veil` per gli elenchi, `badge` per il simbolo nel cerchio, `slider`, `lever`, `gauge`, `empty` per le schermate vuote.
- **I pulsanti** si aggiungono con `add` o, nella barra in basso, con `nav`. Il loro aspetto dice che cosa fanno: `ST_ACC` l'azione principale, una sola per
  schermata; `ST_TXT` le altre; `ST_NORM` quello che è già scelto; `ST_RED` quello che cancella; `ST_DIS` quello che adesso non si può.
- **Un'app può vestire tutto il sistema**, come Tema Gleam: riempie `as_tema` (i ruoli, chiaro e scuro), `as_tile` (i colori delle icone), `as_figura` (icone tutte sue, per nome), `as_vetro` e `as_nome`, poi chiama
  `as_pick()`. Quando si spegne o viene tolta li svuota. Offre `te_via()`, che Aspetto chiama quando si sceglie un altro colore. Uno sfondo nella sua cartella lo prepara
  il suo programma `sfondo` (`sfondo.h`), e può restare chiaro: le scritte sopra diventano scure.
- Dopo aver cambiato `simboli.txt`, `tinte.py` o il simbolo di un'app: `genera.sh`.

## Le app

Un'app riempie una `struct app` (`app.h`). Quelle del sistema sono compilate dentro; le altre sono moduli `/app/ID/ID.mod`, che `carica.h` carica nel
processo mentre gira: disegnano veloci come le altre, ma si installano e si tolgono senza riavviare.

- `moduli.py` legge i sorgenti di `ipadui` e prepara le dichiarazioni per le app e la tabella dei nomi che possono usare.
- `servizi.h`: le funzioni che un'app offre alle altre. Se l'app non c'è, la chiamata non fa niente.
- `guasti.h`: un modulo che si rompe fa cadere l'interfaccia. Al riavvio si sa di chi era la colpa, e dopo due volte quell'app resta ferma finché non si
  tocca Riprova nello store.
- `gabbia.h`: i programmi a parte di un'app partono chiusi in una gabbia, se l'app la chiede a `spawn()` con `GABBIA=NOME`. I sistemi 1.0 e 1.1 non la
  conoscono e fanno partire il programma come prima. Le gabbie sono sei, e in cima al file c'è che cosa può fare ognuna.
- `patto.txt`: tutto quello che le app pubblicate usano del sistema. Se una di queste cose cambia, la compilazione si ferma: le app già installate si
  aspettano di trovarla com'era. Costanti e campi nuovi vanno in coda.

## Dati

In RAM, in `/tmp`: `ui.conf` (impostazioni, una riga di numeri), `touch.cal`, `suono.vol`, `batteria`, `codice` (l'impronta del codice per sbloccare, mai il
codice), `ipadui.exit` (le uscite dell'interfaccia). Note, segnalibri
e disegni sono in `/documenti`. `/bin/memo` salva nella memoria interna quelli che devono restare.

## Hardware

- **Pannello**: comandi, ordine e attese di `panel.h` sono quelli di iBEC. Non leggere registri sconosciuti del pannello: il trasmettitore si blocca fino al
  riavvio.
- **Luce e rotazione**: TSL2581 e LIS331DLH, sul bus I2C 2; assi e indirizzi dal device tree di iOS.
- **Tasti**: Home, Accensione, volume e levetta sono i pin 0-4 del GPIO (`0xbfa00000`), letti senza driver.

## Prove e misure

`../test/prove.sh` compila tutto per il PC e lancia le prove. Per misurare sull'iPad: `-DPROVA_TEMPI` scrive in `/tmp/tempi` i giri oltre 25 ms, `-DPROVA_TASTI` legge
i tasti da `/tmp/tasti`, `-DPROVA_VERSO` il verso da `/tmp/verso`. `snap.py` fotografa lo schermo, `ora.py` regola l'ora dal PC.
