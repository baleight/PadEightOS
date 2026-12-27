// check.h - Collaudo guidato (da Sistema): una prova alla volta per dita, tasti, levetta, suono, luce, rotazione e cavo, cioe' per
// quello che si puo' controllare solo con l'iPad in mano. L'esito resta in DOCDIR/collaudo.txt.
enum { CL_DITO, CL_DUE, CL_HOME, CL_VOL, CL_POWER, CL_LEVA, CL_SUONO, CL_CUFFIE, CL_LUCE, CL_GIRA, CL_ALTO, CL_CAVO, CL_MURO, CL_N };
#define CL_FILE DOCDIR "/collaudo.txt"
static int tx, ty, tdown, tx2, ty2, tdown2;     // il dito e il secondo dito (ipadui.c)
static const struct { const char *name, *l1, *l2; } cl_s[CL_N] = {
    {"Precisione del tocco", "Tocca il centro del cerchio, cinque volte.", ""},
    {"Due dita", "Appoggia due dita vicine e allargale,", "come per ingrandire una foto."},
    {"Tasto Home", "Premi una volta il tasto Home.", "Per uscire usa il pulsante qui sotto."},
    {"Volume", "Premi il tasto che alza il volume, poi quello che lo abbassa.", ""},
    {"Tasto di accensione", "Premi per un attimo il tasto di accensione.", "Questa volta lo schermo resta acceso."},
    {"Levetta sul fianco", "", ""},
    {"Altoparlante", "Senza cuffie collegate, tocca «Suona» e ascolta.", ""},
    {"Cuffie", "Se ne hai un paio, collegale adesso.", "Altrimenti tocca «Salta»."},
    {"Sensore di luce", "Copri con la mano il bordo nero opposto al tasto Home.", "In una stanza buia non si può provare: tocca «Salta»."},
    {"Rotazione", "Metti l'iPad in verticale, col tasto Home in basso.", ""},
    {"Rotazione al contrario", "Ora giralo ancora, col tasto Home in alto.", ""},
    {"Cavo USB", "", ""},
    {"Caricatore da muro", "Se ce l'hai, collegalo al posto del PC e aspetta un minuto.", "Altrimenti tocca «Salta»."}};
static const char *const cl_sy[CL_N] = {SY_touch_app, SY_pinch, SY_home, SY_volume_up, SY_power_settings_new, SY_toggle_on, SY_speaker, SY_headphones, SY_light_mode, SY_screen_rotation, SY_screen_rotation_up, SY_usb, SY_power};
static int cl_i = CL_N, cl_ph, cl_sum, cl_min, cl_max, cl_rot, cl_one, cl_new; static long cl_t, cl_ok;       // cl_ph: a che punto e' la prova; cl_ok: istante in cui e' finita
static char cl_res[CL_N], cl_note[CL_N][64];    // esito: 0 da fare, 1 va, 2 non va, 3 saltata
static const char *const cl_word[4] = {"da fare", "va", "non va", "saltata"};

