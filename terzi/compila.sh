#!/usr/bin/env bash
# compila.sh [kernel busybox wifi browser browser-pc] - ricompila per l'iPad i programmi di altri autori scaricati da scarica.sh e li mette in
# sorgenti/rootfs-overlay. Senza nomi: i primi quattro; browser-pc serve solo alle prove sul PC. Per le app: MuPDF (Libri) con AppStorEight/pdf/mupdf.sh, FFmpeg
# (YouTube) con AppStorEight/youtube/ffmpeg.sh.
# Sul PC servono: gcc e make, arm-none-eabi-gcc (per il kernel), cmake, llvm-objcopy, gperf, flex, bison, bc, perl, python3, pkg-config; per
# browser-pc anche le librerie di sviluppo di curl, openssl, expat, libpng, libjpeg e freetype.
#   TERZI = un'altra cartella al posto di terzi/lavoro;  J = quanti lavori insieme
set -euo pipefail
QUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; S="$(cd "$QUI/../sorgenti" && pwd)"; . "$S/percorsi.sh"; T="$(realpath -m "$T")"; B="$T/browser"
R="${R:-$S/rootfs-overlay}"; J="${J:-$(nproc)}"; W="$T/wifi"; LOG="$T/log"; mkdir -p "$LOG" "$R/bin" "$R/lib/wifi" "$R/browser/res"

arm() { sh "$S/browser/arm-tool.sh" "$B"; A="$B/arm-tool/arm"; }      # zig come compilatore per l'iPad: arm-tool/arm-cc e gli altri
apri() {    # apri CARTELLA ARCHIVIO: la prima volta soltanto
    [ -e "$1" ] || { mkdir -p "$1.x"; tar xf "$2" -C "$1.x" --strip-components=1; mv "$1.x" "$1"; }
}
do_kernel() {
    if [ ! -e "$K612/.modificato" ]; then
        rm -rf "$K612"; apri "$K612" "$T/kernel612/linux-6.12.123.tar.xz"
        for p in "$S"/kernel612/*.patch; do patch -d "$K612" -p1 <"$p"; done; touch "$K612/.modificato"
    fi
    cmp -s "$S/kernel612/config" "$K612/.config" || cp "$S/kernel612/config" "$K612/.config"
    local M=(make -C "$K612" ARCH=arm CROSS_COMPILE=arm-none-eabi- KBUILD_BUILD_USER=ipad KBUILD_BUILD_HOST=linux KBUILD_BUILD_VERSION=1 KBUILD_BUILD_TIMESTAMP=2026-12-27 -j"$J")
    "${M[@]}" olddefconfig; "${M[@]}" zImage modules; "${M[@]}" INSTALL_HDR_PATH="$KHDR" headers_install
    for m in brcmutil/brcmutil brcmfmac/brcmfmac brcmfmac/wcc/brcmfmac-wcc; do
        arm-none-eabi-strip --strip-debug -o "$R/lib/wifi/${m##*/}.ko" "$K612/drivers/net/wireless/broadcom/brcm80211/$m.ko"; done
}
do_busybox() {
    arm; cp "$QUI/busybox.config" "$T/busybox/src/.config"
    export SOURCE_DATE_EPOCH="$(git -C "$T/busybox/src" log -1 --format=%ct)"      # non la data di oggi: da chiunque lo compili escono gli stessi byte
    local M=(make -C "$T/busybox/src" ARCH=arm CROSS_COMPILE="$B/arm-tool/arm-" CC="$A-cc" HOSTCC=gcc STRIP=true SKIP_STRIP=y -j"$J")
    "${M[@]}" oldconfig </dev/null; "${M[@]}" busybox; llvm-objcopy --strip-all "$T/busybox/src/busybox" "$R/bin/busybox"; chmod 755 "$R/bin/busybox"
}
do_wifi() {
    arm; apri "$W/src/libnl-3.12.0" "$W/dl/libnl-3.12.0.tar.gz"; apri "$W/src/wpa_supplicant-2.12.2" "$W/dl/wpa_supplicant-2.12.2.tar.gz"
    local F="-Os -ffunction-sections -fdata-sections -fno-sanitize=undefined"
    if [ ! -f "$W/inst/lib/libnl-genl-3.a" ]; then ( cd "$W/src/libnl-3.12.0"
        ./configure --host=arm-linux-musleabihf --prefix="$W/inst" --disable-shared --enable-static --disable-cli --disable-pthreads CC="$A-cc" AR="$A-ar" RANLIB="$A-ranlib" CFLAGS="$F"
        make -j"$J"; make install ); fi
    cp "$QUI/wpa_supplicant.config" "$W/src/wpa_supplicant-2.12.2/wpa_supplicant/.config"
    PKG_CONFIG_LIBDIR="$W/inst/lib/pkgconfig" CFLAGS="$F" LDFLAGS="-static -Wl,--gc-sections -Wl,-z,noexecstack -L$W/inst/lib" \
        make -C "$W/src/wpa_supplicant-2.12.2/wpa_supplicant" CC="$A-cc" wpa_supplicant wpa_cli -j"$J"
    for p in wpa_supplicant wpa_cli; do llvm-objcopy --strip-all "$W/src/wpa_supplicant-2.12.2/wpa_supplicant/$p" "$R/bin/$p"; chmod 755 "$R/bin/$p"; done
}
do_browser() { arm; J="$J" bash "$S/browser/build-arm.sh" "$B"; cp -r "$B/arm-out/browser/." "$R/browser/"; }
do_browser_pc() { bash "$S/browser/build-pc.sh" "$B"; }

[ $# -gt 0 ] || set -- kernel busybox wifi browser
[ -e "$T/browser/dl" ] && [ -e "$T/busybox/src" ] || { echo "Mancano i sorgenti: lancia prima $QUI/scarica.sh" >&2; exit 1; }
for n; do
    case $n in kernel|busybox|wifi|browser|browser-pc) ;; *) echo "non conosco $n" >&2; exit 1 ;; esac
    echo "== $n (circa $(case $n in kernel|browser) echo dieci minuti ;; *) echo un minuto ;; esac); quello che scrive e' in $LOG/$n.log"
    set +e; ( set -e; "do_${n//-/_}" ) >"$LOG/$n.log" 2>&1; r=$?; set -e         # con "( ... ) ||" il set -e di dentro non varrebbe
    [ $r = 0 ] || { tail -30 "$LOG/$n.log"; echo "$n: NON riuscito" >&2; exit 1; }
done
ls -l "$R/bin" "$R/lib/wifi"
