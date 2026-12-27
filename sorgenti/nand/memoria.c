/* memoria -- archivio permanente dei documenti di Linux nella NAND dell'iPad 1.
 *
 * Usa solo blocchi liberi della riserva VSVFL di iOS (slot WIN_LO..WIN_HI di ogni banco),
 * quindi il disco di iOS, il suo indice (YAFTL) e la partizione Linux non vengono toccati.
 * Le protezioni della scrittura sono quelle di k48nandw.c: un blocco si arma solo se
 * libero in ogni copia dei contesti di iOS, non speciale, non difettoso, e cancellato o nostro.
 *
 *   memoria controlla        (una volta per avvio) sceglie i blocchi e li scrive in ELENCO
 *   memoria leggi  FILE      l'ultimo salvataggio valido -> FILE   (3 = archivio vuoto)
 *   memoria scrivi FILE      nuovo salvataggio, su due copie, riletto e confrontato
 *   memoria -a ...           lo stesso, per il secondo archivio: le app installate (bin/app)
 *   memoria capienza         i byte che ci stanno in un salvataggio
 * Ritorna 4 se su questa memoria non si salva: chip sconosciuto, o conosciuto ma mai provato senza che chi ha installato
 * Linux abbia detto di si' (CONSENSO, lo mette l'installatore).
 *
 * Le misure cambiano col chip (misure()): pagine da 4 o 8 KB, blocchi da 512 KB o 1 MB, da 2 a 8 chip. Sul 64 GB Samsung
 * sono 16 blocchi per chip, 64 MB per copia, 28 MB per salvataggio. Sugli altri la riserva e' la stessa struttura con
 * altri numeri; se nei contesti di iOS non si ritrovano, `controlla' non sceglie nessun blocco e non si scrive niente.
 *
 * I due archivi sono uguali ma non hanno niente in comune: i documenti stanno nel banco 0, le app nel banco 1 (AR), e il
 * numero dell'archivio e' anche in ogni testata.
 *
 * Formato: due copie (vCE pari = bus 0, dispari = bus 1), ognuna un anello di blocchi.  Ogni
 * pagina ha una testata con generazione del blocco, numero del salvataggio, indice e CRC.  Un
 * salvataggio occupa pagine consecutive, anche a cavallo di piu' blocchi in ordine di
 * generazione.  La copia 1 si scrive solo quando la 0 e' riletta e giusta; l'ultimo
 * salvataggio valido non viene mai cancellato (un salvataggio usa al massimo MAXB blocchi). */
#define K48NANDW_LIB
#include "k48nandw.c"
#include <sys/file.h>

static unsigned PER_VCE, CERCA;         /* blocchi per chip; slot guardati all'avvio: i primi PER_VCE buoni stanno qui */
#define RMAX     96
#define RING     (PER_VCE * NCE / 2)    /* blocchi per copia */
#define MAXB     (RING / 2 - 2)
#define PG       G.c->page
#define HDR      64
#define PAY      (PG - HDR)
#define CAPIENZA ((MAXB - 1) * G.c->ppb * PAY)
#ifndef CONSENSO
#define CONSENSO "/etc/memoria.si"
#endif
#ifndef ELENCO
#define ELENCO   "/tmp/memoria.blocchi"
#endif
#define BLOCCO   "/tmp/memoria.lock"
static int AR;                          /* quale archivio: 0 documenti, 1 app */
static const char *elenco(void) { static char b[128]; snprintf(b, sizeof b, "%s%s", ELENCO, AR ? ".app" : ""); return b; }
#define SLOT(i)  conv(AR, POOL_START + WIN_LO[AR] + (i))        /* il blocco i-esimo della finestra, nel banco di questo archivio */

struct hdr {                            /* 64 byte, little endian */
    uint8_t magic[16];
    uint32_t ver, vce, blk, pg;         /* i campi che guarda is_ours() */
    uint32_t gen, seq, idx, npg, len, crc, hcrc, arc;
};
struct rb { int vce; uint32_t blk, gen; int st; };      /* st: 0 cancellato, 1 nostro, -1 inutilizzabile */
static struct rb R[2][RMAX];
static int nr[2];

static uint8_t pl[MAX_PAGE] __attribute__((aligned(8))), en[MAX_PAGE] __attribute__((aligned(8)));

