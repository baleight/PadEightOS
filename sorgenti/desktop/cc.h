// cc.h - Centro di controllo: si apre toccando (o trascinando giu') la barra in alto, si chiude toccando fuori.
// I suoi bottoni si aggiungono dopo quelli della schermata (da nbs in poi): finche' e' aperto contano solo quelli.
static void action(int id);
static void warm_tick(void)
{
    int h = wall() > 1700000000 ? wall() / 3600 % 24 : 12, w = warm_md == 2 || (warm_md == 1 && (h >= 20 || h < 7));
    if (w != warm) { warm = w; inval_all(); }
}

// ------------------------------------------------------------ luminosita' e volume: le due righe col cursore, qui e in Sistema
static int sl_x, sl_w; static void sl_inval(void);       // sl_who (chi si sta trascinando): 1 luminosita', 2 volume; dove comincia e quanto e' largo
static void sl_draw(int who, int x, int y, int w)               // alta 56: simbolo, cursore, valore
{
    char v[16]; const char *no = 0; int f = 0, a = abl_active(), e;
    if (who == 1) {
        if (!bl_max) no = "Luminosità non regolabile"; else if (a) { f = (abl_ofs + 6) * 1000 / 12; snprintf(v, sizeof v, abl_ofs > 0 ? "+%d" : "%d", abl_ofs); } else { f = bl_now * 1000 / bl_max; snprintf(v, sizeof v, "%d%%", (bl_now * 20 + bl_max / 2) / bl_max * 5); }
        sym(x + 20, y + 16, a ? SY_brightness_auto : SY_brightness_medium, C(ON_SURFACE_VAR));
    } else {
        if ((e = snd_state()) <= 0) no = e ? "Audio non disponibile" : "Audio: errore";
        f = vol * 1000 / VMAX; if (vol && !muted) snprintf(v, sizeof v, "%d%%", vol * 100 / VMAX); else strcpy(v, "Muto");
        sym(x + 20, y + 16, vol && !muted && !no ? SY_volume_up : SY_volume_off, C(ON_SURFACE_VAR));
    }
    if (no) { text(&f_txt, x + 64, y + (56 - f_txt.h) / 2, no, C(ON_SURFACE_VAR)); return; }
    slider(x + 64, y + 6, w - 140, f); textr(&f_lab, x + w - 20, y + (56 - f_lab.h) / 2, v, C(ON_SURFACE));
}
static void sl_move(int x)                      // il dito e' in x
{
    int f = imax(0, imin(1000, (x - sl_x) * 1000 / sl_w)), v;
    if (sl_who == 1) {
        if (!bl_max) return;
        if (abl_active()) abl_ofs = (f * 12 + 500) / 1000 - 6;
        else { bl_now = imax(1, bl_max * imax(1, (f * 20 + 500) / 1000) / 20); bl_write(bl_now); }
    } else if (sl_who == 2) { v = (f * VMAX + 500) / 1000; if (v == vol || snd_state() < 0) return; vol = v; vol_out(); }
    sl_inval();
}
static int sl_down(int who, int x0, int w, int x) { sl_who = who; sl_x = x0; sl_w = w; sl_move(x); return 1; }
static int sl_hit(int who, int x, int y, int w, int px, int py) { return px >= x + 44 && px < x + w - 56 && py >= y && py < y + 56 ? sl_down(who, x + 64, w - 140, px) : 0; }      // il dito in px, py: e' sulla riga che comincia in x, y?
static void sl_up(void) { sl_who = 0; save_conf(); sl_inval(); }

