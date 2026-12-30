#!/usr/bin/env bash
# prove.sh [PROVA...] - compila l'interfaccia e le app per il PC una volta sola e lancia le prove indicate (test_PROVA.py), tutte insieme.
# Senza argomenti compila soltanto. Ogni prova vede la sua cartella sempre allo stesso posto (FIX), con un "mount --bind" in uno spazio dei
# nomi suo, perche' i percorsi sono dentro i programmi; anche processi e rete sono suoi, quindi le porte fisse non si scontrano (Internet non c'e').
#   APP = la cartella con le app aggiuntive (AppStorEight/app); IDS = quali (tutte); FUORI = dove restano programmi e risultati
#   J = quante insieme; SHOTDIR = dove mettere le schermate; SALTA=1 = non ricompilare; EXTRA = opzioni in piu' per gcc; CODA = righe d'errore
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; FUORI="${FUORI:-${TMPDIR:-/tmp}/ipadui-prove}"; FIX="${FIX:-/tmp/ipadui}"; J="${J:-8}"
S="$SRC"; . "$S/percorsi.sh"; export APP="$(realpath -m "${APP:-$SRC/app}")"
mkdir -p "$FUORI" "$FIX"; cd "$SRC" || exit 1
C=(gcc -m32 -O1 -static -fno-pic -no-pie -fno-builtin -fno-stack-protector -ffreestanding -nostdlib -I"$NOLIBC" -include nolibc.h -w ${EXTRA:-}
   -DUI_TEST -DFBDEV="\"$FIX/fb\"" -DRUNDIR="\"$FIX/run\"" -DSYSDIR="\"$FIX/sys\"" -DPROCDIR="\"$FIX/proc\"" -DDOCDIR="\"$FIX/run/doc\"" -DARCDIR="\"$FIX/run/arc\""
   -DBUSYBOX="\"$FIX/run/bb\"" -DNSDIR="\"$FIX/run/ns\"" -DWIFIBIN="\"$FIX/run/ns/wifi\"" -DPROXY_IP="\"127.0.0.1\"" -DAPPDIR="\"$FIX/app\"" -DGLDIR="\"$FIX/gleam\"")
T0=$(date +%s)
if [ -z "${SALTA:-}" ]; then
    python3 desktop/moduli.py sistema "$FUORI/gen" "${C[@]}" || exit 1
    "${C[@]}" -I"$FUORI/gen" -o "$FUORI/ipadui.host" desktop/ipadui.c || exit 1
    rm -rf "$FUORI/app" "$FUORI/app.prova"; mkdir "$FUORI/app"; ids="${IDS:-$(cd "$APP" 2>/dev/null && ls */scheda.txt | cut -d/ -f1 | tr '\n' ' ')}"
    pids=(); for i in $ids; do python3 desktop/moduli.py app "$FUORI/gen" "$FUORI/app" "$APP/$i" "${C[@]}" & pids+=($!); done
    python3 desktop/moduli.py app "$FUORI/gen" "$FUORI/app.prova" test/app/rotta "${C[@]}" & pids+=($!)       # app che servono solo alle prove
    if [ -f "$APP/../README.md" ]; then         # l'esempio "Scrivere un'app" del README di AppStorEight deve funzionare davvero
        rm -rf "$FUORI/esempio"; mkdir -p "$FUORI/esempio/ciao"; sed -n '/^```c$/,/^```$/p' "$APP/../README.md" | sed '/^```/d' >"$FUORI/esempio/ciao/ciao.c"
        python3 desktop/moduli.py app "$FUORI/gen" "$FUORI/app.prova" "$FUORI/esempio/ciao" "${C[@]}" & pids+=($!); fi
    for p in "${pids[@]}"; do wait "$p" || exit 1; done
fi
echo "compilato in $(( $(date +%s) - T0 )) s"
[ $# -gt 0 ] || exit 0
CP="$FUORI/copia.$$"; mkdir "$CP"; cp -r "$FUORI/ipadui.host" "$FUORI/app" "$FUORI/app.prova" "$CP/"; trap 'rm -rf "$CP"' EXIT      # si puo' ricompilare mentre girano
set -m                                          # senza, i processi in sottofondo ignorano SIGINT e il ^C del terminale di prova non funziona
una() {
    local u="$FUORI/p_$1"; rm -rf "$u"; mkdir -p "$u/app" "$u/tmp"; cp "$CP/ipadui.host" "$u/"; cp -r "$CP/app/." "$u/app/"; cp -r "$CP/app.prova" "$u/"
    unshare -m -p -f -n --mount-proc --kill-child --map-current-user --keep-caps bash -c 'ip link set lo up; mount --bind "$1" "$2" && export TMPDIR="$2/tmp" && cd "$3" && python3 -I test/test_"$4".py "$2/ipadui.host" "$2" ${SHOTDIR:+"$SHOTDIR"}; exit $?' x "$u" "$FIX" "$SRC" "$1" >"$FUORI/$1.log" 2>&1
    echo $? >"$FUORI/$1.rc"
}
n=0; for t in "$@"; do rm -f "$FUORI/$t.rc"; if [ $n -ge "$J" ]; then wait -n; fi; una "$t" & n=$((n+1)); done; wait
male=0
for t in "$@"; do echo "-- $t: rc=$(cat "$FUORI/$t.rc") righe=$(wc -l <"$FUORI/$t.log")"; [ "$(cat "$FUORI/$t.rc")" = 0 ] || { male=1; grep -iv "^ok" "$FUORI/$t.log" | tail -${CODA:-12}; }; done
echo "fatto in $(( $(date +%s) - T0 )) s"; exit $male