static int hdr_ok(const uint8_t *p, const uint8_t *m, int vce, uint32_t blk, uint32_t pg)
{
    struct hdr h;
    memcpy(&h, p, sizeof h);
    uint32_t c = h.hcrc;
    h.hcrc = 0;
    return m[9] == T_LINUX && !memcmp(h.magic, LMAGIC, 16) && h.ver == 1 && h.vce == (uint32_t)vce && h.blk == blk &&
           h.pg == pg && h.arc == (uint32_t)AR && h.gen && h.npg && h.idx < h.npg && h.len <= h.npg * PAY && h.len > (h.npg - 1) * PAY &&
           crc32_ieee(0, (uint8_t *)&h, sizeof h) == c;
}

/* 1 nostra e intera, 2 cancellata, 0 altro o rovinata */
static int leggi_pag(int vce, uint32_t blk, uint32_t pg, struct hdr *h, uint8_t *pay)
{
    static uint8_t dec[MAX_PAGE] __attribute__((aligned(8)));
    uint8_t m[META_BYTES];
    uint32_t row = row_of(&G, blk, pg);
    int s = read_phys(vce, row, pdata, m);
    if (s == 2)
        return 2;
    if (s != 1)
        return 0;
    aesf_cbc(DK_META, row, pdata, dec, PG);
    if (!hdr_ok(dec, m, vce, blk, pg))
        return 0;
    memcpy(h, dec, sizeof *h);
    if (crc32_ieee(0, dec + HDR, PAY) != h->crc)
        return 0;
    if (pay)
        memcpy(pay, dec + HDR, PAY);
    return 1;
}

static int scrivi_pag(const struct rb *b, uint32_t pg, struct hdr *h, const uint8_t *pay, uint32_t n)
{
    uint8_t meta[12], mw[META_BYTES], nst = 0;
    uint32_t row = row_of(&G, b->blk, pg), l = b->blk << 8 | pg;
    static uint8_t back[MAX_PAGE];
    struct hdr g;
    memset(pl, 0, PG);
    memcpy(pl + HDR, pay, n);
    memcpy(h->magic, LMAGIC, 16);
    h->ver = 1, h->vce = b->vce, h->blk = b->blk, h->pg = pg, h->gen = b->gen;
    h->crc = crc32_ieee(0, pl + HDR, PAY);
    h->hcrc = 0, h->arc = AR;
    h->hcrc = crc32_ieee(0, (uint8_t *)h, sizeof *h);
    memcpy(pl, h, sizeof *h);
    memset(meta, 0xff, 12);
    memcpy(meta, &l, 4);
    memcpy(meta + 4, &h->seq, 4);
    meta[8] = 0, meta[9] = T_LINUX;
    aese_cbc_meta(row, pl, en, PG);
    meta_unwhiten(meta, mw, row);
#ifdef K48NAND_FAKE_FLASH
    int r = fake_program(b->vce, row, en, mw);
#else
    arm(OP_PROGRAM, b->vce, b->blk);
    int r = program_page(vce_bus[b->vce], vce_ce[b->vce], row, en, mw, &nst, META_PRE, 1, 0);
    disarm();
#endif
    if (r) {
        fprintf(stderr, "memoria: vCE %d blocco %u pagina %u: scrittura fallita (%d, stato 0x%02x)\n", b->vce, b->blk,
                pg, r, nst);
        return -1;
    }
    if (leggi_pag(b->vce, b->blk, pg, &g, back) != 1 || memcmp(&g, h, sizeof g) || memcmp(back, pl + HDR, PAY)) {
        fprintf(stderr, "memoria: vCE %d blocco %u pagina %u: riletta diversa\n", b->vce, b->blk, pg);
        return -1;
    }
    return 0;
}

static int cancella(struct rb *b)
{
    uint8_t nst = 0;
    b->st = -1;
#ifdef K48NAND_FAKE_FLASH
    int r = fake_erase(b->vce, b->blk);
#else
    arm(OP_ERASE, b->vce, b->blk);
    int r = erase_block(vce_bus[b->vce], vce_ce[b->vce], b->blk, &nst);
    disarm();
#endif
    if (r)
        fprintf(stderr, "memoria: vCE %d blocco %u: cancellazione fallita (%d, stato 0x%02x)\n", b->vce, b->blk, r, nst);
    else
        b->st = 0;
    return r ? -1 : 0;
}

/* PER_VCE e CERCA per questo chip.  Nelle riserve piccole la finestra ha 16 slot: se ne usano 12.  I blocchi da
 * 512 KB sono di piu', dove c'e' posto, per tenere una misura simile */
static void misure(void)
{
    unsigned finestra = WIN_HI[0] - WIN_LO[0] + 1;
    if (finestra < 40)
        PER_VCE = 12, CERCA = finestra;
    else if (NCE < 8 || G.c->ppb * G.c->page < 1u << 20)
        PER_VCE = 24, CERCA = 48;
    else
        PER_VCE = 16, CERCA = 40;
}

