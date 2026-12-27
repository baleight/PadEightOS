/* prova di memoria.c con una NAND finta, per ognuno dei chip che l'iPad 1 puo' avere.
 *   memtest SEME QUANTI [a] [CHIP]     salvataggi con la corrente che manca, pagine abbinate rovinate, blocchi rotti
 *                                      (a: l'archivio delle app; CHIP: riga di MEMORIE, 0 = il 64 GB Samsung)
 *   memtest scelta SEME QUANTI [CHIP]  `controlla' su contesti di iOS inventati: sceglie solo blocchi liberi in ogni copia,
 *                                      e nessuno quando i contesti non sono quelli che il programma conosce */
#include <stdint.h>
#include <setjmp.h>
#define K48NAND_FAKE_FLASH
#define MEMORIA_TEST
static char elenco_[64];
#define ELENCO elenco_
static int fake_program(int vce, uint32_t row, const uint8_t *en, const uint8_t *mw);
static int fake_erase(int vce, uint32_t blk);
#include "memoria.c"

static const struct { const char *nome; uint8_t id[4]; uint32_t ce; unsigned riserva; } MEMORIE[] = {
    { "Samsung 8 GB x 8", { 0xec, 0xde, 0xd5, 0x72 }, 0x0f0f, 3904 },
    { "Samsung 4 GB x 4", { 0xec, 0xd7, 0x94, 0x72 }, 0x0505, 1952 },
    { "Samsung 4 GB x 8", { 0xec, 0xd7, 0x94, 0x72 }, 0x0f0f, 1952 },
    { "Hynix 2 GB x 8", { 0xad, 0xd5, 0x14, 0xb6 }, 0x0f0f, 1952 },
    { "Hynix 4 GB x 4", { 0xad, 0xd7, 0x94, 0x25 }, 0x0505, 3904 },
    { "Toshiba 4 GB x 4", { 0x98, 0xe7, 0x94, 0x32 }, 0x0505, 1952 },
    { "Toshiba 4 GB (b) x 8", { 0x98, 0xd7, 0x94, 0x32 }, 0x0f0f, 1952 },
    { "Toshiba 8 GB x 8", { 0x98, 0xde, 0x95, 0x32 }, 0x0f0f, 3904 },
    { "Toshiba 8 GB (b) x 8", { 0x98, 0xee, 0x95, 0x32 }, 0x0f0f, 3904 },
    { "Micron 4 GB x 4", { 0x2c, 0x68, 0x04, 0x46 }, 0x0505, 1952 },
    { "Micron 4 GB x 8", { 0x2c, 0x68, 0x04, 0x46 }, 0x0f0f, 1952 },
};
#define SLOTS 48                                /* quanti slot della finestra esistono davvero: CERCA al massimo */
static uint8_t *F[8][SLOTS]; static uint8_t S[8][SLOTS][256]; static int cattivo[8][SLOTS];   /* S: 0 cancellata 1 scritta 2 rovinata */
static long ops, taglio; static jmp_buf jb; static long cancellazioni; static int scelta;
static void male(const char *s) { printf("ERRORE: %s\n", s); exit(1); }

static int monta(int k)                         /* il chip k: geometria, finestra, misure */
{
    uint8_t id[8] = { 0 };
    memcpy(id, MEMORIE[k].id, 4); memcpy(chip_id, id, 8); cemap = MEMORIE[k].ce;
    if (geom_for(id, &G) || vsvfl_setup() || window_setup() || POOL_START != MEMORIE[k].riserva) return -1;
    misure(); return PER_VCE <= CERCA && CERCA <= SLOTS && RING <= RMAX && MAXB >= 4 && WIN_LO[0] + CERCA - 1 <= WIN_HI[0] ? 0 : -1;
}

/* ---- la NAND della prova dei salvataggi: solo i blocchi della finestra ---------------------------- */
static int idx(uint32_t blk) { int i = ((int)blk - (int)SLOT(0)) / 2; if (i < 0 || i >= (int)CERCA || (blk ^ SLOT(0)) & 1) abort(); return i; }
static void loc(uint32_t row, uint32_t *b, uint32_t *p) { for (*b = SLOT(0); *b < SLOT(CERCA); *b += 2) { uint32_t r = row_of(&G, *b, 0); if (row >= r && row < r + G.c->ppb) { *p = row - r; return; } } abort(); }
static int scelta_read(int vce, uint32_t row, uint8_t *d, uint8_t *m);
static int fake_read_phys(int vce, uint32_t row, uint8_t *d, uint8_t *m)
{ if (scelta) return scelta_read(vce, row, d, m);
  uint32_t b, p; loc(row, &b, &p); int i = idx(b); if (S[vce][i][p] == 0) { memset(m, 255, 10); memset(d, 255, PG); return 2; } if (S[vce][i][p] == 2) return -1;
  memcpy(d, F[vce][i] + p * (PG + 10), PG); meta_unwhiten(F[vce][i] + p * (PG + 10) + PG, m, row); return 1; }
