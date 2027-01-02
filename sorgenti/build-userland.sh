#!/usr/bin/env bash
# build-userland.sh - compila i programmi del sistema per l'iPad, li prova sul PC e li mette nell'overlay solo se le prove passano.
# Poi: ./build-sistema.sh. Le app aggiuntive si compilano a parte (app/compila.sh, in AppStorEight); qui servono solo per le prove.
#   APP = cartella delle app (predefinita: app/, se c'e'); gli altri percorsi in percorsi.sh
#   PROVE = "note find schede": solo queste prove dell'interfaccia; PROVE=- nessuna, se sono gia' passate con gli stessi sorgenti
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; S="$PWD"; . ./percorsi.sh
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT; mkdir "$W/tmp"
[ -d "$KHDR/include/linux" ] ||
    make -s -C "$K612" ARCH=arm O="$W/kbuild" INSTALL_HDR_PATH="$KHDR" headers_install

COMMON=(-fno-stack-protector -ffreestanding -nostdlib -I"$NOLIBC" -include nolibc.h
        -Wall -Wno-unused-function -Wno-misleading-indentation)
ARM=(-march=armv7-a -marm -Wl,-z,noexecstack "${COMMON[@]}" -I"$KHDR/include")
LIBGCC="$(arm-none-eabi-gcc -mcpu=cortex-a8 -print-libgcc-file-name)"
python3 desktop/moduli.py sistema "$W/gen" arm-none-eabi-gcc -O2 "${ARM[@]}" -w       # quello che il sistema offre alle app
python3 desktop/moduli.py patto "$W/gen" desktop/patto.txt                            # e che le app gia' pubblicate ci trovino ancora tutto uguale
for s in desktop/ipadui desktop/fbdesk desktop/fbshot touch/touchd touch/mtprobe; do
    arm-none-eabi-gcc $([ $s = desktop/ipadui ] && echo "-O2 -I$W/gen" || echo -Os) "${ARM[@]}" -o "$W/$(basename $s)" $s.c "$LIBGCC"
    # senza GNU_STACK RW il kernel 6.12 rende eseguibile anche la mmap dello schermo e va in Oops
    LC_ALL=C readelf -lW "$W/$(basename $s)" | grep -q 'GNU_STACK.* RW ' || { echo "$s: stack eseguibile" >&2; exit 1; }
done

HOST=(gcc -m32 -O1 -static -fno-pic -no-pie -fno-builtin "${COMMON[@]}" -w)
"${HOST[@]}" -DFBDEV="\"$W/fb\"" -DTOUCHDAT="\"$W/touch\"" -o "$W/fbdesk.host" desktop/fbdesk.c
"${HOST[@]}" -DZ2_MOCK -o "$W/touchd.host"  touch/touchd.c
"${HOST[@]}" -DZ2_MOCK -o "$W/mtprobe.host" touch/mtprobe.c
export TMPDIR="$W/tmp"                                  # le prove lasciano qui le loro cose
p=(); prova() { python3 -I "$@" >"$W/$(basename "$1").log" 2>&1 & p+=("$!:$(basename "$1")"); }       # non dipendono l'una dall'altra: tutte insieme
prova test/test_touchd.py "$W/touchd.host" "$W/mtprobe.host"; prova test/test_fbdesk.py "$W/fbdesk.host" "$W/fb" "$W/touch"
prova test/test_carica.py rootfs-overlay/bin/usb-guardia; prova test/test_ora.py rootfs-overlay/bin/ora; prova test/test_uirun.py
prova test/test_pacchetti.py; prova test/test_sistema.py; prova test/test_initramfs.py; prova test/test_rete.py
for x in "${p[@]}"; do if wait "${x%%:*}"; then echo "OK   ${x#*:}"; else cat "$W/${x#*:}.log"; echo "ERRORE: ${x#*:}" >&2; exit 1; fi; done
[ ! -x "$NSFB" ] || {                                   # NetSurf per il PC, con gli stessi file di browser/
    python3 -I test/test_scarica.py; python3 -I test/test_schede_browser.py; python3 -I test/test_immagini.py; }
export APP="${APP:-$PWD/app}"; U="${PROVE:-raggi aspetto ipadui esempio verticale tablet app zoom extra maps radio news recenti libri carte sugg podcast check note find copia contatti posta posta2 posta_google elenchi pdf down ics schede store aggiorna pannello gleam google google_app pallini cornice youtube codice home moto spotifeight ascolto ascolto2}"
[ -x "$NSFB" ] || { U="$(echo " $U " | sed 's/ down / /; s/ schede / /; s/^ *//; s/ *$//')"; echo "Senza NetSurf per il PC (../terzi/compila.sh browser-pc) non provo Internet: schede e file da scaricare"; }
if [ "$U" = - ]; then :
elif [ -d "$APP" ]; then FUORI="$W/prove" CODA=40 test/prove.sh $U
else echo "Le prove dell'interfaccia usano le app: scarica AppStorEight e indica APP=.../AppStorEight/app" >&2; fi

mkdir -p out; cp "$W/ipadui" out/ipadui.elf        # coi nomi: per capire gli indirizzi di /tmp/ipadui.log (arm-none-eabi-addr2line -f -e)
for b in ipadui fbdesk fbshot touchd mtprobe; do arm-none-eabi-strip "$W/$b"; install -m755 "$W/$b" rootfs-overlay/bin/$b; done
ls -l rootfs-overlay/bin
