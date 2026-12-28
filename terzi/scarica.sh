#!/usr/bin/env bash
# scarica.sh [NOME...] - scarica dai siti dei loro autori i sorgenti che servono per ricompilare Linux per iPad 1, in terzi/lavoro, e ne
# controlla l'impronta SHA-256. Senza nomi: tutti (circa 380 MB). Poi compila.sh. Per installare non serve: Linux e' gia' pronto in sistema/.
#   TERZI = un'altra cartella al posto di terzi/lavoro
set -euo pipefail
T="${TERZI:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lavoro}"
BUSYBOX=a00ac5f13ca1643090c80202e460c69288e0c573
elenco() { cat <<'E'
zig browser/dl 3581863e3cbcfd0fce0efc682ce7e9e93da96668a977791d356a26d2a7e9b17a https://ziglang.org/download/0.17.1/zig-x86_64-linux-0.17.1.tar.xz
linux kernel612 392e4f76ff9c70efabf4dc6d35ed340934b8b8c58e1c02fe8e19c53d842d37d5 https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.123.tar.xz
libnl wifi/dl fc51ca7196f1a3f5fdf6ffd3864b50f4f9c02333be28be4eeca057e103c0dd18 https://github.com/thom311/libnl/releases/download/libnl3_12_0/libnl-3.12.0.tar.gz
wpa_supplicant wifi/dl 69355cba5418b1beefbb0ab1dee8516ad863b19abab942b22535b6cd113012c5 https://w1.fi/releases/wpa_supplicant-2.12.2.tar.gz
zlib browser/dl 4f11c512053d7bab8d9e9b89bde3575add3e4c50a383b42ef6cb837035fc5a7c https://github.com/madler/zlib/releases/download/v1.4/zlib-1.4.tar.xz
openssl browser/dl 809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03 https://github.com/openssl/openssl/releases/download/openssl-3.5.10/openssl-3.5.10.tar.gz
curl browser/dl fc2186817a3966cc99567da5d7284bcd5ed0538d654a634f666ebeeeebe4b174 https://curl.se/download/curl-8.24.0.tar.xz
expat browser/dl 61e7614b602201c28a189dafee78f5bceaee192bbde46a930752ff09cf5542fa https://github.com/libexpat/libexpat/releases/download/R_2_11_0/expat-2.11.0.tar.xz
libpng browser/dl 2540302a1844ad2b2b501977abecfa850f265f97b78f065a712ab4074a89f5b5 https://github.com/pnggroup/libpng/archive/refs/tags/v1.6.59.tar.gz libpng-v1.6.59.tar.gz
jpeg browser/dl 6d47c2b56790451c118a7a5d6a905c7a0f0ca51ba7adeaf5321f576d95ed385a https://github.com/libjpeg-turbo/libjpeg-turbo/releases/download/3.2.2/libjpeg-turbo-3.2.2.tar.gz
freetype browser/dl 87c7f1f8699b91e89f773f7dcfa505b044e1dae67f62a55d4e29c3afdcac4fb8 https://github.com/freetype/freetype/archive/refs/tags/VER-2-15-0.tar.gz freetype-VER-2-15-0.tar.gz
netsurf browser/dl 4dea880ff3c2f698bfd62c982b259340f9abcd7f67e6c8eb2b32c61f71644b7b https://download.netsurf-browser.org/netsurf/releases/source-full/netsurf-all-3.11.tar.gz
mupdf pdf/dl 4052527c5064dc15033f8c2d842665afd409be520c9f52945ef703e5dec9d3ea https://mupdf.com/downloads/archive/mupdf-1.28.7-source.tar.gz
ffmpeg ffmpeg/dl 8155bdaf6640bfcec206d543a152832d1737a225eb64edf7d9e4f912f0f04bac https://ffmpeg.org/releases/ffmpeg-8.1.4.tar.xz
roboto font d7598e12c5dbef095ff8272cfc55da0250bd07fbdecbac8a530b9b277872a134 https://raw.githubusercontent.com/google/fonts/6183fc0d26361f6ddfd6f6b7a736e1467c6d8a43/ofl/roboto/Roboto%5Bwdth%2Cwght%5D.ttf Roboto.ttf
simboli font 7e74e36533ccee12c2b81e75bfcf3ccf123d3bb7e7e46d65d94445f23db0c97c https://raw.githubusercontent.com/google/material-design-icons/10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7/variablefont/MaterialSymbolsRounded%5BFILL%2CGRAD%2Copsz%2Cwght%5D.ttf MaterialSymbolsRounded.ttf
simboli-nomi font a7404d9e5a1b63f496cf05ace45d386075886b5a7f123fba9f29527cb6006fde https://raw.githubusercontent.com/google/material-design-icons/10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7/variablefont/MaterialSymbolsRounded%5BFILL%2CGRAD%2Copsz%2Cwght%5D.codepoints MaterialSymbolsRounded.codepoints
E
}
[ $# -gt 0 ] || set -- $(elenco | cut -d' ' -f1) busybox
for n; do
    if [ "$n" = busybox ]; then                             # il sito non da' un archivio di questo punto della storia: si prende con git
        d="$T/busybox/src"; [ -d "$d/.git" ] || { rm -rf "$d"; git clone -q --shallow-since=2026-12-01 https://git.busybox.net/busybox "$d"; }
        git -C "$d" -c advice.detachedHead=false checkout -q "$BUSYBOX"; echo "busybox: $BUSYBOX"; continue
    fi
    r="$(elenco | grep "^$n ")" || { echo "non conosco $n: c'e' $(elenco | cut -d' ' -f1 | tr '\n' ' ')busybox" >&2; exit 1; }
    read -r _ dove sha url nome <<<"$r"; f="$T/$dove/${nome:-${url##*/}}"; mkdir -p "$T/$dove"
    if [ ! -f "$f" ]; then echo "$n: scarico $url"; curl -fL --retry 3 -sS -o "$f.parte" "$url"; mv "$f.parte" "$f"; fi
    echo "$sha  $f" | sha256sum -c --quiet || { echo "$f e' rovinato o diverso: cancellalo e riprova" >&2; exit 1; }
    echo "$n: a posto"
done