static int fake_program(int vce, uint32_t row, const uint8_t *en, const uint8_t *mw)
{ uint32_t b, p; if (scelta) abort(); loc(row, &b, &p); int i = idx(b); if (S[vce][i][p]) male("pagina gia' scritta");
  for (unsigned q = p; q < G.c->ppb; q++) if (S[vce][i][q]) male("fuori ordine");
  memcpy(F[vce][i] + p * (PG + 10), en, PG); memcpy(F[vce][i] + p * (PG + 10) + PG, mw, 10); S[vce][i][p] = 1;
  if (++ops == taglio) { S[vce][i][p] = 2 * (rand() & 1); if (p) for (int k = 0; k < 3; k++) { int q = p - 1 - rand() % 6; if (q >= 0) S[vce][i][q] = 2; } longjmp(jb, 1); }
  if (cattivo[vce][i] && rand() % 20 == 0) { S[vce][i][p] = 2; return -EIO; } if (rand() % 60000 == 0) { S[vce][i][p] = 2; } return 0; }
static int fake_erase(int vce, uint32_t blk)
{ if (scelta) abort(); int i = idx(blk); cancellazioni++; if (++ops == taglio) { for (unsigned p = 0; p < G.c->ppb; p++) S[vce][i][p] = 2 * (rand() & 1); longjmp(jb, 1); }
  if (cattivo[vce][i] == 2) return -EIO; memset(S[vce][i], 0, sizeof S[vce][i]); return 0; }
static uint8_t dato(uint32_t s, uint32_t i) { return (s * 2654435761u + i * 40503u) >> 11; }
uint32_t mmio_rd(int a,int b,uint32_t c){abort();} void mmio_wr(int a,int b,uint32_t c,uint32_t d){abort();} uint8_t mmio_rd8(int a,int b,uint32_t c){abort();}

static int salvataggi(int seme, int N, int app, int k)
{
    AR = app;
    if (monta(k)) return printf("%s: geometria\n", MEMORIE[k].nome), 1;
    srand(seme); if (!freopen("/dev/null", "w", stderr)) return 1;
    FILE *f = fopen(elenco(), "w");
    for (unsigned v = 0; v < NCE; v++) for (unsigned i = 0; i < PER_VCE; i++) {
        /* i primi PER_VCE buoni: con qualche buco, come su un chip vero */
        fprintf(f, "%u %u\n", v, SLOT(i)); F[v][i] = malloc(G.c->ppb * (PG + 10)); if (rand() % 40 == 0) cattivo[v][i] = 1 + (rand() & 1); }
    fclose(f);
    uint8_t *buf = malloc(CAPIENZA); uint32_t buono = 0; volatile uint32_t prova; volatile int tagli = 0, persi = 0, grandi = 0, soloc = 0;
    static uint32_t lung[100000]; if (N >= 100000 || !buf) return 1;
    for (prova = 1; prova <= (uint32_t)N; prova++) {
        uint32_t len = rand() % 25 == 0 ? 1 + rand() % CAPIENZA : rand() % 3 ? 1 + rand() % 60000 : 1 + rand() % 900000;
        if (prova == 40) len = CAPIENZA;
        if (len > CAPIENZA / 2) grandi++;
        for (uint32_t i = 0; i < len; i++) buf[i] = dato(prova, i);
        lung[prova] = len; taglio = rand() % 3 ? 0 : ops + 1 + rand() % (len / PAY * 2 + 6);
        volatile int fatto = 0;
        if (!setjmp(jb)) {
            if (apri(0)) return 1; uint32_t ms = 0; struct hdr h; for (int c = 0; c < 2; c++) ultimo(c, &h, NULL, &ms);
            /* il contenuto dice da quale prova viene: i primi 4 byte */
            memcpy(buf, (void *)&prova, 4); if (len < 4) len = lung[prova] = 4;
            int b = salva(buf, len, ms + 1); fatto = b > 0; if (b == 1) soloc++; if (!b) { printf("prova %u: nessuna copia\n", prova); persi++; }
        } else tagli++;
        taglio = 0; uint8_t *d; struct hdr h; int cp; uint32_t ms = 0; if (apri(0)) return 1;
        int ok = leggi(&d, &h, &cp, &ms); uint32_t q = 0; if (ok) memcpy(&q, d, 4);
        if (fatto ? (!ok || q != prova) : (buono && (!ok || (q != buono && q != prova)))) { printf("PERSO: prova %u, letto %u, atteso %u\n", prova, q, buono); return 1; }
        if (ok) { if (h.len != lung[q]) male("lunghezza"); for (uint32_t i = 4; i < h.len; i++) if (d[i] != dato(q, i)) male("dati diversi"); buono = q; free(d); }
        if (prova % 50 == 0) {                  /* come all'avvio: i blocchi si cercano, senza elenco */
            char t[80]; snprintf(t, sizeof t, "%s.x", elenco()); rename(elenco(), t);
            if (apri(1) || !leggi(&d, &h, &cp, &ms)) male("all'avvio non si ritrova"); memcpy(&q, d, 4); if (q != buono) male("all'avvio se ne trova un altro"); free(d); rename(t, elenco()); }
    }
    printf("%-20s %5.1f MB: %d salvataggi, %d interrotti, %d grandi, %d con una sola copia, %ld cancellazioni\n", MEMORIE[k].nome, CAPIENZA / 1048576.0, N, tagli, grandi, soloc, cancellazioni);
    return persi > 0;
}

