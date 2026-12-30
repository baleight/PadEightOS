# Sorgenti del sistema

Da qui nasce `../sistema/`: kernel, descrizione dell'iPad (device tree) e initramfs. Per installare non serve compilare niente.

## Come funziona

- **Avvio.** iOS parte, il suo avviatore (`../avviatore/`) legge `/boot/payload.bin` dalla partizione Linux e lo lancia. Il payload contiene kernel e
  initramfs, e non può superare 8 MB. Lo compone l'installatore, che ci aggiunge i firmware di touch e Wi-Fi letti da quell'iPad.
- **Tutto in RAM.** Il sistema è l'initramfs: 242 MB di RAM, circa 200 liberi a riposo. La memoria interna si legge all'avvio e si scrive solo quando un
  documento, un'impostazione o un'app cambia.
- **Interfaccia.** `ipadui` disegna sul framebuffer, senza server grafico, e ridisegna solo quello che cambia. Le app sono moduli `.mod` che carica
  dentro di sé; quelle pesanti (browser, foto, musica, video, PDF) hanno un processo loro e disegnano in memoria condivisa.
- **Se qualcosa si rompe.** `ui-run` rilancia l'interfaccia; un'app che la fa cadere più volte viene lasciata ferma; come ultima riserva c'è un desktop
  minimo (`fbdesk`).
- **Gabbie.** I programmi che aprono cose arrivate da fuori girano con un utente loro, senza privilegi, con le sole chiamate al kernel che servono
  (`desktop/gabbia.h`). Chi va su Internet vede solo la sua cartella; chi legge i file di chi usa l'iPad non può scriverli né usare la rete.
- **Rete.** Dal Wi-Fi non risponde nessuna porta: telnet e audio ascoltano solo sul cavo. Regole e impostazioni del kernel sono in `init.sh`.

| Cartella | |
|---|---|
| `init.sh` | il primo programma che parte: rete sul cavo, touch, audio, documenti, interfaccia |
| `rootfs-overlay/` | i file del sistema. In git ci sono solo script e testi: i programmi compilati li riprende da `../sistema/` `build-sistema.sh` |
| `desktop/` | l'interfaccia e le app del sistema: [README](desktop/README.md) |
| `gleam/` | gli sfondi e le icone di GleamOS, e il programma che prepara gli sfondi |
| `browser/` | NetSurf adattato all'iPad, e la parte che va su Internet per le app: [README](browser/README.md) |
| `touch/` | il touch, dal programma e non dal kernel: [README](touch/README.md) |
| `audio/` | codec, amplificatore, cuffie: [README](audio/README.md) |
| `nand/` | la memoria interna, letta e scritta senza passare da iOS: [README](nand/README.md) |
| `kernel612/` | le modifiche a Linux 6.12: [README](kernel612/README.md) |
| `servizi/` | i due programmi per il PC: Internet dal cavo, e quello che serviva a YouTube 1.0 |
| `parole/` | da dove vengono le parole suggerite dalla tastiera |
| `nolibc/` | la piccola libreria C di Linux |
| `test/` | le prove, sul PC; `prova_gabbia.sh` si fa sull'iPad |

## Compilare

Provato su Arch Linux (CachyOS), a 64 bit. Servono: gcc anche a 32 bit (`lib32-glibc`), make, `arm-none-eabi-gcc`, cmake, llvm, gperf, flex, bison, bc,
perl, python3, xz, `e2fsprogs`.

```sh
../terzi/scarica.sh          # i sorgenti degli altri, dai loro siti, con le impronte controllate (380 MB)
../terzi/compila.sh          # kernel, busybox, Wi-Fi, browser: mezz'ora la prima volta
sh nand/build-memoria.sh && sh nand/build-archivio.sh && sh audio/build.sh && sh gleam/build.sh
APP=/percorso/AppStorEight/app ./build-userland.sh      # interfaccia e touch, con le prove
./build-sistema.sh           # scrive ../sistema
cd .. && ./installa          # lo mette sull'iPad
```

Se hai cambiato solo una parte, basta il suo comando e poi `build-sistema.sh`, che si ferma se un programma è più vecchio dei suoi sorgenti.

Tutti i programmi per l'iPad vanno collegati con `-z noexecstack`: senza, il kernel si blocca appena uno di loro mappa lo schermo.

## Provare sul PC

L'interfaccia gira anche sul PC, a 32 bit, con uno schermo finto: `test/prove.sh NOME...` compila tutto e lancia `test/test_NOME.py`. Servono
[AppStorEight](https://github.com/baleight/AppStorEight) (`APP=.../AppStorEight/app`), `ffmpeg` e, per le prove col browser vero, `../terzi/compila.sh browser-pc`. La prova a caso gira in `bwrap`.

```sh
APP=/percorso/AppStorEight/app J=8 test/prove.sh store tablet note      # J: quante insieme
APP=/percorso/AppStorEight/app test/prove-app.sh                        # musica, video, PDF, EPUB, Geary
APP=/percorso/AppStorEight/app test/a-caso.sh 300 1 2 3 4               # tocchi a caso per 300 secondi, con quattro semi: cerca dove si chiude
```

Una prova sul PC non dice che la stessa cosa funzioni sull'iPad: touch, audio, sensori e memoria interna qui sono finti.

## Provare sull'iPad

Con Linux acceso e il cavo collegato: `telnet 192.168.7.2`, da root e senza password, solo dal cavo. I programmi di base sono in busybox
(`/bin/busybox ls`).

- `python3 -I desktop/snap.py FILE.png`: una fotografia dello schermo dell'iPad.
- `bash test/prova_gabbia.sh`: da dentro ogni gabbia prova a fare quello che non deve riuscire. In fondo dice se tengono tutte.
- `/tmp/ipadui.log`, `/tmp/ipadui.exit`, `/tmp/touchd.log`, `/tmp/wifi.log`, `/tmp/memoria.log`: che cosa è successo.
- Tutto quello che si copia in `/tmp` o `/bin` sparisce al riavvio: per prova si può sostituire un programma senza rischi.

## Numeri di versione

`VERSIONE` è il numero del sistema: si vede in Sistema e lo legge l'installatore. `APP_API`, in `desktop/app.h`, dice quali app vanno bene: finché non cambia,
le app già pubblicate devono continuare a funzionare, e `desktop/patto.txt` lo fa controllare a ogni compilazione.
