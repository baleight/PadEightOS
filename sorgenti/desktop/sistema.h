// sistema.h - Sistema: lo stato dell'iPad e le impostazioni; e la sua pagina Aspetto (tema, colore, icone), che vale subito per tutte le app.
// Le righe sono bottoni ST_ROW larghi quanto il riquadro: si disegnano qui, col velo quando il dito ci sta sopra.
#define SS_X (PORT ? 16 : 512)
#define SS_Y (PORT ? 304 : 48)
#define SS_IY(i) (PORT ? 52 + (i) % 4 * 60 : 60 + (i) * 76)            // le righe sullo stato: in verticale su due colonne
#define SS_W (PORT ? 736 : 496)
static void sl_inval(void)                      // luminosita' o volume sono cambiati, o la tinta
{ if (scr == S_SYS && !dlg_on) inval(SS_X, SS_Y + 424, SS_W, 128); else if (sl_who == 3) inval_all(); cc_inval(); }
static int sl_hue(int f) { int v = imin(AS_HUES - 1, f * AS_HUES / 1000); if (v == as_hue && !as_nome) return 0; te_via(); as_hue = v; as_pick(); return 1; }

// ------------------------------------------------------------ righe
static void ss_row(int id, int x, int y, int w, int h, const char *s, const char *t, const char *sub)       // simbolo, nome e, sotto, una spiegazione
{
    if (down_on(id)) rrect(x + 4, y, w - 8, h, 12, C(ON_SURFACE), 24);
    sym(x + 20, y + (h - 24) / 2, s, C(ON_SURFACE_VAR));
    text(&f_txt, x + 60, y + (sub ? h / 2 - 22 : (h - f_txt.h) / 2), t, C(ON_SURFACE)); if (sub) text(&f_small, x + 60, y + h / 2 + 2, sub, C(ON_SURFACE_VAR));
}
static void ss_value(int x, int y, int w, int h, const char *v) { textr(&f_lab, x + w - 20, y + (h - f_lab.h) / 2, v, C(ACCENT)); }
static const struct { short id; const char *s, *t; } ss_sw[4] = {{B_LOCK, SY_lock, "Schermo di blocco"}, {B_AUTOBL, SY_brightness_auto, "Luce automatica"}, {B_ROT, SY_screen_rotation, "Gira da solo"}, {B_CURSOR, SY_touch_app, "Mostra il tocco"}};
static int ss_on(int i) { return i == 0 ? lock_on : i == 1 ? abl_on : i == 2 ? rot_on : show_cur; }
static void ss_layout(void)
{
    int i, x = SS_X, y = SS_Y, w = SS_W, k = (w - 8) / 2;
    add(B_LOOK, x, y, w, 72, ST_ROW, 0); add(B_AGAPRI, 24, SS_IY(0), PORT ? 352 : 468, PORT ? 60 : 76, ST_ROW, 0);
    for (i = 0; i < 4; i++) add(ss_sw[i].id, x, y + 84 + i * 52, w, 52, ST_ROW, 0);
    add(B_AUTOS, x, y + 308, w, 52, ST_ROW, 0); if (pb_switch() >= 0) add(B_SWMODE, x, y + 360, w, 52, ST_ROW, 0);
    add(B_VOLT, x, y + 432, 56, 56, ST_ROW, 0);
    add(B_CALIB, x, y + 560, k, 44, ST_NORM, "Calibra il touch"); add(B_RTOUCH, x + k + 8, y + 560, k, 44, ST_NORM, "Riavvia il touch");
    add(B_RUI, x, y + 612, k, 44, ST_NORM, "Riavvia la grafica"); add(B_POWER, x + k + 8, y + 612, k, 44, ST_OUT, SY_power_settings_new " Spegni...");
    if (exists(RUNDIR "/carica.stato")) add(B_FAST, PORT ? 24 : 290, SS_IY(2), PORT ? 352 : 206, PORT ? 60 : 76, ST_ROW, 0);
    nav(B_CHECK, 292, 210, ST_NORM, SY_checklist " Collaudo guidato"); nav(B_GUIDE, 510, 120, ST_NORM, SY_help " Guida"); nav(B_PIN, 638, 130, ST_NORM, SY_lock " Codice");
}
static int ss_down(int x, int y)                // il dito su uno dei due cursori
{
    int i;
    for (i = 0; i < 2; i++) if (sl_hit(2 - i, SS_X, SS_Y + 432 + i * 56, SS_W, x, y)) return 1;
    return 0;
}
static void draw_sys(void)
{
    static const char *const k[8] = {"Modello e sistema", "Batteria", "Ricarica", "Acceso da", "Memoria", "Rete USB", "Touch", "Calibrazione"};
    static const char *const s[8] = {SY_tablet_mac, SY_battery_full, SY_bolt, SY_schedule, SY_memory, SY_usb, SY_touch_app, SY_adjust};
    char v[96], rel[64]; int i, n, x, y, w, e;
    if (PORT) card(16, 48, 736, 248); else card(16, 48, 484, 656);
    for (i = 0; i < 8; i++) {
        x = PORT ? 32 + i / 4 * 360 : 32; y = SS_IY(i); w = PORT ? i == 2 && btn(B_FAST) ? 160 : 270 : 390;
        v[0] = 0;
        switch (i) {
        case 0: if ((n = rdfile("/etc/versione", rel, 16)) && rel[n-1] == '\n') rel[n-1] = 0;
                n = snprintf(v, sizeof v, "iPad 1, Linux %s%s", rel, n ? ", kernel " : "");
                n += rdfile(PROCDIR "/sys/kernel/osrelease", v + n, sizeof v - n); if (v[n-1] == '\n') v[n-1] = 0; break;
        case 1: if (bat < 0) strcpy(v, "non leggibile con questo kernel"); else snprintf(v, sizeof v, "%d%%, %s, %d,%d%d V, %d °C", bat, bat_st == 'C' ? "in carica" : bat_st == 'F' ? "carica" : "in uso", bat_mv / 1000, bat_mv / 100 % 10, bat_mv / 10 % 10, bat_dc / 10); break;
        case 2: charge_txt(v, sizeof v); break;
        case 3: uptxt(v, sizeof v); break;
        case 4: snprintf(v, sizeof v, "%lu di %lu MB di RAM in uso", mem_used / 1024, mem_tot / 1024); break;
        case 5: snprintf(v, sizeof v, "%s%s", ip[0] ? ip : "assente", usb_up ? "" : " (scollegata)"); break;
        case 6: if (touch_ok) snprintf(v, sizeof v, "attivo, %d tocchi", seen); else strcpy(v, "in attesa del primo tocco"); break;
        case 7: strcpy(v, tcal[1] == 14744 && tcal[3] == 19660 && !tcal[0] && !tcal[2] ? "di fabbrica" : "personalizzata"); break;
        }
        n = PORT ? 60 : 76; if (!i) { if (down_on(B_AGAPRI)) rrect(24, y + 4, PORT ? 352 : 468, n - 8, 12, C(ON_SURFACE), 24); sym(PORT ? 344 : 460, y + (n - 24) / 2, SY_chevron_right, C(ON_SURFACE_VAR)); if (ae_new && ae_n && ae_state(AE + ae_n - 1) == SV_UP) avv_numero(PORT ? 336 : 446, y + n / 2 - 6); }
        badge(x, y + (n - 40) / 2, s[i], C(SECONDARY_BOX), C(ON_SECONDARY_BOX));
        text(&f_small, x + 56, y + n / 2 - 21, k[i], C(ON_SURFACE_VAR)); text(width(&f_txt, v) > w ? &f_small : &f_txt, x + 56, y + n / 2 - 1, v, C(ON_SURFACE));
        if (i == 2 && btn(B_FAST)) { struct btn *b = btn(B_FAST); int r = b->x + b->w - 16; if (down_on(B_FAST)) rrect(b->x + 40, y + 6, b->w - 48, n - 12, 12, C(ON_SURFACE), 24); lever(r - 52, y + (n - 32) / 2, fast_chg, 0); textr(&f_small, r - 62, y + (n - f_small.h) / 2, "Veloce", C(ON_SURFACE_VAR)); }
        if (PORT ? i % 4 < 3 : i < 7) line(x + 56, y + n - 1, PORT ? 280 : 396);
    }
    if (!PORT) text(&f_small, 88, 676, exists(RUNDIR "/memoria.stato") ? "Le impostazioni restano anche spegnendo l'iPad." : "Le impostazioni si perdono spegnendo l'iPad.", C(ON_SURFACE_VAR));
    x = SS_X; y = SS_Y; w = SS_W;
    card(x, y, w, 72); if (down_on(B_LOOK)) rrect(x, y, w, 72, 16, C(ON_SURFACE), 24);
    badge(x + 16, y + 16, SY_palette, C(PRIMARY_BOX), C(ON_PRIMARY_BOX)); text(&f_title, x + 72, y + 11, "Aspetto", C(ON_SURFACE));
    for (e = 0, i = 0; i < (int)(sizeof as_ready / sizeof as_ready[0]); i++) if (as_ready[i].h == as_hue) e = i + 1;
    snprintf(v, sizeof v, "Tema %s, %s", as_mode == AS_DARK ? "scuro" : as_mode == AS_AUTO ? "automatico" : "chiaro", as_nome ? as_nome : e ? as_ready[e-1].n : "tinta a scelta"); text(&f_small, x + 72, y + 39, v, C(ON_SURFACE_VAR));
    sym(x + w - 40, y + 24, SY_chevron_right, C(ON_SURFACE_VAR));
    card(x, y + 80, w, 216);
    for (i = 0; i < 4; i++) { ss_row(ss_sw[i].id, x, y + 84 + i * 52, w, 52, ss_sw[i].s, ss_sw[i].t, 0); lever(x + w - 72, y + 84 + i * 52 + 10, ss_on(i), 0); }
    e = pb_switch() >= 0; card(x, y + 304, w, e ? 112 : 60);
    ss_row(B_AUTOS, x, y + 308, w, 52, SY_timer, "Schermo spento dopo", 0); ss_value(x, y + 308, w, 52, auto_lab());
    if (e) { ss_row(B_SWMODE, x, y + 360, w, 52, SY_volume_off, "Levetta sul fianco", 0); ss_value(x, y + 360, w, 52, sw_mute ? "Muto" : "Blocca la rotazione"); }
    card(x, y + 424, w, 128); if (down_on(B_VOLT)) rrect(x + 8, y + 436, 48, 48, 24, C(ON_SURFACE), 24);
    sl_draw(2, x, y + 432, w); sl_draw(1, x, y + 488, w);
}

