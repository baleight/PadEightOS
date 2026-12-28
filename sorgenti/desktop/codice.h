// codice.h - il codice per sbloccare, se lo si vuole: si sceglie da Sistema, Codice, ed e' di 4-8 cifre. Dopo aver fatto scorrere il cursore
// della schermata di blocco (lock.h) si scrive qui. In RUNDIR/codice, che memo salva con le impostazioni, non c'e' il codice ma una sua impronta.
// Difende da chi prende in mano l'iPad, non da chi ha anche un PC e il cavo: per quello c'e' "Accesso dal PC", in Rete. Se lo si dimentica:
// documenti.py --togli-codice, o installa --togli-codice.
// Mentre lo si sceglie locked vale 1, come a schermo bloccato: cosi' il resto dell'iPad, app comprese, sa di essere coperto.
#define CZ_FILE RUNDIR "/codice"
#define CZ_ITER 20000                           // circa un decimo di secondo sull'iPad
#ifdef UI_TEST
#define CZ_PAUSA(n) ((n) == 5 ? 1500 : 3000)
#else
#define CZ_PAUSA(n) ((n) == 5 ? 30000 : (n) == 6 ? 60000 : 300000)
#endif
#define CZW 392
#define CZH 536
#define CZX ((W - CZW) / 2)
#define CZY ((H - CZH) / 2 + 10)
enum { CZ_NO, CZ_APRE, CZ_ORA, CZ_NUOVO, CZ_ANCORA };         // il cursore; si sblocca; quello di adesso, per cambiarlo; uno nuovo; di nuovo quello nuovo
static void two_lines(const char *title, const char *s);
static int cz_has, cz_len, cz_st, cz_n, cz_bad, cz_key = -1; static long cz_wait; static char cz_in[10], cz_new[10], cz_msg[64]; static unsigned char cz_salt[16], cz_sum[32];

