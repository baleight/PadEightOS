# Internet

Il browser è [NetSurf 3.11](https://www.netsurf-browser.org) (GPL-2.0), con curl e OpenSSL, compilato in un programma solo: `/browser/nsfb`. Lo avvia
`ipadui` come processo a parte: disegna in memoria condivisa, riceve comandi su stdin e manda eventi sul descrittore 3, una riga ciascuno. L'elenco è in
cima a `ipad_gui.h`.

Lo stesso programma fa da rete per tutto il resto, così curl e i certificati ci sono una volta sola:

| Comando | Che cosa fa |
|---|---|
| `nsfb -f ipad ...` | il browser |
| `nsfb --testo PROXY INDIRIZZO USCITA` | "Leggi": solo il testo di un articolo |
| `nsfb --negozio PROXY ...` | AppStorEight: catalogo firmato, icone, pacchetti |
| `nsfb --app ID ...` | la parte per Internet di un'app aggiuntiva (`motore.mod`) |
| `nsfb --google PROXY CARTELLA` | impegni, contatti e iscrizioni dell'account Google, e i gettoni per la Posta |

`PROXY` è l'indirizzo del PC quando si naviga dal cavo, `-` quando c'è il Wi-Fi.

## I file

- `applica.py`: aggiunge la modalità `ipad` ai sorgenti di NetSurf. Corregge anche due difetti: `pagina#punto` restava in cima, e poi "Indietro" tornava
  nel punto sbagliato. Nelle pagine d'errore dice in italiano che cosa è successo e, quando manca il PC, che cosa fare.
- `pagine.css`: l'aspetto di quelle pagine, aggiunto in fondo a `internal.css`; i colori del tema scelto li mette `w_css` in `../desktop/web.h`. `res.sh`: mette insieme i file che NetSurf legge quando parte.
- `ipad.c`: lo schermo in memoria condivisa. `ipad_gui.h`, `ipad_run.h`: comandi ed eventi. `schede.h`: al massimo otto pagine aperte insieme; con meno di
  12 MB liberi non se ne aprono altre. `tieni.h`: il dito fermo, per copiare testo e immagini. `scarica.h`: i file che il browser non sa mostrare, uno alla
  volta, fino a 64 MB, in RAM.
- `testo.h`, `rete.h`: da una pagina web a un testo pulito. Li usano anche le app.
- `negozio.h`, `chiave.h`: lo store. Accetta solo un catalogo firmato con la chiave di `chiave.h`, mai più vecchio dell'ultimo visto, e solo pacchetti con
  l'impronta scritta nel catalogo.
- `google.h`, `json.h`: l'account Google (facoltativo). Il permesso arriva da stdin e non si scrive; i comandi sono in cima a `google.h`. Quando
  accenderlo lo decide `../desktop/google.h`.
- `app.h`, `nomi.c`: il caricatore delle parti per Internet delle app, e l'elenco delle funzioni che possono usare. Aggiungere va bene, togliere no: un'app già
  pubblicata potrebbe averne bisogno.
- `build-arm.sh`: compila per l'iPad (lo lancia `../../terzi/compila.sh browser`). `build-pc.sh`: compila per il PC, per le prove.
- `prova.py`: guida a mano il programma compilato, senza interfaccia. Con `qemu-arm -cpu cortex-a8` anche quello per l'iPad.

Dopo una modifica: `../../terzi/compila.sh browser`, poi `../build-sistema.sh`.

## Limiti

Poco JavaScript, impaginazione approssimativa dei siti moderni, niente video nelle pagine.
