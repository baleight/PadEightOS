#!/usr/bin/env bash
# a-caso.sh SECONDI SEME... - usa l'interfaccia e le app a caso (a_caso.py), una prova per ogni seme, tutte insieme. I programmi sono compilati coi controlli di gcc e
# si fermano alla prima cosa storta: indici fuori dai vettori, puntatori nulli, somme che traboccano, divisioni per zero. In fondo dice dove, riga per riga.
# Il Terminale dell'interfaccia apre una shell vera: percio' tutto gira in bubblewrap, senza rete e col disco in sola lettura, tranne la cartella della prova.
#   FUORI, APP, SALTA: come prove.sh;  TIENI=1 = lascia le cartelle;  SOLO="YouTube,Posta" = solo quelle app;  SAN = altri controlli per gcc;  MUPDF = i sorgenti di MuPDF compilati per il PC, per avere i PDF veri
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; export FUORI="${FUORI:-${TMPDIR:-/tmp}/ipadui-caso}" FIX="${FIX:-/tmp/ipadui}"; export APP="$(realpath -m "${APP:-$SRC/app}")"
[ $# -ge 2 ] || { sed -n '2,5p' "$0"; exit 2; }
SEC=$1; shift; SAN="${SAN:-bounds,null,integer-divide-by-zero,signed-integer-overflow,object-size,shift}"
EXTRA="-g -fsanitize=$SAN -fsanitize-undefined-trap-on-error -fno-crossjumping -fno-tree-tail-merge" bash "$SRC/test/prove.sh" || exit 1
pids=()
for s in "$@"; do
    u="$FUORI/c_$s"; rm -rf "$u"; mkdir -p "$u/tmp"; cp -r "$FUORI/ipadui.host" "$FUORI/app" "$FUORI/app.prova" "$u/"
    bwrap --ro-bind / / --dev /dev --proc /proc --bind "$u" "$FIX" --unshare-net --unshare-pid --unshare-ipc --die-with-parent --new-session --chdir "$SRC" \
        --setenv TMPDIR "$FIX/tmp" --setenv SECONDI "$SEC" --setenv SEME "$s" --setenv SOLO "${SOLO:-}" --setenv MUPDF "${MUPDF:-}" \
        timeout -k 5 $((SEC + 120)) python3 -I test/a_caso.py "$FIX/ipadui.host" "$FIX" >"$FUORI/c_$s.log" 2>&1 & pids+=($!)
done
wait "${pids[@]}"
[ -n "${TIENI:-}" ] || for s in "$@"; do rm -rf "$FUORI/c_$s"; done; male=0          # sono 45 MB per seme; TIENI=1 le lascia
for s in "$@"; do
    grep -h "^seme\|^la prova\|^Traceback\|Error" "$FUORI/c_$s.log" | cut -c1-600; grep -q "^seme" "$FUORI/c_$s.log" || { male=1; tail -5 "$FUORI/c_$s.log"; }
    grep -h -A12 "^PROGRAMMA" "$FUORI/c_$s.log" && male=1
done
dove() { local f="$FUORI/ipadui.host"; [ -f "$FUORI/app/$1/$1.mod" ] && f="$FUORI/app/$1/$1.mod"; addr2line -e "$f" -f -s "0x$2" 2>/dev/null | sed 's/ (discr.*//' | paste -sd' '; }
while read -r _ chi seg pc resto; do            # da un indirizzo alla riga del sorgente
    male=1; echo "GUASTO $chi, segnale $seg: $(dove "$chi" "$pc")"; echo "    ${resto%%||*}" | cut -c1-420; echo "        ${resto##*## }"; resto="${resto%%##*}"
    case $resto in *"||"*) ;; *) continue ;; esac
    for x in ${resto##*||}; do echo "        $(dove "${x%%:*}" "$(printf %x $((0x${x##*:} - 1)))")"; done | uniq | head -14
done < <(for s in "$@"; do grep -h "^GUASTO" "$FUORI/c_$s.log"; done)
exit $male
