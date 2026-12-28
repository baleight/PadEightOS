#!/usr/bin/env bash
# build-arm.sh CARTELLA - compila NetSurf e le sue librerie per l'iPad (ARMv7, musl, statico) con zig cc: il risultato e' in
# CARTELLA/arm-out/browser. Rilanciandolo ricompila solo i nostri file cambiati. Di solito lo lancia terzi/compila.sh, che prepara anche
#   CARTELLA/dl   gli archivi scaricati e controllati (terzi/scarica.sh);  CARTELLA/tool   zig 0.17.1
#   APP = la cartella di AppStorEight/app: compila anche le parti per Internet delle app, in CARTELLA/arm-gen/app (servono solo per provarle)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; B="$(realpath "$1")"
S="$B/arm-src"; P="$B/arm-inst"; T="$B/arm-tool"; G="$B/arm-gen"; J="${J:-6}"
mkdir -p "$S" "$P" "$G"
sh "$HERE/arm-tool.sh" "$B"
export SOURCE_DATE_EPOCH=1703721600      # al posto della data di oggi
export CC="$T/arm-cc" CXX="$T/arm-c++" AR="$T/arm-ar" RANLIB="$T/arm-ranlib"
export CFLAGS="-O2 -fno-sanitize=undefined -ffunction-sections -fdata-sections" CPPFLAGS="-I$P/include" LDFLAGS="-L$P/lib"
export PKG_CONFIG_LIBDIR="$P/lib/pkgconfig" PKG_CONFIG_PATH="$P/lib/pkgconfig"
un() { rm -rf "$S/$1"; mkdir -p "$S/$1"; tar xf "$B"/dl/$2 -C "$S/$1" --strip-components=1; cd "$S/$1"; }
passo() {
    [ ! -e "$P/.$1" ] || return 0; echo "== $1"; local r
    set +e; ( set -e; "do_$1" ) > "$B/arm-$1.log" 2>&1; r=$?; set -e; [ $r = 0 ] || { tail -30 "$B/arm-$1.log"; exit 1; }; touch "$P/.$1"
}
do_zlib()    { un zlib 'zlib-1.4.tar.xz'; ./configure --static --prefix="$P"; make -j$J libz.a; make install; }
do_openssl() { un openssl 'openssl-3.5.*.tar.gz'
    export CC=arm-cc AR=arm-ar RANLIB=arm-ranlib PATH="$T:$PATH"; unset CPPFLAGS LDFLAGS      # i percorsi di questo PC finirebbero dentro la libreria
    ./Configure linux-armv4 --prefix=/browser --libdir=lib --openssldir=/browser/ssl no-shared no-tests no-apps no-docs no-dso no-engine no-module \
        no-legacy no-dtls no-quic no-srp no-psk no-comp no-async no-sm2 no-sm3 no-sm4 no-aria no-camellia no-seed no-idea no-bf no-cast no-rc2 no-rc4 no-ml-dsa no-slh-dsa
    make -j$J build_libs; rm -rf "$P.ssl"; make install_dev DESTDIR="$P.ssl"; cp -r "$P.ssl/browser/." "$P/"; rm -rf "$P.ssl"
    sed -i "s|^prefix=.*|prefix=$P|" "$P"/lib/pkgconfig/{libcrypto,libssl,openssl}.pc; }
do_curl()    { un curl 'curl-8.24.0.tar.xz'
    ./configure --host=arm-linux-musleabihf --prefix="$P" --disable-shared --enable-static --with-openssl="$P" --with-zlib="$P" --without-libpsl --without-brotli --without-zstd \
        --without-libidn2 --without-nghttp2 --disable-ldap --disable-ftp --disable-file --disable-dict --disable-telnet --disable-tftp --disable-pop3 \
        --disable-gopher --disable-mqtt --disable-rtsp --disable-manual --disable-docs --disable-ntlm --disable-unix-sockets --disable-websockets --with-ca-bundle=/browser/res/ca-bundle
    make -j$J -C lib; make -C lib install; make -C include install; make install-pkgconfigDATA; }
do_expat()   { un expat 'expat-2.11.0.tar.xz'; ./configure --host=arm-linux-musleabihf --prefix="$P" --disable-shared --without-xmlwf --without-examples --without-tests --without-docbook; make -j$J; make install; }
do_png()     { un png 'libpng-v1.6.*.tar.gz'; ./configure --host=arm-linux-musleabihf --prefix="$P" --disable-shared --disable-tools --enable-arm-neon=no; make -j$J libpng16.la; make install-libLTLIBRARIES install-pkgincludeHEADERS install-nodist_pkgincludeHEADERS install-pkgconfigDATA install-data-hook install-exec-hook || make install; }
do_jpeg()    { un jpeg 'libjpeg-turbo-3.2.2.tar.gz'
    cmake -S . -B b -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=armv7 -DCMAKE_C_COMPILER="$CC" -DCMAKE_ASM_COMPILER="$CC" -DCMAKE_AR="$AR" -DCMAKE_RANLIB="$RANLIB" -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="$P" -DCMAKE_INSTALL_LIBDIR=lib -DENABLE_SHARED=0 -DENABLE_STATIC=1 -DWITH_TURBOJPEG=0 -DWITH_TOOLS=0 -DWITH_TESTS=0 -DWITH_SIMD=1
    cmake --build b -j$J; cmake --install b; }
