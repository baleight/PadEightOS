// sleep.h - sospensione, tasti e spegnimento.
// La sospensione e' leggera: luce spenta, touch, browser e video fermi, processore quasi sempre a riposo. RAM, Wi-Fi e
// USB restano vivi. Si risveglia con Home o Power. Spegnere e riavviare lo fa /bin/alim.
static int s_touch, off_pid, off_fd = -1; static long off_ms, sl_t; static void ev_up(int cancel); static void render(void); static void rc_open(void); static void rc_close(void);
#ifdef UI_TEST
#define SL_TICK 200
#else
#define SL_TICK 30000
#endif
static void sleep_on(void)
{
    if (asleep) return;
    if (tdown) { tdown = 0; ev_up(1); }
    if (cz_st > CZ_APRE) locked = cz_st = 0;    // lasciato a meta' mentre si sceglieva
    if (lock_on || cz_has) lock_set();
    n_save(); ap_save(); dlg_on = 0; bl_dim = nt_on = 0; cc_on = sl_who = rc_on = 0;
    ap_sleep(1);
    if (w_pid) kill(w_pid, SIGSTOP);
    if ((s_touch = touch_pid(0))) KILL(s_touch, SIGSTOP);
    sens_power(0);
    if (bl_max) { bl_write(0); panel_down(); }
    else set32(fb, 0, PIXN);                    // kernel vecchio: schermo nero
    asleep = 1; sl_t = t_ms; px_secondo(1);
}
static void sleep_off(void)
{
    if (!asleep) return;
    asleep = 0; panel_up(); ap_sleep(0);
    if (s_touch) KILL(s_touch, SIGCONT);
    if (w_pid) kill(w_pid, SIGCONT);
    sens_power(1); sample(); inval_all(); render();            // prima il disegno, poi la luce
    panel_on(); if (bl_max) bl_write(bl_now);
    wf_wake();
}
static void sleep_tick(void)                    // i programmi nel terminale e la musica continuano; sveglia, promemoria e batteria restano attivi
{
    static long bt; ap_sleep(2); ck_tick();
    if (t_ms - bt > SL_TICK) { bt = t_ms; bat_read(); bat_warn(); wf_sleep(t_ms - sl_t); }
}
static void power_menu(void)
{
    if (!cz_has) locked = 0;                    // il codice non si salta passando di qui
    if (!locked && (scr == S_VID || scr == S_FILM || scr == S_CAL)) go(S_HOME);
    n_save(); ap_save();
    ask(B_POWER, "Spegnere l'iPad?", exists(RUNDIR "/memoria.stato") ? "Note, disegni e impostazioni vengono salvati." : "Note, disegni e impostazioni andranno persi.", 0, 0);
}
static void power_do(const char *cmd)
{
    char *av[] = {(char *)POWERBIN, (char *)cmd, 0};
    dlg_on = 0; inval_all();
    if (off_pid) return;
    if (!exists(POWERBIN)) { say("Comando di spegnimento assente"); return; }
    say(cmd[0] == 's' ? "Spegnimento..." : "Riavvio..."); layout(); render();
    off_pid = run_bg(av, &off_fd); off_ms = t_ms;
}
static void snd_test(void)                      // due note
{
    char *av[] = {(char *)SUONOBIN, "tono", 0};
    if (snd_state() < 0) say("Audio non disponibile"); else if (!vol) say("Il volume è a zero"); else run_bg(av, 0);
}
static void off_tick(void)
{
    if (!off_pid || t_ms - off_ms < 90000) return;
    off_pid = 0; if (off_fd >= 0) { close(off_fd); off_fd = -1; }
    say("Non riuscito: tieni premuti Power e Home per 10 secondi");
}
static int p_action(int id)
{
    switch (id) {
    case B_POWER: power_menu(); break;
    case B_PSLEEP: sleep_on(); break;
    case B_PBOOT: power_do("riavvia"); break;
    case B_POFF: power_do("spegni"); break;
    case B_AUTOS: auto_i = (auto_i + 1) % AUTO_N; save_conf(); inval_all(); break;
    default: return 0;
    }
    return 1;
}
// Levetta laterale: blocca la rotazione oppure toglie l'audio (si sceglie in Sistema). Agisce quando cambia posizione:
// il centro di controllo puo' riaprire la rotazione finche' non la si muove di nuovo.
static int sw_pos = -1;
static void sw_apply(void)
{
    if (sw_mute) { muted = sw_pos == 1; vol_out(); cc_inval(); }
    else { rot_on = sw_pos != 1; save_conf(); }
}
static void sw_tick(void)
{
    static int last = -1; int r = pb_switch(), first = sw_pos < 0;
    if (r < 0 || r != last) { last = r; return; }       // due letture uguali
    if (r == sw_pos) return;
    sw_pos = r;
    if (first && !r) return;                            // all'avvio a riposo: non si tocca nulla
    sw_apply();
    if (!first) { inval_all(); say(sw_mute ? muted ? "Audio muto" : "Audio attivo" : rot_on ? "Lo schermo gira con l'iPad" : "Rotazione bloccata"); }
}
static void sw_mode(void)                               // da Sistema: si lascia la funzione di prima e si passa all'altra
{
    if (sw_pos == 1 && !sw_mute) rot_on = 1;
    muted = 0; sw_mute = !sw_mute; if (sw_pos == 1) sw_apply();
    vol_out(); save_conf(); inval_all();
}

