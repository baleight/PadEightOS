// neon.h - i cinque cicli che costano di piu' (copiare, copiare al contrario, riempire, velare, girare di 90 gradi) con le
// istruzioni NEON del Cortex-A8. Un elenco che scorre passa da 57 a meno di 15 ms a fotogramma (misure in README.md).
// Il programma e' compilato senza virgola mobile: il compilatore non usa mai i registri d0-d31, qui si possono toccare.
// Sul PC (prove) ci sono le stesse funzioni in C, con risultati identici pixel per pixel.
static unsigned mix(unsigned d, unsigned c, unsigned a)     // a: 0..256; per canale (d * (256 - a) + c * a) / 256
{
    unsigned rb = d & 0xff00ff, g = d & 0xff00;
    rb = ((rb << 8) + ((c & 0xff00ff) - rb) * a) >> 8; g = ((g << 8) + ((c & 0xff00) - g) * a) >> 8;
    return (rb & 0xff00ff) | (g & 0xff00);
}
static void cpy32(unsigned *d, const unsigned *s, int n)
{
#ifdef __arm__
    if (n >= 24) {
        while ((unsigned long)d & 31) { *d++ = *s++; n--; }
        n -= 16;
        asm volatile(".fpu neon\n1: pld [%1, #320]\n vld1.32 {d0-d3}, [%1]!\n vld1.32 {d4-d7}, [%1]!\n subs %2, %2, #16\n"
                     " vst1.32 {d0-d3}, [%0, :256]!\n vst1.32 {d4-d7}, [%0, :256]!\n bge 1b\n" : "+r"(d), "+r"(s), "+r"(n) : : "cc", "memory");
        n += 16;
    }
#endif
    while (n-- > 0) *d++ = *s++;
}
static void rev32(unsigned *d, const unsigned *s, int n)       // d[-i] = s[i]: riga specchiata, per lo schermo capovolto
{
#ifdef __arm__
    if (n >= 8) {
        int st = -16; d -= 3; n -= 4;
        asm volatile(".fpu neon\n1: pld [%1, #256]\n vld1.32 {d0-d1}, [%1]!\n vrev64.32 q0, q0\n vswp d0, d1\n subs %2, %2, #4\n"
                     " vst1.32 {d0-d1}, [%0], %3\n bge 1b\n" : "+r"(d), "+r"(s), "+r"(n) : "r"(st) : "cc", "memory");
        n += 4; d += 3;
    }
#endif
    while (n-- > 0) *d-- = *s++;
}
static void set32(unsigned *d, unsigned c, int n)
{
#ifdef __arm__
    if (n >= 24) {
        while ((unsigned long)d & 31) { *d++ = c; n--; }
        n -= 16;
        asm volatile(".fpu neon\n vdup.32 q0, %2\n vmov q1, q0\n1: subs %1, %1, #16\n"
                     " vst1.32 {d0-d3}, [%0, :256]!\n vst1.32 {d0-d3}, [%0, :256]!\n bge 1b\n" : "+r"(d), "+r"(n) : "r"(c) : "cc", "memory");
        n += 16;
    }
#endif
    while (n-- > 0) *d++ = c;
}
static void mix32(unsigned *d, unsigned c, int a, int n)       // vela n pixel col colore c; a: 1..255
{
#ifdef __arm__
    if (n >= 8) {
        n -= 8;
        asm volatile(".fpu neon\n vdup.32 d30, %2\n vdup.8 d31, %3\n vdup.8 d29, %4\n vmull.u8 q12, d30, d31\n"      // q12 = c * a
                     "1: pld [%0, #256]\n vld1.32 {d0-d3}, [%0]\n subs %1, %1, #8\n"
                     " vmull.u8 q8, d0, d29\n vmull.u8 q9, d1, d29\n vmull.u8 q10, d2, d29\n vmull.u8 q11, d3, d29\n"
                     " vadd.i16 q8, q8, q12\n vadd.i16 q9, q9, q12\n vadd.i16 q10, q10, q12\n vadd.i16 q11, q11, q12\n"
                     " vshrn.i16 d0, q8, #8\n vshrn.i16 d1, q9, #8\n vshrn.i16 d2, q10, #8\n vshrn.i16 d3, q11, #8\n"
                     " vst1.32 {d0-d3}, [%0]!\n bge 1b\n" : "+r"(d), "+r"(n) : "r"(c & 0xffffff), "r"(a), "r"(256 - a) : "cc", "memory");
        n += 8;
    }
#endif
    for (; n > 0; n--, d++) *d = mix(*d, c, a);
}
static void velo32(unsigned *d, const unsigned *s, const unsigned *t, int a, int n)       // da s a t: a = 0 e' s, 256 e' t
{
    if (a <= 0 || a >= 256) { cpy32(d, a <= 0 ? s : t, n); return; }
#ifdef __arm__
    if (n >= 8) {
        n -= 8;
        asm volatile(".fpu neon\n vdup.8 d30, %4\n vdup.8 d31, %5\n1: pld [%1, #256]\n pld [%2, #256]\n vld1.32 {d0-d3}, [%1]!\n vld1.32 {d4-d7}, [%2]!\n subs %3, %3, #8\n"
                     " vmull.u8 q8, d0, d31\n vmull.u8 q9, d1, d31\n vmull.u8 q10, d2, d31\n vmull.u8 q11, d3, d31\n"
                     " vmlal.u8 q8, d4, d30\n vmlal.u8 q9, d5, d30\n vmlal.u8 q10, d6, d30\n vmlal.u8 q11, d7, d30\n"
                     " vshrn.i16 d0, q8, #8\n vshrn.i16 d1, q9, #8\n vshrn.i16 d2, q10, #8\n vshrn.i16 d3, q11, #8\n"
                     " vst1.32 {d0-d3}, [%0]!\n bge 1b\n" : "+r"(d), "+r"(s), "+r"(t), "+r"(n) : "r"(a), "r"(256 - a) : "cc", "memory");
        n += 8;
    }
#endif
    for (; n > 0; n--) *d++ = mix(*s++, *t++, a);
}
static void testo32(unsigned *d, const unsigned char *s, unsigned c, int n)        // una riga di un carattere: s la copertura, 0..255; dove c'e', mix(d, c, s + 1)
{
#ifdef __arm__
    if (n >= 8) {
        n -= 8;
        asm volatile(".fpu neon\n vdup.8 d4, %3\n vdup.8 d5, %4\n vdup.8 d6, %5\n vmov.i8 d19, #0\n1: vld1.8 {d20}, [%1]!\n vld4.8 {d0-d3}, [%0]\n subs %2, %2, #8\n vmvn d21, d20\n vtst.8 d22, d20, d20\n"
                     " vmull.u8 q12, d0, d21\n vmull.u8 q13, d1, d21\n vmull.u8 q14, d2, d21\n vmlal.u8 q12, d4, d20\n vmlal.u8 q13, d5, d20\n vmlal.u8 q14, d6, d20\n"
                     " vbit d0, d4, d22\n vbit d1, d5, d22\n vbit d2, d6, d22\n vaddw.u8 q12, q12, d0\n vaddw.u8 q13, q13, d1\n vaddw.u8 q14, q14, d2\n"
                     " vshrn.i16 d16, q12, #8\n vshrn.i16 d17, q13, #8\n vshrn.i16 d18, q14, #8\n vst4.8 {d16-d19}, [%0]!\n bge 1b\n"
                     : "+r"(d), "+r"(s), "+r"(n) : "r"(c), "r"(c >> 8), "r"(c >> 16) : "cc", "memory");
        n += 8;
    }
#endif
    for (; n > 0; n--, d++, s++) if (*s) *d = *s == 255 ? c : mix(*d, c, *s + 1);
}
static void scala32(unsigned *d, const unsigned *l, const short *m, int n)       // d[i] = l[m[i]]: una riga rimpicciolita. m ha 64 posti in piu' in fondo, letti per chiamare in anticipo la memoria
{
#ifdef __arm__
    if (n >= 8) {
        n -= 8;
        asm volatile("1: ldrsh r8, [%2, #96]\n ldrsh r4, [%2], #2\n ldrsh r5, [%2], #2\n ldrsh r6, [%2], #2\n ldrsh r7, [%2], #2\n pld [%1, r8, lsl #2]\n"
                     " ldr r4, [%1, r4, lsl #2]\n ldr r5, [%1, r5, lsl #2]\n ldr r6, [%1, r6, lsl #2]\n ldr r7, [%1, r7, lsl #2]\n stmia %0!, {r4-r7}\n"
                     " ldrsh r4, [%2], #2\n ldrsh r5, [%2], #2\n ldrsh r6, [%2], #2\n ldrsh r7, [%2], #2\n subs %3, %3, #8\n"
                     " ldr r4, [%1, r4, lsl #2]\n ldr r5, [%1, r5, lsl #2]\n ldr r6, [%1, r6, lsl #2]\n ldr r7, [%1, r7, lsl #2]\n stmia %0!, {r4-r7}\n bge 1b\n"
                     : "+r"(d), "+r"(l), "+r"(m), "+r"(n) : : "r4", "r5", "r6", "r7", "r8", "cc", "memory");
        n += 8;
    }
#endif
    while (n-- > 0) *d++ = l[*m++];
}
static void sopra32(unsigned *d, const unsigned *s, int n)     // s, ARGB con l'alfa gia' moltiplicata, sopra a d
{
#ifdef __arm__
    if (n >= 8) {
        n -= 8;
        asm volatile(".fpu neon\n vmov.i8 d7, #0\n1: pld [%1, #256]\n pld [%0, #256]\n vld4.8 {d16-d19}, [%1]!\n vld4.8 {d0-d3}, [%0]\n vmvn d20, d19\n vshr.u8 d21, d20, #7\n subs %2, %2, #8\n"
                     " vmull.u8 q12, d0, d20\n vmull.u8 q13, d1, d20\n vmull.u8 q14, d2, d20\n vmlal.u8 q12, d0, d21\n vmlal.u8 q13, d1, d21\n vmlal.u8 q14, d2, d21\n"
                     " vshrn.i16 d4, q12, #8\n vshrn.i16 d5, q13, #8\n vshrn.i16 d6, q14, #8\n vadd.i8 d4, d4, d16\n vadd.i8 d5, d5, d17\n vadd.i8 d6, d6, d18\n"
                     " vst4.8 {d4-d7}, [%0]!\n bge 1b\n" : "+r"(d), "+r"(s), "+r"(n) : : "cc", "memory");
        n += 8;
    }
#endif
    for (; n > 0; n--, d++, s++) {
        unsigned a = 255 - (*s >> 24), c = *d; if (a == 255) continue;
        a += a >> 7; *d = ((*s & 0xffffff) + (((c & 0x00ff00ff) * a >> 8 & 0x00ff00ff) | ((c & 0xff00) * a >> 8 & 0xff00))) & 0xffffff;
    }
}
// Luce calda: d = s con meno blu (55%) e un po' meno verde (80%). Si fa solo scrivendo sullo schermo vero: tutto il resto non lo sa.
static int warm, warm_md; static unsigned warm_b[16 * 1024];     // warm_md, la scelta: 0 no, 1 dalle 20 alle 7, 2 sempre
static void warm32(unsigned *d, const unsigned *s, int n)
{
#ifdef __arm__
    if (n >= 8) {
        n -= 8;
        asm volatile(".fpu neon\n vmov.i8 d30, #141\n vmov.i8 d31, #205\n1: pld [%1, #256]\n vld4.8 {d0-d3}, [%1]!\n subs %2, %2, #8\n"
                     " vmull.u8 q8, d0, d30\n vmull.u8 q9, d1, d31\n vshrn.i16 d0, q8, #8\n vshrn.i16 d1, q9, #8\n"
                     " vst4.8 {d0-d3}, [%0]!\n bge 1b\n" : "+r"(d), "+r"(s), "+r"(n) : : "cc", "memory");
        n += 8;
    }
#endif
    for (; n > 0; n--, d++, s++) *d = (*s & 0xffff0000) | ((*s & 0xff00) * 205 >> 8 & 0xff00) | (*s & 0xff) * 141 >> 8;
}
// Quattro colonne di s (n righe, multiplo di 4, distanti ss pixel) diventano quattro righe di d (distanti ds): la colonna k,
// letta dall'alto, va nella riga k da sinistra.
static void rot4(unsigned *d, int ds, const unsigned *s, int ss, int n)
{
#ifdef __arm__
    unsigned *e = d + ds, *f = e + ds, *g = f + ds;
    ss *= 4;
    asm volatile(".fpu neon\n1: vld1.32 {d0-d1}, [%4], %6\n vld1.32 {d2-d3}, [%4], %6\n vld1.32 {d4-d5}, [%4], %6\n vld1.32 {d6-d7}, [%4], %6\n"
                 " vtrn.32 q0, q1\n vtrn.32 q2, q3\n vswp d1, d4\n vswp d3, d6\n subs %5, %5, #4\n"
                 " vst1.32 {d0-d1}, [%0]!\n vst1.32 {d2-d3}, [%1]!\n vst1.32 {d4-d5}, [%2]!\n vst1.32 {d6-d7}, [%3]!\n bgt 1b\n"
                 : "+r"(d), "+r"(e), "+r"(f), "+r"(g), "+r"(s), "+r"(n) : "r"(ss) : "cc", "memory");
#else
    int k; for (; n > 0; n--, d++, s += ss) for (k = 0; k < 4; k++) d[k * ds] = s[k];
#endif
}
// Lo schermo in verticale: il rettangolo x0..x1, y0..y1 di s (righe di sw pixel) va nel framebuffer (righe di fw pixel, fh righe),
// girato per orient 2 o 3. I bordi si allargano a multipli di 4; a quadri di 16 per restare nella cache.
static void rot_blit(unsigned *f, int fw, int fh, const unsigned *s, int sw, int x0, int y0, int x1, int y1, int orient)
{
    int x, y, k, n; const unsigned *q;
    x0 &= ~3; y0 &= ~3; x1 = (x1 + 3) & ~3; y1 = (y1 + 3) & ~3;
    for (y = y0; y < y1; y += n) {
        n = y1 - y < 16 ? y1 - y : 16; q = s + y * sw;
        if (warm) { for (k = 0; k < n; k++) warm32(warm_b + k * sw + x0, q + k * sw + x0, x1 - x0); q = warm_b; }
        for (x = x0; x < x1; x += 16) for (k = x; k < x + 16 && k < x1; k += 4) {
            if (orient == 2) rot4(f + (fh - 1 - k) * fw + y, -fw, q + k, sw, n);
            else rot4(f + k * fw + fw - y - n, fw, q + (n - 1) * sw + k, -sw, n);
        }
    }
}
// Il rettangolo x0..x1, y0..y1 di s (grande quanto lo schermo come lo si guarda) va sullo schermo vero, nel verso giusto. Si scrive
// tutto, anche i pixel uguali a prima: confrontarli costa piu' che riscriverli.
static int mt_ferma;                            // un'animazione e' in corso (moto.h): sullo schermo scrive solo lei
static void blit(const unsigned *s, int x0, int y0, int x1, int y1, int orient)
{
    if (mt_ferma) return;
    if (orient >= 2) { rot_blit(fb, PW, PH, s, PH, x0, y0, x1, y1, orient); return; }
    for (s += y0 * PW + x0; y0 < y1; y0++, s += PW) {
        const unsigned *q = s; if (warm) { warm32(warm_b, s, x1 - x0); q = warm_b; }
        if (orient) rev32(fb + (PH - 1 - y0) * PW + PW - 1 - x0, q, x1 - x0); else cpy32(fb + y0 * PW + x0, q, x1 - x0);
    }
}