do_freetype(){ un freetype 'freetype-VER-*.tar.gz'
    cmake -S . -B b -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=armv7 -DCMAKE_C_COMPILER="$CC" -DCMAKE_AR="$AR" -DCMAKE_RANLIB="$RANLIB" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$P" \
        -DCMAKE_INSTALL_LIBDIR=lib -DFT_DISABLE_ZLIB=1 -DFT_DISABLE_BZIP2=1 -DFT_DISABLE_PNG=1 -DFT_DISABLE_HARFBUZZ=1 -DFT_DISABLE_BROTLI=1
    cmake --build b -j$J; cmake --install b; }
do_netsurf() {
    local I="$S/netsurf/inst-framebuffer" F="$S/netsurf/netsurf/frontends/framebuffer" f="" v l; local ACC=("$CC" -fno-sanitize=undefined "-I$P/include" "-I$P/include/libpng16")
    [ -e "$F/ipad_gui.h" ] || un netsurf 'netsurf-all-3.11.tar.gz'; cd "$S/netsurf"; python3 -I "$HERE/applica.py" .
    python3 -I "$HERE/../desktop/moduli.py" nomi "$G" "${ACC[@]}"; cmp -s "$G/nomi.h" "$F/nomi.h" || cp "$G/nomi.h" "$F/"         # quello che il browser offre alle app
    [ ! -d "${APP:-}" ] || { rm -rf "$G/app"; python3 -I "$HERE/../desktop/moduli.py" motore "$G" "$G/app" "$(dirname "$APP"/*/scheda.txt | paste -sd,)" "${ACC[@]}"; }
    for v in SANS_SERIF:sans_serif SANS_SERIF_BOLD:sans_serif_bold SANS_SERIF_ITALIC:sans_serif_italic SANS_SERIF_ITALIC_BOLD:sans_serif_italic_bold \
        SERIF:serif SERIF_BOLD:serif_bold MONOSPACE:monospace MONOSPACE_BOLD:monospace_bold; do f="$f NETSURF_FB_FONT_${v%%:*}=${v#*:}.ttf"; done
    if [ ! -e "$I/.librerie" ]; then        # nsgenbind gira sul PC: si compila a parte, prima, con gcc
        mkdir -p "$I/bin" "$I/lib" "$I/include"
        env -u CC -u CXX -u AR -u RANLIB -u CFLAGS -u CPPFLAGS -u LDFLAGS make install -C buildsystem PREFIX="$I"
        env -u CC -u CXX -u AR -u RANLIB -u CFLAGS -u CPPFLAGS -u LDFLAGS make install -C nsgenbind PREFIX="$I" NSSHARED="$I/share/netsurf-buildsystem" WARNFLAGS='-Wall -Wno-error'
    fi
    export PKG_CONFIG_LIBDIR="$I/lib/pkgconfig:$P/lib/pkgconfig" PKG_CONFIG_PATH="$I/lib/pkgconfig:$P/lib/pkgconfig" PATH="$I/bin:$PATH"
    export CFLAGS="$CFLAGS -I$P/include -I$I/include"
    local M="HOST=arm-linux-musleabihf PREFIX=$I NSSHARED=$I/share/netsurf-buildsystem CC=$CC AR=$AR VARIANT=release"
    [ -e "$I/.librerie" ] || for l in libwapcaplet libparserutils libcss libhubbub libdom libnsbmp libnsgif librosprite libnsutils libutf8proc libnspsl libsvgtiny; do
        echo "-- $l"; make install -C $l $M WARNFLAGS='-Wall -Wno-error' -j$J; done
    touch "$I/.librerie"; for l in libnsfb libnsbmp libdom; do make install -C $l $M WARNFLAGS='-Wall -Wno-error' -j$J       # quelle che cambia applica.py
        [ ! "$I/lib/$l.a" -nt netsurf/nsfb ] || rm -f netsurf/nsfb; done                                  # il Makefile di NetSurf non guarda se sono nuove
    export LDFLAGS="-static -Wl,--gc-sections -L$P/lib -L$I/lib"         # dall'ambiente: il Makefile ci aggiunge le sue librerie
    make -C netsurf TARGET=framebuffer HOST=arm-linux-musleabihf PREFIX=/browser CC="$CC" AR="$AR" BUILD_CC=gcc PKG_CONFIG="pkg-config --static" NETSURF_FB_FONTLIB=freetype NETSURF_USE_NSLOG=NO \
        NETSURF_STRIP_BINARY=NO $f -j$J; }
for p in zlib openssl curl expat png jpeg freetype; do passo $p; done; rm -f "$P/.netsurf"; passo netsurf

O="$B/arm-out/browser"; rm -rf "$O"; mkdir -p "$O/res"; N="$S/netsurf/netsurf"
"$B/tool/zig" objcopy --strip-all "$N/nsfb" "$O/nsfb" 2>/dev/null || llvm-objcopy --strip-all "$N/nsfb" "$O/nsfb"; chmod 755 "$O/nsfb"
bash "$HERE/res.sh" "$N" "$O/res"
ls -l "$O"
