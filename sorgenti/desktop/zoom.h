// zoom.h - ingrandire un'immagine con due dita (Foto, pagine dei PDF). Si parte da quella gia' sullo schermo; intanto il
// lettore (../foto/foto.c, comando H) ne prepara una grande in un file a parte, che qui si ricampiona nel riquadro.
#define ZM_PX 6000000                           // pixel dell'immagine grande, come in foto.c
#define ZM_MAX 1024                             // 4x (256 = intera)
static struct {
    int z, vx, vy, bx, by, bw, bh;              // ingrandimento; angolo nella pagina; l'immagine intera nella pagina
    const unsigned *s; int stride, sw, sh;      // da dove si campiona
    int hi, hw, hh, seq, fine;                  // immagine grande arrivata; numero della richiesta; passata accurata
    int d0, mx, my, z0, x0, y0;                 // inizio del gesto
    char path[400], file[64];
} zm = {.z = 256};
static unsigned *zm_px;
static int zm_fing, zm_pan;                     // due dita: 1 in corso, 2 finite (si ignora il resto); un dito che sposta: 1 fermo, 2 mosso

static void zm_redraw(void) { inval(0, TOPH, W, PG_H); }
static void zm_reset(void) { zm.z = 256; zm.hi = 0; zm.path[0] = 0; zm.seq++; zm_pan = 0; }        // immagine cambiata
static void zm_free(void)                       // il lettore si chiude
{
    if (zm_px) { my_syscall2(__NR_munmap, zm_px, ZM_PX * 4); zm_px = 0; unlink(zm.file); }
    zm_reset();
}
// Prima di un gesto: src e' l'immagine a schermo (righe di stride pixel), x y w h dove sta nella pagina.
static void zm_begin(const unsigned *src, int stride, int x, int y, int w, int h, const char *path, const char *file, int to)
{
    char c[480]; int fd; long p;
    if (zm.z > 256) return;                     // gia' ingrandita: si continua
    zm.bx = zm.vx = x; zm.by = zm.vy = y; zm.bw = w; zm.bh = h; zm.fine = 0;
    if (zm.hi && !strcmp(zm.path, path)) { zm.s = zm_px; zm.stride = zm.sw = zm.hw; zm.sh = zm.hh; return; }
    zm.s = src + (long)y * stride + x; zm.stride = stride; zm.sw = w; zm.sh = h;
    if (!strcmp(zm.path, path)) return;         // gia' chiesta
    strlcpy(zm.path, path, sizeof zm.path); zm.hi = 0; zm.seq++;
    if (!zm_px && (fd = open(file, O_RDWR | O_CREAT | O_CLOEXEC, 0600)) >= 0) {
        my_syscall3(__NR_fchown32, fd, GB_LETTURA->uid, GB_LETTURA->uid);       // il lettore non e' root (gabbia.h)
        if (!my_syscall2(__NR_ftruncate, fd, ZM_PX * 4)) { p = my_syscall6(__NR_mmap2, 0, ZM_PX * 4, PROT_READ, MAP_SHARED, fd, 0); if ((unsigned long)p < (unsigned long)-4095) zm_px = (unsigned *)p; }
        close(fd); strlcpy(zm.file, file, sizeof zm.file);
    }
    if (zm_px) write(to, c, snprintf(c, sizeof c, "H %d %s\n", zm.seq, path));
}
static void zm_big(int seq, int w, int h)       // il lettore ha finito quella grande
{
    if (seq != zm.seq || !zm_px || w < 1 || h < 1 || w > ZM_PX / h) return;
    zm.hi = 1; zm.hw = zm.stride = zm.sw = w; zm.hh = zm.sh = h; zm.s = zm_px;
    if (zm.z > 256) zm_redraw();
}
static void zm_clamp(void)                      // dentro la pagina; intera: al suo posto
{
    int zw = zm.bw * zm.z >> 8, zh = zm.bh * zm.z >> 8;
    if (zm.z <= 256) { zm.z = 256; zm.vx = zm.bx; zm.vy = zm.by; return; }
    zm.vx = imax(imin(0, W - zw), imin(zm.vx, imax(0, W - zw)));
    zm.vy = imax(imin(0, PG_H - zh), imin(zm.vy, imax(0, PG_H - zh)));
}
static void zm_pinch(int x1, int y1, int x2, int y2, int first)
{
    int d = imax(24, isqrt((x2 - x1) * (x2 - x1) + (y2 - y1) * (y2 - y1))), mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - TOPH, z = zm.z, x = zm.vx, y = zm.vy;
    if (first) { zm.d0 = d; zm.mx = mx; zm.my = my; zm.z0 = zm.z; zm.x0 = zm.vx; zm.y0 = zm.vy; zm.fine = 0; return; }
    zm.z = imax(256, imin(ZM_MAX, zm.z0 * d / zm.d0));
    zm.vx = mx - (zm.mx - zm.x0) * zm.z / zm.z0; zm.vy = my - (zm.my - zm.y0) * zm.z / zm.z0;
    zm_clamp(); if (z != zm.z || x != zm.vx || y != zm.vy) zm_redraw();
}
static void zm_done(void) { if (zm.z < 270) zm.z = 256; zm_clamp(); zm.fine = 1; zm_redraw(); }
static void zm_grab(int x, int y) { zm.mx = x; zm.my = y; zm.x0 = zm.vx; zm.y0 = zm.vy; zm_pan = 1; }
static void zm_drag(int x, int y)
{
    int vx = zm.vx, vy = zm.vy;
    if (zm_pan == 1 && iabs(x - zm.mx) < 10 && iabs(y - zm.my) < 10) return;        // ancora un tocco
    zm_pan = 2; zm.fine = 0; zm.vx = zm.x0 + x - zm.mx; zm.vy = zm.y0 + y - zm.my; zm_clamp();
    if (vx != zm.vx || vy != zm.vy) zm_redraw();
}
static void zm_toggle(int x, int y)             // doppio tocco: 2,5x intorno al punto, o di nuovo intera
{
    int z = zm.z > 256 ? 256 : 640; y -= TOPH;
    zm.vx = x - (x - zm.vx) * z / zm.z; zm.vy = y - (y - zm.vy) * z / zm.z; zm.z = z; zm.fine = 1; zm_clamp(); zm_redraw();
}
static void zm_draw(unsigned bg, unsigned inv)  // nel riquadro da ridisegnare; mentre si muove un punto solo, poi quattro
{
    int zw = zm.bw * zm.z >> 8, zh = zm.bh * zm.z >> 8, stx = (zm.sw << 16) / zw, sty = (zm.sh << 16) / zh, x, y;
    int x0 = imax(cx0, zm.vx), x1 = imin(cx1, zm.vx + zw);
    for (y = imax(cy0, TOPH); y < imin(cy1, NAVY); y++) {
        unsigned *d = bb + y * W; int iy = y - TOPH - zm.vy; const unsigned *s, *t; unsigned u;
        if (iy < 0 || iy >= zh || x1 <= x0) { for (x = cx0; x < cx1; x++) d[x] = bg; continue; }
        for (x = cx0; x < x0; x++) d[x] = bg;
        for (x = x1; x < cx1; x++) d[x] = bg;
        s = zm.s + (long)((unsigned)(iy * sty) >> 16) * zm.stride; u = (x0 - zm.vx) * stx;
        if (!zm.fine) { for (x = x0; x < x1; x++, u += stx) d[x] = (s[u >> 16] & 0xffffff) ^ inv; continue; }
        t = zm.s + (long)((unsigned)(iy * sty + sty / 2) >> 16) * zm.stride;
        for (x = x0; x < x1; x++, u += stx) {
            unsigned a = s[u >> 16], b = s[(u + stx / 2) >> 16], c = t[u >> 16], e = t[(u + stx / 2) >> 16];
            d[x] = (((a >> 2 & 0x3f3f3f) + (b >> 2 & 0x3f3f3f) + (c >> 2 & 0x3f3f3f) + (e >> 2 & 0x3f3f3f)) ^ inv) & 0xffffff;
        }
    }
}
