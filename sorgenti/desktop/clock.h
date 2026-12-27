// clock.h - Orologio: ora, sveglia, timer, cronometro. La sveglia suona anche con lo schermo spento, non a iPad spento.
static int ck_tab, al_min = 420, al_on, al_day, ring; static long tm_left = 300000, tm_end, sw_acc, sw_t0, rg_t, rg_t0;     // tm_end, sw_t0: 0 = fermo
static int tm_quiet;                            // allo scadere il timer non suona: ferma musica, radio, podcast e video
#define CKY (PORT ? 90 : 0)                     // in verticale tutto un po' piu' in basso
#define CKX(i) (PORT ? 20 + (i) * 122 : 112 + (i) * 135)
#define CKW (PORT ? 114 : 125)
static int al_code(void) { return 1 + al_min * 4 + al_on + al_day * 2; }
static void al_set(int c) { if (c > 0 && c <= 5760) { c--; al_on = c & 1; al_day = c >> 1 & 1; al_min = c >> 2; } }
static long sw_ms(void) { return sw_acc + (sw_t0 ? t_ms - sw_t0 : 0); }
static long tm_ms(void) { return tm_end ? imax(0, tm_end - t_ms) : tm_left; }
static void ck_status(char *o, int n)           // per la schermata di blocco
{
    char h[8]; o[0] = 0;
    if (tm_end) { int s = (tm_ms() + 999) / 1000; snprintf(o, n, tm_quiet ? "Silenzio fra %d min" : "Timer: ancora %d min", (s + 59) / 60); }
    else if (al_on) { hhmm(h, al_min * 60L); snprintf(o, n, "Sveglia alle %s", h); }
}
// Comodino: l'ora grande e tenue sul nero, con la luce quasi spenta. Resta acceso finche' non lo si tocca (o la batteria cala).
static void nt_off(void) { if (!nt_on) return; nt_on = 0; if (bl_max) bl_write(bl_now); inval_all(); }
static int nt_low(void) { return bat_st == 'D' && bat >= 0 && bat <= 20; }
static void nt_start(void)
{
    if (nt_low()) { say("Batteria scarica: collega l'alimentazione"); return; }
    nt_on = 1; if (bl_max) bl_write(imax(1, bl_max / 130)); inval_all();
}
static void nt_draw(void)
{
    char b[200]; int y = H / 2 - 210; unsigned c = RGB(236,104,56), d = RGB(158,70,40);
    fill(0, 0, W, H, 0); b[0] = 0;
    if (wall() > 1700000000) { hhmm(b, wall() % 86400); numc(y, b, c); date_it(b, sizeof b); textc(&f_big, 0, y + 200, W, 40, b, d); } else numc(y, "--:--", c);
    ck_status(b, sizeof b); textc(&f_txt, 0, y + 260, W, 30, b, d);
    if (ap_lines(L_BED, b, sizeof b)) textc(&f_txt, 0, y + 298, W, 30, clip(&f_txt, b, W - 60), d);
    if (bat >= 0) { snprintf(b, sizeof b, bat_st == 'D' ? "Batteria %d%%  •  tocca per uscire" : "Tocca per uscire", bat); textc(&f_small, 0, H - 56, W, 24, b, RGB(84,40,24)); }
}
static void nt_tick(void)
{
    static int m = -1; int k = wall() / 60 % 1440; if (!nt_on) return;
    if (nt_low()) nt_off(); else if (k != m) { m = k; inval_all(); }
}
static void ck_write_vol(int v) { save_ints(RUNDIR "/suono.vol", &v, 1); }
static void ck_ring(const char *title, const char *l)
{
    if (asleep) sleep_off();
    nt_off(); ap_hush(); ring = 1; rg_t0 = t_ms; rg_t = t_ms - 5000; ck_write_vol(imax(vol, 11));      // si deve sentire anche col volume a zero
    ask(B_RING, title, l, 0, 0);
}
static void ck_tick(void)
{
    static int last = -1; int m;
    if (tm_end && t_ms - tm_end >= 0) { tm_end = 0; tm_left = 300000; if (tm_quiet) { ap_hush(); if (scr == S_CLOCK && !asleep) inval_all(); } else ck_ring("Timer", "Il tempo è scaduto."); }
    m = wall() > 1700000000 ? wall() / 60 % 1440 : -1;
    if (last >= 0 && m != last && al_on && m == al_min) { if (!al_day) { al_on = 0; save_conf(); } ck_ring("Sveglia", "È ora!"); }
    last = m;
    if (!ring) return;
    if (!dlg_on || dlg.act != B_RING || asleep || t_ms - rg_t0 > 120000) { ring = 0; vol_out(); if (dlg_on && dlg.act == B_RING) { dlg_on = 0; inval_all(); } return; }
    if (t_ms - rg_t > 1600) { char *av[] = {(char *)SUONOBIN, "tono", 0}; rg_t = t_ms; run_bg(av, 0); }
}
static void ck_anim(void)                       // cronometro e timer: si ridisegnano solo le cifre
{
    static long o; long v; if (scr != S_CLOCK || locked || asleep || nt_on) return;
    v = ck_tab == 3 ? sw_ms() / 100 : ck_tab == 2 ? (tm_ms() + 999) / 1000 : wall();
    if (v != o) { o = v; inval(OX + 150, CKY + 170, 724, 190); }
}
static void ck_layout(void)
{
    static const char *t[4] = {SY_schedule "  Ora", SY_alarm "  Sveglia", SY_hourglass_empty "  Timer", SY_timer "  Cronometro"}; int i;
    for (i = 0; i < 4; i++) nav(B_CTAB + i, 292 + i * 182, 176, i == ck_tab ? ST_NORM : ST_TXT, t[i]);
    if (!ck_tab) add(B_CACT + 5, OX + 362, CKY + 540, 300, 64, ST_NORM, SY_bedtime "  Modalità comodino");
    if (ck_tab == 1) {
        static const char *l[6] = {"-1 ora", "+1 ora", "-5 min", "-1 min", "+1 min", "+5 min"};
        for (i = 0; i < 6; i++) add(B_CACT + i, CKX(i), CKY + 420, CKW, 64, ST_NORM, l[i]);
        add(B_CACT + 6, OX + 232, CKY + 520, 270, 72, ST_ROW, 0); add(B_CACT + 7, OX + 522, CKY + 520, 270, 72, ST_ROW, 0);
    } else if (ck_tab == 2) {
        static const char *l[6] = {"-10 min", "-1 min", "+1 min", "+5 min", "+10 min", "+1 ora"};
        for (i = 0; i < 6; i++) add(B_CACT + i, CKX(i), CKY + 420, CKW, 64, tm_end ? ST_OFF : ST_NORM, l[i]);
        add(B_CACT + 6, OX + 232, CKY + 520, 270, 72, tm_ms() ? ST_ACC : ST_OFF, tm_end ? SY_pause_f "  Pausa" : SY_play_arrow_f "  Avvia"); add(B_CACT + 7, OX + 522, CKY + 520, 270, 72, ST_NORM, SY_restart_alt "  Azzera");
        add(B_TMQ, OX + 232, CKY + 606, 560, 60, ST_ROW, 0);
    } else if (ck_tab == 3) { add(B_CACT + 6, OX + 232, CKY + 520, 270, 72, ST_ACC, sw_t0 ? SY_pause_f "  Ferma" : sw_acc ? SY_play_arrow_f "  Riprendi" : SY_play_arrow_f "  Avvia"); add(B_CACT + 7, OX + 522, CKY + 520, 270, 72, ST_NORM, SY_restart_alt "  Azzera"); }
}
static void ck_switch(int id, const char *t, int on)     // un riquadro con l'interruttore
{
    struct btn *b = btn(id); if (!b) return;
    card(b->x, b->y, b->w, b->h); veil(id, b->x, b->y, b->w, b->h, 16); text(&f_txt, b->x + 20, b->y + (b->h - f_txt.h) / 2, t, C(ON_SURFACE)); lever(b->x + b->w - 68, b->y + (b->h - 32) / 2, on, 0);
}
static void ck_draw(void)
{
    char b[96]; long s; int k;
    b[0] = 0;
    if (ck_tab == 0) {
        if (wall() > 1700000000) { hhmm(b, wall() % 86400); k = wall() % 60; b[5] = ':'; b[6] = '0' + k / 10; b[7] = '0' + k % 10; b[8] = 0; } else strcpy(b, "--:--");
        numc(CKY + 190, b, C(ON_SURFACE)); if (wall() > 1700000000) { date_it(b, sizeof b); b[0] -= 'a' - 'A'; textc(&f_big, 0, CKY + 400, W, 40, b, C(ON_SURFACE)); }
        if (!al_on && !tm_end) return;
        ck_status(b, sizeof b); textc(&f_txt, 0, CKY + 460, W, 30, b, C(ON_SURFACE_VAR));
    } else if (ck_tab == 1) {
        hhmm(b, al_min * 60L); numc(CKY + 190, b, al_on ? C(ON_SURFACE) : C(OUTLINE)); ck_switch(B_CACT + 6, "Sveglia attiva", al_on); ck_switch(B_CACT + 7, "Ogni giorno", al_day);
        textc(&f_txt, 0, CKY + 620, W, 30, "Suona anche con lo schermo spento, ma non con l'iPad spento.", C(ON_SURFACE_VAR));
    }
    else {
        s = ck_tab == 2 ? (tm_ms() + 999) / 1000 : sw_ms() / 1000;
        if (s >= 3600) snprintf(b, 24, "%d:%d%d:%d%d", (int)(s / 3600), (int)(s / 600 % 6), (int)(s / 60 % 10), (int)(s % 60 / 10), (int)(s % 10));
        else snprintf(b, 24, "%d%d:%d%d", (int)(s / 600), (int)(s / 60 % 10), (int)(s % 60 / 10), (int)(s % 10));
        if (ck_tab == 3 && s < 3600) { k = strlen(b); b[k] = ','; b[k+1] = '0' + sw_ms() / 100 % 10; b[k+2] = 0; }
        numc(CKY + 190, b, C(ON_SURFACE)); if (ck_tab == 2) ck_switch(B_TMQ, "Alla fine ferma la musica, senza suonare", tm_quiet);
    }
}
static int ck_action(int id)
{
    static const short da[6] = {-60, 60, -5, -1, 1, 5}, dt[6] = {-10, -1, 1, 5, 10, 60}; int i = id - B_CACT;
    if (id == B_CLOCK) { go(S_CLOCK); return 1; }
    if (id >= B_CTAB && id < B_CTAB + 4) { ck_tab = id - B_CTAB; inval_all(); return 1; }
    if (id == B_TMQ) { tm_quiet = !tm_quiet; inval_all(); return 1; }
    if (i < 0 || i > 7) return 0;
    if (!ck_tab) { if (i == 5) nt_start(); return 1; }
    if (ck_tab == 1) {
        if (i < 6) al_min = (al_min + da[i] + 1440) % 1440; else if (i == 6) al_on = !al_on; else al_day = !al_day;
        if (i < 6) al_on = 1;
        save_conf();
    } else if (ck_tab == 2) {
        if (i < 6) tm_left = imax(0, imin(tm_left + dt[i] * 60000L, 86340000)); else if (i == 7) { tm_end = 0; tm_left = 0; }
        else if (tm_end) { tm_left = tm_ms(); tm_end = 0; } else if (tm_left) { tm_end = t_ms + tm_left; if (!tm_end) tm_end = 1; }
    } else if (ck_tab == 3) { if (i == 7) { sw_acc = 0; if (sw_t0) sw_t0 = t_ms; } else if (sw_t0) { sw_acc = sw_ms(); sw_t0 = 0; } else sw_t0 = t_ms ? t_ms : 1; }
    inval_all(); return 1;
}
