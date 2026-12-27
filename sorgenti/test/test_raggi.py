#!/usr/bin/env python3
"""Prova le forme coi bordi tondi di desktop/ipadui.c (rrect, edge), pezzi.h (frame) e tema.h (mask_at): raggi da 0 a 400, pillole, cerchi, ritagli e
trasparenze a caso. Le funzioni sono quelle vere, prese dai sorgenti e compilate con AddressSanitizer: un raggio troppo grande una volta scriveva
fuori dalla tabella degli angoli. Non serve l'interfaccia: gli argomenti di prove.sh non si usano."""
import os, subprocess, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__)); D = QUI+"/../desktop/"
leggi = lambda f: open(D+f, encoding="utf-8").read()
def pezzo(s, a, b): i = s.index(a); return s[i:s.index(b, i)]
u, t, p = leggi("ipadui.c"), leggi("tema.h"), leggi("pezzi.h")
C = """#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define PW 1024
#define PH 768
#define PIXN (PW * PH)
static int W = PW, H = PH, orient; static unsigned *fb;
static unsigned bb[PIXN], prima[PIXN]; static int cx0, cy0, cx1, cy1;
static int imin(int a, int b) { return a < b ? a : b; }
static int imax(int a, int b) { return a > b ? a : b; }
"""+pezzo(u, '#include "neon.h"', "static const struct glyph *find(")+pezzo(t, "static int mask_px(", "static void sym_at(")+pezzo(p, "static void frame(", "// Una riga:")+r"""
static int male; static unsigned seme = 7;
static int caso(int n) { seme = seme * 1103515245u + 12345u; return (int)((seme >> 8) % (unsigned)n); }
static void err(const char *che, int x, int y, int w, int h, int r, int a, int px, int py, unsigned v, unsigned atteso)
{ if (male++ < 12) printf("ERR  %s: x %d y %d w %d h %d r %d a %d, pixel %d,%d: %06x invece di %06x\n", che, x, y, w, h, r, a, px, py, v, atteso); }
static void ritaglio(int a, int b, int c, int d) { cx0 = a; cy0 = b; cx1 = c; cy1 = d; }
static int lum(unsigned c) { return c & 255; }
static double parte(double x, double y, double w, double h, double r, int i, int j)      // quanto del pixel (i, j) sta dentro la forma, con 16 x 16 punti
{
    int k, l, n = 0;
    for (k = 0; k < 16; k++) for (l = 0; l < 16; l++) {
        double u = i + (l + .5) / 16 - x, v = j + (k + .5) / 16 - y, a, b;
        if (u < 0 || v < 0 || u > w || v > h) continue;
        a = u < r ? r - u : u > w - r ? u - (w - r) : 0; b = v < r ? r - v : v > h - r ? v - (h - r) : 0; n += !(a > 0 && b > 0) || a * a + b * b <= r * r;
    }
    return n / 256.;
}
static void una(int x, int y, int w, int h, int r, int a, int prec)
{
    int i, j, k = imax(0, imin(r, imin(w, h) / 2)), X0 = imax(0, x - 3), X1 = imin(W, x + w + 3), Y0 = imax(0, y - 3), Y1 = imin(H, y + h + 3);
    memset(bb, 0, sizeof bb); rrect(x, y, w, h, r, 0xffffff, a);
    for (j = 0; j < H; j++) for (i = 0; i < W; i++) {
        unsigned v = bb[j * W + i];
        if (i < x || i >= x + w || j < y || j >= y + h || i < cx0 || i >= cx1 || j < cy0 || j >= cy1) { if (v) err("fuori dalla forma o dal ritaglio", x, y, w, h, r, a, i, j, v, 0); continue; }
        if (!prec) continue;
        {   int ii = 2 * x + w - 1 - i, jj = 2 * y + h - 1 - j;       // gli specchi, se cadono nel ritaglio
            if (ii >= cx0 && ii < cx1 && ii >= 0 && ii < W && bb[j * W + ii] != v) err("non simmetrica", x, y, w, h, r, a, i, j, v, bb[j * W + ii]);
            if (jj >= cy0 && jj < cy1 && jj >= 0 && jj < H && bb[jj * W + i] != v) err("non simmetrica", x, y, w, h, r, a, i, j, v, bb[jj * W + i]); }
    }
    if (prec) for (j = Y0; j < Y1; j++) for (i = X0; i < X1; i++) if (i >= cx0 && i < cx1 && j >= cy0 && j < cy1) {
        double q = parte(x, y, w, h, k, i, j) * imin(a, 256) / 256 * 255; int v = lum(bb[j * W + i]);
        if (v < q - 20 || v > q + 20) err("bordo impreciso", x, y, w, h, r, a, i, j, v, (unsigned)(q + .5));
    }
}
int main(void)
{
    int i, r, n;
    ritaglio(0, 0, W, H);
    for (r = 0; r <= 400; r++) una(100, 40, 2 * r + 7 > 900 ? 900 : 2 * r + 7, imin(700, 2 * r + 5), r, 256, r < 80 || r % 40 == 0);      // ogni raggio, compresi quelli che non stanno nella tabella
    for (r = 1; r <= 380; r += r < 70 ? 1 : 31) { una(512 - r, 384 - r, 2 * r, 2 * r, r, 256, 1); una(20, 100, 900, 2 * r, 999, 256, r < 40); una(500, 20, 2 * r, 700, 999, 256, r < 40); }    // cerchi e pillole
    printf("%s  raggi da 0 a 400, cerchi e pillole\n", male ? "ERR" : "OK "); n = male;
    for (i = 0; i < 1500; i++) {               // misure, ritagli e trasparenze a caso, anche mezze fuori dallo schermo
        int a = caso(W), b = caso(H); ritaglio(a, b, a + 1 + caso(W - a), b + 1 + caso(H - b));
        una(caso(1200) - 100, caso(900) - 100, caso(700) - 5, caso(500) - 5, caso(i % 3 ? 60 : 500) - 2, i % 4 ? 256 : caso(300) - 10, i % 10 == 0);
    }
    printf("%s  misure, ritagli e trasparenze a caso\n", male > n ? "ERR" : "OK "); n = male;
    for (i = 0; i < 300; i++) {                // a pezzi o tutto insieme e' la stessa cosa: cosi' si ridisegna una zona sola
        int x = caso(900) - 50, y = caso(600) - 50, w = 1 + caso(500), h = 1 + caso(400), rr = caso(90), a = caso(5) ? 256 : 1 + caso(255), mx = 1 + caso(W - 1), my = 1 + caso(H - 1), k;
        for (k = 0; k < PIXN; k++) bb[k] = prima[k] = 0x203040 + (k & 0xfff);
        ritaglio(0, 0, W, H); rrect(x, y, w, h, rr, 0x1fa5c3, a); if (rr > 3) edge(x, y, w, h, rr, 1 + caso(3), 0xb12c25); if (rr > 3) frame(x, y, w, h, rr, 0x445566);
        memcpy(prima, bb, sizeof bb); for (k = 0; k < PIXN; k++) bb[k] = 0x203040 + (k & 0xfff);
        seme -= 0; { unsigned s0 = seme; int t; for (t = 0; t < 4; t++) { ritaglio(t & 1 ? mx : 0, t & 2 ? my : 0, t & 1 ? W : mx, t & 2 ? H : my); rrect(x, y, w, h, rr, 0x1fa5c3, a); } seme = s0; }
        if (rr <= 3 && memcmp(prima, bb, sizeof bb)) err("a pezzi viene diversa", x, y, w, h, rr, a, mx, my, 0, 0);
        if (rr > 3) { memcpy(prima, bb, sizeof bb); ritaglio(0, 0, W, H); for (k = 0; k < PIXN; k++) bb[k] = 0x203040 + (k & 0xfff); rrect(x, y, w, h, rr, 0x1fa5c3, a); if (memcmp(prima, bb, sizeof bb)) err("a pezzi viene diversa", x, y, w, h, rr, a, mx, my, 0, 0); }
    }
    printf("%s  a pezzi o tutto insieme\n", male > n ? "ERR" : "OK "); n = male;
    for (i = 0; i < 600; i++) {                // il contorno: dentro resta vuoto, fuori non esce niente
        int rr = 2 + caso(60), tt = 1 + caso(imin(3, imin(rr, RMAX) - 1)), w = 2 * rr + caso(300), h = 2 * rr + caso(200), x = caso(900) - 40, y = caso(700) - 40, k, j, q; ritaglio(0, 0, W, H); if (i % 3 == 0) ritaglio(200, 150, 700, 500);
        memset(bb, 0, sizeof bb); edge(x, y, w, h, rr, tt, 0xffffff); q = imin(RMAX, rr);
        for (j = 0; j < H; j++) for (k = 0; k < W; k++) {
            unsigned v = bb[j * W + k]; int in = k >= x && k < x + w && j >= y && j < y + h && k >= cx0 && k < cx1 && j >= cy0 && j < cy1; double z;
            if (!in) { if (v) err("contorno fuori", x, y, w, h, rr, tt, k, j, v, 0); continue; }
            if (k > x + q && k < x + w - 1 - q && j > y + tt && j < y + h - 1 - tt) { if (v) err("contorno: dentro non e' vuoto", x, y, w, h, rr, tt, k, j, v, 0); continue; }
            if (i % 20 == 0) { z = (parte(x, y, w, h, q, k, j) - parte(x + tt, y + tt, w - 2 * tt, h - 2 * tt, q - tt, k, j)) * 255; if (lum(v) < z - 24 || lum(v) > z + 24) err("contorno impreciso", x, y, w, h, rr, tt, k, j, v, (unsigned)z); }
        }
    }
    printf("%s  il contorno\n", male > n ? "ERR" : "OK "); n = male;
    {   static unsigned char m[52 * 52]; int s, j, k;       // le maschere delle icone, piu' piccole e piu' grandi, anche mezze fuori
        memset(m, 255, sizeof m);
        for (i = 0; i < 500; i++) {
            int x = caso(1100) - 60, y = caso(850) - 60; s = 8 + caso(200); ritaglio(0, 0, W, H); if (i % 2) ritaglio(100, 100, 800, 600); memset(bb, 0, sizeof bb); mask_at(m, 52, x, y, s, 0xffffff);
            for (j = 0; j < H; j++) for (k = 0; k < W; k++) { int in = k >= x && k < x + s && j >= y && j < y + s && k >= cx0 && k < cx1 && j >= cy0 && j < cy1; if ((bb[j * W + k] != 0) != in || (in && lum(bb[j * W + k]) < 250)) err("maschera", x, y, s, s, 0, 0, k, j, bb[j * W + k], in ? 0xffffff : 0); }
        }
        printf("%s  le maschere delle icone\n", male > n ? "ERR" : "OK ");
    }
    printf("ERRORI: %d\n", male); return male != 0;
}
"""
with tempfile.TemporaryDirectory() as d:
    open(d+"/r.c", "w", encoding="utf-8").write(C)
    subprocess.run(["gcc", "-O2", "-g", "-w", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-I", D, "-o", d+"/r", d+"/r.c", "-lm"], check=True)
    sys.exit(subprocess.run([d+"/r"], env={"ASAN_OPTIONS": "detect_leaks=0"}).returncode)
