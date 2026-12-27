/* test_scacchi.c - il motore di ../app/giochi/scacchi.h sul PC: conteggi "perft" noti (mosse legali giuste), matti, stallo,
 * materiale. gcc -O2 -o t test_scacchi.c && ./t */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define iabs(a) abs(a)
#include "app/giochi/scacchi.h"      /* gcc -I la cartella che contiene app/ */
static long ch_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000 + t.tv_nsec / 1000000; }
static int bad;
static void check(const char *n, int ok, const char *extra) { bad += !ok; printf("%s  %s %s\n", ok ? "OK " : "ERR", n, ok ? "" : extra); }
static void fen(struct chpos *p, const char *f)
{
    static const char *pc = " pnbrqk"; int r = 0, c = 0;
    memset(p, 0, sizeof *p); p->ep = -1;
    for (; *f && *f != ' '; f++) {
        if (*f == '/') { r++; c = 0; }
        else if (*f >= '1' && *f <= '8') c += *f - '0';
        else { int t = strchr(pc, *f | 32) - pc, sq = r * 16 + c++; p->b[sq] = t | (*f >= 'a' ? CP_BLACK : 0); if (t == CP_K) p->king[*f >= 'a'] = sq; }
    }
    p->side = *++f == 'b'; f += 2;
    for (; *f && *f != ' '; f++) p->cast |= *f == 'K' ? 1 : *f == 'Q' ? 2 : *f == 'k' ? 4 : *f == 'q' ? 8 : 0;
    if (*f && *++f != '-') p->ep = (8 - (f[1] - '0')) * 16 + (f[0] - 'a');
}
static long perft(const struct chpos *p, int d)
{
    chmove m[CH_MAXMV]; int i, n = ch_gen(p, m, 0); long k = 0; struct chpos q;
    for (i = 0; i < n; i++) { q = *p; if (ch_make(&q, m[i])) k += d > 1 ? perft(&q, d - 1) : 1; }
    return k;
}
static void conta(const char *nome, const char *f, int d, long atteso)
{
    struct chpos p; char e[64]; long k; fen(&p, f); k = perft(&p, d); snprintf(e, sizeof e, "(%ld invece di %ld)", k, atteso); check(nome, k == atteso, e);
}
static const char *mossa(chmove m) { static char o[8]; snprintf(o, sizeof o, "%c%c%c%c", 'a' + (CM_FROM(m) & 7), '8' - (CM_FROM(m) >> 4), 'a' + (CM_TO(m) & 7), '8' - (CM_TO(m) >> 4)); return o; }
static void matto(const char *nome, const char *f, const char *attesa)
{
    struct chpos p; chmove m; long t; fen(&p, f); t = ch_ms(); m = ch_think(&p, 1, 1); t = ch_ms() - t;
    char e[64]; snprintf(e, sizeof e, "(%s, %ld ms, %ld nodi)", mossa(m), t, ch_nodes); check(nome, !strcmp(mossa(m), attesa), e);
}
int main(void)
{
    struct chpos p; chmove m[CH_MAXMV]; long t;
    conta("posizione iniziale, 4 mosse", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", 4, 197281);
    conta("arrocchi, prese al passo, inchiodature", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 3, 97862);
    conta("finale con presa al passo scoperta", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 5, 674624);
    conta("promozioni", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", 4, 422333);
    conta("promozioni e arrocco", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", 3, 62379);
    matto("matto in una", "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", "d1d8");
    matto("matto del corridoio col nero", "3r2k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1", "d8d1");
    matto("prende la donna lasciata li'", "rnb1kbnr/pppp1ppp/8/4p1q1/4P3/3P4/PPP2PPP/RNBQKBNR w KQkq - 0 3", "c1g5");
    fen(&p, "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"); check("stallo: nessuna mossa e nessuno scacco", !ch_legal(&p, m) && !ch_in_check(&p, 1), "");
    fen(&p, "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"); check("matto: nessuna mossa e scacco", !ch_legal(&p, m) && ch_in_check(&p, 1), "");
    fen(&p, "8/8/4k3/8/8/3NK3/8/8 w - - 0 1"); check("re e cavallo: patta per materiale", ch_material_draw(&p), "");
    ch_start(&p); t = ch_ms(); { chmove b = ch_think(&p, 1, 7); char e[64]; t = ch_ms() - t; snprintf(e, sizeof e, "(%s %ld ms)", mossa(b), t); check("la prima mossa arriva in tempo", b && t < 1500, e); printf("     %s in %ld ms, %ld nodi\n", mossa(b), t, ch_nodes); }
    t = ch_ms(); ch_think(&p, 2, 7); printf("     difficile: %ld ms, %ld nodi\n", ch_ms() - t, ch_nodes);
    printf("ERRORI: %d\n", bad);
    return bad != 0;
}
