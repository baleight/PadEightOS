# Licenze

Il codice scritto per questo progetto è sotto la **GNU General Public License**, versione 2 o successiva ([LICENSE](LICENSE)), tranne:

- `avviatore/`: solo versione 2. È una copia modificata di [ipad-bootloader](https://github.com/mlainez/ipad-bootloader); le modifiche sono
  elencate in [avviatore/MODIFICHE.md](avviatore/MODIFICHE.md).
- `sorgenti/nand/k48*` e `sorgenti/kernel612/`: solo versione 2. Vengono da
  [nerves_system_ipad1_1](https://github.com/Spin42/nerves_system_ipad1_1), che a sua volta parte da
  [Project Cascadia](https://github.com/rzxvx/Project-Cascadia).
- `sorgenti/touch/`: versione 3 o successiva ([testo](licenze/gpl-3.0.txt)). Il codice è nuovo, ma segue passo per passo il protocollo del touch
  ricostruito da [openiBoot](https://github.com/iDroid-Project/openiBoot).
- `sorgenti/nolibc/`: [LGPL-2.1](licenze/lgpl-2.1.txt) o MIT, dal kernel Linux.

Nessuna garanzia: vedi le sezioni 11 e 12 della licenza.

## Programmi di altri autori

In `sistema/` c'è il Linux già pronto, che contiene anche questi. I testi completi sono nella cartella [licenze](licenze); i sorgenti si
scaricano dai siti dei loro autori con `terzi/scarica.sh`, che ne controlla l'impronta, e sono anche tra i file della pagina delle versioni.

| Programma | Licenza | Dove sono le nostre modifiche |
|---|---|---|
| Linux 6.12.123 | [GPL-2.0](licenze/linux.txt) | `sorgenti/kernel612/`: modifiche e configurazione |
| BusyBox, commit `a00ac5f1` | [GPL-2.0](licenze/busybox.txt) | nessuna; configurazione in `terzi/busybox.config` |
| wpa_supplicant 2.12.2 | [BSD](licenze/wpa_supplicant.txt) | nessuna; configurazione in `terzi/wpa_supplicant.config` |
| libnl 3.12.0 | [LGPL-2.1](licenze/libnl.txt) | nessuna |
| NetSurf 3.11 | [GPL-2.0](licenze/netsurf.txt) | `sorgenti/browser/`: `applica.py` e i file che aggiunge |
| Librerie di NetSurf | [MIT e altre](licenze/netsurf-librerie.txt) | `sorgenti/browser/ipad.c`, dentro libnsfb |
| OpenSSL 3.5.10 | [Apache-2.0](licenze/openssl.txt) | nessuna |
| curl 8.24.0 | [curl](licenze/curl.txt) | nessuna |
| expat 2.11.0, zlib 1.4, libpng 1.6.59 | [MIT](licenze/expat.txt), [zlib](licenze/zlib.txt), [libpng](licenze/libpng.txt) | nessuna |
| libjpeg-turbo 3.2.2 | [IJG e BSD](licenze/libjpeg-turbo.txt) | nessuna |
| FreeType 2.15.0 | [FreeType](licenze/freetype.txt) | nessuna |
| musl | [MIT](licenze/musl.txt) | nessuna |

## Caratteri, parole e altri dati

| Cosa | Licenza |
|---|---|
| L'aspetto: colori e quattro sfondi (ridotti e ricompressi) di [GleamOS 1.2.4](https://github.com/Spidermonkey1234/gleam-os), GleamOS Contributors | [MIT](licenze/GleamOS-MIT.txt) |
| Icone di GleamOS ([Cutefish](https://github.com/cutefishos/icons), basate su [Colloid](https://github.com/vinceliuice/Colloid-icon-theme)); quelle di Store e Wallpaper sono ridisegnate dalla sua immagine. Sorgenti in `sorgenti/gleam/icone` | [GPL 3.0](licenze/GleamOS-icone-GPL-3.0.txt) |
| Roboto, i caratteri dell'interfaccia, disegnati dentro `sorgenti/desktop/font_aa.h` e `font_num.h`, e quelli delle schermate di avvio, in `avviatore/common/fonts.c` | [OFL 1.1](licenze/font-roboto.txt) |
| [Material Symbols Rounded](https://github.com/google/material-design-icons) di Google: i simboli, in `sorgenti/desktop/font_sy.h` e `icone.h` | [Apache-2.0](licenze/material-symbols.txt) |
| Noto Serif, i caratteri dei libri, in `sorgenti/desktop/font_book.h` | [OFL 1.1](licenze/font-noto.txt) |
| DejaVu Sans: il Terminale, e i segni che negli altri mancano, negli stessi file | [libera](licenze/font-dejavu.txt) |
| Liberation, i caratteri del browser | [OFL 1.1](licenze/font-liberation.txt) |
| `font8x16.h`, dal kernel Linux | [GPL-2.0](licenze/linux.txt) |
| `etc/parole.txt`, le parole suggerite: ricavate da [FrequencyWords](https://github.com/hermitdave/FrequencyWords) di Hermit Dave, a sua volta da OpenSubtitles.org; scelte e riordinate con `sorgenti/parole/parole.py` | [CC BY-SA 4.0](licenze/cc-by-sa-4.0.txt), come l'originale |
| Certificati dei siti (`ca-bundle`), da Mozilla | [MPL-2.0](licenze/mpl-2.0.txt) |
| Regole radio del Wi-Fi (`regulatory.db`) | [ISC](licenze/wireless-regdb.txt) |

## File di Apple

In questo repository non ce ne sono. Per avviare Linux e per far funzionare touch e Wi-Fi ne servono alcuni: `./installa` li ricava sul tuo PC
dall'iOS che scarica dal sito di Apple e da quello che c'è nel tuo iPad. Restano sul tuo PC e sul tuo iPad: non vanno ridistribuiti.

iPad e iOS sono marchi di Apple Inc., che non ha niente a che fare con questo progetto.
