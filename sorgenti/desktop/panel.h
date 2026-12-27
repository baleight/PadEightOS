// panel.h - spegne davvero il pannello durante la sospensione: a luce spenta assorbiva ancora circa 240 mA dalla batteria.
// Comandi, ordine e attese sono quelli di iBEC 5.1.1 (pinot_quiesce e pinot_init): trasmettitore MIPI DSI a 0x89500000,
// reset del pannello sul GPIO 0x1404. La luce cade insieme al pannello: al risveglio va riscritta (bl_write).
// La lettura dello schermo dalla RAM (catena video, 0x89200050 bit 0; il bit 1 dice che e' ferma) si ferma dopo il pannello:
// altri 25 mA. Misure del 26 dic 2026 a batteria, con 100 mA dall'USB: 268 mA, poi 34, poi 10.
// Se i registri non sono quelli attesi non si tocca nulla.
static int pn_off;                              // 0 acceso, 1 a riposo, 2 si sta svegliando
#ifdef UI_TEST                                  // prove: RUNDIR/pannello elenca i passaggi
static void pn_log(const char *s) { int fd = open(RUNDIR "/pannello", O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644); if (fd >= 0) { write(fd, s, strlen(s)); close(fd); } }
static void panel_down(void) { if (bl_max && !pn_off) { pn_off = 1; pn_log("giu\n"); } }
static void panel_up(void) { if (pn_off == 1) { pn_off = 2; pn_log("su\n"); } }
static void panel_on(void) { if (pn_off) { pn_off = 0; pn_log("acceso\n"); } }
static void panel_init(void) { }
#else
static volatile unsigned *pn_d, *pn_g, *pn_v; static long pn_t;
#define PN(r) pn_d[(r) / 4]
static void *pn_map(unsigned long a)
{
    int fd = open("/dev/mem", O_RDWR | O_SYNC | O_CLOEXEC); long p;
    if (fd < 0) return 0;
    p = my_syscall6(__NR_mmap2, 0, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fd, a >> 12); close(fd);
    return (unsigned long)p < (unsigned long)-4095 ? (void *)p : 0;
}
static void pn_ms(int n) { long t = now_ms(); while (now_ms() - t <= n) poll(0, 0, 1); }
static int pn_wait(int r, unsigned bit, int on)                 // al piu' 100 ms
{
    int i; for (i = 0; i < 100; i++) { if (!(PN(r) & bit) == !on) return 1; pn_ms(1); }
    return 0;
}
static void pn_cmd(int c) { PN(0x34) = 5 | c << 8; pn_wait(0x44, 0x400000, 1); }                // comando DCS breve
static void pn_reset(int v) { pn_g[0x290 / 4] = (pn_g[0x290 / 4] & 0xfffffd80) | (v ? 0x213 : 0x212); }
static void pn_hs(int on) { if (on) PN(8) |= 0x80000000; else PN(8) &= 0x7fffffff; pn_wait(0, 0x400, on); }      // orologio veloce
static void panel_down(void)
{
    if (!bl_max || !pn_d || pn_off) return;
    pn_off = 1;
    pn_cmd(0x28); pn_cmd(0x10); pn_ms(17 * 8);                  // immagine spenta, riposo, otto fotogrammi
    PN(0x18) &= 0x7fffffff; pn_ms(34); pn_hs(0); pn_reset(0);   // video fermo, orologio fermo, reset basso
    pn_v[0x50 / 4] &= ~1u;
}
static void panel_up(void)                      // prima meta': intanto si puo' disegnare
{
    if (pn_off != 1) return;
    pn_reset(0); pn_ms(11); pn_reset(1); pn_ms(7);
    pn_cmd(0x11); pn_hs(1); pn_v[0x50 / 4] |= 1; pn_t = now_ms(); pn_off = 2;
}
static void panel_on(void)                      // seconda meta', poi la luce
{
    long d;
    if (pn_off == 1) panel_up();
    if (!pn_off) return;
    if ((d = 125 - (now_ms() - pn_t)) > 0) pn_ms(d);
    pn_cmd(0x29); PN(0x18) |= 0x80000000; pn_ms(17 * 4); pn_off = 0;
}
static void panel_init(void)
{
    if (!bl_max) return;
    pn_g = pn_map(0xbfa00000ul); pn_v = pn_map(0x89200000ul); pn_d = pn_map(0x89500000ul);
    if (!pn_d) return;
    if (!pn_g || !pn_v || !(pn_v[0x50 / 4] & 3) || (PN(0x18) & 0x7fffffff) != 0x03000400 || (PN(0x08) & 0x7fffffff) != 0x1bf80004 || (pn_g[0x290 / 4] & 0x27e) != 0x212) { pn_d = 0; return; }
    if (!(PN(0x18) & 0x80000000)) { pn_off = 1; panel_on(); }   // chiusa mentre era sospesa
}
#endif
