/* sfondo.c - prepara gli sfondi di Gleam: "sfondo sfondo W H USCITA FILE.jpg" (come foto, vedi desktop/sfondo.h) scrive in USCITA l'immagine
 * ritagliata a W x H, 0x00RRGGBB, e in fondo un numero: 1 = e' chiara, e ci si scrive sopra in scuro. foto.c scurisce tutto quanto basta per le scritte
 * bianche; qui un'immagine chiara resta chiara, e se ha dei punti troppo scuri li si alza. GPL-2.0 o successiva. */
#include <fcntl.h>
#include <setjmp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <jpeglib.h>
struct err { struct jpeg_error_mgr m; jmp_buf j; };
static void basta(j_common_ptr c) { longjmp(((struct err *)c->err)->j, 1); }
static void zitto(j_common_ptr c) { (void)c; }
static int radice(uint32_t v) { uint32_t r = 0; while (r * r < v) r++; return r; }
int main(int argc, char **argv)
{
    static struct jpeg_decompress_struct c; static struct err e; static uint32_t q[256]; uint8_t *p, *r; uint32_t *d; FILE *f; int w, h, sw, sh, cw, ch, ox, oy, x, y, k, chiaro, fd; size_t i, n; uint32_t media = 0;
    if (argc != 6 || strcmp(argv[1], "sfondo")) return 2;
    w = atoi(argv[2]); h = atoi(argv[3]); if (w < 1 || h < 1 || w > 1024 || h > 1024 || !(f = fopen(argv[5], "rb"))) return 1;
    c.err = jpeg_std_error(&e.m); e.m.error_exit = basta; e.m.output_message = zitto; if (setjmp(e.j)) return 1;
    jpeg_create_decompress(&c); jpeg_stdio_src(&c, f); jpeg_read_header(&c, TRUE); if (c.image_width > 4096 || c.image_height > 4096) return 1;
    c.out_color_space = JCS_RGB; c.scale_denom = 8;
    for (c.scale_num = 1; c.scale_num < 8 && (c.image_width * c.scale_num / 8 < (unsigned)w || c.image_height * c.scale_num / 8 < (unsigned)h); c.scale_num++) ;
    jpeg_start_decompress(&c); sw = c.output_width; sh = c.output_height; if (sw < 2 || sh < 2 || !(p = malloc((size_t)sw * sh * 3)) || !(d = malloc((size_t)w * h * 4 + 4))) return 1;
    while (c.output_scanline < c.output_height) { r = p + (size_t)c.output_scanline * sw * 3; jpeg_read_scanlines(&c, &r, 1); }
    cw = sw; ch = (int64_t)sw * h / w; if (ch > sh) { ch = sh; cw = (int64_t)sh * w / h; }      /* ritaglio centrale */
    ox = (sw - cw) / 2; oy = (sh - ch) / 2; n = (size_t)w * h;
    for (y = 0; y < h; y++) {                   /* sfumata fra i quattro punti vicini, in 256esimi */
        int v = ((int64_t)(2 * y + 1) * ch * 128 / h) - 128, v0, v1; if (v < 0) v = 0; v0 = oy + (v >> 8); if (v0 > sh - 1) v0 = sh - 1; v1 = v0 + 1 < sh ? v0 + 1 : v0; v &= 255;
        for (x = 0; x < w; x++) {
            int u = ((int64_t)(2 * x + 1) * cw * 128 / w) - 128, u0, u1, t, o[3]; const uint8_t *a, *b; if (u < 0) u = 0; u0 = ox + (u >> 8); if (u0 > sw - 1) u0 = sw - 1; u1 = u0 + 1 < sw ? u0 + 1 : u0; u &= 255;
            a = p + (size_t)v0 * sw * 3; b = p + (size_t)v1 * sw * 3;
            for (t = 0; t < 3; t++) o[t] = ((a[u0*3+t] * (256 - u) + a[u1*3+t] * u) * (256 - v) + (b[u0*3+t] * (256 - u) + b[u1*3+t] * u) * v) >> 16;
            d[(size_t)y * w + x] = o[0] << 16 | o[1] << 8 | o[2]; q[(54 * o[0] * o[0] + 183 * o[1] * o[1] + 19 * o[2] * o[2]) >> 16]++;
        }
    }
    for (k = 0; k < 256; k++) media += (uint64_t)q[k] * k * 256 / n;
    chiaro = media / 256 > 110;                 /* luminosita' (lineare) media */
    /* Scritte bianche: nessun punto sopra un grigio di 118 (contrasto 4,5); scritte scure: nessuno sotto 134. Si schiacciano solo i punti che danno fastidio,
     * piu' o meno secondo quanto: il resto dell'immagine resta coi suoi colori. */
    for (k = 0; k < 256; k++) { y = radice(k * 256 + 128); q[k] = !chiaro ? (y <= 84 ? 256 : (84 + (y - 84) * 33 / 171) * 256 / y) : y >= 176 ? 256 : (255 - (137 + y * 39 / 176)) * 256 / (255 - y); }
    for (i = 0; i < n; i++) {
        uint32_t v = d[i], a = v >> 16, b = v >> 8 & 255, g = v & 255; k = q[(54 * a * a + 183 * b * b + 19 * g * g) >> 16];
        d[i] = !chiaro ? (a * k >> 8) << 16 | (b * k >> 8) << 8 | (g * k >> 8) : (255 - ((255 - a) * k >> 8)) << 16 | (255 - ((255 - b) * k >> 8)) << 8 | (255 - ((255 - g) * k >> 8));
    }
    d[n] = chiaro;
    if ((fd = open(argv[4], O_WRONLY | O_CREAT | O_TRUNC, 0600)) < 0) return 1;
    for (i = 0; i < n * 4 + 4; ) { ssize_t l = write(fd, (char *)d + i, n * 4 + 4 - i); if (l <= 0) return 1; i += l; }
    return 0;
}
