// copy.h - scegliere e copiare da Libri, da Internet e dalle app che lo permettono (struct app, pick: il Terminale): dito fermo su una parola, poi si trascina; al rilascio compare il menu
// (clip.h). Nelle Note, dove si puo' anche tagliare e incollare, vedi apps.h.
static int held_r, tdown, tc_no;

// ---------------------------------------------------------- pagine di Libri, Notizie, Wiki: il testo scelto e' quello evidenziato
static int rs_x, rs_y0, rs_y1;
static int rs_sep(int i) { return i < 0 || i >= bk_len || (unsigned char)bk_txt[i] <= ' '; }
static void rs_drag(int x, int y)
{
    int p, a = rs_ga, b = rs_gb;
    if (rs_on != 1) return;
    bk_hx = x; bk_hyy = y; bk_hp = -1; bk_lay(bk_pg[bk_page], 1, 0); bk_hx = -1; p = bk_hp;
    if (p < 0) return;                          // fra una riga e l'altra: resta com'era
    if (p < a) for (a = p; !rs_sep(a - 1); a--) ; else if (p >= b) for (b = p; !rs_sep(b); b++) ;
    if (a != ix_hl0 || b != ix_hl1) { ix_hl0 = a; ix_hl1 = b; inval(0, TOPH, W, NAVY - TOPH); }
}
static void rs_end(int cancel)
{
    char w[64];
    if (rs_on != 1) return;
    if (cancel) { rs_off(); return; }
    if (ix_hl0 == rs_ga && ix_hl1 == rs_gb && ap_id("wiki")) { rs_off(); if (bk_word(w, sizeof w, d_x, d_y)) wk_word(w); return; }      // una parola sola: il dizionario, se c'e'
    rs_on = 2; rs_x = (d_x + tx) / 2; rs_y0 = imin(d_y, ty) - 16; rs_y1 = imax(d_y, ty) + 16; layout();
}
static int rs_text(char *o, int n)              // senza i segni dei titoli
{
    int i, k = 0;
    for (i = ix_hl0; i < ix_hl1 && k < n - 1; i++) { if (bk_txt[i] == '#' && (!i || bk_txt[i-1] == '\n')) { while (bk_txt[i] == '#') i++; continue; } o[k++] = bk_txt[i]; }
    o[k] = 0; return k;
}