/* i blocchi dell'elenco e la generazione di ognuno; page 0 illeggibile = nostro interrotto
 * (l'elenco contiene solo blocchi che `controlla' ha visto cancellati o nostri) */
static int apri(int solo_lettura)
{
    FILE *f = fopen(elenco(), "r");
    int v, n = 0;
    unsigned b;
    nr[0] = nr[1] = 0;
    if (!f && !solo_lettura)
        return fprintf(stderr, "memoria: manca %s (memoria controlla)\n", elenco()), -1;
    if (!f) {                                   /* all'avvio: i nostri si riconoscono dalla pagina 0 */
        for (v = 0; v < (int)NCE; v++)
            for (unsigned i = 0; i < CERCA && nr[v & 1] < (int)RING; i++) {
                struct hdr h;
                b = SLOT(i);
                if (leggi_pag(v, b, 0, &h, NULL) == 1) {
                    struct rb *q = &R[v & 1][nr[v & 1]++];
                    q->vce = v, q->blk = b, q->gen = h.gen, q->st = 1;
                }
            }
        return 0;
    }
    while (fscanf(f, "%d %u", &v, &b) == 2) {
        if (v < 0 || v >= (int)NCE || b >= G.c->blocks || nr[v & 1] >= (int)RING)
            break;
        struct rb *q = &R[v & 1][nr[v & 1]++];
        struct hdr h;
        q->vce = v, q->blk = b, q->gen = 0;
        int s = leggi_pag(v, b, 0, &h, NULL);
        q->st = s == 2 ? 0 : 1;
        if (s == 1)
            q->gen = h.gen;
        allow_block(v, b);
        n++;
    }
    fclose(f);
    return n ? 0 : -1;
}

/* indici dei blocchi scritti della copia c, dalla generazione piu' alta */
static int ordina(int c, int *o)
{
    int n = 0;
    for (int i = 0; i < nr[c]; i++)
        if (R[c][i].st == 1 && R[c][i].gen) {
            int j = n++;
            for (; j && R[c][o[j - 1]].gen < R[c][i].gen; j--)
                o[j] = o[j - 1];
            o[j] = i;
        }
    return n;
}

/* dove sta l'ultimo salvataggio valido di ogni copia: generazione del blocco dove comincia, blocco e pagina
 * dove finisce, e se e' in cima al blocco piu' nuovo */
static struct { int ok, bi, pg, cima; uint32_t seq, gen0, gen1; } U[2];

/* l'ultimo salvataggio intero della copia c.  buf NULL: solo la testata.  1 trovato */
static int ultimo(int c, struct hdr *top, uint8_t **buf, uint32_t *maxseq)
{
    int o[RMAX], n = ordina(c, o);
    U[c].ok = 0, U[c].seq = 0;
    struct hdr h;
    for (int i = 0; i < n; i++)
        for (int pg = G.c->ppb - 1; pg >= 0; pg--) {
            const struct rb *b = &R[c][o[i]];
            if (leggi_pag(b->vce, b->blk, pg, &h, NULL) != 1)
                continue;
            if (h.seq > *maxseq)
                *maxseq = h.seq;
            if (h.idx != h.npg - 1)
                continue;
            /* la fine di un salvataggio: all'indietro fino alla pagina 0 */
            uint8_t *d = malloc((size_t)h.npg * PAY);
            int bi = i, p = pg, ok = d != NULL;
            for (uint32_t k = h.npg; ok && k-- > 0;) {
                struct hdr g;
                b = &R[c][o[bi]];
                ok = leggi_pag(b->vce, b->blk, p, &g, d + (size_t)k * PAY) == 1 && g.seq == h.seq && g.idx == k &&
                     g.npg == h.npg && g.len == h.len;
                if (--p < 0 && k) {
                    p = G.c->ppb - 1;
                    if (++bi >= n)
                        ok = 0;
                }
            }
            if (ok) {
                *top = h;
                U[c].ok = 1, U[c].seq = h.seq, U[c].bi = o[i], U[c].pg = pg, U[c].cima = i == 0;
                U[c].gen0 = R[c][o[bi]].gen, U[c].gen1 = R[c][o[i]].gen;
                if (buf)
                    *buf = d;
                else
                    free(d);
                return 1;
            }
            free(d);
        }
    return 0;
}

/* il prossimo blocco da usare: uno cancellato, poi il piu' vecchio.  Mai quelli dell'ultimo salvataggio valido
 * (gen0..gen1) ne' quelli scritti in questo tentativo (oltre `fino'); i resti di tentativi interrotti si' */
