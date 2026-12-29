// aggiorna.h - gli avvisi: ogni tanto AppStorEight riguarda da solo il suo elenco, e se c'e' qualcosa di nuovo (un'app, o Linux) lo dice con una
// striscia in alto, col numero sulla sua icona nella Home e sullo schermo di blocco. La stessa novita' si annuncia una volta sola.
// Qui si conferma anche una versione nuova di Linux: se l'interfaccia non arriva a farlo, l'iPad torna a quella di prima (bin/sistema).
#define AVV_CONF RUNDIR "/aggiorna.conf"         // "ACCESO VISTI": resta anche spegnendo (bin/memo)
#define AVV_W imin(W - 32, 620)
#define AVV_X ((W - AVV_W) / 2)
#define AVV_Y (TOPH + 8)
#define AVV_H 80
#ifdef UI_TEST
#define AVV_PRIMA 3                              // secondi dall'avvio al primo controllo
#define AVV_PROVA 4                              // quanto deve girare l'interfaccia perche' la versione nuova vada bene
#else
#define AVV_PRIMA 60
#define AVV_PROVA 40
#endif
enum { AVV_NO, AVV_NOVITA, AVV_PRONTO, AVV_FATTO };
static int avv_on = 1, avv_vis, avv_due, avv_dito, avv_pid, avv_s; static unsigned avv_visti; static long avv_t, avv_poi; static char avv_a[64], avv_b[96];    // avv_vis: la striscia che si vede; avv_due: quella che aspetta

