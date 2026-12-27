#!/usr/bin/env bash
# servizi.sh - sul PC, per l'iPad collegato via USB: Internet (porta 3128) e
# YouTube (3129). Avvio: ./servizi.sh; per fermarli: ./servizi.sh stop
# Rispondono solo a 192.168.7.2. Con un firewall attivo serve root per la regola,
# che e' temporanea (sparisce al riavvio del PC o con stop).
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; U="${SUDO_USER:-$(id -un)}"; ID="$(id -u "$U")"
D="/run/user/$ID"; [ -d "$D" ] || D=/tmp
RULE=(INPUT -s 192.168.7.2 -d 192.168.7.1 -p tcp --dport 3128:3129 -j ACCEPT)
come_utente() { if [ "$(id -u)" = 0 ] && [ "$U" != root ]; then runuser -u "$U" -- env XDG_RUNTIME_DIR="$D" HOME="$(getent passwd "$U" | cut -d: -f6)" "$@"; else "$@"; fi; }
if [ "${1:-}" = stop ]; then
    pkill -u "$U" -f "^python3 -I $HERE/sorgenti/servizi/(proxy|tubo)\.py"
    [ "$(id -u)" = 0 ] && iptables -D "${RULE[@]}" 2>/dev/null
    echo "  servizi fermati"; exit 0
fi
ip -4 addr show | grep -q ' 192\.168\.7\.1/' || { echo "  l'iPad non e' collegato (manca 192.168.7.1)"; exit 1; }
if [ "$(id -u)" = 0 ]; then iptables -C "${RULE[@]}" 2>/dev/null || iptables -I "${RULE[@]}"
elif systemctl is-active --quiet ufw firewalld; then echo "  firewall attivo: se l'iPad non naviga, usa sudo ./servizi.sh"; fi
avvia() {   # nome, porta, programma
    if ss -Hltn "src 192.168.7.1:$2" | grep -q .; then echo "  $1: gia' attivo"; return; fi
    rm -f "$D/ipad-$2.log"      # puo' essere di root, da un avvio precedente
    come_utente setsid python3 -I "$HERE/sorgenti/$3" >"$D/ipad-$2.log" 2>&1 </dev/null &
    for _ in $(seq 30); do ss -Hltn "src 192.168.7.1:$2" | grep -q . && { echo "  $1: attivo"; return; }; sleep .5; done
    echo "  $1: non partito, vedi $D/ipad-$2.log"
}
avvia "Internet per l'iPad" 3128 servizi/proxy.py
avvia "YouTube per l'iPad" 3129 servizi/tubo.py
# avviato dalla memoria interna, l'iPad non sa che ore sono
python3 -I "$HERE/sorgenti/desktop/ora.py" | sed "s/^/  /"