static struct rb *prossimo(int c, uint32_t fino)
{
    struct rb *best = NULL;
    static int giro[2];
    for (int k = 0; k < nr[c]; k++) {
        struct rb *b = &R[c][(k + giro[c]) % nr[c]];
        if (b->st == 0 && (!best || best->st))
            best = b;
        else if (b->st == 1 && b->gen <= fino && !(U[c].ok && b->gen >= U[c].gen0 && b->gen <= U[c].gen1) && (!best || (best->st && b->gen < best->gen)))
            best = b;
    }
    if (best)
        giro[c] = (best - R[c] + 1) % nr[c];
    return best;
}

/* sicura: l'altra copia e' valida, quindi si puo' continuare nel blocco dell'ultimo salvataggio (se manca la
 * corrente mentre si scrive, le ultime pagine dello stesso blocco si possono rovinare) */
static int salva_copia(int c, const uint8_t *d, uint32_t len, uint32_t seq, int sicura)
{
    int o[RMAX], n = ordina(c, o);
    uint32_t npg = (len + PAY - 1) / PAY, gen = n ? R[c][o[0]].gen : 0, fino = gen;
    struct hdr h;
    struct rb *b = NULL;
    uint32_t pg = 0;
    int nuovo = 1;
    if (U[c].ok && U[c].cima && sicura) {
        uint32_t q = pg = U[c].pg + 1;
        b = &R[c][U[c].bi];
        while (q < G.c->ppb && leggi_pag(b->vce, b->blk, q, &h, NULL) == 2)
            q++;
        nuovo = q != G.c->ppb;
    }
    for (int prova = 0; prova < 4; prova++) {
        int rotto = 0;
        for (uint32_t k = 0; k < npg && !rotto; k++) {
            if (nuovo || pg == G.c->ppb) {
                do {
                    if (!(b = prossimo(c, fino)))
                        return fprintf(stderr, "memoria: copia %d: nessun blocco disponibile\n", c), -1;
                } while (cancella(b));
                b->gen = ++gen;
                pg = 0, nuovo = 0;
            }
            memset(&h, 0, sizeof h);
            h.seq = seq, h.idx = k, h.npg = npg, h.len = len;
            uint32_t m = len - k * PAY > PAY ? PAY : len - k * PAY;
            if (scrivi_pag(b, pg, &h, d + (size_t)k * PAY, m))
                rotto = 1;
            b->st = pg || !rotto ? 1 : -1;
            pg++;
        }
        if (!rotto)
            return 0;
        fino = gen;
        nuovo = 1;                      /* da capo in un blocco nuovo; quello rovinato non si riusa ora */
        b->st = -1;
    }
    return -1;
}

static uint8_t *carica(const char *nome, uint32_t *len)
{
    FILE *f = fopen(nome, "rb");
    if (!f)
        return perror(nome), NULL;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    rewind(f);
    if (n <= 0 || n > (long)CAPIENZA)
        return fprintf(stderr, "memoria: %ld byte: vuoto o troppo grande\n", n), fclose(f), NULL;
    uint8_t *d = malloc(n);
    if (!d || fread(d, 1, n, f) != (size_t)n)
        return fclose(f), NULL;
    fclose(f);
    *len = n;
    return d;
}

static int leggi(uint8_t **d, struct hdr *h, int *copia, uint32_t *ms)
{
    struct hdr t[2];
    uint8_t *b[2] = { 0 };
    int ok[2], c;
    for (c = 0; c < 2; c++)
        ok[c] = ultimo(c, &t[c], &b[c], ms);
    if (!ok[0] && !ok[1])
        return 0;
    c = !ok[0] || (ok[1] && t[1].seq > t[0].seq);
    free(b[!c]);
    *d = b[c], *h = t[c], *copia = ok[0] && ok[1] && t[0].seq == t[1].seq ? 2 : 1;
    return 1;
}

static int cmd_leggi(const char *nome)
{
    uint8_t *d;
    struct hdr h;
    int copie, scritti = 0;
    uint32_t ms = 0;
    if (!leggi(&d, &h, &copie, &ms)) {
        for (int c = 0; c < 2; c++)
            for (int i = 0; i < nr[c]; i++)
                scritti += R[c][i].st == 1;
        printf("vuoto (%d blocchi scritti)\n", scritti);
        return 3;
    }
    FILE *f = fopen(nome, "wb");
    if (!f || fwrite(d, 1, h.len, f) != h.len || fclose(f))
        return perror(nome), 1;
    printf("salvataggio %u, %u byte, copie uguali %d\n", h.seq, h.len, copie);
    return 0;
}

