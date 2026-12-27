#!/usr/bin/env bash
# prove-app.sh - prova sul PC i programmi e le parti per Internet delle app aggiuntive (l'interfaccia la prova prove.sh)
#   APP = la cartella con le app (AppStorEight/app; accanto ci sono musica/, video/, pdf/, foto/)
#   MuPDF deve essere compilato anche per il PC: pdf/mupdf.sh pc
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."; S="$PWD"; . ./percorsi.sh; export APP="$(realpath "${APP:-app}")"; R="$(dirname "$APP")"; W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT; mkdir "$W/tmp"; export TMPDIR="$W/tmp"
gcc -O2 -w -I"$R" -o "$W/scacchi" test/test_scacchi.c && "$W/scacchi"
gcc -O1 -w -I"$MU/include" -o "$W/pdf.host" "$R/pdf/pdf.c" "$MU/build/pc/libmupdf.a" "$MU/build/pc/libmupdf-third.a" -ljpeg -lpng -lz -lm
python3 -I test/test_pdf_motore.py "$W/pdf.host"
python3 -I test/test_epub.py                  # gli EPUB (app/libri/motore.c), coi controlli di gcc
python3 -I test/test_posta_rete.py            # la posta (app/posta/motore.c) contro un server finto
gcc -O2 -w -o "$W/musica.host" "$R/musica/musica.c" && mkdir "$W/mus" && python3 -I test/test_musica.py "$W/musica.host" "$W/mus"
gcc -O2 -w -o "$W/video.host" "$R/video/video.c" -ljpeg && mkdir "$W/video" && python3 -I test/test_video_locale.py "$W/video.host" "$W/video"
echo "programmi e motori: tutto a posto"
