#!/bin/sh
# arm-tool.sh CARTELLA - scrive in CARTELLA/arm-tool i comandi arm-cc, arm-c++, arm-ar, arm-ranlib: zig (CARTELLA/tool) che compila per l'iPad
set -e
B="$(cd "$1" && pwd)"; T="$B/arm-tool"; F="-target arm-linux-musleabihf -mcpu=cortex_a8"; mkdir -p "$T"
[ -x "$B/tool/zig" ] || { mkdir -p "$B/tool"; tar xf "$B"/dl/zig-*.tar.xz -C "$B/tool" --strip-components=1; }      # scaricato da terzi/scarica.sh
export ZIG_GLOBAL_CACHE_DIR="$B/zig-cache" ZIG_LOCAL_CACHE_DIR="$B/zig-cache"
scrivi() { cat >"$T/$1~"; chmod 755 "$T/$1~"; cmp -s "$T/$1~" "$T/$1" && rm "$T/$1~" || mv "$T/$1~" "$T/$1"; }
Z="export ZIG_GLOBAL_CACHE_DIR=\"$B/zig-cache\" ZIG_LOCAL_CACHE_DIR=\"$B/zig-cache\""
for t in cc c++; do         # zig non accetta -march insieme a -mcpu, ne' --trace
    printf '#!/bin/bash\n%s\na=(); for x; do case $x in -march=*|-Wl,--trace) ;; *) a+=("$x") ;; esac; done\nexec "%s/tool/zig" %s %s "${a[@]}"\n' "$Z" "$B" $t "$F" | scrivi arm-$t; done
for t in ar ranlib; do printf '#!/bin/sh\n%s\nexec "%s/tool/zig" %s "$@"\n' "$Z" "$B" $t | scrivi arm-$t; done
