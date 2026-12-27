// z2_mock.h - controller Zephyr2 simulato, per provare touchd/mtprobe su PC.
// Z2_TRACE: registro dei comandi; Z2_FRAMES: frame da consegnare
// ([u16 n][n byte]...); Z2_FAULT: guasto da simulare; Z2_END: ms finali.
#define SPI_CTRL   (spi1[0])
#define SPI_CFG    (spi1[1])
#define SPI_STAT   (spi1[2])
#define SPI_PIN    (spi1[3])
#define SPI_TXD    (spi1[4])
#define SPI_RXD    (spi1[8])
#define SPI_CLKDIV (spi1[12])
#define SPI_RXCNT  (spi1[13])
#define SPI_TXCNT  (spi1[19])
static unsigned regs[5][0x4000];
static long mk_ms; static int mk_us, mk_tr = -1, mk_fr = -1, mk_ack = 0x1f01, mk_lat, mk_run, mk_n, mk_bad;
static long mk_endt = -1;
static unsigned char mk_f[2100]; static unsigned char mk_pmu[256];
static int mk_fault(const char *n) { char *e = getenv("Z2_FAULT"); return e && !strcmp(e, n); }
static void mk_log(const char *k, const unsigned char *d, int n) {
    static const char hx[] = "0123456789abcdef"; char b[64]; int i;
    if (mk_tr < 0) return;
    write(mk_tr, k, strlen(k));
    for (i = 0; i < n; i++) { b[0] = hx[d[i] >> 4]; b[1] = hx[d[i] & 15]; write(mk_tr, b, 2); }
    write(mk_tr, "\n", 1);
}
static void mk_next(void) {
    unsigned char h[2]; mk_n = 0;
    if (mk_fr >= 0 && read(mk_fr, h, 2) == 2) { mk_n = h[0] | h[1] << 8; read(mk_fr, mk_f, mk_n); mk_lat = 1; }
    else if (mk_endt < 0) mk_endt = mk_ms + (getenv("Z2_END") ? atoi(getenv("Z2_END")) : 30000);
}
static int mock_usleep(unsigned us) {
    mk_us += us; mk_ms += mk_us / 1000; mk_us %= 1000;
    if (mk_endt >= 0 && mk_ms > mk_endt) exit(0);        // fine simulazione: ancora vivo
    return 0;
}
#define usleep mock_usleep
static long now_ms(void) { return mk_ms; }
static int  atn_latched(void) { return mk_lat || !mk_run; }
static void atn_clear(void) { mk_lat = 0; }
static int  atn_pin(void) { return !(mk_run && (mk_n || mk_fault("atn"))); }
static unsigned i2c_read(unsigned a, unsigned r, unsigned char *o, int n) {
    static unsigned char junk; int i;
    for (i = 0; i < n; i++) o[i] = mk_fault("i2c") ? (junk += 37) : mk_pmu[r & 255]; (void)a; return 0x100; }
static unsigned i2c_write(unsigned a, unsigned r, unsigned d) {
    unsigned char l[2] = {r, d}; mk_log("pmu ", l, 2); mk_pmu[r & 255] = d; (void)a; return 0x10; }
static void spi1_setup(unsigned d, int a, int b) { (void)d; (void)a; (void)b; }
static void spi1_txrx(const unsigned char *o, int n, unsigned char *i, int m) { (void)o; (void)n; memset(i, 0, m); }
static void mk_sum(unsigned char *b) { unsigned s = 0; int i; for (i = 0; i < 14; i++) s += b[i]; b[14] = s; b[15] = s >> 8; }
static int spi1_xfer(const unsigned char *t, int n, unsigned char *r, int m, unsigned div) {
    char k[] = "spi div=5 dl=0 "; int i;
    k[8] = div == 5 ? '5' : 'N'; k[13] = '0' + (regs[0][15] & 1);
    mk_log(k, t, n);
    if (regs[0][49] & 1) { printf("MOCK: CS alto durante il trasferimento\n"); exit(99); }
    if (!(regs[0][20] & 1)) { printf("MOCK: chip in reset\n"); exit(99); }
    if (r) memset(r, 0, m);
    if (!r) { mk_ack = mk_fault("fw") ? 0 : 0x4bc1; return 0; }
    if (t[0] == 0x1a) { r[0] = mk_ack >> 8; r[1] = mk_ack; if (n == 8) { r[2] = 0; r[3] = 0x2a; r[4] = 0x5a; r[5] = 2; } }
    else if (t[0] == 0x1e) mk_ack = 0x4ad1;
    else if (t[0] == 0x1f) mk_ack = 0x4969;
    else if (t[0] == 0x1d) { mk_run = 1; mk_next(); }
    else if (t[0] == 0xe2) {
        if (mk_fault("boot") || (mk_fault("dead") && mk_endt >= 0)) return 0;
        r[0] = 0xe2; r[1] = 0x13; r[2] = 1; r[3] = 0xe2; r[4] = 0x0f; mk_sum(r);
    } else if (t[0] == 0xeb && t[2] == 0) {
        r[0] = 0xe1; if (mk_n) { r[1] = (mk_n - 5); r[2] = (mk_n - 5) >> 8; } mk_sum(r);
        if (mk_fault("noise") && ++mk_bad % 7 == 0) r[14] ^= 1;
        if (mk_fault("corrupt")) r[14] ^= 1;
    } else if (t[0] == 0xeb) {
        for (i = 0; i < m && i < mk_n; i++) r[i] = mk_f[i];
        if (mk_fault("noise") && mk_bad % 5 == 0) r[1] ^= 8;
        mk_next();
    }
    return 0;
}
static int spi0_xfer(const unsigned char *t, int n, unsigned char *r, int m, unsigned div) {
    static unsigned char nor[0x8000]; unsigned a = t[1] << 16 | t[2] << 8 | t[3]; int i;
    static const unsigned char h[] = {0x67,0x66,0x43,0x53,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,
        0x42,0x54,0x4e,0x43, 0x6c,0x43,0x74,0x4d, 0,4,0,0, 0xd4,0x1b,0,0, 0,0,0,0};
    if (t[0] != 3) { printf("MOCK: comando NOR %x non di lettura!\n", t[0]); exit(98); }
    memcpy(nor + 0x4000, h, sizeof h);
    if (mk_fault("bigcal")) nor[0x4000 + 24 + 9] = 0x20;           // 8192 byte > buffer
    for (i = 0; i < 1024; i++) nor[0x5bd4 + i] = i * 7;
    for (i = 4; i < m; i++) r[i] = nor[(a + i - 4) & 0x7fff];
    (void)n; (void)div; return 0;
}
static int mem_fd = -1;
static void *map(int fd, unsigned p) { (void)fd; (void)p; return 0; }
static int z2_map(void) {
    char *e;
    gpio = regs[0]; pmgr = regs[1]; spi1 = regs[2]; spi0 = regs[3]; i2c0 = regs[4]; (void)map;
    mk_pmu[0x15] = 0x2f; mk_pmu[0x50] = 0x13;                       // rail spento, come a freddo
    if ((e = getenv("Z2_TRACE"))) mk_tr = open(e, O_WRONLY|O_CREAT|O_TRUNC, 0644);
    if ((e = getenv("Z2_FRAMES"))) mk_fr = open(e, O_RDONLY);
    return 0;
}
