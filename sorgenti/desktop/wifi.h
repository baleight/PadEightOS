// wifi.h - schermata Wi-Fi di ipadui. Il lavoro lo fa /bin/wifi (wpa_supplicant
// e udhcpc); qui elenco delle reti, password e stato. Serve il kernel 6.12.
#ifndef WIFIBIN
#define WIFIBIN "/bin/wifi"
#endif
#define WF_MAX 9
#define WF_Y 122
#ifdef UI_TEST
#define WF_PAUSE 500
#else
#define WF_PAUSE 120000
#endif
#define WF_ROW 62
#define WF_KEEP 8                               // reti ricordate in wpa.conf, che /bin/memo salva: l'ultima scelta sta in cima
static struct wnet { char ssid[33]; int len, sig, sec, sav; } wn[WF_MAX];     // sec: 0 aperta, 1 WPA2, 2 non supportata; sav: ricordata
static int wf_n, wf_sel = -1, wf_pid, wf_fd = -1, wf_err, wf_pn; static char wf_msg[96] = "Tocca \"Cerca\" per vedere le reti", wf_ip[20], wf_pw[65];
static char wf_cur[33], wf_last[33], wf_bad[33];        // rete collegata, ultima scelta, ultima rifiutata (richiede la password)
static int wifi_on(void) { return exists(RUNDIR "/wifi.ok") || exists(RUNDIR "/wifi.pausa"); }  // anche se si sta riprendendo
static void wf_run(const char *cmd)
{
    char *av[] = {(char *)WIFIBIN, (char *)cmd, 0};
    if (wf_pid) return;
    if (!exists(WIFIBIN)) { strcpy(wf_msg, "Wi-Fi non installato"); wf_err = 1; return; }
    wf_err = 0; wf_pid = run_bg(av, &wf_fd);
}
static int wf_unesc(char *o, const char *s)     // nomi con \xHH come li scrive wpa_supplicant
{
    int n = 0;
    while (*s && n < 32) {
        if (*s != '\\') { o[n++] = *s++; continue; }
        s++;
        if (*s == 'x' && s[1] && s[2]) { int a = s[1] | 32, b = s[2] | 32; o[n++] = (a > '9' ? a - 'a' + 10 : a - '0') << 4 | (b > '9' ? b - 'a' + 10 : b - '0'); s += 3; }
        else if (*s) { o[n++] = *s == 'n' ? '\n' : *s == 'r' ? '\r' : *s == 't' ? '\t' : *s == 'e' ? 27 : *s; s++; }
    }
    o[n] = 0; return n;
}
static void wf_hex(char *o, const char *s) { *o = 0; for (; *s; s++, o += 2) snprintf(o, 3, "%c%c", "0123456789abcdef"[(unsigned char)*s >> 4], "0123456789abcdef"[*s & 15]); }
// Riscrive wpa.conf: in cima la rete ssid con le righe body (0 = la si toglie), poi le altre com'erano. got, se c'e', riceve le
// righe che la rete aveva gia'. write = 0 legge soltanto. Ritorna quante reti restano, o -1.
static int wf_store(const char *ssid, const char *body, char *got, int write)
{
    static char c[4096], o[4096]; char h[70], key[90], *b, *e, *l, *m; int n, k = 0;
    memset(c, 0, sizeof c); rdfile(RUNDIR "/wpa.conf", c, sizeof c); wf_hex(h, ssid); snprintf(key, sizeof key, " ssid=%s\n", h);
    n = snprintf(o, sizeof o, "ctrl_interface=/tmp/wpa\ncountry=IT\n"); if (got) *got = 0;
    if (body) { n += snprintf(o + n, sizeof o - n, "network={\n%s priority=1\n%s}\n", key, body); k = 1; }
    for (b = c; k < WF_KEEP && (b = strstr(b, "network={\n")); b = e) {
        if (!(e = strstr(b, "\n}"))) break;
        e += 2; if (*e == '\n') e++;
        m = strstr(b, key); if (m && m > e) m = 0;
        if (!m && n + (e - b) > (int)sizeof o - 16) break;
        for (l = b; l < e; ) {                  // riga per riga, senza la precedenza
            char *z = strchr(l, '\n'); int d = (z && z < e ? z + 1 : e) - l;
            if (!strncmp(l, " priority=", 10) || (m && l == m)) ;
            else if (!m) { memcpy(o + n, l, d); n += d; }
            else if (got && l > b && *l == ' ' && strlen(got) + d < 160) strncat(got, l, d);
            l += d;
        }
        if (!m) k++;
    }
    o[n] = 0;
    if (write) { if (put_file(RUNDIR "/wpa.conf", o, n)) return -1; my_syscall3(__NR_fchmodat, AT_FDCWD, RUNDIR "/wpa.conf", 0600); }        // ci sono le password
    return k;
}
static int wf_has(const char *ssid) { char g[170]; wf_store(ssid, 0, g, 0); return !!g[0]; }
static void wf_marks(void) { int i; for (i = 0; i < wf_n; i++) wn[i].sav = wf_has(wn[i].ssid); }
static void wf_line(char *l)
{
    char *f[5]; int i, k; struct wnet w;
    if (l[0] && l[1] == ' ') {
        if (l[0] == 'S' || l[0] == 'E') { strlcpy(wf_msg, l + 2, sizeof wf_msg); wf_err = l[0] == 'E'; if (wf_err) { wf_ip[0] = wf_cur[0] = 0; if (strstr(l, "password")) strlcpy(wf_bad, wf_last, sizeof wf_bad); } return; }
        if (l[0] == 'K') { strlcpy(wf_ip, l + 2, sizeof wf_ip); snprintf(wf_msg, sizeof wf_msg, "Collegato, indirizzo %s", wf_ip); wf_bad[0] = 0; return; }
        if (l[0] == 'N') { wf_unesc(wf_cur, l + 2); snprintf(wf_msg, sizeof wf_msg, "%s   •   indirizzo %s", wf_cur, wf_ip); return; }
    }
    for (i = 0, f[0] = l; i < 4; i++) { if (!(f[i+1] = strchr(f[i], '\t'))) return; *f[i+1]++ = 0; }        // bssid, frequenza, segnale, tipo, nome
    memset(&w, 0, sizeof w); w.len = wf_unesc(w.ssid, f[4]); w.sig = atoi(f[2]);
    if (!w.len || !w.ssid[0]) return;           // rete nascosta
    w.sec = strstr(f[3], "PSK") ? 1 : strstr(f[3], "WPA") || strstr(f[3], "RSN") || strstr(f[3], "WEP") ? 2 : 0;
    for (i = 0; i < wf_n; i++) if (wn[i].len == w.len && !memcmp(wn[i].ssid, w.ssid, w.len)) { if (wn[i].sig >= w.sig) return; memmove(wn + i, wn + i + 1, (wf_n - i - 1) * sizeof w); wf_n--; break; }
    for (i = 0; i < wf_n && wn[i].sig >= w.sig; i++);
    if (i >= WF_MAX) return;
    if (wf_n == WF_MAX) wf_n--;
    for (k = wf_n; k > i; k--) wn[k] = wn[k-1];
    wn[i] = w; wf_n++;
}
static void wf_tick(void)
{
    static char b[2048]; static int n; int r; char *s, *e;
    if (wf_fd < 0) return;
    while ((r = read(wf_fd, b + n, sizeof b - 1 - n)) > 0) {
        n += r; b[n] = 0;
        for (s = b; (e = strchr(s, '\n')); s = e + 1) { *e = 0; wf_line(s); }
        n -= s - b; memmove(b, s, n); if (n == (int)sizeof b - 1) n = 0;
        if (scr == S_WIFI) inval_all();
    }
    if (r == 0) { close(wf_fd); wf_fd = -1; n = 0; }
}
static void wf_reaped(int pid) { if (pid && pid == wf_pid) { wf_tick(); wf_pid = 0; wf_marks(); if (scr == S_WIFI) inval_all(); } }
static void wf_join(void)
{
    char g[170]; struct wnet *w = wn + wf_sel;
    if (wf_sel < 0 || wf_pid) return;
    if (!w->sec) strcpy(g, " key_mgmt=NONE\n");
    else if (wf_pn >= 8) snprintf(g, sizeof g, wf_pn == 64 ? " key_mgmt=WPA-PSK\n psk=%s\n" : " key_mgmt=WPA-PSK\n psk=\"%s\"\n", wf_pw);
    else { wf_store(w->ssid, 0, g, 0); if (wf_pn || !g[0]) { say("La password ha almeno 8 caratteri"); return; } }     // gia' ricordata
    if (wf_store(w->ssid, g, 0, 1) < 0) { say("Configurazione non scritta"); return; }
    strlcpy(wf_last, w->ssid, sizeof wf_last);
    wf_ip[0] = wf_cur[0] = 0; wf_sel = -1; strcpy(wf_msg, "Mi collego..."); wf_run("collega");
    if (w_pid) kill(w_pid, SIGTERM);            // il browser ripartira' con la rete giusta
}
static int wf_confirm(int act)
{
    int k;
    if (act != B_WFDEL) return 0;
    k = wf_store(wf_cur, 0, 0, 1); if (k < 0) { say("Configurazione non scritta"); return 1; }
    wf_ip[0] = wf_cur[0] = 0; wf_run(k ? "collega" : "spegni"); if (w_pid) kill(w_pid, SIGTERM);
    return 1;
}
// Sospesa da due minuti e a batteria: la radio si spegne; torna in circa un secondo al risveglio, o comunque entro un secondo
// dall'avvio dell'interfaccia. Se si ascolta qualcosa (musica, radio, YouTube) resta accesa.
static void wf_sleep(long slept)
{
    static char *av[] = {(char *)WIFIBIN, (char *)"pausa", 0};
    if (slept < WF_PAUSE || bat_st != 'D' || wf_pid || ap_suona() || exists(RUNDIR "/wifi.pausa") || !(exists(RUNDIR "/wifi.ok") || exists(RUNDIR "/wpa"))) return;
    run_bg(av, 0);
}
static void wf_wake(void) { if (!wf_pid && exists(RUNDIR "/wifi.pausa")) wf_run("riprendi"); }
static void wf_key(const struct keydef *k, int sp, int c)
{
    if (sp) { if (k->a == K_HIDE) { wf_sel = -1; inval_all(); } else if (k->a == K_DEL) { wf_pn = 0; wf_pw[0] = 0; } }
    else if (c == '\r') wf_join();
    else if (c == 127) { if (wf_pn) wf_pw[--wf_pn] = 0; }
    else if (c >= 32 && c < 127 && wf_pn < 64) { wf_pw[wf_pn++] = c; wf_pw[wf_pn] = 0; }
    inval(0, KBY - ADDR_H, W, ADDR_H);
}
static void wf_layout(void)
{
    int i;
    if (wf_cur[0]) nav(B_WFDEL, 292, 200, wf_pid ? ST_DIS : ST_TXT, SY_delete "  Dimentica");
    nav(B_WFSCAN, 560, 220, wf_pid ? ST_DIS : ST_ACC, wf_pid ? "Attendi..." : SY_wifi_find "  Cerca le reti");
    nav(B_WFOFF, 788, 228, wf_pid ? ST_DIS : ST_TXT, SY_wifi_off "  Spegni il Wi-Fi");
    if (wf_sel >= 0) add(B_WFGO, W - 164, KBY - ADDR_H + 8, 152, 44, wf_pn >= 8 ? ST_ACC : ST_OFF, "Collega");
    else for (i = 0; i < wf_n; i++) add(B_COL + i, 24, WF_Y + i * WF_ROW, W - 48, WF_ROW - 6, ST_ROW, 0);
}
static void wf_draw(void)
{
    static const char *ty[3] = {"aperta, senza password", "WPA2", "non supportata"}; int i, k; const struct font *f = &f_txt;
    i = wf_err ? C_WARN_BOX : wf_ip[0] ? C_PRIMARY_BOX : C_CARD; k = wf_err ? C_ON_WARN_BOX : wf_ip[0] ? C_ON_PRIMARY_BOX : C_ON_SURFACE;
    rrect(24, 48, W - 48, 60, 16, as_c[i], 256); sym(44, 66, wf_err ? SY_warning : SY_wifi, as_c[k]); text(f, 84, 48 + (60 - f->h) / 2, clip(f, wf_msg, W - 128), as_c[k]);
    if (wf_n) card(24, WF_Y - 4, W - 48, wf_n * WF_ROW + 2);
    for (i = 0; i < wf_n; i++) {
        int y = WF_Y + i * WF_ROW - 3, h = WF_ROW, in = i == wf_sel, bars = wn[i].sig > -55 ? 4 : wn[i].sig > -65 ? 3 : wn[i].sig > -75 ? 2 : 1, me = wf_ip[0] && !strcmp(wn[i].ssid, wf_cur); unsigned c = in ? C(ON_PRIMARY_BOX) : C(ON_SURFACE);
        if (in) rrect(28, y + 2, W - 56, h - 4, 12, C(PRIMARY_BOX), 256); else veil(B_COL + i, 28, y + 2, W - 56, h - 4, 12);
        if (i < wf_n - 1 && !in && i != wf_sel - 1) line(92, y + h - 1, W - 136);
        for (k = 0; k < 4; k++) rrect(46 + k * 8, y + 38 - k * 6, 5, 8 + k * 6, 2, k < bars ? c : C(OUTLINE_VAR), 256);
        text(f, 92, y + (h - f->h) / 2, clip(f, wn[i].ssid, W - 330), c); textr(&f_small, W - 76, y + (h - f_small.h) / 2, me ? "collegata" : wn[i].sav ? "ricordata" : ty[wn[i].sec], in ? c : me ? C(ACCENT) : C(ON_SURFACE_VAR));
        if (me) sym(W - 66, y + (h - 24) / 2, SY_check, C(ACCENT)); else if (wn[i].sec) sym_at(W - 63, y + (h - 18) / 2, 18, SY_lock, C(ON_SURFACE_VAR));
    }
    if (!wf_n && !wf_pid) empty(260, SY_wifi, "Cerca le reti qui intorno", "Le ultime otto reti usate restano ricordate: l'iPad si ricollega da solo.");
    if (wf_sel >= 0) {
        fill(0, KBY - ADDR_H, W, ADDR_H, C(BOX)); field_box(12, KBY - ADDR_H + 8, W - 188, 44, 12, 1);
        if (!wf_pn) { char t[80]; snprintf(t, sizeof t, "Password di %s", wn[wf_sel].ssid); text(f, 28, KBY - ADDR_H + 30 - f->h / 2, t, C(ON_SURFACE_VAR)); }
        else { const char *s = wf_pw; while (width(f, s) > W - 224) s++; text(f, 28, KBY - ADDR_H + 30 - f->h / 2, s, C(ON_SURFACE)); caret(30 + width(f, s), KBY - ADDR_H + 16, 28); }
    }
}
static int wf_action(int id)
{
    if (scr == S_WIFI && id >= B_COL && id < B_COL + WF_MAX) {
        int i = id - B_COL;
        if (i >= wf_n || wf_pid) return 1;
        if (wn[i].sec == 2) { say("Questo tipo di rete non è supportato"); return 1; }
        wf_sel = i; wf_pn = 0; wf_pw[0] = 0;
        if (!wn[i].sec || (wn[i].sav && strcmp(wn[i].ssid, wf_bad))) wf_join();
        inval_all(); return 1;
    }
    switch (id) {
    case B_WIFI: go(S_WIFI); wf_sel = -1; wf_run("stato"); break;
    case B_WFSCAN: wf_sel = -1; wf_n = 0; wf_run("cerca"); inval_all(); break;
    case B_WFDEL: ask(id, "Dimenticare questa rete?", 0, "Dimentica", 1); snprintf(dlg.l2, sizeof dlg.l2, "%s", wf_cur); break;
    case B_WFOFF: wf_sel = -1; wf_n = 0; wf_ip[0] = wf_cur[0] = 0; wf_run("spegni"); if (w_pid) kill(w_pid, SIGTERM); inval_all(); break;
    case B_WFGO: wf_join(); inval_all(); break;
    default: return 0;
    }
    return 1;
}