static void avv_salva(void) { char b[32]; snprintf(b, sizeof b, "%d %u\n", avv_on, avv_visti); put_file(AVV_CONF, b, strlen(b)); }
static void avv_inval(void) { inval(AVV_X, AVV_Y, AVV_W, AVV_H); }
static void avv_via(void) { if (avv_vis) { avv_vis = 0; avv_inval(); } }
static unsigned avv_conta(int *n, int *linux_)   // quanti aggiornamenti ci sono, e un numero che cambia se cambiano
{
    unsigned h = 0; int i, s;
    for (*n = *linux_ = i = 0; i < ae_n; i++) if (AE[i].have && ((s = ae_state(AE + i)) == SV_UP || s == SV_PC)) {
        const char *p; unsigned k = 5381; for (p = AE[i].id; *p; p++) k = k * 33 + *p; for (p = AE[i].ver; *p; p++) k = k * 33 + *p;
        h += k; ++*n; if (is_os(AE + i)) *linux_ = 1;
    }
    return h;
}
static void avv_guarda(void)                     // e' arrivato l'elenco
{
    int n, l; unsigned h = avv_conta(&n, &l);
    avv_poi = t_ms + 12 * 3600000L; if (scr == S_HOME) inval_all();
    if (!n) { if (avv_due == AVV_NOVITA) avv_due = 0; return; }
    if (h == avv_visti) return;
    if (scr == S_STORE && !asleep) { avv_visti = h; avv_salva(); return; }        // li sta gia' vedendo
    avv_due = AVV_NOVITA;
}
static void avv_scrivi(int k)
{
    int n, l; unsigned h; struct ae_app *a = ae_id(OS_ID); const char *v = a && a->ver ? a->ver : "";
    if (k == AVV_PRONTO) { strcpy(avv_a, "Linux è pronto"); strcpy(avv_b, "Per finire tocca qui: l'iPad si riavvia."); return; }
    if (k == AVV_FATTO) { snprintf(avv_a, sizeof avv_a, "Linux è aggiornato alla %s", os_have); strcpy(avv_b, "Tocca per vedere che cosa c'è di nuovo."); return; }
    h = avv_conta(&n, &l); avv_visti = h; avv_salva();
    strcpy(avv_a, n == 1 ? "C'è un aggiornamento" : "Ci sono aggiornamenti");
    if (n == 1) { for (n = 0; n < ae_n; n++) if (AE[n].have && (ae_state(AE + n) == SV_UP || ae_state(AE + n) == SV_PC)) snprintf(avv_b, sizeof avv_b, "%s %s. Tocca per vederlo.", AE[n].name, AE[n].ver); }
    else if (l) snprintf(avv_b, sizeof avv_b, "Linux %s e %d app. Tocca per vederli.", v, n - 1); else snprintf(avv_b, sizeof avv_b, "%d app da aggiornare. Tocca per vederle.", n);
}
static void avv_draw(void)
{
    int x = AVV_X, y = AVV_Y, w = AVV_W;
    rrect(x, y, w, AVV_H, 24, C(OUTLINE_VAR), 256); rrect(x + 1, y + 1, w - 2, AVV_H - 2, 23, avv_dito == 1 ? held(C(BOX_HIGH), C(ON_SURFACE)) : C(BOX_HIGH), 256);
    app_fig(&ic_shopping_bag, 0, "AppStorEight", ae_icon8, x + 14, y + 12, 56, 0);
    text(&f_lab, x + 86, y + 17, clip(&f_lab, avv_a, w - 150), C(ON_SURFACE)); text(&f_small, x + 86, y + 43, clip(&f_small, avv_b, w - 150), C(ON_SURFACE_VAR));
    sym(x + w - 46, y + (AVV_H - 24) / 2, SY_close, C(ON_SURFACE_VAR));
}
static void avv_apri(int k)
{
    gg_on = 0; ae_want[0] = 0; ae_sel[0] = 0; ae_tab = 2; sc_ae.pos = 0;
    if (k == AVV_FATTO) strcpy(ae_sel, OS_ID);
    go(S_STORE); if (k == AVV_PRONTO) os_chiedi();
}
static int avv_down(int x, int y)                // il dito si appoggia: 1 = sulla striscia
{ if (!avv_vis || dlg_on || locked || rc_on || cc_on || x < AVV_X || x >= AVV_X + AVV_W || y < AVV_Y || y >= AVV_Y + AVV_H) return 0; avv_dito = x >= AVV_X + AVV_W - 64 ? 2 : 1; avv_inval(); return 1; }
static int avv_up(int cancel)                    // si toglie anche spingendola in su
{
    int k = avv_vis, d = avv_dito;
    if (!d) return 0;
    avv_dito = 0; if (!k) return 1;
    avv_inval(); if (cancel) return 1;
    if (d == 2 || d_y - ty > 24) avv_via(); else if (iabs(ty - d_y) < 24 && iabs(tx - d_x) < 40) { avv_via(); avv_apri(k); }
    return 1;
}
static void avv_second(void)
{
    static char *av[] = {(char *)SISBIN, (char *)"conferma", 0}; static char t[64]; char b[64]; int i;
    gs_secondo();
    if (!avv_s++) {
        if (rdfile(AVV_CONF, b, sizeof b) > 1) { avv_on = b[0] != '0'; avv_visti = num(skip(b, 1)); }
        os_leggi(); avv_poi = t_ms + AVV_PRIMA * 1000;
        if (rdfile(RUNDIR "/sistema.guasta", b, 16)) {
            unlink(RUNDIR "/sistema.guasta"); snprintf(t, sizeof t, "Linux %s non è partito bene", strtok1(b));
            if (!dlg_on) { ask(0, t, "Puoi riprovare da AppStorEight.", 0, 0); snprintf(dlg.l2, sizeof dlg.l2, "Sono tornato alla versione %s.", os_have); }
        }
    }
    if (os_prova && avv_s > AVV_PROVA && !avv_pid) { os_prova = 0; avv_pid = run_bg(av, 0); }        // fin qui tutto gira: la versione nuova va bene
    for (i = 0; i < ap_n; i++) if (AP[i] != &st_app && AP[i]->busy() & 1) return;                // un filmato, una chiamata: dopo
    if (avv_vis && t_ms - avv_t > 10000 && !avv_dito) avv_via();
    if (avv_due && !avv_vis && !locked && !dlg_on && !cc_on && !rc_on && !nt_on && !tdown && scr != S_CAL) { avv_scrivi(avv_due); avv_vis = avv_due; avv_due = 0; avv_t = t_ms; avv_inval(); }
    if (avv_on && t_ms > avv_poi && !ae_cpid && !ae_pid && (wifi_on() || usb_up)) { avv_poi = t_ms + 30 * 60000L; ae_fetch(); }        // se non riesce, fra mezz'ora
}
static int avv_line(int where, char *o, int n) { return where == L_LOCK && ae_new ? snprintf(o, n, ae_new == 1 ? "Un aggiornamento" : "%d aggiornamenti", ae_new) : 0; }
static void avv_numero(int x, int y)             // sull'icona di AppStorEight nella Home: x, y l'angolo in alto a destra
{
    char b[8]; int n = ae_new + os_riav, w;
    if (n < 1) return;
    snprintf(b, sizeof b, "%d", n); w = imax(28, width(&f_small, b) + 16); rrect(x - w + 8, y - 8, w, 28, 14, C(ERROR), 256); textc(&f_small, x - w + 8, y - 8, w, 28, b, C(ON_ERROR));
}
