#!/usr/bin/env bash
# build-pc.sh CARTELLA - compila per il PC lo stesso NetSurf dell'iPad, per le prove (test_schede, test_scarica...): CARTELLA/host/netsurf/nsfb.
# Rilanciandolo ricompila solo cio' che e' cambiato. APP = la cartella di AppStorEight/app: compila anche le parti per Internet delle app,
# in CARTELLA/host/app. EXTRA = opzioni in piu' per gcc
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; B="$(realpath "$1")"; H="$B/host"; I="$H/inst-framebuffer"; F="$H/netsurf/frontends/framebuffer"; M="$HERE/../desktop/moduli.py"
export APP="${APP:-$HERE/../app}"
O=(TARGET=framebuffer NETSURF_FB_FONTLIB=freetype NETSURF_USE_NSLOG=NO)
for v in sans_serif sans_serif_bold sans_serif_italic sans_serif_italic_bold serif serif_bold monospace monospace_bold; do O+=("NETSURF_FB_FONT_${v^^}=$v.ttf"); done
[ -d "$H" ] || { mkdir -p "$H.x"; tar xf "$B/dl/netsurf-all-3.11.tar.gz" -C "$H.x" --strip-components=1; mv "$H.x" "$H"; }
cd "$H"; python3 -I "$HERE/applica.py" .
python3 -I "$M" nomi "$H/gen" gcc; cmp -s gen/nomi.h "$F/nomi.h" || cp gen/nomi.h "$F/"
[ ! -d "$APP" ] || python3 -I "$M" motore "$H/gen" "$H/app" "$(dirname "$APP"/*/scheda.txt | paste -sd,)" gcc ${EXTRA:-}
[ -x "$I/bin/nsgenbind" ] && [ -f "$I/lib/libnsfb.a" ] || make "${O[@]}" PREFIX=/browser WARNFLAGS='-Wall -W -Wno-error' -j"${J:-6}"
for l in libnsbmp libdom; do make install -C $l PREFIX="$I" NSSHARED="$I/share/netsurf-buildsystem" WARNFLAGS='-Wall -W -Wno-error' -j"${J:-6}" >/dev/null; [ ! "$I/lib/$l.a" -nt netsurf/nsfb ] || rm -f netsurf/nsfb; done      # quelle che cambia applica.py
export PKG_CONFIG_PATH="$I/lib/pkgconfig" PATH="$I/bin:$PATH" CFLAGS="-O1 -g -I$I/include" LDFLAGS="-L$I/lib"
nice make -C netsurf "${O[@]}" PREFIX=/browser -j"${J:-6}"
bash "$HERE/res.sh" netsurf "$B/res"; ls -l netsurf/nsfb
