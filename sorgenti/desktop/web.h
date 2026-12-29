// web.h - app Internet di ipadui. Il motore e' NetSurf (/browser/nsfb), un
// processo a parte: disegna la pagina in un file condiviso, riceve comandi su
// stdin e manda eventi sul descrittore 3 (vedi ../browser/ipad_gui.h).
#ifndef NSDIR
#define NSDIR "/browser"
#endif
#ifndef PROXY_IP
#define PROXY_IP PC_IP
#endif
#define TUBE "http://" PROXY_IP ":3129"         // ricerca di YouTube, servita dal PC
#define PG_H (NAVY - TOPH)                      // altezza della pagina: 676, in verticale 932
#define PG_AREA (768 * 932)                     // pixel dei file condivisi: basta per entrambi i versi
#define FAVS DOCDIR "/preferiti.txt"
#define HOMEPG RUNDIR "/inizio.html"            // come la vede il browser; noi la scriviamo in WTMP
static int v_left;                              // YouTube: appena usciti da un filmato, il browser sta tornando ai risultati
static int w_pid, w_in = -1, w_ev = -1, w_load, w_back, w_fwd, w_pos, w_max;
static int w_ck, w_cy, w_ch, w_kbd, w_edit, w_sel, w_off;       // cursore nella pagina; tastiera; barra indirizzo
static int w_zp = 100, w_zk = 256, w_zd, w_zax, w_zay, w_zmx, w_zmy; static long w_zt;   // due dita: ingrandimento; anteprima finche' il browser non ha ridisposto
static int w_touch, w_drag, w_axis, w_wx, w_wy, w_v; static long w_sent, w_vt, w_born;  // gesto; scorrimento da inviare
static unsigned *w_px; static int w_pw; static char w_url[1024], w_title[128];
static unsigned short w_ad[400]; static int w_an;               // indirizzo in scrittura
static int w_nav; static char w_url1[1024];     // aperto da un'altra app: la pagina a cui si e' arrivati, da cui "Indietro" ci riporta (torna.h); w_nav: poi se n'e' aperta un'altra
#define W_HTTP (!strncmp(w_url, "http", 4) && strncmp(w_url, TUBE, sizeof TUBE - 1))
static int w_hold; static void w_held(char t, const char *s);   // dito fermo (copy.h): 1 si aspetta il browser, 2 si sceglie, 3 e 4 c'e' il menu, 5 niente
static int dl_st, dl_tot, dl_got; static char dl_name[128];     // un file che si scarica (down.h): 1 arriva, 2 c'e', 3 non e' arrivato (dl_name: il motivo); KB
#define DL_H 60                                 // la sua striscia, in fondo alla pagina
#define DL_ON (dl_st && !w_edit && !w_kbd)
static void dl_event(const char *s); static void dl_layout(void); static void dl_draw(void); static void dl_gone(void);
static void w_homepage(void);
#include "webconf.h"
static long w_bl; static int w_vuota;               // quando guardare se la pagina caricata e' rimasta vuota; e lo e'
static int w_bot(void) { return w_edit ? KBY - ADDR_H : w_kbd ? KBY : dl_st ? NAVY - DL_H : NAVY; }
static int toast_up(void) { return scr == S_WEB && DL_ON ? DL_H : 0; }
static void w_page(void) { inval(0, W_TOP, W, w_bot() - W_TOP); }
static void w_cmd(const char *s) { if (w_in >= 0) write(w_in, s, strlen(s)); }
static int fav_has(const char *u)
{
    int n = rdfile(FAVS, io, sizeof io), l = strlen(u); const char *p = io; (void)n;
    while (*p) { const char *e = strchr(p, '\n'); int k = e ? e - p : (int)strlen(p); if (k >= l && !strncmp(p, u, l) && (k == l || p[l] == '\t')) return 1; if (!e) break; p = e + 1; }
    return 0;
}
static int esc(char *o, int max, const char *s, int l)          // testo per HTML
{
    int n = 0;
    for (; l-- > 0 && *s && n < max - 8; s++) { if (*s == '<' || *s == '>' || *s == '&' || *s == '"' || *s == '\'') n += snprintf(o + n, 8, "&#%d;", *s); else o[n++] = *s; }
    o[n] = 0; return n;
}
// Le ultime pagine viste, nella pagina iniziale. Solo in RAM: chiudendo Internet dalle app recenti l'elenco si svuota.
#define HI_N 8
static struct { char u[400], t[100]; } hi[HI_N]; static int hi_n, hi_tit;       // hi_tit: e' arrivato il titolo (di un file che si scarica non arriva mai)
static void hi_add(void)                        // la pagina appena caricata va in cima
{
    int i;
    if (!hi_tit || strncmp(w_url, "http", 4) || !strncmp(w_url, TUBE, sizeof TUBE - 1) || strlen(w_url) >= sizeof hi[0].u || !w_title[0]) return;
    for (i = 0; i < hi_n && strcmp(hi[i].u, w_url); i++) ;
    if (i == hi_n) { if (hi_n < HI_N) hi_n++; else i--; }
    memmove(hi + 1, hi, i * sizeof hi[0]); strcpy(hi[0].u, w_url); strlcpy(hi[0].t, w_title, sizeof hi[0].t);
    for (i = strlen(hi[0].t); i > 0 && (w_title[i] & 0xC0) == 0x80; i--) hi[0].t[i-1] = 0;       // senza mezze lettere in fondo
}
static const unsigned *w_hc;                    // con quali colori sono scritte la pagina iniziale e quelle qui sotto
static const char *hx(unsigned c)               // un colore, per i fogli di stile: valgono gli ultimi sedici
{
    static char b[16][8]; static int i; char *q = b[i = (i + 1) & 15]; int j;
    for (j = 0; j < 6; j++) q[j] = "0123456789abcdef"[c >> (20 - 4 * j) & 15];
    return q;
}
// I colori del tema nelle pagine d'errore del browser (internal.css, con altre righe in fondo) e in quelle che il PC prepara per YouTube, che hanno la
// classe ipad8 (user.css, che per gli altri siti non cambia niente). NetSurf li cerca prima qui che in NSDIR/res, se ci sono gia' quando parte.
#define WCSS WTMP "/.netsurf"
static void w_css(void)
{
    const char *fo = hx(C(SURFACE)), *te = hx(C(ON_SURFACE)), *ca = hx(C(CARD)), *bo = hx(C(BOX_HIGHEST)), *pr = hx(C(PRIMARY)), *sp = hx(C(ON_PRIMARY)), *ac = hx(C(ACCENT)), *va = hx(C(ON_SURFACE_VAR)), *sb = hx(C(SECONDARY_BOX)), *ss = hx(C(ON_SECONDARY_BOX));
    int n = rdfile(NSDIR "/res/internal.css", io, 40000);
    my_syscall2(__NR_mkdir, WCSS, 0755);
    if (n > 0) put_file(WCSS "/internal.css", io, n + snprintf(io + n, 2000, "\nhtml,.ns-even-bg{background-color:#%s}body,.ns-even-fg,.ns-odd-fg,.ns-odd-fg-bad{color:#%s}h1,form,h1.ns-odd-bg,h1.ns-even-bg{background-color:#%s}.ns-odd-bg{background-color:#%s}"
        ".ns-even-fg-faded,.ns-odd-fg-faded{color:#%s}.ns-border{border-color:#%s}a{color:#%s}#buttons input,input.default-action,#buttons input#back{background-color:#%s;color:#%s}#buttons input.default-action,#buttons input#retry{background-color:#%s;color:#%s}\n",
        fo, te, ca, bo, va, hx(C(OUTLINE_VAR)), ac, sb, ss, pr, sp));
    n = snprintf(io, 2000, ".ipad8{background-color:#%s!important;color:#%s!important}.ipad8 h1{color:#%s!important}.ipad8 a{color:#%s!important}.ipad8 table{background-color:#%s!important}.ipad8 small{color:#%s!important}"
        ".ipad8 input{background-color:#%s!important;color:#%s!important;border-color:#%s!important}.ipad8 input.v{background-color:#%s!important;color:#%s!important;border-color:#%s!important}\n", fo, te, ac, te, ca, va, bo, te, bo, pr, sp, pr);
    put_file(WCSS "/user.css", io, n);
}
static void w_homepage(void)
{
    static char h[70000]; const char *p = io, *te = hx(C(ON_SURFACE)), *bo = hx(C(BOX_HIGHEST)), *pr = hx(C(PRIMARY)); int n, k = 0, e0 = ws_eg == WE_GOOGLE ? WE_DDG : ws_eg;
    if (w_hc != as_c) { w_css(); w_hc = as_c; }
    rdfile(FAVS, io, sizeof io);
    n = snprintf(h, sizeof h, "<!doctype html><html lang=it><meta charset=utf-8><title>Pagina iniziale</title><style>"
        "body{font-family:sans-serif;margin:50px 10%%;background:#%s;color:#%s}h1{font-size:34px;margin:0 0 24px}h2{font-size:22px;margin:40px 0 12px}"
        "input{font-size:22px;padding:10px;background:#%s;color:#%s;border:2px solid #%s}input.v{background:#%s;color:#%s;border-color:#%s}a{color:#%s;text-decoration:none}p.f{background:#%s;margin:0 0 10px;padding:14px 18px;font-size:20px}</style>"
        "<h1>Internet</h1><form action=\"%s\" method=get>%s<input type=text name=%s size=36> <input class=v type=submit value=\"Cerca\"></form><h2>Preferiti</h2>\n",
        hx(C(SURFACE)), te, bo, te, bo, pr, hx(C(ON_PRIMARY)), pr, hx(C(ACCENT)), hx(C(CARD)), ws_e[e0].form, ws_e[e0].hide, ws_e[e0].field);
    while (*p && n < 40000 - 6000) {
        const char *e = strchr(p, '\n'), *t; int l = e ? e - p : (int)strlen(p), u;
        for (u = 0; u < l && p[u] != '\t'; u++);
        t = u < l ? p + u + 1 : p;
        if (u) { n += snprintf(h + n, 32, "<p class=f><a href=\""); n += esc(h + n, 3000, p, u); n += snprintf(h + n, 8, "\">"); n += esc(h + n, 1000, t, l - (t - p)); n += snprintf(h + n, 8, "</a>\n"); k++; }
        if (!e) break; p = e + 1;
    }
    if (!k) n += snprintf(h + n, 200, "<p class=f><a href=\"https://it.wikipedia.org/\">Wikipedia</a>\n<p class=f><a href=\"https://www.debian.org/\">Debian</a>\n<p>Tocca \"Preferito\" per aggiungere qui la pagina aperta.\n");
    for (k = 0; k < hi_n; k++) {
        n += snprintf(h + n, 64, k ? "<p class=f><a href=\"" : "<h2>Viste di recente</h2>\n<p class=f><a href=\""); n += esc(h + n, 2500, hi[k].u, 1 << 20); n += snprintf(h + n, 8, "\">"); n += esc(h + n, 700, hi[k].t, 1 << 20); n += snprintf(h + n, 8, "</a>\n");
    }
    put_file(WTMP "/inizio.html", h, n);
}
static void fav_tog(const char *u, const char *t)       // aggiunge o toglie questa pagina (anche quella di Chrome)
{
    static char o[60000]; const char *p = io; int n = 0, had = fav_has(u), l = strlen(u);
    if (!strncmp(u, "file:", 5) || !strncmp(u, "about:", 6) || !l) { say("Questa pagina non si può aggiungere"); return; }
    rdfile(FAVS, io, sizeof io);
    while (*p && n < 50000) { const char *e = strchr(p, '\n'); int k = e ? e - p : (int)strlen(p);
        if (k && k < 4000 && !(k >= l && !strncmp(p, u, l) && (k == l || p[l] == '\t'))) { memcpy(o + n, p, k); n += k; o[n++] = '\n'; }
        if (!e) break; p = e + 1; }
    if (!had) n += snprintf(o + n, 1400, "%s\t%s\n", u, t[0] ? t : u);
    if (put_file(FAVS, o, n)) say("Salvataggio non riuscito"); else say(had ? "Tolta dai preferiti" : "Aggiunta ai preferiti");
    fav_ch++; w_homepage(); inval(0, NAVY, W, NAVH); if (ws_bar) inval(0, TOPH, W, WB_H);
}
static void w_fav(void) { fav_tog(w_url, w_title); }
static void w_close(void) { if (w_in >= 0) close(w_in); if (w_ev >= 0) close(w_ev); w_in = w_ev = -1; w_hold = w_load = w_ck = w_kbd = w_off = w_v = w_wx = w_wy = w_back = w_fwd = 0; w_zk = 256; w_zt = 0; }
// Avvia un programma con stdin e descrittore 3 collegati a noi. Restituisce il PID o 0.
static int spawn(char **av, char **ev, const char *log, int *in, int *out)
{
    int a[2], b[2], n, pid; const struct gb *g = sp_gabbia ? sp_gabbia : gb_chiesta(ev);
    if (pipe(a)) return 0;
    if (pipe(b)) { close(a[0]); close(a[1]); return 0; }
    if (!(pid = fork())) {
        my_syscall5(__NR_prctl, 1, SIGKILL, 0, 0, 0);       // muore con l'interfaccia, anche se era fermo (schermo spento)
        if ((n = open("/proc/self/oom_score_adj", O_WRONLY)) >= 0) { write(n, "800", 3); close(n); }    // se manca memoria, si chiude lui
        my_syscall1(__NR_nice, 5);
        n = open(log, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        a[0] = my_syscall3(__NR_fcntl, a[0], F_DUPFD, 10); b[1] = my_syscall3(__NR_fcntl, b[1], F_DUPFD, 10); n = my_syscall3(__NR_fcntl, n, F_DUPFD, 10);
        dup2(a[0], 0); dup2(n, 1); dup2(n, 2); dup2(b[1], 3);
        for (n = 4; n < 64; n++) close(n);
        pipe_sig(0);
        if (g) gabbia(g);
        execve(av[0], av, ev);
        _exit(127);
    }
    close(a[0]); close(b[1]);
    if (pid < 0) { close(a[1]); close(b[0]); return 0; }
    *in = a[1]; *out = b[0];
    my_syscall3(__NR_fcntl, *in, F_SETFD, FD_CLOEXEC); my_syscall3(__NR_fcntl, *out, F_SETFD, FD_CLOEXEC);
    my_syscall3(__NR_fcntl, *in, F_SETFL, O_NONBLOCK); my_syscall3(__NR_fcntl, *out, F_SETFL, O_NONBLOCK);
    return pid;
}
#include "tabs.h"
static void w_start(const char *url)
{
    static char *av[] = {(char *)NSDIR "/nsfb", (char *)"--http_proxy=1", (char *)"--http_proxy_host=" PROXY_IP, (char *)"--http_proxy_port=3128", (char *)"--http_proxy_noproxy=localhost," PROXY_IP,
        0, 0, (char *)"-f", (char *)"ipad", (char *)"-w", 0, (char *)"-h", 0, 0, 0}; static char sw[8], sh_[8];
    static char *ev[] = {(char *)"NSIPAD_SHM=" RUNDIR "/web.fb", (char *)"NETSURFRES=" NSDIR "/res", (char *)"HOME=" RUNDIR, (char *)"PATH=/bin", 0};
    if (w_pid || !exists(av[0])) return;
    snprintf(sw, sizeof sw, "%d", W); snprintf(sh_, sizeof sh_, "%d", W_PH); av[10] = sw; av[12] = sh_; w_pw = W; av[13] = (char *)url;
    av[5] = (char *)(ws_js ? "--enable_javascript=1" : "--enable_javascript=0"); av[6] = (char *)(ws_fs == 2 ? "--font_size=200" : ws_fs ? "--font_size=170" : "--font_size=140"); w_bl = w_vuota = 0; av[1] = (char *)(wifi_on() ? "--http_proxy=0" : "--http_proxy=1");   // col Wi-Fi il PC non serve
    w_homepage(); unlink(WTMP "/web.fb"); gb_file(GB_BROWSER, WTMP "/web.fb", 0); gb_file(GB_BROWSER, WTMP "/web.clip", 0); gb_file(GB_BROWSER, WTMP "/web.img", 0); gb_file(GB_BROWSER, WTMP "/scarico", 1);
    if (w_px) { my_syscall2(__NR_munmap, w_px, PG_AREA * 4); w_px = 0; }
    sp_gabbia = GB_BROWSER; w_pid = spawn(av, ev, RUNDIR "/web.log", &w_in, &w_ev); sp_gabbia = 0; if (!w_pid) return;
    w_load = 1; w_url[0] = w_title[0] = 0; w_born = t_ms; w_zp = 100; wt_boot(url);
}
static void w_reaped(int pid)
{
    if (pid != w_pid || !pid) return;
    w_pid = 0; w_close(); dl_gone();
    if (scr == S_TABS) go(S_WEB);
    if (scr != S_WEB) return;
    inval_all();
    if (ws_re[0]) { static char u[1024]; strlcpy(u, ws_re, sizeof u); ws_re[0] = 0; w_start(u); return; }      // l'abbiamo chiuso noi: impostazioni nuove
    if (t_ms - w_born > 15000) { w_start("file://" HOMEPG); say("Il browser si è chiuso: l'ho riavviato"); }
}
static void w_view(void)                        // il campo in cui si scrive resta sopra la tastiera. Si rifa' tornando qui (go): da un'altra schermata w_bot() e' quello della sua tastiera
{
    int o = w_ck && w_kbd && !w_edit ? imax(0, imin(w_cy + w_ch + 24 - (w_bot() - W_TOP), W_PH - (w_bot() - W_TOP))) : 0;
    if (o != w_off) { w_off = o; w_page(); }
}
static void w_resize(void)                      // il browser risponde "W" quando ha cambiato misura; fino ad allora non si mostra
{ char c[32]; if (!w_pid) return; snprintf(c, sizeof c, "W %d %d\n", W, W_PH); w_cmd(c); w_v = w_wy = w_wx = 0; w_view(); }
static void w_event(char *l)
{
    int v[4] = {0, 0, 0, 0}, i; const char *s = l + 2; int on = scr == S_WEB;
    if (strchr("DNPCW", l[0])) for (i = 0; i < 4 && *s; i++) { v[i] = atoi(s); s = skip(s, 1); }
    switch (l[0]) {
    case 'J': case 'j': wt_event(l[0], s); break;
    case 'z': w_zp = imax(50, imin(300, atoi(s))); break;
    case 'D':
        w_sent = 0;
        if (!w_px) { int fd = open(WTMP "/web.fb", O_RDONLY | O_CLOEXEC); long p;
            if (fd < 0) break;
            p = my_syscall6(__NR_mmap2, 0, PG_AREA * 4, PROT_READ, MAP_SHARED, fd, 0); close(fd);
            if ((unsigned long)p < (unsigned long)-4095) { w_px = (unsigned *)p; if (on) w_page(); } }
        if (wt_wait && wt_ok) { wt_wait = 0; if (on) w_page(); }
        if (on && !w_zt) { int y0 = imax(W_TOP, W_TOP + v[1] - w_off), y1 = imin(w_bot(), W_TOP + v[1] + v[3] - w_off); inval(v[0], y0, v[2], y1 - y0); }
        break;
    case 'W': w_pw = v[0]; w_page(); break;
    case 'Z': w_zk = 256; w_zt = 0; w_page(); break;
    case 'U':
        strlcpy(w_url, l + 2, sizeof w_url);
        if (on && !strncmp(w_url, TUBE "/guarda?v=", sizeof TUBE + 9) && strlen(w_url) == sizeof TUBE + 20 && (v_left || yt_open(w_url + sizeof TUBE + 9))) break;     // tornando indietro NetSurf riannuncia prima il video
        v_left = w_hold = 0; if (!w_nav) strlcpy(w_url1, w_url, sizeof w_url1);
        if (on) { inval(0, NAVY, W, NAVH); if (ws_bar) inval(0, TOPH, W, WB_H); } break;
    case 'M': hi_tit = 1; strlcpy(w_title, l + 2, sizeof w_title); if (on || scr == S_VID) inval(0, 0, W, TOPH); break;
    case 'L': w_load = l[2] == '1'; if (w_load) hi_tit = 0; else hi_add(); w_bl = w_load ? 0 : t_ms + 1500; if (w_vuota) { w_vuota = 0; if (on) inval_all(); } if (on) { inval(0, 0, W, TOPH); inval(0, NAVY, W, NAVH); } break;
    case 'N': w_back = v[0]; w_fwd = v[1]; if (on) inval(0, NAVY, W, NAVH); break;
    case 'P': w_pos = v[0]; w_max = v[1]; w_sent = 0; if (on) inval(W - 8, W_TOP, 8, w_bot() - W_TOP); break;
    case 'C':
        i = w_kbd; w_ck = v[0]; w_cy = v[2]; w_ch = v[3]; w_kbd = w_ck;
        if (on && i != w_kbd && !w_edit) inval_all();
        w_view(); break;
    case 'E': if (on) say(l + 2); break;
    case 'S': dl_event(l + 2); break;
    case 'X': case 'Y': if (on) w_held(l[0], s); break;
    }
}
static void w_tick(void)
{
    static char b[8192]; static int n; int r, k; char *s, *e, c[48];
    if (w_ev < 0) { n = 0; return; }
    for (k = 0; k < 8 && (r = read(w_ev, b + n, sizeof b - 1 - n)) > 0; k++) {
        n += r; b[n] = 0;
        for (s = b; (e = strchr(s, '\n')); s = e + 1) { *e = 0; if (e - s > 1) w_event(s); }
        n -= s - b; memmove(b, s, n);
        if (n == (int)sizeof b - 1) n = 0;
    }
    if (w_hc && scr == S_WEB && !w_load && (as_pick(), w_hc != as_c)) { w_homepage(); if (!strncmp(w_url, "file:", 5) || !strncmp(w_url, TUBE, sizeof TUBE - 1)) w_cmd("R\n"); }       // e' cambiato il tema (as_pick: di ritorno da un film quella scelta e' ancora la tavolozza scura)
    if (w_bl && t_ms > w_bl && scr == S_WEB && !w_load && !wt_wait) { w_bl = 0; if (!w_edit && !w_kbd && W_HTTP && w_blank()) { w_vuota = 1; inval_all(); } }
    if (w_zt && t_ms - w_zt > 4000) { w_zk = 256; w_zt = 0; w_page(); }
    if (!w_touch && w_v) {                      // inerzia
        int dt = imin(t_ms - w_vt, 100);
        if (dt >= 16) { w_wy += w_v * dt / 1000; w_v -= w_v * dt / 500; w_vt = t_ms;
            if (iabs(w_v) < 80 || (w_v < 0 && w_pos <= 0) || (w_v > 0 && w_pos >= w_max)) w_v = 0; }
    }
    // un solo passo di scorrimento alla volta: il prossimo parte quando questo e' disegnato
    if ((w_wy || w_wx) && (!w_sent || t_ms - w_sent > 250)) {
        if (w_wy) { snprintf(c, sizeof c, "V %d %d %d\n", d_x, d_y - W_TOP + w_off, w_wy); w_cmd(c); }
        if (w_wx) { snprintf(c, sizeof c, "H %d\n", w_wx); w_cmd(c); }
        w_wx = w_wy = 0; w_sent = t_ms ? t_ms : 1;
    }
}
static int w_down(int x, int y)
{
    if (y < W_TOP || y >= w_bot() || !w_pid || wt_wait) return 0;
    w_touch = 1; w_drag = w_axis = 0; if (w_v) { w_v = 0; w_wy = 0; w_drag = 1; w_axis = 1; }
    (void)x; return 1;
}
static void w_move(int x, int y)
{
    static int ox, oy; int dt = t_ms - w_vt;
    if (!w_drag) { if (iabs(x - d_x) < 14 && iabs(y - d_y) < 14) return; w_drag = 1; w_axis = iabs(x - d_x) > 2 * iabs(y - d_y) ? 2 : 1; ox = d_x; oy = d_y; w_vt = t_ms; dt = 0; w_v = 0; }
    else if (w_axis == 1 && !dt) return;
    if (w_axis == 1) { w_wy += oy - y; if (dt > 0) w_v = (w_v + (oy - y) * 1000 / dt) / 2; w_v = imax(-6000, imin(6000, w_v)); w_vt = t_ms; }
    else w_wx += ox - x;
    ox = x; oy = y;
}
static void w_up(int cancel)
{
    char c[48]; w_touch = 0;
    if (w_drag) { if (t_ms - w_vt > 90 || cancel) w_v = 0; w_vt = t_ms; return; }
    if (cancel) return;
    if (w_edit) { w_edit = 0; inval_all(); w_view(); return; }
    snprintf(c, sizeof c, "T %d %d\n", d_x, d_y - W_TOP + w_off); w_cmd(c); w_nav = 1;
}
// Due dita: mentre si muovono si ingrandisce l'immagine che c'e' gia'; poi il browser ridispone la pagina a quella misura,
// con cio' che stava fra le dita ancora fra le dita.
static int w_dist(int x1, int y1, int x2, int y2) { return imax(24, isqrt((x2 - x1) * (x2 - x1) + (y2 - y1) * (y2 - y1))); }
static int w_pinch_start(int x1, int y1, int x2, int y2)
{
    if (scr != S_WEB || !w_pid || !w_px || w_pw != W || w_edit || w_zt || wt_wait || y1 >= w_bot() || y2 >= w_bot()) return 0;
    w_touch = w_drag = 0; w_v = w_wx = w_wy = 0; w_zk = 256; w_zd = w_dist(x1, y1, x2, y2); w_zax = w_zmx = (x1 + x2) / 2; w_zay = w_zmy = (y1 + y2) / 2 - W_TOP; return 1;
}
static void w_pinch(int x1, int y1, int x2, int y2)
{
    int k = imax(50 * 256 / w_zp, imin(300 * 256 / w_zp, w_dist(x1, y1, x2, y2) * 256 / w_zd)), x = (x1 + x2) / 2, y = (y1 + y2) / 2 - W_TOP;
    if (k == w_zk && x == w_zmx && y == w_zmy) return;
    w_zk = k; w_zmx = x; w_zmy = y; w_page();
}
static void w_pinch_end(void)
{
    char c[64]; int p = (w_zp * w_zk + 128) >> 8;
    if (p > 90 && p < 110) p = 100;
    p = imax(50, imin(300, p));
    if (p == w_zp) { w_zk = 256; w_page(); return; }
    snprintf(c, sizeof c, "Z %d %d %d %d %d\n", p, w_zax, w_zay + w_off, w_zmx, w_zmy + w_off); w_cmd(c); w_zp = p; w_zt = t_ms ? t_ms : 1;
    snprintf(c, sizeof c, "Pagina al %d%%", p); say(c);
}
static void w_editing(int on)
{
    const char *s = w_url;
    w_edit = on; w_an = 0; w_sel = 1;
    if (!strncmp(s, "file:", 5) || !strncmp(s, "about:", 6)) s = "";
    while (on && *s && w_an < 400) w_ad[w_an++] = utf8(&s);
    w_view(); inval_all();
}
static void w_go(void)
{
    char u[1600], g[1700]; int i, n = 0, dot = 0, sp = 0, ip4 = 1, sch = 0;
    while (w_an && w_ad[w_an-1] == ' ') w_an--;
    for (i = 0; i < w_an && w_ad[i] == ' '; i++);
    if (i == w_an) { w_editing(0); return; }
    memmove(w_ad, w_ad + i, (w_an - i) * sizeof w_ad[0]); w_an -= i;
    for (i = 0; i < w_an; i++) { int c = w_ad[i]; dot |= c == '.'; sp |= c == ' '; if (c == ':' && i + 2 < w_an && w_ad[i+1] == '/' && w_ad[i+2] == '/') sch = 1;
        if (!strchr("0123456789.:", c < 128 ? c : 'x') && ip4 == 1) ip4 = c == '/' && i ? 2 : 0; }
    if (sp || (!dot && !sch)) n = snprintf(u, sizeof u, "%s", ws_e[ws_eng()].pre);
    else if (!sch) n = snprintf(u, sizeof u, ip4 ? "http://" : "https://");
    for (i = 0; i < w_an && n < (int)sizeof u - 12; i++) {
        unsigned char t[3]; int k = 0, j, c = w_ad[i], q = sp || (!dot && !sch);
        if (c < 0x80) t[k++] = c; else if (c < 0x800) { t[k++] = 0xC0 | c >> 6; t[k++] = 0x80 | (c & 63); } else { t[k++] = 0xE0 | c >> 12; t[k++] = 0x80 | (c >> 6 & 63); t[k++] = 0x80 | (c & 63); }
        for (j = 0; j < k; j++) if (t[j] > 127 || (q && !((t[j] | 32) >= 'a' && (t[j] | 32) <= 'z') && !(t[j] >= '0' && t[j] <= '9'))) n += snprintf(u + n, 4, "%%%c%c", "0123456789ABCDEF"[t[j] >> 4], "0123456789ABCDEF"[t[j] & 15]); else u[n++] = t[j];
    }
    u[n] = 0;
    if ((sp || (!dot && !sch)) && ws_eg == WE_GOOGLE) { if (ws_eng() == WE_GOOGLE) { w_editing(0); if (nv_open(u, 0)) return; i = strlen(ws_e[WE_GOOGLE].pre); strlcpy(g, u + i, sizeof g); snprintf(u, sizeof u, "%s%s", ws_e[WE_DDG].pre, g); } say("Google ha bisogno del PC: cerco con DuckDuckGo"); }
    snprintf(g, sizeof g, "G %s\n", u); w_cmd(g); w_load = w_nav = 1; w_editing(0);
}
static void web_key(const struct keydef *k, int sp, int c)      // tasto premuto nell'app Internet
{
    char s[24]; int v;
    if (w_edit) {
        inval(0, KBY - ADDR_H, W, ADDR_H);
        if (sp && k->a == K_HIDE) { w_editing(0); return; }
        if (sp) { if (k->a == K_DEL) w_an = 0; w_sel = 0; return; }
        if (c == '\r') { w_go(); return; }
        if (w_sel) { w_an = 0; w_sel = 0; if (c == 127) return; }
        if (c == 127) { if (w_an) w_an--; } else if (c >= 32 && w_an < 400) w_ad[w_an++] = c;
        return;
    }
    if (sp && k->a == K_HIDE) { w_kbd = 0; inval_all(); w_view(); return; }
    v = sp ? (k->a == K_LEFT ? 28 : k->a == K_RIGHT ? 29 : k->a == K_UP ? 30 : k->a == K_DOWN ? 31 : k->a == K_DEL ? 127 : 0) : c == 127 ? 8 : c;
    if (v) { snprintf(s, sizeof s, "K %d\n", v); w_cmd(s); }
}
static int lg_pid; static void lg_start(const char *url);       // leggi.h
static int fav_now(void)                        // la pagina aperta e' fra i preferiti? Si guarda solo quando cambia qualcosa
{
    static char u[400]; static int is, n = -1;
    if (n != fav_ch || strncmp(u, w_url, sizeof u - 1)) { n = fav_ch; strlcpy(u, w_url, sizeof u); is = !strncmp(w_url, "http", 4) && fav_has(w_url); }
    return is;
}
static void w_layout(void)
{
    static char lab[96], wt_lab[4]; const char *u = w_url; int no = w_pid ? ST_TXT : ST_DIS;
    nav(B_WFWD, 292, 48, w_fwd ? ST_TXT : ST_DIS, SY_arrow_forward);
    nav(B_WREL, 344, 48, no, w_load ? SY_close : SY_refresh);
    if (!strncmp(u, "https://", 8)) u += 8; else if (!strncmp(u, "http://", 7)) u += 7;
    if (!*u || !strncmp(u, "file:", 5) || !strncmp(u, "about:", 6)) u = "Cerca o indirizzo";
    strlcpy(lab, u, sizeof lab);
    nav(B_WADDR, 400, 252, w_pid ? w_edit ? ST_NORM : ST_FIND : ST_OFF, lab);
    snprintf(wt_lab, sizeof wt_lab, "%d", imax(1, wt_n)); nav(B_WTAB, 658, 52, no, wt_lab);     // il quadratino attorno al numero lo fa draw_btn
    nav(B_WREAD, 716, 56, !w_pid || !W_HTTP ? ST_DIS : lg_pid ? ST_NORM : ST_TXT, SY_menu_book);     // solo il testo della pagina
    nav(WB_NAVI, 777, 56, !w_pid || !W_HTTP ? ST_DIS : ST_TXT, SY_desktop_windows);    // la stessa pagina in Chrome, sul PC
    nav(B_WHOME, 838, 56, no, SY_home);
    nav(B_WFAV, 899, 56, no, fav_now() ? SY_star_f : SY_star);
    nav(WB_GEAR, 960, 56, ST_TXT, SY_settings);
    wb_layout();
    if (w_vuota && !w_edit) add(WB_NAV2, W / 2 - 160, W_TOP + 310, 320, 48, ST_ACC, SY_desktop_windows "  Apri col PC");
    dl_layout();
    if (w_edit) { add(B_WCLR, W - 256, KBY - ADDR_H + 8, 120, 44, ST_OUT, "Cancella"); add(B_WGO, W - 128, KBY - ADDR_H + 8, 116, 44, ST_ACC, "Vai"); }
}
static void w_draw(void)
{
    int y, x, bot = w_bot(), sx = cx1;
    w_off = imin(w_off, W_PH - (bot - W_TOP));                   // mai oltre la fine della pagina
    if (!w_px || !w_pid || w_pw != W) {
        fill(0, W_TOP, W, bot - W_TOP, C(SURFACE));
        empty(220, SY_language, !exists(NSDIR "/nsfb") ? "Il browser non è installato" : w_pid ? w_px ? "Ridispongo la pagina..." : "Apro il browser..." : "Il browser si è chiuso", !w_pid && exists(NSDIR "/nsfb") ? "Torna alla Home e riapri Internet per riavviarlo." : 0);
    } else if (wt_wait) wt_blur(bot);
    else if (w_zk != 256) {                     // anteprima dell'ingrandimento
        int step = (256 << 16) / w_zk;
        for (y = imax(cy0, W_TOP); y < imin(cy1, bot); y++) {
            int v = w_zay + w_off + (y - W_TOP - w_zmy) * 256 / w_zk, u = (w_zax << 16) + (cx0 - w_zmx) * step; unsigned *d = bb + y * W;
            if (v < 0 || v >= W_PH) { for (x = cx0; x < cx1; x++) d[x] = C(SURFACE_DIM); continue; }
            for (x = cx0; x < cx1; x++, u += step) d[x] = (unsigned)(u >> 16) < (unsigned)W ? w_px[v * W + (u >> 16)] & 0xffffff : C(SURFACE_DIM);
        }
    } else for (y = imax(cy0, W_TOP); y < imin(cy1, bot); y++) cpy32(bb + y * W + cx0, w_px + (y - W_TOP + w_off) * W + cx0, cx1 - cx0);
    if (w_max > 0 && w_px && w_pw == W && !wt_wait) { int h = bot - W_TOP, hh = imax(30, h * 100 / ((w_max + h) * 100 / h)); rrect(W - 7, W_TOP + (h - hh) / 100 * (w_pos * 25 / (w_max / 4 + 1)), 5, hh, 2, C(OUTLINE), 220); }
    if (w_edit) {
        const struct font *f = &f_txt; int k = w_an, w = 0;
        fill(0, KBY - ADDR_H, W, ADDR_H, C(BOX)); field_box(12, KBY - ADDR_H + 8, W - 280, 44, 12, 1);
        while (k > 0 && w + find(f, w_ad[k-1])->adv < W - 314) w += find(f, w_ad[--k])->adv;      // si vede la fine
        if (w_sel && w_an) fill(26, KBY - ADDR_H + 16, w + 4, 28, C(PRIMARY_BOX));
        for (x = 28; k < w_an; k++) { const struct glyph *g = find(f, w_ad[k]); glyph(f, g, x, KBY - ADDR_H + 30 - f->h / 2 + f->asc, w_sel ? C(ON_PRIMARY_BOX) : C(ON_SURFACE)); x += g->adv; }
        if (!w_an) text(f, 32, KBY - ADDR_H + 30 - f->h / 2, "Indirizzo o parole da cercare", C(ON_SURFACE_VAR));
        if (!w_sel || !w_an) caret(x + 1, KBY - ADDR_H + 16, 28);
    }
    cx1 = sx; dl_draw(); wb_draw();
    if (w_vuota && !w_edit) { rrect(W / 2 - 300, W_TOP + 90, 600, 290, 24, C(CARD), 256); edge(W / 2 - 300, W_TOP + 90, 600, 290, 24, 1, C(OUTLINE_VAR)); empty(W_TOP + 116, SY_web_asset, "Qui questa pagina resta vuota", "Ha bisogno di un browser completo: Chrome, sul PC."); }
}
static const char *w_name(char *b, int n)
{
    const char *t = w_title[0] ? w_title : "Internet"; int k = snprintf(b, n, "%s%s", w_load && scr == S_WEB ? "Carico...  " : "", t);
    k = imin(k, n - 1); while (width(&f_txt, b) > 340 && k > 4) { k--; while (k > 1 && (b[k] & 0xC0) == 0x80) k--; b[k] = 0; }
    return b;
}
static void w_open(const char *url)
{
    static char c[2200]; int i, k, t = !strncmp(url, TUBE, sizeof TUBE - 1), p = scr == S_WEB ? wt_cur : -2;
    w_edit = 0;
    if (!w_pid) { go(S_WEB); w_start(url); return; }
    if (t && (i = wt_last(1)) >= 0) wt_show(i);                                                  // la scheda di YouTube e' una
    else if (t || (strncmp(wt[wt_cur].u, "file:", 5) && strncmp(wt[wt_cur].u, "about:", 6))) {    // dalla pagina iniziale si resta li'
        if (wt_n == WT_MAX) { for (i = -1, k = 0; k < wt_n; k++) if (wt_ord[k] != wt_cur && wt[wt_ord[k]].par == -2 && (i < 0 || wt[wt_ord[k]].seen < wt[i].seen)) i = wt_ord[k]; if (i >= 0) wt_close(i); }     // via la piu' vecchia di quelle aperte cosi'
        if (wt_new(url, 1, t ? -1 : p) >= 0) { if (scr != S_WEB) go(S_WEB); return; }
    }
    if (scr != S_WEB) go(S_WEB);
    snprintf(c, sizeof c, "G %s\n", url); w_cmd(c); w_load = 1; strlcpy(wt[wt_cur].u, url, sizeof wt[0].u);
}
static void w_to(const char *u)                 // questo indirizzo, nella scheda aperta
{ static char c[4200]; if (!w_pid) { w_start(u); return; } snprintf(c, sizeof c, "G %s\n", u); w_cmd(c); w_load = w_nav = 1; }
static void w_dentro(char *u, int n);
static int yt_link(const char *u, char *id)     // un video di YouTube: il suo codice, 11 segni
{
    static const char *const via[] = {"youtu.be/", "youtube.com/shorts/", "youtube.com/live/", "youtube.com/embed/"}; const char *p = strstr(u, "://"), *q = 0; unsigned i, c;
    if (!p) return 0;
    p += 3; if (!strncmp(p, "www.", 4)) p += 4; else if (!strncmp(p, "m.", 2)) p += 2; else if (!strncmp(p, "music.", 6)) p += 6;
    for (i = 0; i < 4 && !q; i++) if (!strncmp(p, via[i], strlen(via[i]))) q = p + strlen(via[i]);
    if (!q && !strncmp(p, "youtube.com/watch?", 18)) for (q = p + 17; q && strncmp(q + 1, "v=", 2); ) q = strchr(q + 1, '&');
    if (q && q[0] != 0 && strchr("?&", q[0])) q += 3;
    if (!q) return 0;
    for (i = 0; i < 11; i++) { c = (unsigned char)q[i]; if (!((c | 32) >= 'a' && (c | 32) <= 'z') && !(c >= '0' && c <= '9') && c != '-' && c != '_') return 0; id[i] = c; }
    id[11] = 0; return !q[11] || strchr("?&/#", q[11]);
}
static void w_visit(const char *url) { static char u[2100]; char id[12]; int o = scr != S_WEB; if (o && !strncmp(url, "http", 4) && ((yt_link(url, id) && yt_open(id)) || (ws_pc && nv_open(url, 0)))) return; strlcpy(u, url, sizeof u); w_dentro(u, sizeof u); w_open(u); if (o) w_nav = w_url1[0] = 0; }          // apre quell'indirizzo: nel Navigatore, se c'e' il PC, o in Internet, in una scheda sua (da Posta, Notizie, Cerca...)
static int w_action(int id)
{
    int i;
    if (wt_action(id)) return 1;
    switch (id) {
    case B_NAVI:
        if (w_chrome()) break;
        if (!w_pid) { w_edit = 0; go(S_WEB); { static char u[1024]; strlcpy(u, ws_re[0] ? ws_re : ws_first(), sizeof u); ws_re[0] = 0; w_start(u); } }
        else if ((i = wt_last(0)) >= 0) wt_show(i);
        else { w_homepage(); wt_new(ws_first(), 1, -1); go(S_WEB); }        // c'e' solo YouTube
        break;
    case B_WFWD: w_cmd("F\n"); break;
    case B_WREL: w_cmd(w_load ? "S\n" : "R\n"); break;
    case B_WADDR: w_editing(!w_edit); break;
    case B_WHOME: w_homepage(); w_edit = 0; w_cmd("G file://" HOMEPG "\n"); inval_all(); break;
    case B_WFAV: w_fav(); break;
    case B_WREAD: if (W_HTTP) lg_start(w_url); break;
    case B_WCLR: w_an = 0; w_sel = 0; inval(0, KBY - ADDR_H, W, ADDR_H); break;
    case B_WGO: w_go(); break;
    case WB_GEAR: case WB_MORE: w_edit = 0; go(S_WSET); break;
    case WB_NAVI: case WB_NAV2: w_navi(); break;
    default: if (scr == S_WEB && id >= WB_ROW && id < WB_ROW + fv_n) { static char u[4100]; strlcpy(u, fv[id - WB_ROW].u, sizeof u); w_edit = 0; inval_all(); w_to(u); break; } return 0;
    }
    return 1;
}
static int w_goback(void)
{
    if (w_edit) { w_editing(0); return 1; }
    if (w_kbd) { w_kbd = 0; inval_all(); w_view(); return 1; }
    if (rt_here() && !strcmp(w_url, w_url1)) { wt_leave(); return 0; }              // la prima pagina: a chi ha aperto Internet
    if (w_back) { w_cmd("B\n"); return 1; }
    if (w_pid && wt[wt_cur].par >= 0 && wt_has(wt[wt_cur].par)) { wt_close(wt_cur); return 1; }      // alla pagina da cui era stata aperta
    wt_leave(); return 0;
}
