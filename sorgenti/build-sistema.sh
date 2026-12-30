#!/usr/bin/env bash
# build-sistema.sh - mette insieme il Linux dell'iPad in ../sistema: kernel, device tree e initramfs, senza nessun file di Apple.
# Prima ./build-userland.sh (e gli altri build.sh, se si e' cambiato qualcosa); poi ../installa, che ci aggiunge il firmware del touch e
# del Wi-Fi presi dall'iPad e lo scrive. I programmi che qui non si sono compilati si prendono dal Linux che c'e' gia' in ../sistema.
#   K612 = il kernel compilato (percorsi.sh); se non c'e', kernel e device tree restano quelli di ../sistema
set -euo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; . "$S/percorsi.sh"; D="${SISTEMA:-$S/../sistema}"; R="$S/rootfs-overlay"; mkdir -p "$D"
[ ! -f "$D/initramfs.cpio.xz" ] || python3 -I "$S/initramfs.py" prendi "$D/initramfs.cpio.xz"

# un programma piu' vecchio del suo sorgente finirebbe nell'iPad senza che nessuno se ne accorga
VECCHI=0
fresco() {  # programma, come si ricompila, sorgenti
    local b="$1" c="$2" f; shift 2
    for f; do if [ "$f" -nt "$R/$b" ]; then echo "ERRORE: $b e' piu' vecchio di ${f#"$S"/}: lancia $c" >&2; VECCHI=1; break; fi; done
}
fresco bin/ipadui  ./build-userland.sh "$S"/desktop/{ipadui.c,*.h,moduli.py}
fresco bin/touchd  ./build-userland.sh "$S"/touch/{touchd.c,zephyr2.h,zframe.h}
fresco bin/fbdesk  ./build-userland.sh "$S/desktop/fbdesk.c"
fresco bin/suono   audio/build.sh "$S/audio/suono.c"
fresco bin/memoria nand/build-memoria.sh "$S"/nand/{memoria.c,k48nand.c,k48nandw.c,k48dma.c,k48aes-neon.S}
fresco bin/archivio nand/build-archivio.sh "$S"/nand/{archivio.c,k48nand.c,k48dma.c,k48aes-neon.S}
fresco gleam/sfondo gleam/build.sh "$S/gleam/sfondo.c"
for f in "$S"/gleam/*.jpg "$S/gleam/icone.raw" "$S/gleam/logo.raw"; do cmp -s "$f" "$R/gleam/${f##*/}" || { echo "ERRORE: gleam/${f##*/} e' cambiato: lancia gleam/build.sh" >&2; VECCHI=1; }; done
fresco browser/nsfb  browser/build-arm.sh "$S"/browser/{*.c,*.h,applica.py} "$S"/desktop/carica.h
tail -c "$(stat -c %s "$S/browser/pagine.css")" "$R/browser/res/internal.css" | cmp -s - "$S/browser/pagine.css" || { echo "ERRORE: browser/res/internal.css non ha le ultime righe di browser/pagine.css: lancia browser/build-arm.sh" >&2; VECCHI=1; }
[ "$VECCHI" = 0 ] || exit 1

sed -n 's/^#define APP_API \([0-9]*\).*/\1/p' "$S/desktop/app.h" >"$R/etc/app.api"      # che app accetta questo sistema (bin/app)
cp "$S/VERSIONE" "$R/etc/versione"
if [ -f "$K612/arch/arm/boot/zImage" ]; then
    cp "$K612/arch/arm/boot/zImage" "$D/zImage"; "$K612/scripts/dtc/dtc" -q -I dts -O dtb -o "$D/k48ap.dtb" "$S/kernel612/k48ap.dts"
fi
# il nucleo (kernel e device tree) da Internet non si cambia: bin/sistema rifiuta un Linux fatto per un altro
cat "$D/zImage" "$D/k48ap.dtb" | sha256sum | cut -c1-16 >"$R/etc/nucleo"
python3 -I "$S/initramfs.py" fai "$D/initramfs.cpio.xz"
cp "$S/VERSIONE" "$D/VERSIONE"; (cd "$D" && sha256sum zImage k48ap.dtb initramfs.cpio.xz >SHA256SUMS && ls -l && cat SHA256SUMS)
