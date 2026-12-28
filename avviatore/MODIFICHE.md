# Che cosa è cambiato rispetto a ipad-bootloader

Questa cartella è una copia modificata di [ipad-bootloader](https://github.com/mlainez/ipad-bootloader) di Marc Lainez, dal commit
`955bf2f` del 23 dicembre 2026, sotto GPL-2.0. Le modifiche sono del dicembre 2026, di `baleight`. La documentazione originale è in
[docs/](docs): [README](docs/README-originale.md), [DESIGN.md](docs/DESIGN.md), [IMAGES.md](docs/IMAGES.md); dove non dice il contrario questo
elenco, vale ancora.

**Schermate di avvio** (`common/ipad-boot.c`, `common/screen.c`, `common/screen.h`, `common/fastboot.c`, `common/fonts.c`, `scripts/make-fonts`)
- in italiano, con le lettere accentate;
- coi colori chiari e il carattere (Roboto) dell'interfaccia che poi compare in Linux;
- dove l'iPad resta in iOS ci sono tre bottoni da toccare: Avvia Linux, Riavvia, Spegni;
- se Linux non parte la schermata lo dice, e i bottoni restano;
- comandi nuovi `ipad-boot screen` e `ipad-boot tap X Y`, per vedere e provare le schermate dal PC (`scripts/ipad-screen`).

**Memorie** (`devices/ipad1_1/flash_profile.h`, `ios/lib/flash_check.c`, `ios/partition/`, `ios/launcher/`, `host/ipadkit/flash.py`, `gpt.py`, `parts.py`)
- non più un chip solo ma la tabella di quelli usati negli iPad 1, con settori da 4 o da 8 KB; su un chip sconosciuto ci si ferma prima di
  scrivere, come prima;
- lo spazio di iOS che finisce a metà di un blocco, come negli iPad da 64 GB, viene accorciato a blocchi interi;
- la dimensione proposta per Linux è 8 GB, o un quarto dello spazio di iOS se è meno.

**Installatore** (`install`, `partition`, `flash`, `host/ipadkit/`)
- in italiano;
- prepara da sé Linux: `linux.py` compone il payload da `../sistema` coi firmware di touch e Wi-Fi e l'indirizzo Wi-Fi letti dall'iPad;
- parte anche con l'iPad acceso in Linux: `switch.py` lo riporta in iOS;
- chiede il permesso prima di far salvare i documenti su una memoria mai provata;
- `--togli-codice` riscrive Linux con l'ordine di togliere il codice per sbloccare, se lo si dimentica.

**Compilazione** (`scripts/build-ios`, `devices/ipad1_1/build-ios.sh`)
- `k48ap-hold` e `ipad-ioreg`, i cui sorgenti non sono cambiati, sono i programmi compilati dall'autore (`devices/ipad1_1/original/`), non
  quelli di un altro compilatore.

Le prove (`scripts/test`) seguono queste modifiche.