// Tasti: due letture uguali di fila contano come vere. Power breve sospende, tenuto 1,5 s apre il menu; Home va alla
// Home; il volume regola l'audio. Ritorna 1 se c'e' stata attivita'.
static int pb_poll(void)
{
    static int last, st, held, woke, chord; static long t; int r = pb_read(), dn, up;
    if (r != last) { last = r; return 0; }
    dn = r & ~st; up = st & ~r; st = r;
    if (asleep) {
        if (dn & (PB_HOME | PB_POWER)) { woke = dn; sleep_off(); return 1; }
        if ((dn & (PB_UP | PB_DOWN)) && ap_suona()) vol_step(dn & PB_UP ? 1 : -1);      // il volume si regola anche al buio
        return 0;
    }
    if (scr == S_CHECK && !dlg_on && (dn || (st & (PB_UP | PB_DOWN))) && cl_btn(dn)) { woke |= dn; return 1; }        // servono al collaudo
    if (dn & PB_POWER) { t = t_ms; held = 0; }
    if ((st & (PB_POWER | PB_HOME)) == (PB_POWER | PB_HOME) && (dn & (PB_POWER | PB_HOME)) && !woke) { held = 1; chord = 1; shot_save(); }
    if ((st & PB_POWER) && !(woke & PB_POWER) && !held && t_ms - t > 1500) { held = 1; power_menu(); }
    if ((up & PB_POWER) && !(woke & PB_POWER) && !held) { sleep_on(); return 0; }
    if ((up & PB_HOME) && !(woke & PB_HOME) && !chord) { if (dlg_on) { dlg_on = 0; inval_all(); } else if (cc_on) cc_close(); else if (!locked) {
        static long ht;                         // due volte di fila: la prima porta alla Home, la seconda apre le app recenti
        if (scr != S_HOME) go(S_HOME); else if (rc_on) rc_close(); else if (t_ms - ht < 700) rc_open(); else ho_vai(0);
        ht = t_ms; } }
    {   static long vt; static int vr;             // volume: un passo a pressione, poi si ripete se resta premuto
        int k = st & (PB_UP | PB_DOWN);
        if (dn & (PB_UP | PB_DOWN)) { vt = t_ms; vr = 0; vol_step(dn & PB_UP ? 1 : -1); }
        else if ((k == PB_UP || k == PB_DOWN) && t_ms - vt > (vr ? 110 : 450)) { vt = t_ms; vr = 1; vol_step(k == PB_UP ? 1 : -1); } }
    woke &= ~up; if (!(st & (PB_POWER | PB_HOME))) chord = 0;
    return dn || up || st;
}
