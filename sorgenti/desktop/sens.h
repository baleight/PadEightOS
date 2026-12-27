// sens.h - luminosita' automatica (TSL2581, 0x39) e rotazione nei quattro versi (LIS331DLH, 0x19), sul bus i2c 2.
// Registri dai fogli tecnici dei due chip; assi e indirizzi dal device tree di iOS. Letti qui, senza driver: circa 1 ms.
static int flip, rot_on = 1, abl_on = 1, abl_ofs, als = -1, acc_x, acc_y, acc_ok; static long sn_t, rot_t;
#ifdef UI_TEST                                  // prove: RUNDIR/sensori contiene "LUCE X Y"
static void sens_power(int on) { (void)on; }
static void sens_read(int light)
{ char b[48]; acc_ok = 0; als = -1; if (!rdfile(RUNDIR "/sensori", b, sizeof b)) return; (void)light; als = atoi(b); acc_x = atoi(skip(b, 1)); acc_y = atoi(skip(b, 2)); acc_ok = 1; }
#else
static int i2c_fd = -1; static long als_t;
static int i2c_io(int a, int r, unsigned char *b, int n, int rd)
{
    struct { unsigned short a, f, n; unsigned char *b; } m[2]; struct { void *m; unsigned n; } d = {m, rd ? 2 : 1}; unsigned char o[2] = {r, 0};
    if (!rd) o[1] = *b;
    m[0].a = m[1].a = a; m[0].f = 0; m[0].n = rd ? 1 : 2; m[0].b = o; m[1].f = 1; m[1].n = n; m[1].b = b;
    return i2c_fd >= 0 && my_syscall3(__NR_ioctl, i2c_fd, 0x0707, &d) == (rd ? 2 : 1) ? 0 : -1;
}
static void i2c_set(int a, int r, unsigned char v) { i2c_io(a, r, &v, 1, 0); }
static void sens_power(int on)                  // spenti durante la sospensione
{
    if (i2c_fd < 0 && (i2c_fd = open("/dev/i2c-2", O_RDWR | O_CLOEXEC)) < 0) return;
    i2c_set(0x19, 0x20, on ? 0x27 : 0x07);      // 50 Hz, tre assi, +-2 g
    if (on) { i2c_set(0x39, 0x80, 1); i2c_set(0x39, 0x81, 0x6c); i2c_set(0x39, 0x87, 2); }      // 400 ms, guadagno 16
    i2c_set(0x39, 0x80, on ? 3 : 0);
    als = -1; als_t = t_ms;
}
static void sens_read(int light)
{
    unsigned char b[6];
    acc_ok = !i2c_io(0x19, 0xa8, b, 6, 1); if (acc_ok) { acc_x = (short)(b[0] | b[1] << 8); acc_y = (short)(b[2] | b[3] << 8); }       // 1 g = 16384
#ifdef PROVA_VERSO                              // solo per le prove dal PC: RUNDIR/verso contiene "X Y"
    { char t[32]; if (rdfile(RUNDIR "/verso", t, sizeof t)) { acc_x = atoi(t); acc_y = atoi(skip(t, 1)); acc_ok = 1; } }
#endif
    if (light && t_ms - als_t > 900) als = i2c_io(0x39, 0xb4, b, 2, 1) ? -1 : b[0] | b[1] << 8;
}
#endif
static void sel_off(void);
static void ap_turned(void) { int i; for (i = 0; i < ap_n; i++) AP[i]->turned(); }
static void set_orient(int o)
{
    int was = PORT;
    if (orient == o) return;
    orient = o; flip = o == 1; W = PORT ? PH : PW; H = PORT ? PW : PH;
    if (was != PORT) { sel_off(); flash = press = 0; sc_file.v = sc_note.v = 0; n_wrap(); n_show(0); ap_turned(); w_resize(); bk_resize(); sf_try = 0; sf_start(); }
    inval_all();
}
static int abl_pct(int l)                       // luce letta -> percentuale, a tratti; l'utente la sposta con + e -
{
    static const int t[8][2] = {{0, 8}, {4, 14}, {20, 42}, {55, 70}, {400, 88}, {2000, 100}, {10000, 100}, {70000, 100}}; int i = 1, p;
    while (i < 7 && l > t[i][0]) i++;
    p = t[i-1][1] + (t[i][1] - t[i-1][1]) * (imin(l, t[i][0]) - t[i-1][0]) / (t[i][0] - t[i-1][0]);
    return imax(3, imin(100, p + p * abl_ofs * 15 / 100 + abl_ofs));
}
static int nt_on;                               // comodino (clock.h): la luce resta al minimo
static int abl_active(void) { return abl_on && bl_max && als >= 0 && !nt_on; }
static void sens_tick(void)
{
    static int want, side; static long bt; int d, x, y;
    if (t_ms - sn_t >= 200) {
        sn_t = t_ms; sens_read(abl_on || scr == S_CHECK);
        // Assi dal device tree di iOS ("orientation" del nodo accelerometer): x < 0 = lato lungo in basso, tasto Home a
        // destra; y > 0 = tasto Home in basso. Fra un verso e l'altro serve uno scarto netto; in piano resta com'e'.
        x = iabs(acc_x); y = iabs(acc_y);
        d = !acc_ok || !rot_on ? -1 : x > 7500 && x * 4 > y * 5 ? acc_x > 0 : y > 7500 && y * 4 > x * 5 ? 2 + (acc_y < 0) : -1;
        if (d >= 0 && A->turn(d)) d = -1;
        if (d != side) { side = d; rot_t = t_ms; }
        if (d >= 0 && d != orient && !tdown && scr != S_CAL && t_ms - rot_t >= 500) set_orient(d);
        if (abl_active()) { int w = bl_max / 100 * abl_pct(als) + bl_max % 100 * abl_pct(als) / 100; if (!want || iabs(w - want) > want / 8 + 1) want = w; }
        else want = 0;
    }
    if (want && !bl_dim && bl_now != want && !asleep && t_ms - bt >= 30) {     // si avvicina con dolcezza
        bt = t_ms; d = want - bl_now; bl_now += iabs(d) < 12 ? d : d / 12; bl_write(imax(1, bl_now)); if (bl_now == want) sl_inval();
    }
}