static void cl_save(void)
{
    static char o[CL_N * 120 + 80]; char h[8], d[64]; int i, n;
    if (!cl_new) return;
    cl_new = 0; h[0] = d[0] = 0; if (wall() > 1700000000) { hhmm(h, wall() % 86400); date_it(d, sizeof d); }
    n = snprintf(o, sizeof o, "Collaudo di %s, ore %s\n", d[0] ? d : "data sconosciuta", h[0] ? h : "?");
    for (i = 0; i < CL_N; i++) n += snprintf(o + n, sizeof o - n, "%s: %s%s%s%s\n", cl_s[i].name, cl_word[(int)cl_res[i]], cl_note[i][0] ? " (" : "", cl_note[i], cl_note[i][0] ? ")" : "");
    mkdir(DOCDIR, 0755); if (put_file(CL_FILE, o, n)) say("L'esito non si può salvare");
}
static void cl_leave(void) { if (cl_i == CL_GIRA || cl_i == CL_ALTO) rot_on = cl_rot; if (cl_i == CL_SUONO || cl_i == CL_CUFFIE) vol_out(); }
static void cl_close(void) { cl_leave(); cl_i = CL_N; cl_save(); }         // si esce dalla schermata
static void cl_set(int i)
{
    cl_leave(); cl_i = i; cl_ph = cl_sum = cl_max = 0; cl_min = 1 << 20; cl_ok = 0; cl_t = t_ms;
    if (i == CL_GIRA || i == CL_ALTO) { cl_rot = rot_on; rot_on = 1; }
    if (i == CL_N) cl_save();
    inval_all();
}
static void cl_next(void) { cl_set(cl_one ? CL_N : cl_i + 1); }
static void cl_open(void) { go(S_CHECK); ap_hush(); cl_one = 0; cl_set(CL_N); }
static void cl_end(int r, const char *note) { if (cl_ok || cl_i >= CL_N) return; cl_res[cl_i] = r; strlcpy(cl_note[cl_i], note, sizeof cl_note[0]); cl_new = 1; cl_ok = t_ms ? t_ms : 1; inval_all(); }
static void cl_play(void) { char *av[] = {(char *)SUONOBIN, (char *)"tono", 0}; ck_write_vol(imax(vol, 10)); run_bg(av, 0); }
static void cl_target(int k, int *x, int *y) { *x = k == 4 ? W / 2 : k & 1 ? W * 5 / 6 : W / 6; *y = k == 4 ? NAVY - 230 : k & 2 ? NAVY - 80 : TOPH + 130; }
static int cl_btn(int dn)                       // un tasto fisico: 1 = serviva alla prova, e non fa altro
{
    if (cl_ok || (cl_i != CL_HOME && cl_i != CL_VOL && cl_i != CL_POWER)) return cl_ok && cl_i >= CL_HOME && cl_i <= CL_POWER;
    if (cl_i == CL_HOME && (dn & PB_HOME)) cl_end(1, "");
    if (cl_i == CL_POWER && (dn & PB_POWER)) cl_end(1, "");
    if (cl_i == CL_VOL && (dn & (PB_UP | PB_DOWN))) {
        if (!cl_ph) { cl_ph = dn & PB_UP ? PB_UP : PB_DOWN; inval_all(); }
        else if (!(dn & cl_ph)) cl_end(cl_ph == PB_UP ? 1 : 2, cl_ph == PB_UP ? "" : "su e giù scambiati");
    }
    return 1;
}
static void cl_tick(void)
{
    char b[64]; static long ft;
    if (scr != S_CHECK || cl_i >= CL_N || asleep) return;
    if (cl_ok) { if (t_ms - cl_ok > (cl_res[cl_i] == 1 ? 1000 : 250)) cl_next(); return; }
    if (cl_i == CL_DUE && tdown && tdown2) {
        int d = isqrt((tx - tx2) * (tx - tx2) + (ty - ty2) * (ty - ty2));
        cl_min = imin(cl_min, d); cl_max = imax(cl_max, d); inval(0, TOPH + 220, W, NAVY - TOPH - 220);
        if (cl_max - cl_min > 200 && d == cl_max) { snprintf(b, sizeof b, "da %d a %d punti", cl_min, cl_max); cl_end(1, b); }
    }
    if (t_ms - ft < 300) return;
    ft = t_ms;
    if (cl_i == CL_CUFFIE && !cl_ph && exists(RUNDIR "/cuffie")) { cl_ph = 1; cl_play(); inval_all(); }
    if (cl_i == CL_LUCE && als >= 0) { cl_min = imin(cl_min, als); cl_max = imax(cl_max, als); if (cl_max >= 4 && cl_min * 3 <= cl_max) { snprintf(b, sizeof b, "da %d a %d", cl_max, cl_min); cl_end(1, b); } else inval(0, TOPH + 280, W, 60); }
    if ((cl_i == CL_GIRA && orient == 2) || (cl_i == CL_ALTO && orient == 3)) { if (!cl_ph) { cl_ph = 1; inval_all(); } } else if ((cl_i == CL_GIRA || cl_i == CL_ALTO) && cl_ph) { cl_ph = 0; inval_all(); }
    if (cl_i == CL_CAVO || cl_i == CL_MURO) {
        b[0] = 0; rdfile(RUNDIR "/carica.stato", b, sizeof b);
        if (cl_i == CL_MURO) { if (b[0] == 'a' && b[1] == 'l') { char *e = strchr(b, '\n'); if (e) *e = 0; cl_end(1, b); } }
        else if (!cl_ph) { if (b[0] == 'b') { cl_ph = 1; cl_t = t_ms; inval_all(); } }
        else if (b[0] == 'p') { char n[48]; snprintf(n, sizeof n, "tornato dopo %d s", (int)((t_ms - cl_t) / 1000)); cl_end(1, n); }
    }
}
static void cl_tap(int i)
{
    int x, y, r;
    if (i == 3) { cl_one = 0; cl_set(0); return; }                              // da capo
    if (cl_i == CL_N) { if (i >= 20 && i < 20 + CL_N) { cl_one = 1; cl_set(i - 20); } return; }
    if (cl_ok) return;
    if (i == 2) { cl_end(3, ""); return; }
    if (i == 4) { cl_end(2, cl_ph ? "a metà" : ""); return; }
    if (i == 5) { cl_play(); return; }
    if (cl_i == CL_DITO && i == 9) {
        cl_target(cl_ph, &x, &y); r = isqrt((d_x - x) * (d_x - x) + (d_y - y) * (d_y - y));
        if (r > 120) { say("Più vicino al centro del cerchio"); return; }
        cl_sum += r;
        if (++cl_ph == 5) { char b[64]; snprintf(b, sizeof b, "scarto medio %d punti", cl_sum / 5); cl_ph = 4; cl_end(cl_sum <= 5 * 26 ? 1 : 2, b); } else inval_all();
    } else if (cl_i == CL_LEVA) {
        if (!cl_ph) { cl_min = pb_switch(); cl_ph = 1; inval_all(); return; }
        r = pb_switch();
        if (cl_min == 1 && r == 0) cl_end(1, "");
        else if (cl_min == 0 && r == 1) { sw_inv = !sw_inv; save_conf(); cl_end(1, "era letta al contrario, corretta"); }
        else cl_end(2, "la posizione non cambia");
    } else if (cl_i == CL_SUONO && !cl_ph) { cl_ph = 1; cl_play(); inval_all(); }
    else if (cl_i == CL_SUONO || cl_i == CL_CUFFIE) cl_end(i ? 2 : 1, i ? "non si sente" : "");
    else if (cl_i == CL_GIRA || cl_i == CL_ALTO) cl_end(i ? 2 : 1, i ? "scritta al contrario" : "");
}
static void cl_layout(void)
{
    int i, y = NAVY - 190, x = W / 2;
    if (cl_i == CL_N) {
        int h = imin(48, (NAVY - TOPH - 90) / CL_N);
        nav(B_ROW + 3, 292, 240, ST_ACC, cl_res[0] ? "Ricomincia" : "Comincia");
        for (i = 0; i < CL_N; i++) add(B_ROW + 20 + i, 18, TOPH + 74 + i * h, W - 36, h, ST_ROW, 0);
        return;
    }
    nav(B_ROW + 2, 292, 170, ST_TXT, SY_skip_next_f " Salta"); nav(B_ROW + 4, 470, 170, ST_TXT, SY_cancel " Non funziona");
    if (cl_ok) return;
    if (cl_i == CL_DITO) add(B_ROW + 9, 0, TOPH, W, NAVY - TOPH, ST_ROW, 0);
    if (cl_i == CL_LEVA) add(B_ROW, x - 120, y, 240, 64, ST_ACC, "Fatto");
    if (cl_i == CL_SUONO && !cl_ph) add(B_ROW, x - 120, y, 240, 64, ST_ACC, "Suona");
    if ((cl_i == CL_SUONO || cl_i == CL_CUFFIE) && cl_ph) { add(B_ROW, x - 330, y, 210, 64, ST_ACC, "Sì, si sente"); add(B_ROW + 1, x - 105, y, 210, 64, ST_NORM, "No"); add(B_ROW + 5, x + 120, y, 210, 64, ST_OUT, "Suona ancora"); }
    if ((cl_i == CL_GIRA || cl_i == CL_ALTO) && cl_ph) { add(B_ROW, x - 220, y, 210, 64, ST_ACC, "Sì"); add(B_ROW + 1, x + 10, y, 210, 64, ST_NORM, "No"); }
}
static void cl_draw(void)
{
    char b[96]; int i, x, y = TOPH + 200; const char *a, *c;
    const unsigned col[4] = {C(ON_SURFACE_VAR), C(GOOD), C(ERROR), C(ON_SURFACE_VAR)}; const char *const ic[4] = {SY_radio_button_unchecked, SY_check_circle, SY_cancel, SY_skip_next_f};
    if (cl_i == CL_N) {
        int h = imin(48, (NAVY - TOPH - 90) / CL_N), n = 0; for (i = 0; i < CL_N; i++) n += cl_res[i] == 1;
        if (cl_res[0]) snprintf(b, sizeof b, "Prove riuscite: %d di %d", n, CL_N); else strcpy(b, "Collaudo guidato: circa tre minuti");
        textc(&f_big, 0, TOPH + 12, W, 40, b, C(ON_SURFACE)); card(12, TOPH + 66, W - 24, CL_N * h + 16);
        for (i = 0; i < CL_N; i++) {
            int r = cl_res[i], yy = TOPH + 74 + i * h, w = width(&f_small, cl_word[r]);
            veil(B_ROW + 20 + i, 18, yy + 1, W - 36, h - 2, 12); if (i + 1 < CL_N) line(76, yy + h - 1, W - 106);
            sym(34, yy + (h - 24) / 2, cl_sy[i], C(ACCENT)); text(&f_txt, 76, yy + (h - f_txt.h) / 2, cl_s[i].name, C(ON_SURFACE));
            sym(W - 58, yy + (h - 24) / 2, ic[r], col[r]); textr(&f_small, W - 68, yy + (h - f_small.h) / 2, cl_word[r], col[r]);
            if (cl_note[i][0]) textr(&f_small, W - 86 - w, yy + (h - f_small.h) / 2, cl_note[i], C(ON_SURFACE_VAR));
        }
        return;
    }
    for (i = 0; i < CL_N; i++) { int w = (W - 60) / CL_N; rrect(30 + i * w, TOPH + 16, w - 6, 8, 4, i == cl_i ? C(PRIMARY) : cl_res[i] == 1 ? C(GOOD_BAR) : cl_res[i] == 2 ? C(ERROR_BAR) : C(TRACK), 256); }
    a = cl_s[cl_i].l1; c = cl_s[cl_i].l2;
    if (cl_i == CL_LEVA) { a = cl_ph ? "Ora rimettila dall'altra parte, senza puntino," : "Sposta la levetta finché si vede il puntino arancione,"; c = "poi tocca «Fatto»."; }
    if (cl_i == CL_CAVO) { a = cl_ph ? "Staccato. Ora riattaccalo al PC e aspetta." : "Stacca il cavo USB dall'iPad."; c = cl_ph ? "Può volerci mezzo minuto." : "Se non è collegato a un PC, tocca «Salta»."; }
    if (cl_i == CL_VOL && cl_ph) a = "Bene. Ora l'altro tasto del volume.";
    if (cl_i == CL_SUONO && cl_ph) a = "Hai sentito due note?";
    if (cl_i == CL_CUFFIE && cl_ph) { a = "Cuffie viste. Il suono esce da lì?"; c = ""; }
    if ((cl_i == CL_GIRA || cl_i == CL_ALTO) && cl_ph) a = "La scritta è dritta?";
    rrect(W / 2 - 40, y - 100, 80, 80, 28, C(SECONDARY_BOX), 256); sym(W / 2 - 12, y - 72, cl_sy[cl_i], C(ON_SECONDARY_BOX));
    textc(&f_big, 0, y, W, 40, cl_s[cl_i].name, C(ON_SURFACE)); textc(&f_txt, 0, y + 50, W, 30, a, C(ON_SURFACE)); textc(&f_txt, 0, y + 80, W, 30, c, C(ON_SURFACE_VAR));
    if (cl_ok) {
        int r = cl_res[cl_i]; const char *t = r == 1 ? "Va bene" : r == 2 ? "Segnato: non va" : "Saltata"; x = (W - width(&f_big, t) - 34) / 2;
        sym(x, y + 162, ic[r], col[r]); text(&f_big, x + 34, y + 174 - f_big.h / 2, t, col[r]); if (r == 1 && cl_note[cl_i][0]) textc(&f_txt, 0, y + 200, W, 30, cl_note[cl_i], C(ON_SURFACE_VAR)); return;
    }
    if (cl_i == CL_DITO) { cl_target(cl_ph, &x, &y); disk(x, y, 34, C(PRIMARY)); disk(x, y, 26, C(SURFACE)); disk(x, y, 6, C(ACCENT)); }
    if (cl_i == CL_DUE && tdown && tdown2) { disk(tx, ty, 46, C(PRIMARY)); disk(tx2, ty2, 46, C(TERTIARY)); }
    if (cl_i == CL_LUCE && als >= 0) { snprintf(b, sizeof b, "Luce letta: %d", als); textc(&f_txt, 0, y + 130, W, 30, b, C(ON_SURFACE_VAR)); }
}
