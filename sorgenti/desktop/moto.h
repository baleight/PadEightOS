// moto.h - le animazioni: un'app cresce dalla sua icona e ci torna dentro, le schermate della stessa app scorrono di lato, il centro di controllo e la
// tastiera entrano dal bordo, i riquadri e gli avvisi in dissolvenza; e gli elenchi rimbalzano in fondo. Si lavora su due immagini dello schermo: com'era (mt_a,
// una foto da 3 MB) e come sara' (bb, gia' disegnato). Il fotogramma si compone a strisce di 16 righe, che restano nella cache, e va sullo schermo solo dove
// cambia. Le app non se ne accorgono, le loro schermate sono gia' quelle nuove. Va con l'orologio e non coi
// fotogrammi (se l'iPad ne disegna pochi la durata non cambia) e un tocco conclude subito. "Riduci movimento", in Aspetto, toglie tutto (mt_poco).
// Le app recenti hanno il loro movimento, in anima.h.
enum { MT_NO, MT_APRE, MT_CHIUDE, MT_AVANTI, MT_INDIETRO, MT_SALE, MT_VELO, MT_CALA, MT_SPUNTA, MT_SU, MT_GIU };     // fermo; dall'icona; nell'icona; di lato; il blocco se ne va in su; dissolvenza; un pannello dall'alto; uno dal basso; una schermata che sale dal basso, e che scende
static const short mt_dura[] = {0, 280, 260, 240, 260, 260, 150, 220, 180, 280, 260};
struct mt_stato { int si, scr, w, bloc, cc, dlg, nt, avv, kb, dito; long av; };      // quello che, cambiando, si anima
static struct mt_stato mt_u;                    // com'era nell'ultimo disegno
static unsigned *mt_a; static unsigned mt_st[16 * 1024]; static long mt_t; static int mt_e, mt_w, mt_dietro, mt_apre, mt_va, mt_giri, mt_intero;      // mt_va: go() ha gia' preso la foto; mt_apre: il pannello entra (0: esce)
static struct rqd mt_q, mt_r;                   // l'icona da cui si parte, o in cui si torna; il pannello, o la parte che cambia
static struct rqd mt_da; static int mt_dada;    // chiudendo col dito: da dove si parte, invece che da tutto lo schermo
static void draw(void); static void mt_dal_dito(void);
static int mt_si(void)
{
#ifdef UI_TEST                                  // le prove guardano lo schermo subito dopo un tocco: si anima solo se lo chiedono. MOTO=3: tre volte piu' lento
    static int v = -1; if (v < 0) v = getenv("MOTO") ? imax(1, atoi(getenv("MOTO"))) : 0; if (!v) return 0; mt_giri = v;
#else
    mt_giri = 1;
#endif
    return !mt_poco && !asleep;
}
static void mt_componi(unsigned *o, int y0, int y1);
static int mt_foto(void)                       // in mt_a lo schermo com'era; le righe che l'app ha scritto da sola si chiedono a lei
{
    int y, z = !mt_u.cc && !mt_u.dlg && !mt_u.nt && !mt_u.bloc && !mt_u.avv && !mt_u.av && !mt_u.dito ? NAVY - mt_u.kb : 0; const unsigned *r;
    if (!mt_a && !(mt_a = px_prendi())) return 0;
    for (y = 0; y < H; y++) { r = y >= TOPH && y < z ? A->row(y) : 0; cpy32(mt_a + y * W, r ? r : bb + y * W, W); }
    return 1;
}
static void mt_libera(void) { px_lascia(mt_a); mt_a = 0; mt_ferma = mt_va = mt_dada = 0; mt_md = MT_NO; }
static void mt_fine(void) { if (mt_md) { mt_libera(); inval_all(); } else if (mt_va) mt_libera(); }        // subito alla fine
static struct rqd mt_icona(int id)              // dove sta l'icona di quell'app nella Home; se non si vede, il centro
{
    struct rqd q = {W / 2 - 46, H / 2 - 46, 92, 92}; struct btn *b = id ? btn(id) : 0;
    if (b && b->st == ST_TILE && b->x >= 0 && b->x + b->w <= W) { q.x = b->x + (b->w - 92) / 2; q.y = b->y + (b->h - 124) / 2; }
    return q;
}
static void mt_prima(int s)                     // da go(): si sta per passare alla schermata s
{
    struct btn *b;
    if (mt_va || rc_on || locked || nt_on || s == scr || s == S_CAL || scr == S_CAL || !mt_si()) return;
    if (mt_md) { unsigned *a = px_prendi(); if (a) mt_componi(a, 0, H); mt_libera(); if (!a) return; mt_a = a; }       // si parte da dov'era arrivato il movimento di prima
    else if (!mt_foto()) return;
    mt_va = 1; mt_w = W; mt_dietro = mt_indietro || rt_on; mt_dada = 0;
    if (scr == S_HOME) { b = btn(flash); mt_q = mt_icona(b && b->st == ST_TILE ? flash : rc_tile(s)); }
}
static void mt_dal_dito(void)                   // da ra_su(): la foto c'e' gia'
{ if (!ra_px || ra_w != W || !mt_si()) return; mt_libera(); mt_a = ra_px; ra_px = 0; mt_va = mt_dada = mt_dietro = 1; mt_w = W; mt_da = ra_r; }
static int mt_tipo(const struct mt_stato *c)    // che cosa e' cambiato, e come si muove
{
    const struct mt_stato *u = &mt_u; struct rqd tutto = {0, 0, W, H}; int t;
    mt_r = tutto; mt_intero = 1;
    if (!u->si || u->w != c->w || (u->dito && !mt_dada) || c->dito) return MT_NO;
    if (u->bloc != c->bloc) return u->bloc ? MT_SALE : MT_NO;
    if (c->bloc) return MT_NO;
    if (u->scr != c->scr) {
        if (!mt_va) return MT_NO;
        if (u->scr == S_FIND || c->scr == S_FIND) return MT_VELO;
        if (c->scr == S_HOME) { mt_q = mt_icona(rc_tile(u->scr)); return MT_CHIUDE; }
        if (u->scr != S_HOME && A->flags & APP_SALE && A->scr[1]) { if (c->scr == A->scr[1] && u->scr == A->scr[0]) return MT_SU; if (c->scr == A->scr[0] && u->scr == A->scr[1]) return MT_GIU; }
        return u->scr == S_HOME ? MT_APRE : mt_dietro ? MT_INDIETRO : MT_AVANTI;
    }
    if (u->nt != c->nt || u->dlg != c->dlg) return MT_VELO;
    if (u->cc != c->cc) { struct rqd q = {CCX, CCY, CCW, CCH}; mt_r = q; mt_apre = c->cc; return MT_CALA; }
    if (c->cc || c->dlg || c->nt) return MT_NO;
    mt_intero = 0;
    if (!u->avv != !c->avv) { struct rqd q = {AVV_X, AVV_Y, AVV_W, AVV_H}; mt_r = q; mt_apre = !!c->avv; return MT_CALA; }
    if (!u->kb != !c->kb) { t = c->kb ? c->kb : u->kb; mt_r.y = NAVY - t; mt_r.h = t; mt_apre = !!c->kb; mt_intero = 1; return MT_SPUNTA; }
    if (!u->av != !c->av) { struct rqd q = {0, H - 188, W, 120}; mt_r = q; return MT_VELO; }
    return MT_NO;
}
static void mt_adesso(struct mt_stato *c)
{
    memset(c, 0, sizeof *c); c->si = 1; c->scr = scr; c->w = W; c->bloc = locked; c->cc = cc_on && !dlg_on; c->dlg = dlg_on; c->nt = nt_on; c->avv = avv_vis; c->dito = rc_on || ra_md;
    c->kb = !locked && !nt_on && kb_on() ? NAVY - KBY : 0; c->av = toast[0] ? 1 : 0;
}
static int mt_c(int a, int b) { return a + (b - a) * mt_e / 256; }
static struct { struct rqd q; int r, al, k, sw, sh; const unsigned *s, *f; } mt_p; static short mt_mx[1024 + 64];       // la pagina in viaggio: dove, gli angoli, quanto si vede; s la pagina, f quello che c'e' dietro
static int mt_tondo(int v, int r) { int a = 0, u; if (v >= r) return 0; v = r - v; u = r * r - v * v; while ((r - a) * (r - a) > u && a < r) a++; return a; }       // quanto manca all'angolo, v righe dentro
static void mt_prepara(void)                    // la pagina, al punto mt_e
{
    struct rqd q, t = {0, 0, W, H}, z = mt_md == MT_APRE ? mt_q : mt_dada ? mt_da : t, u = mt_md == MT_APRE ? t : mt_q; int x, k, sw, v = mt_md == MT_APRE ? mt_e : 256 - mt_e;      // v: quanto e' aperta
    q.x = mt_c(z.x, u.x); q.y = mt_c(z.y, u.y); q.w = imax(8, mt_c(z.w, u.w)); q.h = imax(8, mt_c(z.h, u.h)); k = imax(q.w * 4096 / W, q.h * 4096 / H);
    mt_p.q = q; mt_p.r = imin(26, (256 - v) * 26 / 128); mt_p.al = imin(256, v * 4); mt_p.sw = sw = imin(W, q.w * 4096 / imax(1, k)); mt_p.sh = imin(H, q.h * 4096 / imax(1, k));
    mt_p.s = mt_md == MT_APRE ? bb : mt_a; mt_p.f = mt_md == MT_APRE ? mt_a : bb; for (x = 0; x < q.w && x < 1024; x++) mt_mx[x] = (W - sw) / 2 + x * sw / q.w;
}
static void mt_pagina(unsigned *d, int y)       // la riga y con la pagina, con gli angoli tondi e trasparente quanto dice al (0..256)
{
    struct rqd q = mt_p.q; const unsigned *l = mt_p.f + y * W; int x, a, b;
    if (y < q.y || y >= q.y + q.h || mt_p.al < 1) { cpy32(d, l, W); return; }
    a = mt_tondo(imin(y - q.y, q.y + q.h - 1 - y), mt_p.r); b = imin(q.x + q.w - a, W); a = imax(q.x + a, 0); if (b < a) b = a;
    if (mt_p.al < 256) cpy32(d, l, W); else { if (a > 0) cpy32(d, l, a); if (b < W) cpy32(d + b, l + b, W - b); }
    l = mt_p.s + ((H - mt_p.sh) / 2 + (y - q.y) * mt_p.sh / q.h) * W;
    if (mt_p.al < 256) for (x = a; x < b; x++) d[x] = mix(d[x], l[mt_mx[x - q.x]], mt_p.al); else if (q.w == W && mt_p.sw == W) cpy32(d + a, l + a - q.x, b - a); else scala32(d + a, l, mt_mx + a - q.x, b - a);
}
static void mt_lato(unsigned *d, int y, const unsigned *so, const unsigned *su, int x)     // la schermata su, che sta a destra da x in poi, copre quella sotto, che si scosta di un terzo
{
    int i; if (x > 0) cpy32(d, so + y * W + (W - x) / 3, x);
    for (i = imax(0, x - 8); i < x; i++) d[i] = mix(d[i], 0, (8 - (x - i)) * 7);          // un filo d'ombra
    if (x < W) cpy32(d + x, su + y * W, W - x);
}
static void mt_pannello(unsigned *d, int y, int alto)      // il pannello mt_r entra o esce; sotto, la schermata senza
{
    const unsigned *g = mt_apre ? mt_a : bb, *p = mt_apre ? bb : mt_a; int e = mt_apre ? mt_e : 256 - mt_e, off = (256 - e) * (alto && mt_intero ? mt_r.y + mt_r.h : mt_r.h) / 256, s = alto ? y + off : y - off, sc = alto && mt_intero ? 80 * e / 256 : 0, a;
    cpy32(d, (!alto && (y < mt_r.y || y >= NAVY) ? bb : g) + y * W, W); if (sc) mix32(d, 0, sc, W);
    if (s >= mt_r.y && s < mt_r.y + mt_r.h) { a = mt_tondo(imin(s - mt_r.y, mt_r.y + mt_r.h - 1 - s), alto ? 28 : 0); cpy32(d + mt_r.x + a, p + s * W + mt_r.x + a, mt_r.w - 2 * a); }     // gli angoli del pannello sono tondi
}
static void mt_componi(unsigned *o, int y0, int y1)        // le righe da y0 a y1 del fotogramma, a che punto dice mt_e; o: dove, dalla riga y0
{
    int y, k, v; for (y = y0; y < y1; y++, o += W) switch (mt_md) {
    case MT_APRE: case MT_CHIUDE: mt_pagina(o, y); break;
    case MT_AVANTI: case MT_INDIETRO:
        if (y < TOPH || y >= NAVY) cpy32(o, bb + y * W, W); else if (mt_md == MT_AVANTI) mt_lato(o, y, mt_a, bb, W - W * mt_e / 256); else mt_lato(o, y, bb, mt_a, W * mt_e / 256); break;
    case MT_SALE: k = H * mt_e / 256; cpy32(o, y < H - k ? mt_a + (y + k) * W : bb + y * W, W); break;
    case MT_SU: case MT_GIU: {                  // da TOPH a NAVY; la schermata sotto resta ferma, un po' piu' scura
        const unsigned *su = mt_md == MT_SU ? bb : mt_a, *so = mt_md == MT_SU ? mt_a : bb; v = mt_md == MT_SU ? mt_e : 256 - mt_e; k = TOPH + (NAVY - TOPH) * (256 - v) / 256;
        if (y < TOPH || y >= NAVY) cpy32(o, bb + y * W, W); else if (y >= k) cpy32(o, su + (TOPH + y - k) * W, W); else { cpy32(o, so + y * W, W); mix32(o, 0, imax(1, 70 * v / 256), W); } break; }
    case MT_VELO: if (!mt_intero) cpy32(o, bb + y * W, W); if (y >= mt_r.y && y < mt_r.y + mt_r.h) velo32(o + mt_r.x, mt_a + y * W + mt_r.x, bb + y * W + mt_r.x, mt_e, mt_r.w); break;
    case MT_CALA: mt_pannello(o, y, 1); break;
    case MT_SPUNTA: mt_pannello(o, y, 0); break;
    }
}
static void mt_quadro(int primo)                // un fotogramma, a che punto dice mt_e; dopo il primo, solo la parte che cambia
{
    int y, n, x0 = 0, x1 = W, y0 = 0, y1 = H; struct rqd v = mt_p.q, q;
    if (mt_md == MT_APRE || mt_md == MT_CHIUDE) {
        mt_prepara(); q = mt_p.q; if (!primo) { x0 = imax(0, imin(v.x, q.x)); y0 = imax(0, imin(v.y, q.y)); x1 = imin(W, imax(v.x + v.w, q.x + q.w)); y1 = imin(H, imax(v.y + v.h, q.y + q.h)); }
    } else if (!mt_intero) { x0 = mt_r.x; y0 = mt_r.y; x1 = x0 + mt_r.w; y1 = y0 + mt_r.h; }
    else if (!primo && (mt_md == MT_AVANTI || mt_md == MT_INDIETRO || mt_md == MT_SU || mt_md == MT_GIU)) { y0 = TOPH; y1 = NAVY; }
    else if (!primo && mt_md == MT_SPUNTA) { y0 = mt_r.y; y1 = NAVY; }
    mt_ferma = 0;
    for (y = y0 & ~3; y < y1; y += n) { n = imin(16, ((y1 + 3) & ~3) - y); mt_componi(mt_st, y, y + n); blit(mt_st - y * W, x0, y, x1, y + n, orient); }
    mt_ferma = 1;
}
static int mt_passo(void)                       // da render(): 1 = lo schermo e' in viaggio
{
    int t, d; struct mt_stato c; if (!mt_md) return 0;
    mt_adesso(&c); d = mt_dura[mt_md] * mt_giri; t = now_ms() - mt_t;
    if (mt_w != W || !mt_si() || memcmp(&c, &mt_u, sizeof c) || (t >= d && A->row((TOPH + NAVY) / 2))) { mt_fine(); return 0; }       // e' cambiato qualcos'altro, o l'app intanto ha scritto le sue righe
    if (t >= d) { mt_libera(); blit(bb, 0, 0, W, H, orient); return 0; }       // finito: la schermata e' gia' disegnata. Quello che e' cambiato intanto sta in dr
    t = 256 - t * 256 / d; mt_e = 256 - (t * t / 256 * t / 256); mt_quadro(0); return 1;     // svelto all'inizio, poi rallenta
}
static int mt_parte(void)                       // da render(), coi bottoni gia' a posto: comincia un movimento? 1 = si', e il primo fotogramma c'e'
{
    struct mt_stato c; int k = MT_NO, va = mt_va;
    mt_adesso(&c); if (mt_si()) k = mt_tipo(&c);
    mt_u = c; if (!k || (mt_va && mt_w != W)) { mt_libera(); return 0; }
    if (!va && !mt_foto()) { mt_libera(); return 0; }
    mt_w = W; cx0 = cy0 = 0; cx1 = W; cy1 = H; ndr = 0; draw();
    if (!mt_intero) {                           // il resto cambia subito
        blit(bb, 0, 0, W, mt_r.y, orient); blit(bb, 0, mt_r.y + mt_r.h, W, H, orient);
        if (mt_r.x) { blit(bb, 0, mt_r.y, mt_r.x, mt_r.y + mt_r.h, orient); blit(bb, mt_r.x + mt_r.w, mt_r.y, W, mt_r.y + mt_r.h, orient); }
    }
    mt_md = k; mt_va = 0; mt_t = now_ms(); mt_e = 0; mt_quadro(1); return 1;
}