/* ---- i contesti inventati --------------------------------------------------------------------------- */
#define NSL 512
static struct ce {                              /* quello che c'e' in un chip: 4 blocchi di contesto, i blocchi speciali, i nostri */
    uint32_t cb[4], sp[4]; int nsp, set[4]; uint16_t slot[4][32][NSL]; uint32_t usn[4], dec[4][32]; uint8_t bbt[2048];
    uint8_t cella[NSL];                         /* cosa c'e' nei blocchi della riserva: 0 cancellati 1 nostri 2 dati di altri 3 nostri lasciati a meta' */
    unsigned riserva; int nf[2]; uint32_t scrub;
} CE[8];
static unsigned nr_(void) { return G.c->blocks / 2 - POOL_START; }
static void cod(uint32_t row, uint8_t *p, uint8_t *d) { aese_cbc_meta(row, p, d, PG); }
static int scelta_read(int vce, uint32_t row, uint8_t *d, uint8_t *m)
{
    static uint8_t p[MAX_PAGE]; struct ce *c = CE + vce; uint32_t w = row / G.ppb2, pg = row % G.ppb2, blk = w / G.stride * G.bpd + w % G.stride; int i, k;
    memset(p, 0, PG); memset(m, 0xff, 10);
    for (i = 0; i < 4; i++) if (c->cb[i] == blk) {
        int set = pg / 8; if (set >= c->set[i]) { memset(d, 0xff, PG); return 2; }
        uint32_t s = 0, x = 0, v; uint8_t *q = p;
#define P32(o, val) (v = (val), memcpy(q + (o), &v, 4))
#define P16(o, val) (q[o] = (val) & 255, q[(o) + 1] = (val) >> 8)
        P32(0, 1000 - c->dec[i][set]); P32(4, c->dec[i][set]); P32(8, 2); P16(0x16, c->nf[0]); P16(0x18, c->nf[1]);
        for (k = 0; k < (int)nr_() * 2; k++) P16(0x26 + 2 * k, c->slot[i][set][k]);
        for (k = 0; k < 4; k++) P16(0x68e + 2 * k, c->cb[k]);
        P16(0x696, c->riserva - 20); P16(0x698, c->riserva); P16(0x69a, 30); P16(0x69c, 31); P16(0x69e, 32); if (c->scrub) { P16(0x6a0, 1); P16(0x6a2, c->scrub); }
        for (k = 0; k < 510; k++) { memcpy(&v, p + 4 * k, 4); s += v; x ^= v; }
        P32(0x7f8, s + 0xaabbccddu); P32(0x7fc, x ^ 0xaabbccddu);
        cod(row, p, d); P32(0, 0); memset(m, 0, 10); if (!pg) memcpy(m, &c->usn[i], 4); m[9] = 0x80; return rand() % 400 ? 1 : pg % 8 ? -1 : 1;
    }
    for (i = 0; i < c->nsp; i++) if (c->sp[i] == blk) {
        if (pg) { memset(d, 0xff, PG); return 2; }
        uint32_t v; uint8_t *q = p; strcpy((char *)p, TAGS[3 - i]); P32(0x34, G.c->blocks / 8); if (!i) memcpy(p + 0x38, c->bbt, G.c->blocks / 8);
        memcpy(d, p, PG); memset(m, 0, 10); return 1;
    }
    k = blk / 2 >= POOL_START ? (int)((blk & 1) * nr_() + blk / 2 - POOL_START) : -1;
    if (k >= 0 && (c->cella[k] == 1 || c->cella[k] == 3) && pg < 5) {           /* un salvataggio nostro, di 5 pagine */
        if (c->cella[k] == 3 && pg == 0) return -1;
        struct hdr h = { .ver = 1, .vce = vce, .blk = blk, .pg = pg, .gen = 1, .seq = 1, .idx = pg, .npg = 5, .len = 5 * PAY, .arc = blk & 1 };
        memcpy(h.magic, LMAGIC, 16); memset(p + HDR, blk, PAY); h.crc = crc32_ieee(0, p + HDR, PAY); h.hcrc = crc32_ieee(0, (uint8_t *)&h, sizeof h); memcpy(p, &h, sizeof h);
        cod(row, p, d); memset(m, 0, 10); m[9] = T_LINUX; return 1;
    }
    if (k >= 0 && c->cella[k] == 2 && pg < 9) { memset(d, 7, PG); memset(m, 1, 10); return 1; }
    memset(d, 0xff, PG); return 2;
}
static void inventa(int v, int guasto)          /* una riserva come quella dei chip veri; guasto: cosa non torna */
{
    struct ce *c = CE + v; unsigned n = nr_(), i, k, b, vecchi; int s, last, tocchi = 4;
    memset(c, 0, sizeof *c); c->riserva = POOL_START; memset(c->bbt, 0xff, sizeof c->bbt);
    for (i = 0; i < 4; i++) c->cb[i] = 2 * (1 + i * 3 + rand() % 3) + (i & 1), c->usn[i] = 900 - 10 * i, c->set[i] = i < 3 ? (int)G.c->ppb / 8 : 1 + rand() % (G.c->ppb / 8 - 1);
    c->nsp = 4; for (i = 0; i < 4; i++) c->sp[i] = G.c->blocks - 1 - 2 * i - (i & 1);
    /* la mappa piu' nuova: ricambi dal basso, blocchi morti sparsi, speciali in cima; le copie vecchie ne sanno di meno */
    static uint16_t mappa[NSL]; for (k = 0; k < 2 * n; k++) mappa[k] = FREE_SLOT;
    for (b = 0; b < 2; b++) { c->nf[b] = rand() % 20; for (k = 0; k < (unsigned)c->nf[b]; k++) mappa[b * n + k] = rand() % 8 ? 100 + rand() % 1000 : 0xffff; }
    for (k = 0; k < 2 * n; k++) if (rand() % 60 == 0) { mappa[k] = 0xffff; b = 2 * (POOL_START + k % n) + k / n; c->bbt[b / 8] &= ~(1u << b % 8); }
    for (i = 0; i < 4; i++) { b = c->sp[i]; mappa[(b & 1) * n + b / 2 - POOL_START] = 0xffff; c->bbt[b / 8] &= ~(1u << b % 8); }
    for (i = 0, vecchi = 0; i < 4; i++) for (s = 0; s < c->set[i]; s++, vecchi++) {
        c->dec[i][s] = 900 - vecchi; memcpy(c->slot[i][s], mappa, sizeof mappa); last = i == 3 && s == c->set[i] - 1;
        /* uno slot libero adesso che una copia vecchia dava per preso: non si tocca */
        if (!last && tocchi && rand() % 3 == 0) tocchi--, c->slot[i][s][(rand() & 1) * n + WIN_LO[0] + rand() % (WIN_HI[0] - WIN_LO[0] + 1)] = 120;
    }
    for (k = 0; k < 2 * n; k++) c->cella[k] = rand() % 6 ? 0 : 1 + rand() % 3;
    if (rand() % 3 == 0) c->scrub = SLOT(rand() % CERCA);
    s = c->set[3] - 1;
    if (guasto == 1) c->riserva += rand() & 1 ? 1 : -1;                         /* la riserva comincia altrove */
    if (guasto == 2) c->slot[3][s][n * (rand() & 1) + rand() % n] = 0xffef;      /* un valore che iOS non scrive */
    if (guasto == 3) c->nf[rand() & 1] = WIN_LO[0] - rand() % 6;                 /* iOS e' arrivato vicino alla finestra */
    if (guasto == 4) c->slot[3][s][n * (rand() & 1) + WIN_LO[0] + rand() % 16] = 0xfffe;      /* un prestito nella finestra */
    if (guasto == 5) c->slot[3][s][n * (rand() & 1) + WIN_LO[0] - 1 - rand() % 7] = 1234;     /* un ricambio a ridosso */
    if (guasto == 6) c->dec[rand() % 3][0] = 1;                                  /* la copia che iOS userebbe non e' l'ultima */
    if (guasto == 7) { b = c->sp[rand() % 4]; k = (b & 1) * n + b / 2 - POOL_START; c->slot[3][s][k] = FREE_SLOT; }    /* un blocco speciale che risulta libero */
}
static int scelte(int seme, int N, int k)
{
    int giri, fuori = open("/dev/null", O_WRONLY), vero = dup(1); long presi = 0, rifiuti = 0; unsigned v; scelta = 1; srand(seme);
    if (monta(k)) return printf("%s: geometria\n", MEMORIE[k].nome), 1;
    for (giri = 0; giri < N; giri++) {
        int guasto = rand() % 2 ? 0 : 1 + rand() % 7, chi = rand() % NCE, blocchi[8] = { 0 }, vv; unsigned b; AR = rand() & 1;
        for (v = 0; v < NCE; v++) inventa(v, (int)v == chi ? guasto : 0);
        fflush(stdout); dup2(fuori, 1); cmd_controlla(); fflush(stdout); dup2(vero, 1);
        FILE *f = fopen(elenco(), "r"); if (!f) male("nessun elenco");
        while (fscanf(f, "%d %u", &vv, &b) == 2) {
            struct ce *c = CE + vv; unsigned n = nr_(), slot = b / 2 - POOL_START, q = (b & 1) * n + slot; int i, s;
            if (vv < 0 || vv >= (int)NCE || (int)(b & 1) != AR || slot < WIN_LO[AR] || slot > WIN_HI[AR]) male("fuori dalla finestra");
            for (i = 0; i < 4; i++) for (s = 0; s < c->set[i]; s++) if (c->slot[i][s][q] != FREE_SLOT) male("preso in una copia");
            for (i = 0; i < 4; i++) if (c->sp[i] == b || c->cb[i] == b) male("speciale");
            if (!(c->bbt[b / 8] >> b % 8 & 1)) male("difettoso"); if (c->scrub == b) male("da rileggere"); if (c->cella[q] > 1) male("dati di altri");
            blocchi[vv]++; presi++;
        }
        fclose(f);
        for (v = 0; v < NCE; v++) { if ((int)v == chi && guasto) { if (blocchi[v]) { printf("guasto %d: ", guasto); male("chip scelto lo stesso"); } rifiuti++; } else if (blocchi[v] < 2 || blocchi[v] > (int)PER_VCE) male("quanti blocchi"); }
    }
    printf("%-20s scelta: %d giri, %ld blocchi, tutti liberi; %ld chip rifiutati\n", MEMORIE[k].nome, N, presi, rifiuti); return 0;
}
int main(int argc, char **argv)
{
    whiten_init(), aes_init(), aesf_init(), aes_expand(KEY_META, RK_META), aese_init(); trace = 0;
    snprintf(elenco_, sizeof elenco_, "/tmp/memoria-prova.%d", (int)getpid()); int r;
    if (argc > 1 && !strcmp(argv[1], "scelta")) r = scelte(argc > 2 ? atoi(argv[2]) : 1, argc > 3 ? atoi(argv[3]) : 50, argc > 4 ? atoi(argv[4]) : 0);
    else r = salvataggi(argc > 1 ? atoi(argv[1]) : 1, argc > 2 ? atoi(argv[2]) : 400, argc > 3 && *argv[3] == 'a', argc > 4 ? atoi(argv[4]) : 0);
    unlink(elenco_); AR = 1; unlink(elenco()); return r;
}
