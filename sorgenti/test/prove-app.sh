#!/usr/bin/env bash
# prove-app.sh - prova sul PC i programmi e le parti per Internet delle app aggiuntive (l'interfaccia la prova prove.sh)
#   APP = la cartella con le app (AppStorEight/app; accanto ci sono musica/, video/, pdf/, foto/ e gli altri programmi)
#   MuPDF deve essere compilato anche per il PC: pdf/mupdf.sh pc
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."; S="$PWD"; . ./percorsi.sh; export APP="$(realpath "${APP:-app}")"; R="$(dirname "$APP")"; W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT; mkdir "$W/tmp"; export TMPDIR="$W/tmp"
gcc -O2 -w -I"$R" -o "$W/scacchi" test/test_scacchi.c && "$W/scacchi"
gcc -O1 -w -I"$MU/include" -o "$W/pdf.host" "$R/pdf/pdf.c" "$MU/build/pc/libmupdf.a" "$MU/build/pc/libmupdf-third.a" -ljpeg -lpng -lz -lm
python3 -I test/test_pdf_motore.py "$W/pdf.host"
python3 -I test/test_epub.py                  # gli EPUB (app/libri/motore.c), coi controlli di gcc
python3 -I test/test_google_rete.py           # l'account Google (browser/google.h) contro un Google finto
gcc -O2 -w -o "$W/musica.host" "$R/musica/musica.c" && mkdir "$W/mus" && python3 -I test/test_musica.py "$W/musica.host" "$W/mus"
gcc -O2 -w -o "$W/video.host" "$R/video/video.c" -ljpeg && mkdir "$W/video" && python3 -I test/test_video_locale.py "$W/video.host" "$W/video"
gcc -g -O1 -w -fsanitize=address,undefined -o "$W/cornice" "$R/cornice/cornice.c" -ljpeg -lpng -lm; gcc -g -O1 -w -fsanitize=address,undefined -o "$W/foto" "$R/foto/foto.c" -ljpeg -lpng
python3 -I test/test_cornice_prog.py "$W/cornice" "$W/foto" "$W/cor"
gcc -O2 -w -o "$W/scala" "$R/youtube/scala_prova.c" && "$W/scala" >/dev/null; gcc -g -O1 -w -fsanitize=address,undefined -o "$W/json" "$R/youtube/json_prova.c" && "$W/json"
L="libavformat libavcodec libavutil libcurl libjpeg libcrypto"
if pkg-config --exists $L 2>/dev/null; then  # YouTube, contro un server finto
    gcc -O2 -w -o "$W/yt" "$R/youtube/yt.c" $(pkg-config --cflags --libs $L) -lm -lpthread; python3 -I test/test_yt.py "$W/yt" "$W/ytp"; python3 -I test/test_yt_novita.py "$W/yt" "$W/ytn"; python3 -I test/test_yt_brani.py "$W/yt" "$W/ytb"
else echo "Senza FFmpeg per il PC (libavformat-dev e gli altri) non provo il programma di YouTube"; fi
gcc -g -O1 -w -fsanitize=address,undefined -o "$W/nv" "$R/navigatore/nv.c" -ljpeg; python3 -I test/test_navigatore_pc.py "$W/nv" "$W/navi"       # Chrome vero, se c'e'
python3 -I test/test_posta_pc.py "$W/nv" "$W/posta"      # Geary vero, se c'e'
echo "programmi e motori: tutto a posto"