// ------------------------------------------------------------ il riquadro
#define CCW 520
#define CCM (ap_id("musica") || suo_spf() ? 88 : 0)            // senza un'app che suona la sua riga non c'e'
#define CCH (420 + CCM)
#define CCX (W - CCW - 12)
#define CCY (TOPH + 8)
#define CCS(i) (CCY + 236 + (i) * 56)           // le due righe col cursore
static int cc_out;
static void cc_inval(void) { if (cc_on) inval(CCX - 2, CCY - 2, CCW + 4, CCH + 4); }
static void cc_open(void) { if (locked || dlg_on || scr == S_CAL) return; cc_on = 1; sl_who = 0; press = flash = 0; inval_all(); }
static void cc_close(void) { if (!cc_on) return; cc_on = sl_who = 0; press = 0; inval_all(); }
static const short cc_six[6] = {B_CCWIFI, B_CCDARK, B_CCROT, B_CCWARM, B_CCABL, B_CCSLEEP};      // le sei caselle in alto
static void cc_layout(void)
{
    int i, y = CCY + 356; char t[8]; const char *s;
    for (i = 0; i < 6; i++) add(cc_six[i], CCX + 16 + i % 2 * 248, CCY + 16 + i / 2 * 72, 240, 64, ST_ROW, 0);
    if (suo_now(t, sizeof t, &s)) {
        for (i = 0; i < 3; i++) add(B_CCPREV + i, CCX + CCW - 16 - 168 + i * 54, y + 16, 48, 48, i == 1 ? ST_ACC : ST_TXT, i == 0 ? SY_skip_previous_f : i == 2 ? SY_skip_next_f : suo_playing() ? SY_pause_f : SY_play_arrow_f);
        add(B_CCMUSIC, CCX + 16, y, CCW - 32 - 176, 80, ST_ROW, 0);
    } else if (CCM) add(B_CCMUSIC, CCX + 16, y + 12, CCW - 32, 56, ST_NORM, SY_music_note "  Musica");
    y += CCM; add(B_CCSYS, CCX + 16, y, 157, 48, ST_NORM, SY_settings "  Sistema"); add(B_CCLOCK, CCX + 181, y, 157, 48, ST_NORM, SY_lock "  Blocca"); add(B_CCPOWER, CCX + 346, y, 158, 48, ST_NORM, SY_power_settings_new "  Spegni...");
}
static void cc_tile(int id, const char *s, const char *t, const char *st, int on)       // simbolo, nome e com'e' adesso
{
    struct btn *b = btn(id); unsigned bg = on ? C(PRIMARY) : C(BOX_HIGHEST), fg = on ? C(ON_PRIMARY) : C(ON_SURFACE); if (!b) return;
    rrect(b->x, b->y, b->w, b->h, 28, down_on(id) ? held(bg, fg) : bg, 256); sym(b->x + 18, b->y + 20, s, on ? fg : C(ON_SURFACE_VAR));
    text(&f_lab, b->x + 54, st ? b->y + 11 : b->y + (b->h - f_lab.h) / 2, t, fg); if (st) text(&f_small, b->x + 54, b->y + 33, clip(&f_small, st, b->w - 66), on ? fg : C(ON_SURFACE_VAR));
}
static void cc_draw(void)
{
    char t[200]; const char *s; int w = wifi_on(), y = CCY + 356;
    fill_a(0, 0, W, H, 0, 80);
    if (as_vetro) { rrect(CCX, CCY, CCW, CCH, 28, C(OUTLINE_VAR), 200); rrect(CCX + 1, CCY + 1, CCW - 2, CCH - 2, 28, C(BOX_LOW), 214); } else rrect(CCX, CCY, CCW, CCH, 28, C(BOX_LOW), 256);
    cc_tile(B_CCWIFI, SY_wifi, "Wi-Fi", w ? wf_cur[0] ? wf_cur : "Acceso" : "Spento", w);
    cc_tile(B_CCDARK, as_mode == AS_AUTO ? SY_routine : as_dark ? SY_dark_mode : SY_light_mode, "Tema", as_mode == AS_AUTO ? "Automatico" : as_dark ? "Scuro" : "Chiaro", as_dark);
    cc_tile(B_CCROT, rot_on ? SY_screen_rotation : SY_screen_lock_rotation, "Rotazione", rot_on ? "Automatica" : "Bloccata", rot_on);
    cc_tile(B_CCWARM, SY_nightlight, "Luce calda", warm_md == 2 ? "Sempre" : warm_md ? "Dalle 20 alle 7" : "Spenta", warm_md);
    cc_tile(B_CCABL, SY_brightness_auto, "Luce automatica", abl_on ? "Attiva" : "Spenta", abl_on);
    cc_tile(B_CCSLEEP, SY_bedtime, "Sospendi", 0, 0);
    sl_draw(1, CCX, CCS(0), CCW); sl_draw(2, CCX, CCS(1), CCW);
    if (suo_now(t, sizeof t, &s)) {
        rrect(CCX + 16, y, CCW - 32, 80, 16, C(CARD), 256); if (down_on(B_CCMUSIC)) rrect(CCX + 16, y, CCW - 32, 80, 16, C(ON_SURFACE), 24);
        text(&f_lab, CCX + 32, y + 18, clip(&f_lab, t, CCW - 32 - 200), C(ON_SURFACE)); text(&f_small, CCX + 32, y + 43, clip(&f_small, s, CCW - 32 - 200), C(ON_SURFACE_VAR));
    }
}
static void cc_down(int x, int y)
{
    int i;
    cc_out = !(x >= CCX && x < CCX + CCW && y >= CCY && y < CCY + CCH);
    for (i = 0; i < 2; i++) if (sl_hit(i + 1, CCX, CCS(i), CCW, x, y)) return;
    layout();
    touch_btn(nbs, x, y);
}
static void cc_up(int cancel)
{
    int id = press; press = 0;
    if (!cancel && d_y - ty > 60) { cc_close(); return; }          // trascinato in su
    if (cc_out) { if (!cancel) cc_close(); return; }
    if (!id) return;
    inval_btn(id);
    if (cancel || !press_in) return;
    flash = id; flash_t = t_ms; action(id);
}
static int cc_action(int id)
{
    switch (id) {
    case B_CCWIFI:
        if (wifi_on()) { wf_action(B_WFOFF); say("Wi-Fi spento"); }
        else { char c[4096]; rdfile(RUNDIR "/wpa.conf", c, sizeof c); if (strstr(c, "network=")) { wf_run("collega"); say("Mi collego al Wi-Fi..."); } else { cc_close(); go(S_WIFI); wf_sel = -1; wf_n = 0; wf_run("cerca"); } }
        break;
    case B_CCDARK: as_mode = (as_mode + 1) % 3; as_pick(); save_conf(); inval_all(); break;
    case B_CCROT: rot_on = !rot_on; save_conf(); inval_all(); say(rot_on ? "Lo schermo gira con l'iPad" : "Rotazione bloccata"); break;
    case B_CCABL: abl_on = !abl_on; if (!abl_on) als = -1; abl_ofs = 0; save_conf(); inval_all(); break;
    case B_CCWARM: warm_md = (warm_md + 1) % 3; save_conf(); warm_tick(); cc_inval(); break;
    case B_CCSLEEP: cc_close(); sleep_on(); break;
    case B_CCLOCK: cc_close(); lock_set(); inval_all(); break;
    case B_CCSYS: go(S_SYS); break;
    case B_CCPOWER: cc_close(); power_menu(); break;
    case B_CCMUSIC: if (!suo_spf()) return 0; cc_close(); sp_show(); break;           // senno' risponde Musica
    case B_CCPREV: suo_skip(-1); break;
    case B_CCPLAY: suo_toggle(); break;
    case B_CCNEXT: suo_skip(1); break;
    default: return 0;
    }
    return 1;
}