// ------------------------------------------------------------ Aspetto
#define AX_W (PORT ? 736 : 624)
static const char *const ax_mode[3] = {SY_light_mode "  Chiaro", SY_dark_mode "  Scuro", SY_routine "  Automatico"}, *const ax_icons[2] = {"Ognuna col suo colore", "In tinta col tema"};
#define AX_READY ((int)(sizeof as_ready / sizeof as_ready[0]))
static int ax_cell(void) { return (AX_W - 32) / AX_READY; }
static void ax_layout(void)
{
    int i, w = AX_W - 32, off = as_mode != AS_AUTO;
    for (i = 0; i < 3; i++) add(B_LKMODE + i, 32 + i * w / 3, 96, (i + 1) * w / 3 - i * w / 3, 48, ST_ROW, 0);
    for (i = 0; i < 4; i++) add(B_LKHOUR + i, (int[]){146, 262, 370, 486}[i], 160, 48, 48, off ? ST_OFF : ST_ICO, i & 1 ? SY_add : SY_remove);
    for (i = 0; i < AX_READY; i++) add(B_LKHUE + i, 32 + i * ax_cell(), 280, ax_cell(), 84, ST_ROW, 0);
    for (i = 0; i < 2; i++) add(B_LKICON + i, 32 + i * w / 2, 526, w / 2, 48, ST_ROW, 0);
    add(B_LKRESET, 16, 600, 300, 48, ST_OUT, SY_restart_alt "  Ripristina aspetto iniziale"); if (sf_path[0]) add(B_LKPHOTO, 324, 600, 316, 48, ST_OUT, SY_image "  Togli la foto di sfondo");
}
static int ax_down(int x, int y) { return y >= 408 && y < 464 && x >= 24 && x < AX_W + 8 ? sl_down(3, 32, AX_W - 32, x) : 0; }
static void ax_btn(int x, int y, int w, const char *l, unsigned bg, unsigned fg) { rrect(x, y, w, 44, 22, bg, 256); textc(&f_lab, x, y, w, 44, l, fg); }
static void ax_text(int x, int y, int w)                // un riquadro con le scritte e gli interruttori
{
    rrect(x, y, w, 96, 16, C(CARD), 256);
    text(&f_title, x + 16, y + 14, "Titolo", C(ON_SURFACE)); text(&f_txt, x + 16, y + 41, "Testo normale", C(ON_SURFACE)); text(&f_small, x + 16, y + 66, "Spiegazione, e un ", C(ON_SURFACE_VAR));
    text(&f_small, x + 16 + width(&f_small, "Spiegazione, e un "), y + 66, "collegamento", C(ACCENT)); lever(x + w - 128, y + 14, 0, 0); lever(x + w - 68, y + 14, 1, 0);
}
static void ax_sample(int x, int y, int w, int h)       // l'anteprima: un pezzo di Home e qualche componente
{
    static const short id[6] = {B_NAVI, B_NOTE, B_CLOCK, B_FILE, B_NET, B_SYS}; int i, n = PORT ? 6 : 3, k = (w - 32) / n, s = PORT ? 72 : 80;
    rrect(x, y, w, h, 28, C(SURFACE), 256); edge(x, y, w, h, 28, 1, C(OUTLINE_VAR));
    for (i = 0; i < 6; i++) { int u = x + 16 + i % n * k, v = y + (PORT ? 14 : 24) + i / n * 124; app_icon(id[i], u + (k - s) / 2, v, s, 0); textc(&f_small, u, v + s + 4, k, 22, home_f[i].l, C(ON_SURFACE)); }
    if (PORT) {                                 // larga e bassa: le scritte a sinistra, il resto a destra
        k = (w - 48) / 2; i = (k - 16) / 3; y += 126; ax_text(x + 16, y, k); x += 32 + k; slider(x, y, k, 620); y += 52;
        ax_btn(x, y, i, "Principale", C(PRIMARY), C(ON_PRIMARY)); ax_btn(x + i + 8, y, i, "Normale", C(SECONDARY_BOX), C(ON_SECONDARY_BOX)); ax_btn(x + 2 * i + 16, y, i, "Elimina", C(ERROR), C(ON_ERROR)); return;
    }
    y += 280; ax_text(x + 16, y, w - 32); y += 110; slider(x + 24, y, w - 48, 620); y += 60; i = (w - 40) / 2;
    ax_btn(x + 16, y, i, "Principale", C(PRIMARY), C(ON_PRIMARY)); ax_btn(x + 24 + i, y, i, "Normale", C(SECONDARY_BOX), C(ON_SECONDARY_BOX)); y += 52;
    edge(x + 16, y, i, 44, 22, 1, C(OUTLINE)); textc(&f_lab, x + 16, y, i, 44, "Contornato", C(ACCENT)); ax_btn(x + 24 + i, y, i, "Elimina", C(ERROR), C(ON_ERROR));
}
static void ax_draw(void)
{
    int i, w = AX_W, c = ax_cell(), off = as_mode != AS_AUTO; char b[16];
    card(16, 48, w, 172); text(&f_title, 32, 60, "Tema", C(ON_SURFACE));
    for (i = 0; i < 3; i++) seg(B_LKMODE + i, i, 3, as_mode == i, ax_mode[i]);
    text(&f_txt, 32, 173, "Scuro dalle", off ? mix(C(CARD), C(ON_SURFACE), 97) : C(ON_SURFACE)); text(&f_txt, 326, 173, "alle", off ? mix(C(CARD), C(ON_SURFACE), 97) : C(ON_SURFACE));
    for (i = 0; i < 2; i++) { snprintf(b, sizeof b, "%d:00", i ? as_to : as_from); textc(&f_lab, i ? 418 : 194, 160, 68, 48, b, off ? mix(C(CARD), C(ON_SURFACE), 97) : C(ON_SURFACE)); }
    card(16, 232, w, 240); text(&f_title, 32, 244, "Colore principale", C(ON_SURFACE));
    for (i = 0; i < AX_READY; i++) {
        int x = 32 + i * c + (c - 52) / 2, on = !as_nome && as_hue == as_ready[i].h, dn = down_on(B_LKHUE + i); const unsigned *r = as_roles[as_ready[i].h][as_dark];
        if (on || dn) edge(x - 4, 280, 60, 60, 30, 3, on ? C(ACCENT) : C(OUTLINE_VAR));
        rrect(x, 284, 52, 52, 26, r[C_PRIMARY], 256); if (on) sym(x + 14, 298, SY_check, r[C_ON_PRIMARY]);
        textc(&f_small, 32 + i * c, 342, c, 22, as_ready[i].n, on ? C(ACCENT) : C(ON_SURFACE_VAR));
    }
    { char t[90]; snprintf(t, sizeof t, as_nome ? "Adesso c'è il tema %s: scegliendo un colore si toglie" : "Oppure scegli la tinta", as_nome); text(&f_small, 32, 382, t, C(ON_SURFACE_VAR)); }
    for (i = 0; i < AS_HUES; i++) { int a = 32 + i * (w - 32) / AS_HUES, z = 32 + (i + 1) * (w - 32) / AS_HUES, s0 = cx0, s1 = cx1; cx0 = imax(cx0, a); cx1 = imin(cx1, z); rrect(32, 420, w - 32, 32, 16, as_roles[i][as_dark][C_PRIMARY], 256); cx0 = s0; cx1 = s1; }
    if (!as_nome && as_hue < AS_HUES) { int x = 32 + (2 * as_hue + 1) * (w - 32) / AS_HUES / 2; rrect(x - 7, 408, 14, 56, 7, C(CARD), 256); rrect(x - 4, 411, 8, 50, 4, C(ON_SURFACE), 256); }
    card(16, 484, w, 104); text(&f_title, 32, 494, "Icone delle app", C(ON_SURFACE));
    for (i = 0; i < 2; i++) seg(B_LKICON + i, i, 2, !as_tile && as_mono == i, ax_icons[i]);
    if (!sf_path[0]) text(&f_small, 330, 614, "Vale subito, anche per le app nuove.", C(ON_SURFACE_VAR));
    if (PORT) { card(16, 660, w, 300); text(&f_title, 32, 670, "Anteprima", C(ON_SURFACE)); ax_sample(32, 704, w - 32, 244); }
    else { card(656, 48, 352, 656); text(&f_title, 672, 60, "Anteprima", C(ON_SURFACE)); ax_sample(672, 96, 320, 592); }
}
static int ax_action(int id)
{
    if (id == B_LOOK) go(S_LOOK);
    else if (id >= B_LKMODE && id < B_LKMODE + 3) as_mode = id - B_LKMODE;
    else if (id >= B_LKICON && id < B_LKICON + 2) te_via(), as_mono = id - B_LKICON;
    else if (id >= B_LKHOUR && id < B_LKHOUR + 4) { int *h = id < B_LKHOUR + 2 ? &as_from : &as_to; *h = (*h + ((id - B_LKHOUR) & 1 ? 1 : 23)) % 24; }
    else if (id >= B_LKHUE && id < B_LKHUE + AX_READY) te_via(), as_hue = as_ready[id - B_LKHUE].h;
    else if (id == B_LKPHOTO) { sf_clear(); say("Foto di sfondo tolta"); }
    else if (id == B_LKRESET) { te_via(); as_mode = as_hue = as_mono = 0; as_from = 20; as_to = 7; say("Aspetto iniziale"); }
    else return 0;
    as_pick(); save_conf(); inval_all(); return 1;
}