/* prima la copia piu' vecchia.  Ritorna quante copie sono riuscite (dopo `ultimo' su entrambe) */
static int salva(const uint8_t *d, uint32_t len, uint32_t seq)
{
    int c = U[1].seq < U[0].seq, x = !salva_copia(c, d, len, seq, U[!c].ok);
    return x + !salva_copia(!c, d, len, seq, x);
}

static int cmd_scrivi(const char *nome)
{
    uint32_t len = 0, ms = 0;
    struct hdr h;
    uint8_t *d = carica(nome, &len);
    if (!d)
        return 1;
    for (int c = 0; c < 2; c++)
        ultimo(c, &h, NULL, &ms);
    uint64_t t0 = now_us();
    int bene = salva(d, len, ms + 1);
    printf("salvataggio %u, %u byte, copie %d, %u ms\n", ms + 1, len, bene, (unsigned)((now_us() - t0) / 1000));
    return bene ? 0 : 1;
}

static int cmd_controlla(void)
{
    static struct pool P;
    char nuovo[160];
    snprintf(nuovo, sizeof nuovo, "%s.n", elenco());
    FILE *f = fopen(nuovo, "w");
    unsigned tot = 0;
    if (!f)
        return perror(nuovo), 1;
    for (unsigned v = 0; v < NCE; v++) {
        unsigned n = 0;
        if (pool_scan(v, &P, NULL) || P.stop || !P.have_bbt) {
            printf("vCE %u: non corrisponde al modello, non lo uso\n", v);
            continue;
        }
        for (unsigned i = 0; i < P.nusable && n < PER_VCE; i++) {
            struct hdr h;
            if (P.usable[i] < SLOT(0) || P.usable[i] >= SLOT(CERCA) || (P.usable[i] ^ SLOT(0)) & 1)
                continue;                       /* fuori dalla finestra, o dell'altro archivio */
            int last, s = leggi_pag(v, P.usable[i], 0, &h, NULL);
            if (s != 1)                         /* non e' chiaramente nostro: si guarda tutto */
                s = block_state(v, P.usable[i], &last, 0);
            if (s != 1 && s != 2)
                continue;
            fprintf(f, "%u %u\n", v, P.usable[i]);
            n++;
        }
        tot += n;
    }
    fclose(f);
    rename(nuovo, elenco());
    printf("blocchi scelti: %u\n", tot);
    return tot < RING;                          /* almeno la meta': ogni copia puo' averne persi alcuni */
}

#ifndef MEMORIA_TEST
/* i chip su cui il salvataggio e' stato provato su un iPad */
static int provato(void) { return !memcmp(chip_id, "\xec\xde\xd5\x72", 4) && cemap == 0x0f0f; }

int main(int argc, char **argv)
{
    if (argc > 1 && !strcmp(argv[1], "-a"))
        AR = 1, argc--, argv++;
    if (argc < 2)
        return fprintf(stderr, "memoria [-a] controlla | capienza | leggi FILE | scrivi FILE\n"), 1;
    int misura = !strcmp(argv[1], "capienza"), fuori = dup(1);
    if (misura)
        dup2(2, 1);                             /* la prima volta che si accende la NAND si stampa di tutto: fuori va solo il numero */
    setvbuf(stdout, NULL, _IOLBF, 0);
    whiten_init(), aes_init(), aesf_init(), aes_expand(KEY_META, RK_META), aese_init();
    trace = 0;
    if (aesf_check())
        return 1;
    int lk = open(BLOCCO, O_RDWR | O_CREAT | O_CLOEXEC, 0600);
    flock(lk, LOCK_EX);
    open_hw();                                  /* trattiene anche i segnali */
    if (access(state_file(), R_OK) && cmd_id())
        return 4;                               /* chip diverso: niente archivio */
    if (setup(1, 0))
        return 4;
    if (!provato() && access(CONSENSO, F_OK))
        return printf("chip mai provato: i documenti restano in RAM\n"), 4;
    misure();
    if (misura)
        return dprintf(fuori, "%u\n", CAPIENZA), 0;
    if (!strcmp(argv[1], "controlla"))
        return cmd_controlla();
    if (apri(!strcmp(argv[1], "leggi")))
        return 1;
    if (!strcmp(argv[1], "leggi") && argc > 2)
        return cmd_leggi(argv[2]);
    if (!strcmp(argv[1], "scrivi") && argc > 2)
        return cmd_scrivi(argv[2]);
    return 1;
}
#endif
