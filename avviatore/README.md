# avviatore

Il programma che da iOS avvia Linux, e gli strumenti per installarlo dal PC. È una versione modificata di
[ipad-bootloader](https://github.com/mlainez/ipad-bootloader) di Marc Lainez: che cosa è cambiato è in [MODIFICHE.md](MODIFICHE.md), come funziona
nella sua documentazione, in inglese: [README](docs/README-originale.md), [DESIGN.md](docs/DESIGN.md), [IMAGES.md](docs/IMAGES.md).

Per installare Linux si parte dalla cartella principale, con `./installa`: vedi il [README](../README.md).

## All'accensione

| Che cosa trova | Che cosa si vede |
|---|---|
| un Linux | un conto alla rovescia di 5 secondi, poi parte |
| più d'uno | l'elenco: un tocco lo avvia; senza toccare parte l'ultimo usato |
| nessuno | «Nessun Linux», e che cosa manca |

| Scegli il sistema | Conto alla rovescia | Avvio fermato | Nessun Linux | Comandi dal PC |
|---|---|---|---|---|
| <img src="docs/screens/1-menu.png" width="150" alt="L'elenco dei sistemi da avviare"> | <img src="docs/screens/2-countdown.png" width="150" alt="Il conto alla rovescia"> | <img src="docs/screens/4-stopped.png" width="150" alt="Avvio fermato, con i bottoni Avvia Linux, Riavvia e Spegni"> | <img src="docs/screens/5-nothing.png" width="150" alt="Nessun Linux da avviare"> | <img src="docs/screens/6-fastboot.png" width="150" alt="L'iPad riceve comandi dal PC con fastboot"> |

L'iPad resta in iOS se premi **Home** durante il conto alla rovescia, se dal PC hai lanciato `./ipad-ferma` prima di accenderlo, o se Linux torna in iOS
tre volte di fila in pochi minuti.

## Comandi

Dalla cartella principale, con l'iPad in iOS e il cavo:

```sh
./ipad-ssh                          # un terminale su iOS
./ipad-ssh ipad-boot status         # perché è in iOS, e com'è impostato
./ipad-ssh ipad-boot boot           # avvia Linux
./ipad-ssh ipad-boot reset          # azzera il conto degli avvii falliti
./ipad-ssh ipad-boot disable        # rimette la Home di iOS; enable la toglie di nuovo
./partizioni list                   # le partizioni; add, remove e grow-data le cambiano, chiedendo prima
python3 -I avviatore/flash IMMAGINE.ext4        # scrive un altro sistema nella partizione Linux
```

Funziona anche il programma `fastboot`, senza niente di questo progetto sul PC: `fastboot getvar all`, `fastboot continue`, `fastboot oem help`.

## Compilare

I programmi per iOS sono già pronti in `prebuilt/`. Per rifarli servono clang, `ld64` dei cctools, `ldid` e `arm-linux-gnueabihf-gcc`; i primi due si
indicano in `local.conf` (`IOS_LD=`, `LDID=`), poi `scripts/build-ios ipad1_1`. `scripts/test` fa tutte le prove, senza iPad.