static void cz_sha(const unsigned char *m, int n, unsigned char *o)       // SHA-256 di un blocco solo: n fino a 55
{
    static const unsigned k[64] = {
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
    static const unsigned h0[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    unsigned w[64], a = h0[0], b = h0[1], c = h0[2], d = h0[3], e = h0[4], f = h0[5], g = h0[6], h = h0[7], t, u, v[8]; unsigned char p[64]; int i;
#define CZ_R(x, s) ((x) >> (s) | (x) << (32 - (s)))
    memset(p, 0, 64); memcpy(p, m, n); p[n] = 0x80; p[62] = n >> 5; p[63] = n << 3;
    for (i = 0; i < 16; i++) w[i] = (unsigned)p[i*4] << 24 | p[i*4+1] << 16 | p[i*4+2] << 8 | p[i*4+3];
    for (; i < 64; i++) { t = w[i-15]; u = w[i-2]; w[i] = w[i-16] + (CZ_R(t, 7) ^ CZ_R(t, 18) ^ t >> 3) + w[i-7] + (CZ_R(u, 17) ^ CZ_R(u, 19) ^ u >> 10); }
    for (i = 0; i < 64; i++) {
        t = h + (CZ_R(e, 6) ^ CZ_R(e, 11) ^ CZ_R(e, 25)) + ((e & f) ^ (~e & g)) + k[i] + w[i]; u = (CZ_R(a, 2) ^ CZ_R(a, 13) ^ CZ_R(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
        h = g; g = f; f = e; e = d + t; d = c; c = b; b = a; a = t + u;
    }
    v[0] = a; v[1] = b; v[2] = c; v[3] = d; v[4] = e; v[5] = f; v[6] = g; v[7] = h;
    for (i = 0; i < 8; i++) { t = v[i] + h0[i]; o[i*4] = t >> 24; o[i*4+1] = t >> 16; o[i*4+2] = t >> 8; o[i*4+3] = t; }
}
static void cz_make(const char *pin, const unsigned char *salt, unsigned char *o)         // l'impronta: tante volte di seguito, cosi' provarli tutti costa
{
    unsigned char m[56]; int n = strlen(pin), i;
    memcpy(m, salt, 16); memcpy(m + 16, pin, n); cz_sha(m, 16 + n, o);
    for (i = 0; i < CZ_ITER; i++) { memcpy(m, o, 32); memcpy(m + 32, salt, 16); cz_sha(m, 48, o); }
}
static int cz_hex(const char *s, unsigned char *o, int n)
{
    int i, k, v;
    for (i = 0; i < n; i++, o++) for (*o = k = 0; k < 2; k++, s++) { v = *s >= '0' && *s <= '9' ? *s - '0' : *s >= 'a' && *s <= 'f' ? *s - 'a' + 10 : -1; if (v < 0) return 0; *o = *o << 4 | v; }
    return 1;
}
static void cz_load(void)                       // "1 CIFRE SALE IMPRONTA"
{
    char b[140]; int n = rdfile(CZ_FILE, b, sizeof b);
    cz_has = 0; if (n != 102 || b[0] != '1' || b[1] != ' ' || b[2] < '4' || b[2] > '8' || !cz_hex(b + 4, cz_salt, 16) || !cz_hex(b + 37, cz_sum, 32)) return;
    cz_len = b[2] - '0'; cz_has = 1;
}
static int cz_save(const char *pin)
{
    static const char hx[] = "0123456789abcdef"; char b[104]; int i, k, fd, ok = 0;
    if ((fd = open("/dev/urandom", O_RDONLY | O_CLOEXEC)) >= 0) { ok = read(fd, cz_salt, 16) == 16; close(fd); }
    if (!ok) return 0;
    cz_make(pin, cz_salt, cz_sum); k = snprintf(b, sizeof b, "1 %d ", (int)strlen(pin));
    for (i = 0; i < 16; i++) { b[k++] = hx[cz_salt[i] >> 4]; b[k++] = hx[cz_salt[i] & 15]; }
    b[k++] = ' '; for (i = 0; i < 32; i++) { b[k++] = hx[cz_sum[i] >> 4]; b[k++] = hx[cz_sum[i] & 15]; }
    b[k++] = '\n'; unlink(CZ_FILE "~"); if ((fd = open(CZ_FILE "~", O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600)) < 0) return 0;
    ok = write(fd, b, k) == k; close(fd); if (!ok || my_syscall2(__NR_rename, CZ_FILE "~", CZ_FILE)) { unlink(CZ_FILE "~"); return 0; }
    cz_load(); return cz_has;
}
static int cz_good(const char *pin) { unsigned char o[32]; int i, d = 0; cz_make(pin, cz_salt, o); for (i = 0; i < 32; i++) d |= o[i] ^ cz_sum[i]; return !d; }

static void cz_inval(void) { inval(CZX, CZY, CZW, CZH); }
static void cz_open(int st) { cz_st = st; cz_n = 0; cz_in[0] = cz_msg[0] = 0; cz_key = -1; inval_all(); }
static void cz_close(void) { cz_open(CZ_NO); locked = 0; memset(cz_new, 0, sizeof cz_new); }        // sbloccato, o finito di scegliere
static void cz_set(void) { locked = 1; cz_open(cz_has ? CZ_ORA : CZ_NUOVO); }     // da Sistema
static void cz_rect(int i, int *r)              // 0-8: le cifre da 1 a 9; 10: lo zero; 11: cancella; 12 e 13: i due pulsanti in basso
{
    if (i < 12) { r[0] = CZX + 40 + i % 3 * 108; r[1] = CZY + 148 + i / 3 * 76; r[2] = 96; r[3] = 64; }
    else { r[0] = CZX + 24 + (i - 12) * 176; r[1] = CZY + CZH - 72; r[2] = 168; r[3] = 48; }
}
static const char *cz_lab(int i)                // 0 = qui non c'e' niente da toccare
{
    static const char *const c[12] = {"1", "2", "3", "4", "5", "6", "7", "8", "9", 0, "0", SY_backspace};
    if (i < 12) return c[i];
    return i == 12 ? "Annulla" : cz_st != CZ_NUOVO ? 0 : cz_has && !cz_n ? "Togli il codice" : "Avanti";
}
static int cz_off(int i) { return i == 12 ? 0 : cz_wait || !cz_lab(i) || (i == 11 && !cz_n) || (i == 13 && cz_n < 4 && (cz_n || !cz_has)); }
static void cz_draw(void)
{
    static const char *const t[5] = {"", "Scrivi il codice", "Il codice di adesso", "Un codice nuovo", "Riscrivilo"}, *const s[5] = {"", "", "Serve per cambiarlo o toglierlo", "Da 4 a 8 cifre", "Per essere sicuri"};
    int i, r[4], n = cz_st == CZ_NUOVO ? imax(4, cz_n) : cz_st == CZ_ANCORA ? (int)strlen(cz_new) : cz_len;
    rrect(CZX, CZY, CZW, CZH, 28, C(BOX_LOW), 256); textc(&f_title, CZX, CZY + 22, CZW, 30, t[cz_st], C(ON_SURFACE));
    textc(&f_small, CZX, CZY + 54, CZW, 24, cz_msg[0] ? cz_msg : s[cz_st], cz_msg[0] ? C(ERROR) : C(ON_SURFACE_VAR));
    for (i = 0; i < n; i++) { int x = W / 2 - n * 14 + i * 28 + 6; if (i < cz_n) rrect(x, CZY + 100, 16, 16, 8, C(PRIMARY), 256); else edge(x, CZY + 100, 16, 16, 8, 2, C(OUTLINE)); }
    for (i = 0; i < 14; i++) if (cz_lab(i)) {
        int off = cz_off(i), dn = cz_key == i; unsigned bg = i < 12 ? C(BOX_HIGH) : C(BOX_LOW), fg = i < 12 ? C(ON_SURFACE) : C(ACCENT); cz_rect(i, r);
        if (i == 13) { if (!strcmp(cz_lab(i), "Avanti")) { bg = C(PRIMARY); fg = C(ON_PRIMARY); } else fg = C(ERROR); }
        if (off) { bg = mix(C(BOX_LOW), C(ON_SURFACE), 26); fg = mix(C(BOX_LOW), C(ON_SURFACE), 97); }
        rrect(r[0], r[1], r[2], r[3], r[3] / 2, dn ? held(bg, fg) : bg, 256); if (i == 13 && fg == C(ERROR)) edge(r[0], r[1], r[2], r[3], r[3] / 2, 1, C(OUTLINE));
        textc(i < 11 ? &f_big : &f_lab, r[0], r[1], r[2], r[3], cz_lab(i), fg);
    }
}
static void cz_tell(void) { snprintf(cz_msg, sizeof cz_msg, "Troppi errori: riprova fra %ld s", (cz_wait - t_ms + 999) / 1000); }
static void cz_done(void)                       // scritte tutte le cifre
{
    if (cz_st == CZ_APRE || cz_st == CZ_ORA) {
        if (cz_good(cz_in)) { cz_bad = 0; if (cz_st == CZ_ORA) cz_open(CZ_NUOVO); else { cz_close(); } return; }
        cz_n = 0; cz_in[0] = 0; strcpy(cz_msg, "Codice sbagliato"); if (++cz_bad >= 5) { cz_wait = t_ms + CZ_PAUSA(cz_bad); cz_tell(); }
    } else if (strcmp(cz_in, cz_new)) { cz_open(CZ_NUOVO); strcpy(cz_msg, "I due codici erano diversi: scegline uno"); }
    else if (!cz_save(cz_in)) { cz_close(); say("Codice non salvato: riprova"); }
    else {
        cz_close(); if (!lock_on) lock_on = 1; save_conf();
        two_lines("Codice attivo", pc_off ? "Servirà a ogni risveglio. Se lo dimentichi, si toglie solo reinstallando dal PC." : "Servirà a ogni risveglio. Dal PC, col cavo, si entra lo stesso: si spegne in Rete, con «Accesso dal PC».");
    }
}
static void cz_down(int x, int y)
{
    int i, r[4]; cz_key = -1;
    for (i = 0; i < 14; i++) if (!cz_off(i)) { cz_rect(i, r); if (x >= r[0] - 6 && x < r[0] + r[2] + 6 && y >= r[1] - 6 && y < r[1] + r[3] + 6) { cz_key = i; cz_inval(); return; } }
}
static void cz_up(int x, int y, int cancel)
{
    int i = cz_key, r[4]; if (i < 0) return;
    cz_key = -1; cz_inval(); cz_rect(i, r); if (cancel || x < r[0] - 20 || x >= r[0] + r[2] + 20 || y < r[1] - 20 || y >= r[1] + r[3] + 20) return;
    if (i == 12) { if (cz_st == CZ_APRE) cz_open(CZ_NO); else cz_close(); }
    else if (i == 13) {
        if (cz_n) { strlcpy(cz_new, cz_in, sizeof cz_new); cz_open(CZ_ANCORA); }
        else { unlink(CZ_FILE); cz_has = 0; cz_close(); say("Codice tolto"); }
    } else if (i == 11) { if (cz_n) cz_in[--cz_n] = 0; }
    else if (cz_n < 8) {
        if (cz_msg[0]) cz_msg[0] = 0;
        cz_in[cz_n++] = i == 10 ? '0' : '1' + i; cz_in[cz_n] = 0; if (cz_n == (cz_st == CZ_NUOVO ? 9 : cz_st == CZ_ANCORA ? (int)strlen(cz_new) : cz_len)) cz_done();
    }
}
static void cz_second(void)                     // il file puo' arrivare tardi, all'avvio, e dal PC lo si puo' togliere
{
    int h = exists(CZ_FILE);
    if (h != cz_has) { cz_load(); if (h && cz_has && cz_st < CZ_ORA) { lock_set(); inval_all(); } else if (!cz_has && cz_st && cz_st < CZ_NUOVO) { cz_bad = cz_wait = 0; if (cz_st == CZ_APRE) cz_open(CZ_NO); else cz_close(); } }
    if (cz_wait) { if (t_ms >= cz_wait) { cz_wait = 0; cz_msg[0] = 0; } else cz_tell(); if (locked && cz_st) cz_inval(); }
}
