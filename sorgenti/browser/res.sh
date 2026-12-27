#!/usr/bin/env bash
# res.sh NETSURF USCITA - mette in USCITA quello che NetSurf legge quando parte: fogli di stile (con pagine.css), scritte in italiano,
# opzioni, certificati di Mozilla e caratteri Liberation. Lo usano build-arm.sh e build-pc.sh.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; R="$1/frontends/framebuffer/res"; O="$2"; mkdir -p "$O"
for f in adblock default internal quirks; do install -m644 "$R/$f.css" "$O/$f.css"; done; cat "$HERE/pagine.css" >>"$O/internal.css"
install -m644 "$R/it/Messages" "$HERE/Choices" "$O/"
install -m644 "${CERTIFICATI:-/etc/ssl/certs/ca-certificates.crt}" "$O/ca-bundle"      # il nome cambia da un Linux all'altro
for p in sans_serif=Sans-Regular sans_serif_bold=Sans-Bold sans_serif_italic=Sans-Italic sans_serif_italic_bold=Sans-BoldItalic serif=Serif-Regular serif_bold=Serif-Bold monospace=Mono-Regular monospace_bold=Mono-Bold; do
    install -m644 "${FONTS:-/usr/share/fonts/liberation}/Liberation${p#*=}.ttf" "$O/${p%%=*}.ttf"; done