// ------------------------------------------------------------ gli elenchi: rimbalzo in fondo, e barretta che svanisce
// pos non esce mai da 0..max: le app ci scelgono le righe. Oltre il bordo si sposta soltanto il disegno, di el_y pixel (> 0: in giu').
static int el_y, el_y0, el_k; static long el_t, el_mossa; static struct scroll *el_s;       // el_k: 1 torna a posto; 2 urto a fine corsa
static void el_segna(void) { el_mossa = t_ms; }
static int bar_a(void) { int t; if (!mt_si()) return 256; t = t_ms - el_mossa; return tdown && d_sc ? 256 : t < 900 ? 256 : t < 1200 ? 256 - (t - 900) * 256 / 300 : 0; }
static void el_inval(void) { if (el_s) inval(el_s->x, el_s->y, el_s->w, el_s->h); }
static void el_dito(struct scroll *s, int fuori)        // il dito tira oltre il bordo, di fuori pixel: sempre piu' duro
{ int a = iabs(fuori), y = !mt_si() ? 0 : a * 55 * (s->h / 2) / (100 * (s->h / 2) + 55 * a); el_s = s; el_k = 0; if (fuori < 0) y = -y; if (y != el_y) { el_y = y; el_inval(); } }
static void el_lascia(void) { if (el_y) { el_k = 1; el_y0 = el_y; el_t = now_ms(); } }
static void el_urto(struct scroll *s, int v) { int a = imin(70, iabs(v) / 25); if (!mt_si() || a < 4) return; el_s = s; el_k = 2; el_y0 = v < 0 ? -a : a; el_t = now_ms(); el_segna(); }
static void el_fermo(void) { if (el_y) { el_inval(); el_y = 0; } el_k = 0; }
static void el_tick(void)
{
    static int era; int t, u, a = bar_a(), y; struct scroll *s = scroller();
    if (el_s && (el_s != s || !mt_si())) { el_fermo(); el_s = 0; }
    if (s && s->max && a != era) inval(s->x + s->w - 8, s->y, 8, s->h);
    era = a; if (!el_k || !el_s) return;
    t = now_ms() - el_t; u = (el_k == 1 ? 300 : 420) * mt_giri; if (t >= u) { el_fermo(); return; }
    t = t * 256 / u; u = 256 - t; y = el_k == 1 ? el_y0 * (u * u / 256 * u / 256) / 256 : el_y0 * (t * (u * u / 256) / 256) / 38; if (y != el_y) { el_y = y; el_inval(); }
}
static void el_sposta(void)                     // da render(), dopo draw(): il pezzo dell'elenco appena disegnato si sposta; dove si scopre, si allunga la riga del bordo
{
    int x0, x1, y, y0, y1; if (!el_y || !el_s || dlg_on || cc_on || locked || nt_on) return;
    x0 = imax(cx0, el_s->x); x1 = imin(cx1, el_s->x + el_s->w); y0 = el_s->y; y1 = el_s->y + el_s->h; if (kb_on()) y1 = imin(y1, KBY); if (cy0 > y0 || cy1 < y1 || x0 >= x1) return;
    if (el_y > 0) for (y = y1 - 1; y > y0; y--) cpy32(bb + y * W + x0, bb + imax(y0, y - el_y) * W + x0, x1 - x0);
    else for (y = y0; y < y1 - 1; y++) cpy32(bb + y * W + x0, bb + imin(y1 - 1, y - el_y) * W + x0, x1 - x0);
}
