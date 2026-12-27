# percorsi.sh - dove stanno i sorgenti e gli attrezzi di terzi che servono per compilare. Gli script mettono in S questa cartella e poi lo
# leggono con ". percorsi.sh". Li prepara terzi/scarica.sh in terzi/lavoro; ogni variabile si puo' cambiare prima di lanciare uno script.
T="${TERZI:-$S/../terzi/lavoro}"
NOLIBC="${NOLIBC:-$S/nolibc}"                           # la piccola libreria C di Linux: i programmi del sistema non ne usano altre
KHDR="${KHDR:-$T/khdr}"                                 # gli header del kernel (make headers_install)
K612="${K612:-$T/kernel612/linux-6.12}"                 # il kernel, con le modifiche di kernel612/
B="${B:-$T/browser}"                                    # zig, le librerie e NetSurf (browser/build-arm.sh)
NSFB="${NSFB:-$B/host/netsurf/nsfb}"; RES="${RES:-$B/res}"; export NSFB RES    # lo stesso NetSurf per il PC, e i suoi file: per le prove
MU="${MU:-$T/pdf/src/mupdf-1.28.7-source}"              # MuPDF (pdf/mupdf.sh)
ZIG_GLOBAL_CACHE_DIR="$B/zig-cache"; ZIG_LOCAL_CACHE_DIR="$B/zig-cache"; export ZIG_GLOBAL_CACHE_DIR ZIG_LOCAL_CACHE_DIR
