// anima.h - il movimento delle app recenti (recent.h). Da un'app: la pagina segue il dito e si rimpicciolisce, poi diventa la sua scheda e le
// altre salgono dal basso; riaprendo o chiudendo succede il contrario. Va con l'orologio e non coi fotogrammi: dura RA_MS anche se l'iPad ne
// disegna pochi, e un tocco lo conclude subito. Intanto rc_on vale 1, cosi' le app non scrivono sullo schermo.
#define RA_MS 200
enum { RA_NO, RA_DITO, RA_SU, RA_GIU, RA_VA };          // fermo; segue il dito; si aprono; si chiudono; si va alla scheda ra_i
struct rqd { int x, y, w, h; };
static int ra_md, ra_i, ra_e, ra_w, ra_dy, ra_nude, ra_cf; static long ra_t; static unsigned *ra_px;      // ra_e: a che punto e', 0..256; ra_dy: di quanto le schede sono piu' giu'; ra_nude: si torna alla pagina senza che le schede si siano viste; ra_cf: ra_px e' tutto lo schermo
static struct rqd ra_a, ra_z, ra_r;             // da dove, fin dove, adesso
static void mt_dal_dito(void);                  // moto.h: la pagina va dal dito alla sua icona
// Le foto dello schermo: chiederle ogni volta al kernel costa parecchi millisecondi, proprio al primo fotogramma. Una resta da parte per 20 secondi.
static unsigned *px_p; static long px_t;
static unsigned *px_prendi(void)
{
    long q; unsigned *p = px_p; px_p = 0; if (p) return p;
    q = my_syscall6(__NR_mmap2, 0, PIXN * 4, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | 0x8000, -1, 0); return q < 0 && q > -4096 ? 0 : (unsigned *)q;       // MAP_POPULATE
}
static void px_lascia(unsigned *p) { if (!p) return; if (px_p) my_syscall2(__NR_munmap, p, PIXN * 4); else { px_p = p; px_t = now_ms(); } }
static void px_secondo(int ora) { if (px_p && (ora || now_ms() - px_t > 20000)) { my_syscall2(__NR_munmap, px_p, PIXN * 4); px_p = 0; } }
static void ra_libera(void) { px_lascia(ra_px); ra_px = 0; }
static void ra_ferma(void) { ra_md = RA_NO; ra_dy = ra_nude = 0; ra_i = -1; }
static void ra_foto(void)                       // lo schermo com'e' adesso, in un'altra zona di memoria: 3 MB, finche' le app recenti sono aperte
{
    int y; const unsigned *r;
    ra_libera(); if (!(ra_px = px_prendi())) return;
    ra_w = W;
    for (y = 0; y < H; y++) { r = y >= TOPH && y < NAVY ? A->row(y) : 0; cpy32(ra_px + y * W, r ? r : bb + y * W, W); }
}
static struct rqd ra_scheda(int i)              // l'immagine dentro la scheda i, quando e' ferma
{ struct rqd r; r.w = W / 4; r.h = PG_H / 4; r.x = RC_X(i) + (RC_CW - r.w) / 2; r.y = RC_Y(i) + 47 + (RC_CH - 54 - r.h) / 2; return r; }
static struct rqd ra_tutto(int foto) { struct rqd r = {0, 0, W, H}; if (!foto) { r.y = TOPH; r.h = PG_H; } return r; }
static int ra_mia(void) { return ra_px && ra_w == W && scr != S_HOME && rc_n && RC[rc_ord[0]].id == rc_tile(scr); }       // la foto e' della prima scheda
static int ra_c(int a, int b) { return a + (b - a) * ra_e / 256; }
static void ra_passo(void)                      // da ra_e al posto di tutto
{
    int d = H - 60;
    if (ra_md == RA_NO || ra_md == RA_DITO) return;
    ra_dy = ra_md == RA_SU ? d - ra_c(0, d) : ra_nude ? H : ra_c(0, d);
    ra_r.x = ra_c(ra_a.x, ra_z.x); ra_r.y = ra_c(ra_a.y, ra_z.y); ra_r.w = ra_c(ra_a.w, ra_z.w); ra_r.h = ra_c(ra_a.h, ra_z.h);
}
static void ra_via(int md) { ra_md = md; ra_t = now_ms(); ra_e = 0; ra_passo(); inval_all(); }
static void ra_dito(void)                       // la pagina sotto il dito
{
    int k = imax(0, imin(H * 5 / 8, d_y - ty - 30)), s = 256 - k * 205 / H, dx = (tx - d_x) / 2;
    ra_r.w = W * s >> 8; ra_r.h = H * s >> 8; ra_r.x = (W - ra_r.w) / 2 + imax(-W / 4, imin(W / 4, dx)) * (256 - s) / 128; ra_r.y = H - k * 3 / 4 - ra_r.h;
    inval_all();
}
static void ra_segui(void)                      // il dito e' salito dalla barra in basso di un'app
{
    if (rc_on || locked || dlg_on || cc_on || scr == S_CAL || scr == S_HOME || !rc_tile(scr)) return;
    ra_foto(); if (!ra_px) return;
    rc_keep(S_HOME); if (press) inval_btn(press); press = flash = 0; rc_press = -2; toast[0] = 0; rc_on = 1; ra_md = RA_DITO; ra_i = 0; ra_dy = H; ra_dito();
}
static void ra_apri(void)                       // le schede salgono; la pagina, se c'e', va nella sua
{
    ra_i = ra_mia() ? 0 : -1; ra_cf = 1; ra_a = ra_md == RA_DITO ? ra_r : ra_tutto(1); if (ra_i == 0) ra_z = ra_scheda(0);
    ra_nude = 0; ra_via(RA_SU);
}
static void ra_torna(void)                      // si resta dove si era
{
    int dito = ra_md == RA_DITO;
    ra_i = ra_mia() ? 0 : -1; ra_cf = 1; if (ra_i == 0) { ra_a = dito ? ra_r : ra_scheda(0); ra_z = ra_tutto(1); }
    ra_nude = dito; ra_via(RA_GIU);
}
static void ra_vai(int i)                       // si riapre la scheda i
{
    int e = rc_ord[i]; ra_cf = i == 0 && ra_mia(); ra_i = ra_cf || (RC[e].w == W / 4 && RC[e].h == PG_H / 4) ? i : -1;
    ra_a = ra_scheda(i); ra_z = ra_tutto(ra_cf); ra_e = 0; ra_nude = 0; ra_via(RA_VA); if (ra_i < 0) ra_i = -2 - i;
}
static void ra_fine(void)                       // subito alla fine
{
    int md = ra_md, i = ra_i;
    if (md == RA_NO || md == RA_DITO) return;
    ra_ferma(); inval_all();
    if (md == RA_GIU) rc_via(); else if (md == RA_VA) rc_vera(i < 0 ? -2 - i : i);
}
static int ra_su(int cancel)                    // il dito si alza mentre la pagina lo segue; 1 = era cosi'
{
    if (ra_md != RA_DITO) return 0;
    rc_press = -1;
    if (cancel || d_y - ty <= 80) { ra_torna(); return 1; }
    mt_dal_dito(); ra_ferma(); ra_libera(); rc_on = 0; ra_md = RA_VA; go(S_HOME); ra_ferma(); return 1;         // RA_VA: in go() rc_keep non rifa' la foto, che e' gia' giusta
}
static void ra_tick(void)
{
    int e;
    if (!rc_on) { if (ra_md || ra_px) { ra_ferma(); ra_libera(); } return; }
    if (ra_md == RA_NO) return;
    if (ra_md == RA_DITO) { if (!tdown || ra_w != W || dlg_on) { ra_ferma(); rc_via(); } return; }
    e = now_ms() - ra_t; if (e >= RA_MS || (ra_i >= 0 && ra_cf && ra_w != W)) { ra_fine(); return; }
    e = 256 - e * 256 / RA_MS; ra_e = 256 - e * e / 256; ra_passo(); inval_all();         // svelto all'inizio, poi rallenta
}
static void ra_pagina(void)                     // la pagina in viaggio, sopra alle schede
{
    static short mx[1024 + 64]; const unsigned *s; int x, y, sw, sh, y0 = 0, t, k, r, a, b; unsigned *d; struct rqd q = ra_r;
    if (ra_md == RA_NO || ra_i < 0 || q.w < 1 || q.h < 1) return;
    if (ra_cf) {                                // tutto lo schermo; arrivando alla scheda le due barre spariscono
        t = ra_md == RA_DITO ? 0 : ra_md == RA_SU ? ra_e : ra_nude ? 0 : 256 - ra_e;
        if (!ra_px || ra_w != W) return;
        s = ra_px; sw = W; y0 = TOPH * t / 256; sh = H - (H - PG_H) * t / 256;
    } else { s = RC[rc_ord[ra_i]].px; sw = W / 4; sh = PG_H / 4; }
    for (x = 0; x < q.w && x < 1024; x++) mx[x] = x * sw / q.w;
    r = q.w >= W ? 0 : 14;
    for (y = imax(cy0 - q.y, 0); y < q.h && q.y + y < cy1; y++) {
        k = imin(y, q.h - 1 - y); a = 0; if (k < r) { int v = r - k, u = r * r - v * v; while ((r - a) * (r - a) > u && a < r) a++; }     // angoli tondi
        b = imin(q.w - a, cx1 - q.x); a = imax(a, cx0 - q.x); d = bb + (q.y + y) * W + q.x;
        {   const unsigned *l = s + (y0 + y * sh / q.h) * sw; if (q.w == sw) { if (b > a) cpy32(d + a, l + a, b - a); } else if (b > a) scala32(d + a, l, mx + a, b - a); }
    }
}