// ---------------------------------------------------------- Internet: sceglie il browser (I, i, e, c in ../browser/ipad_run.h), qui il menu
static int w_hx, w_hy0, w_hy1, w_hit; static long w_hms; static char w_hurl[1024], w_hext[8];
static void w_hcmd(char c, int x, int y) { char s[40]; snprintf(s, sizeof s, "%c %d %d\n", c, x, imax(0, imin(y, w_bot() - 1) - TOPH) + w_off); w_cmd(s); }
static void w_hstart(int x, int y) { w_touch = 0; w_hold = 1; w_hms = t_ms; w_hx = x; w_hy0 = w_hy1 = y; w_hurl[0] = 0; w_hcmd('I', x, y); }
static void w_hoff(void) { if (w_hold > 1 && w_hold < 4) w_cmd("c\n"); if (w_hold) { w_hold = 0; layout(); } }
static void w_held(char t, const char *s)       // la risposta del browser: che cosa c'e' sotto il dito, o quanto si e' scelto
{
    if (t == 'Y') {
        if (w_hold != 2) return;
        if (atoi(s) <= 0) { w_hoff(); return; }
        w_hold = 3; w_hit = CM(COPY) | CM(TR) | CM(WEB); layout(); return;
    }
    if (w_hold != 1) { if (*s == 't') w_cmd("c\n"); return; }
    if (*s == 't') { w_hold = 2; if (!tdown) w_hcmd('e', w_hx, w_hy1); return; }
    w_hit = 0;
    if (*s == 'f' && cb_n) { w_hit = CM(PASTE); w_hcmd('T', w_hx, w_hy0); }       // un campo da riempire
    if (*s == 'i') { int i = 0; for (s += 2; *s && *s != ' ' && i < 7; s++) w_hext[i++] = *s; w_hext[i] = 0; w_hit = CM(IMG); }
    if (*s == 'l') s++;
    if (*s == ' ' && !strncmp(s + 1, "http", 4)) { strlcpy(w_hurl, s + 1, sizeof w_hurl); w_hit |= CM(OPEN) | CM(TAB) | CM(URL); }
    w_hold = w_hit ? 4 : tdown ? 5 : 0; layout();
}
static void w_saveimg(void)                     // l'immagine l'ha gia' lasciata il browser in web.img
{
    char p[200], t[210], e[10]; int a, b, r = 0, w = 0;
    snprintf(e, sizeof e, ".%s", w_hext); new_name(p, sizeof p, "immagine-", e); snprintf(t, sizeof t, "%s~", p);
    if ((a = open(WTMP "/web.img", O_RDONLY | O_CLOEXEC)) < 0) { say("Immagine non trovata"); return; }
    if ((b = open(t, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) >= 0) { while ((r = read(a, io, sizeof io)) > 0 && (w = write(b, io, r)) == r) ; close(b); }
    close(a); gb_file(GB_BROWSER, WTMP "/web.img", 0);
    if (b < 0 || r || my_syscall2(__NR_rename, t, p) < 0) { unlink(t); say("Salvataggio non riuscito"); return; }
    snprintf(t, sizeof t, "Salvata %s: %s", ap_id("foto") ? "in Foto" : "nei Documenti", base(p)); say(t);
}

// ---------------------------------------------------------- insieme
static int ap_sel;                              // nell'app a schermo: 1 si sta scegliendo, 2 scelto
static void sel_off(void) { n_unsel(); n_grab = 0; rs_off(); w_hoff(); if (ap_sel) { ap_sel = 0; A->pick(T_CANCEL, 0, 0); } }
static void cm_layout(void)                     // chiamata da layout(): c'e' un testo scelto?
{
    int it = 0, x = 0, ya = 0, yb = 0;
    if (cc_on) ;
    else if (N_SCR && (n_sa >= 0 || n_menu) && !n_grab && !(tdown && drag)) {
        int a = n_sa >= 0 ? n_sa : nc, b = n_sa >= 0 ? n_sb : nc, ka = n_line(a), kb = n_line(b), all = nl && !(n_sa == 0 && n_sb == nl) ? CM(ALL) : 0;
        it = (n_sa >= 0 ? CM(COPY) | (n_ro ? 0 : CM(CUT)) : 0) | (cb_n && !n_ro ? CM(PASTE) : 0) | all;
        x = ka == kb ? 24 + (n_x(ka, a) + n_x(kb, b)) / 2 : W / 2; ya = N_TOP + 8 + ka * n_lh() - sc_note.pos; yb = N_TOP + 8 + (kb + 1) * n_lh() - sc_note.pos;
    } else if (scr == S_READ && rs_on == 2 && !ix_on) { it = CM(COPY) | CM(TR) | CM(WEB); x = rs_x; ya = rs_y0; yb = rs_y1; }
    else if (scr == S_WEB && (w_hold == 3 || w_hold == 4)) { it = w_hit; x = w_hx; ya = w_hy0 - 18; yb = w_hy1 + 18; }
    else if (ap_sel == 2) it = A->menu(&x, &ya, &yb);
    if (it) cm_put(it, x, ya, yb); else if (cm_on) { cm_inval(); cm_on = 0; }
#ifdef UI_TEST
    if (!cm_on) unlink(RUNDIR "/menu");
#endif
}
static void cb_paste(void)                      // nel campo in cui si sta scrivendo
{
    struct keydef k = {4, 0, 0, 0}; int i, n = imin(cb_n, 400), e = cb_n;
    if (N_BODY) { n_paste(); return; }
    while (e && cb[e-1] <= ' ') e--;
    n = imin(n, e); cb_new = 0;
    for (i = 0; i < n; i++) {
        int c = cb[i];
        if (c < 32) c = ' '; else if (c == 0x2018 || c == 0x2019) c = '\''; else if (c == 0x201C || c == 0x201D) c = '"'; else if (c == 0x2013 || c == 0x2014) c = '-'; else if (c >= 0x800 && scr != S_WEB) continue;
        k.a = k.b = c; key_do(&k, c);
    }
    inval_all();
}
static int cm_down(int x, int y)                // il dito si posa con qualcosa di scelto: 1 = gia' servito
{
    int i;
    if (cm_on && y >= cm_y - 7 && y < cm_y + 51 && x >= cm_x - 7 && x < cm_x + cm_w + 7) {
        for (i = 0; i < nb; i++) if (B[i].id >= B_CM && B[i].id < B_CM + CM_N && x >= B[i].x - 2 && x < B[i].x + B[i].w + 2) { press = B[i].id; press_in = 1; inval_btn(press); break; }
        if (!press) held_r = 3;
        return 1;
    }
    if (N_SCR) { if (y >= N_TOP && y < N_TOP + sc_note.h && n_catch(x, y)) { layout(); return 1; } return 0; }
    if ((scr == S_READ && rs_on == 2) || (scr == S_WEB && w_hold > 2) || ap_sel == 2) {
        i = scr == S_WEB ? w_bot() : kb_on() ? KBY : NAVY; sel_off();
        if (y < i) { held_r = 3; return 1; }
    }
    return 0;
}
static void squash(char *o, const char *s, int n)        // su una riga sola, senza spazi doppi
{
    int k = 0;
    for (; *s && k < n - 1; s++) if ((unsigned char)*s > ' ') o[k++] = *s; else if (k && o[k-1] != ' ') o[k++] = ' ';
    while (k && (o[k-1] == ' ' || (*s && (o[k-1] & 0xC0) == 0x80))) k--;
    if (k && *s && (unsigned char)o[k-1] >= 0xC0) k--;                             // tagliato a meta' di un carattere
    o[k] = 0;
}
static void cm_do(int w)
{
    static char u[2100]; int n = 0, fd, i;
    if (N_SCR) { n_do(w); layout(); return; }
    if (scr == S_READ) n = rs_text(io, sizeof io);
    else if (ap_sel) n = A->copy(io, sizeof io);
    else if (scr == S_WEB && w_hold == 3 && (fd = open(WTMP "/web.clip", O_RDONLY | O_CLOEXEC)) >= 0) { while (n < (int)sizeof io - 1 && (i = read(fd, io + n, sizeof io - 1 - n)) > 0) n += i; io[n] = 0; close(fd); gb_file(GB_BROWSER, WTMP "/web.clip", 0); }
    switch (w) {
    case CM_COPY: sel_off(); if (!cb_from8(io, n)) say("Non c'è niente da copiare"); break;
    case CM_TR: squash(u, io, sizeof u); sel_off(); if (!wk_trad(u)) ap_want("Wiki"); break;
    case CM_WEB: squash(u, io, 300); sel_off(); { static char q[1300]; url_q(q, sizeof q, "https://html.duckduckgo.com/html/?q=", u); w_visit(q); } break;
    case CM_PASTE:
        if (ap_sel) { sel_off(); A->paste(); cb_new = 0; }
        else { sel_off(); for (i = 0; i < imin(cb_n, 2000); i++) { snprintf(u, sizeof u, "K %d\n", cb[i] < 32 ? ' ' : cb[i]); w_cmd(u); } cb_new = 0; }
        break;
    case CM_OPEN: snprintf(u, sizeof u, "G %s\n", w_hurl); sel_off(); w_cmd(u); w_load = w_nav = 1; break;
    case CM_TAB: sel_off(); say(wt_new(w_hurl, 0, wt_cur) < 0 ? "Ci sono già 8 schede: chiudine una" : "Aperta in un'altra scheda"); break;     // carica dietro
    case CM_URL: strlcpy(u, w_hurl, sizeof u); sel_off(); cb_from8(u, strlen(u)); break;
    case CM_IMG: sel_off(); w_saveimg(); break;
    }
    layout();
}
// Un giro: il dito fermo comincia una scelta
static void cm_tick(int still)                  // still: giu' da mezzo secondo, fermo, fuori dai bottoni
{
    if (still && N_SCR && d_sc == &sc_note && !n_grab) { if (!N_BODY) n_body(); n_hold(d_x, d_y); }
    if (still && scr == S_WEB && w_touch && !w_drag && !w_edit && !w_hold && w_px) w_hstart(d_x, d_y);
    if (still && !ap_sel && !(tc_no & 4)) { tc_no |= 4; if (A->pick(T_HOLD, d_x, d_y)) ap_sel = 1; }
    if (tdown && n_grab && n_grab < 4) n_edge();
    if (w_hold == 1 && t_ms - w_hms > 5000) w_hold = tdown ? 5 : 0;             // il browser non risponde
}
static int cm_move(int x, int y)                // 1 = gia' servito
{
    if (n_grab) { n_drag(x, y); return 1; }
    if (held_r == 2) { rs_drag(x, y); return 1; }
    if (held_r == 3) return 1;
    if (w_hold == 1 || w_hold == 2 || w_hold == 5) { w_hy1 = y; if (w_hold == 2 && t_ms - w_hms > 40) { w_hms = t_ms; w_hcmd('i', x, y); } return 1; }
    if (ap_sel == 1) { A->pick(T_MOVE, x, y); return 1; }
    return 0;
}
static int cm_up(int cancel)
{
    int h = held_r;
    if (n_grab) { n_grab = 0; press = 0; d_sc = 0; layout(); return 1; }
    if (h >= 2) { held_r = 0; press = 0; d_sc = 0; if (h == 2) rs_end(cancel); return 1; }
    if (w_hold == 4 && !press) return 1;        // il menu e' comparso col dito ancora giu'
    if (w_hold == 1 || w_hold == 2 || w_hold == 5) { if (w_hold == 2) { w_hy1 = ty; w_hx = (w_hx + tx) / 2; if (w_hy1 < w_hy0) { int s = w_hy0; w_hy0 = w_hy1; w_hy1 = s; } w_hcmd('e', tx, ty); } if (w_hold == 5) w_hold = 0; press = 0; return 1; }
    if (ap_sel == 1) { ap_sel = 2; press = 0; d_sc = 0; A->pick(T_UP, tx, ty); layout(); return 1; }
    return 0;
}
