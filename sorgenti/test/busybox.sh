#!/bin/sh
# busybox.sh - prepara il busybox dell'iPad da usare sul PC (con qemu-arm) nelle prove dei suoi script, e ne stampa il percorso.
# Quello del PC non basta: puo' avere comandi diversi.  QEMU = qemu-arm, se non e' nel PATH
set -e
S="$(cd "$(dirname "$0")/.." && pwd)"; . "$S/percorsi.sh"; D="${TMPDIR:-/tmp}/ipad-busybox-$(id -u)"; Q="${QEMU:-$(command -v qemu-arm-static || command -v qemu-arm || echo "$B/qemu/usr/bin/qemu-arm-static")}"
[ -x "$Q" ] || { echo "manca qemu-arm (pacchetto qemu-user)" >&2; exit 1; }
[ -f "$S/rootfs-overlay/bin/busybox" ] || python3 -I "$S/initramfs.py" prendi "${SISTEMA:-$S/../sistema}/initramfs.cpio.xz" >&2       # appena scaricati i sorgenti non c'e' ancora
if [ ! -x "$D/busybox" ] || ! cmp -s "$S/rootfs-overlay/bin/busybox" "$D/busybox.arm"; then
    mkdir -p "$D"; install -m755 "$S/rootfs-overlay/bin/busybox" "$D/busybox.arm"
    printf '#!/bin/sh\nexec "%s" -cpu cortex-a8 "%s" "$@"\n' "$Q" "$D/busybox.arm" >"$D/busybox~"; chmod 755 "$D/busybox~"; mv "$D/busybox~" "$D/busybox"
fi
echo "$D/busybox"
