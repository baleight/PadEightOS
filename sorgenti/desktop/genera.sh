#!/usr/bin/env bash
# genera.sh [APP...] - rifa' caratteri, simboli, icone e colori dell'interfaccia: font_*.h, icone.h, tema_dati.h e l'icona.h di ogni app.
# Coi nomi di una o piu' app rifa' solo le loro icone: i simboli sono quelli della riga "simbolo" di app/NOME/scheda.txt. Un'app puo' averne altri
# suoi: un elenco come simboli.txt nella sua cartella diventa simboli.h, col carattere f_mio, da U+E800 in poi.
# Prima: ../../terzi/scarica.sh roboto simboli simboli-nomi. Servono anche gcc, FreeType, e i font DejaVu e Noto Serif (percorsi in genfont.c).
#   FONTI = un'altra cartella coi font   APPDIR = un'altra cartella di app
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"; S="$(cd .. && pwd)"; . "$S/percorsi.sh"
export FONTI="${FONTI:-$T/font}"; A="${APPDIR:-$S/app}"; D="$(mktemp -d)"; trap 'rm -rf "$D"' EXIT; G="$D/genfont"
gcc genfont.c $(pkg-config --cflags --libs freetype2) -o "$G"
fai() { local o="$1"; shift; "$@" > "$D/o"; cmp -s "$D/o" "$o" || { cp "$D/o" "$o"; echo "  cambiato: ${o#"$S/"}"; }; }        # si scrive solo se cambia: non fa ricompilare per niente
icone() { local n; n="$(sed -n 's/^simbolo //p' "$A/$1/scheda.txt")"; [ -z "$n" ] || fai "$A/$1/icona.h" "$G" icona $n; [ ! -f "$A/$1/simboli.txt" ] || fai "$A/$1/simboli.h" "$G" simboli "$A/$1/simboli.txt" mio E800; }
if [ $# -gt 0 ]; then for a; do icone "$a"; done; exit; fi
fai font_aa.h "$G"; fai font_num.h "$G" num; fai font_book.h "$G" libri; fai font_sy.h "$G" simboli simboli.txt
sistema() { echo "// icone.h - i simboli delle app del sistema (genera.sh)"; "$G" icona public sticky_note_2 schedule folder lan settings shopping_bag; }
fai icone.h sistema
for a in "$A"/*/scheda.txt; do a="${a%/scheda.txt}"; icone "${a##*/}"; done
fai tema_dati.h python3 -I tinte.py; python3 -I tinte.py prova
