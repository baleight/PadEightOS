#!/bin/bash
# icone.sh - prepara icone.raw e ../desktop/icone_dati.h: le icone di GleamOS (icone/*.svg), gia' disegnate a LATO punti, per il sistema (desktop/gleam.h).
# icone.raw: N immagini LATO x LATO in ARGB con l'alfa gia' moltiplicata; poi le maschere dell'Agenda, un byte a punto: 7 giorni GW x GH, 10 cifre CW x CH.
# Quelle che GleamOS ha fatto per un tipo di file stanno sulla sua piastra per le app senza icona, come fa lui ("+"). Vuole rsvg-convert e ImageMagick.
set -euo pipefail; cd "$(dirname "$0")"; L=104; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; F=${FONT:-Adwaita Sans}
#     nome dell'app            icona ("+": sulla piastra; "=": quadrata, senza il margine di quelle di Cutefish)
E=("Internet:chromium" "Posta:+message-rfc822" "YouTube:+video-x-generic" "Video:multimedia-video-player" "Foto:cutefish-preview" "Cornice:=wallpaper" "Musica:cutefish-music" "Libri:+application-epub+zip"
   "Giochi:input-gaming" "Agenda:calendar-dated" "Contatti:cs-user" "Note:text-editor" "Mappe:+application-x-osm+xml" "Notizie:+message-news" "Wiki:preferences-desktop-locale" "Orologio:cutefish-clock"
   "Calcolatrice:calc" "Disegno:preferences-color" "File:file-manager" "Rete:network-workgroup" "Sistema:preferences-system" "Monitor:utilities-system-monitor" "Terminale:terminal" "Pannello:cutefish-overview"
   "AppStorEight:=store" "Linux per iPad:8" ":cutefish-application-plate")
fai() { rsvg-convert -w $2 -h $2 "$1" -o "$3"; }
fai icone/cutefish-application-plate.svg $L $T/piastra.png; : >$T/raw; nomi=
for e in "${E[@]}"; do
    n=${e%%:*}; f=${e#*:}; nomi="$nomi\"$n\", "
    case $f in
    +*) fai "icone/${f#+}.svg" 70 $T/a.png; magick $T/piastra.png $T/a.png -gravity center -composite $T/b.png ;;
    =*) fai "icone/${f#=}.svg" 91 $T/a.png; magick -size ${L}x$L xc:none $T/a.png -gravity center -composite $T/b.png ;;
    8)  # il logo di PadEightOS sul suo quadrato scuro, come in logo/padeightos.jpg; la scritta, cosi' piccola, non si leggerebbe
        magick -size 91x91 gradient:'#34383d-#15181c' \( -size 91x91 xc:none -fill white -draw 'roundrectangle 0,0,90,90,24,24' \) -alpha off -compose CopyOpacity -composite $T/q.png
        magick logo/icona.png -crop 570x910+225+60 +repage -resize x74 $T/a.png; magick -size ${L}x$L xc:none $T/q.png -gravity center -composite $T/a.png -gravity center -composite $T/b.png ;;
    calendar-dated) sed '/<rect id="/d' icone/$f.svg >$T/c.svg; fai $T/c.svg $L $T/b.png ;;
    *) fai "icone/$f.svg" $L $T/b.png ;;
    esac
    magick $T/b.png -depth 8 \( +clone -alpha extract \) \( -clone 0 -background black -alpha remove -alpha off \) -delete 0 +swap -compose CopyOpacity -composite BGRA:- >>$T/raw
done
GW=72 GH=18 CW=26 CH=36
m() { magick -background black -fill white -font "$(fc-match -f '%{file}' "$F:$2")" -pointsize $3 -gravity center -size $4x$5 "label:$1" -colorspace gray -depth 8 GRAY:-; }
for g in Dom Lun Mar Mer Gio Ven Sab; do m $g medium 17 $GW $GH >>$T/raw; done
for g in 0 1 2 3 4 5 6 7 8 9; do m $g medium 43 $CW $CH >>$T/raw; done
[ $(stat -c %s $T/raw) = $((${#E[@]} * L * L * 4 + 7 * GW * GH + 10 * CW * CH)) ] || { echo "misure sbagliate" >&2; exit 1; }
cp $T/raw icone.raw
{ echo "// fatto da ../gleam/icone.sh: l'ordine e le misure di icone.raw"; echo "#define IG_L $L"; echo "#define IG_N ${#E[@]}                                // l'ultima e' la piastra vuota"; echo "#define IG_GW $GW"; echo "#define IG_GH $GH"; echo "#define IG_CW $CW"; echo "#define IG_CH $CH"; echo "#define IG_ROSSO 0xf24236                       // il giorno e il numero dell'Agenda: i colori sono in calendar-dated.svg"; echo "#define IG_NERO 0x3d3d3d"
  echo "static const char *const ig_nomi[IG_N] = {${nomi%, }};"; } >../desktop/icone_dati.h
ls -l icone.raw; gzip -9 -c icone.raw | wc -c
