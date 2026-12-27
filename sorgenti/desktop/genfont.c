// genfont - prepara i caratteri e i simboli di ipadui, gia' disegnati (una maschera di trasparenze per ogni segno). Si usa solo sul PC:
//   gcc genfont.c $(pkg-config --cflags --libs freetype2) -o genfont
//   ./genfont > font_aa.h ; ./genfont num > font_num.h ; ./genfont libri > font_book.h
//   ./genfont simboli simboli.txt > font_sy.h                 i simboli dell'interfaccia, e un nome per ognuno (SY_home)
//   ./genfont simboli LISTA NOME CODICE > simboli.h         per un'app con simboli suoi: il carattere f_NOME, dal codice (esadecimale) in poi
//   ./genfont icona NOME... > icona.h                         per un'app: static const struct icon ic_NOME, da mettere in struct app
// Roboto (OFL) per i testi, Material Symbols Rounded (Apache 2.0) per i simboli: FONTI = la cartella con i due file (terzi/scarica.sh).
// DejaVu (licenza libera) per il terminale e i segni che a Roboto mancano, Noto Serif (OFL) per i libri.
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_MULTIPLE_MASTERS_H
#include FT_OUTLINE_H
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define DJV    "/usr/share/fonts/TTF/DejaVuSans"
#define NOTO_S "/usr/share/fonts/noto/NotoSerif-Regular.ttf"
#define ICON 52                                 // lato del simbolo di un'app
static FT_Library L; static char ROB[512], MSY[512], CPS[512];
static const int sym[] = {0x2022,0x2026,0x2039,0x203a,0x2190,0x2191,0x2192,0x2193,0x21e7,0x21ea,0x2302,0x232b,0x23ce,0x25be,0};
static const int lib[] = {0x2013,0x2014,0x2018,0x2019,0x201c,0x201d,0x2022,0x2026,0x2039,0x203a,0x20ac,0x0153,0x0152,0x201e,0};  // caratteri dei libri
static int total;
static FT_Face apri(const char *f, double px)
{
    FT_Face a;
    if (FT_New_Face(L, f, 0, &a)) { fprintf(stderr, "manca %s\n", f); exit(1); }
    FT_Set_Char_Size(a, 0, px * 64, 72, 72);
    return a;
}
static void assi(FT_Face f, int peso, int pieno, int corpo)     // caratteri variabili: peso 100..900, simbolo pieno o no, corpo ottico
{
    FT_MM_Var *v; FT_Fixed c[8]; unsigned i;
    if (FT_Get_MM_Var(f, &v)) return;
    for (i = 0; i < v->num_axis && i < 8; i++) {
        unsigned long t = v->axis[i].tag; int k = t == 0x77676874 ? peso : t == 0x46494C4C ? pieno : t == 0x6F70737A ? corpo : -1;      // wght, FILL, opsz
        c[i] = k < 0 ? v->axis[i].def : (FT_Fixed)k << 16;
    }
    if (FT_Set_Var_Design_Coordinates(f, v->num_axis, c)) { fprintf(stderr, "assi non validi\n"); exit(1); }
}
static void disegna(FT_Face f, unsigned long c, int come)       // le forme sovrapposte dei caratteri variabili vanno unite, o fra l'una e l'altra resta una riga chiara
{
    FT_Load_Char(f, c, come); if (f->glyph->format != FT_GLYPH_FORMAT_OUTLINE) return;
    f->glyph->outline.flags |= FT_OUTLINE_OVERLAP; FT_Render_Glyph(f->glyph, FT_RENDER_MODE_NORMAL);
}
static void gen(const char *name, const char *f1, int peso, const char *f2, double px, int mono)      // mono 2: solo cifre; 3: solo ASCII
{
    FT_Face a = apri(f1, px), b = f2 ? apri(f2, px) : 0; int cps[600], n = 0, i, c;
    if (peso) assi(a, peso, 0, 0);
    for (c = 32; c < 127; c++) if (mono != 2 || (c >= ',' && c <= ':' && c != '/')) cps[n++] = c;
    for (c = 160; c < 256 && mono < 2; c++) cps[n++] = c;
    if (mono >= 2) ;
    else if (mono) for (c = 0x2500; c < 0x25a0; c++) cps[n++] = c;
    else for (i = 0; (strstr(name, "bk") ? lib : sym)[i]; i++) cps[n++] = (strstr(name, "bk") ? lib : sym)[i];
    static struct { int cp, off, w, h, x, y, adv; } g[600];
    printf("static const unsigned char %s_px[] = {\n", name);
    int off = 0;
    for (i = 0; i < n; i++) {
        FT_Face f = FT_Get_Char_Index(a, cps[i]) || !b ? a : b;
        if (peso && f == a) disegna(f, cps[i], FT_LOAD_TARGET_LIGHT); else FT_Load_Char(f, cps[i], FT_LOAD_RENDER | FT_LOAD_TARGET_LIGHT);
        FT_GlyphSlot s = f->glyph; int x, y;
        g[i].cp = cps[i]; g[i].off = off; g[i].w = s->bitmap.width; g[i].h = s->bitmap.rows;
        g[i].x = s->bitmap_left; g[i].y = s->bitmap_top; g[i].adv = (s->advance.x + 32) >> 6;
        for (y = 0; y < g[i].h; y++) for (x = 0; x < g[i].w; x++) printf("%d,%s", s->bitmap.buffer[y * s->bitmap.pitch + x], ++off % 32 ? "" : "\n");
    }
    printf("0};\nstatic const struct glyph %s_g[] = {\n", name);
    for (i = 0; i < n; i++) printf("{%d,%d,%d,%d,%d,%d,%d},\n", g[i].off, g[i].cp, g[i].w, g[i].h, g[i].x, g[i].y, g[i].adv);
    printf("};\nstatic const struct font %s = {%s_g, %s_px, %d, %d, %d};\n", name, name, name, n,
           (int)(a->size->metrics.ascender >> 6), (int)((a->size->metrics.ascender - a->size->metrics.descender) >> 6));
    total += off;
}
#define CHIUDI 2
#define FIT 8                                   // un simbolo si disegna FIT volte piu' grande, bianco o nero, e poi si riduce: le forme sovrapposte cosi' non lasciano righe
static void senza_resti(FT_Outline *o, int filo)        // qualche simbolo pieno (space_dashboard) si porta dietro la cornice di quello vuoto, schiacciata in una riga larga un filo: via
{
    int k, i, s = 0;
    for (k = 0; k < o->n_contours; s = o->contours[k++] + 1) {
        FT_Vector a = o->points[s], b = a; for (i = s; i <= o->contours[k]; i++) { FT_Vector p = o->points[i]; if (p.x < a.x) a.x = p.x; if (p.y < a.y) a.y = p.y; if (p.x > b.x) b.x = p.x; if (p.y > b.y) b.y = p.y; }
        if (b.x - a.x < filo || b.y - a.y < filo) for (i = s; i <= o->contours[k]; i++) o->points[i] = a;
    }
}
static void ridotto(FT_Face a, unsigned long c, int lato, unsigned char *o)     // il simbolo in un quadrato lato x lato, appoggiato sulla riga di base
{
    int x, y, X, Y, i, j, k, L_ = lato * FIT; static unsigned short n[128][128]; static unsigned char p[2][1024][1024]; memset(n, 0, sizeof n); memset(p, 0, sizeof p);
    FT_Load_Char(a, c, FT_LOAD_NO_HINTING); senza_resti(&a->glyph->outline, L_ * 64 / 50); a->glyph->outline.flags |= FT_OUTLINE_IGNORE_DROPOUTS; FT_Render_Glyph(a->glyph, FT_RENDER_MODE_MONO);
    FT_GlyphSlot q = a->glyph;
    for (y = 0; y < (int)q->bitmap.rows; y++) for (x = 0; x < (int)q->bitmap.width; x++) if (q->bitmap.buffer[y * q->bitmap.pitch + x / 8] >> (7 - x % 8) & 1) {
        X = x + q->bitmap_left; Y = L_ - q->bitmap_top + y; if (X >= 0 && X < L_ && Y >= 0 && Y < L_) p[0][Y][X] = 1; }
    for (k = 0; k < 2; k++) for (y = 0; y < L_; y++) for (x = 0; x < L_; x++) {         // fra i pezzi di un simbolo pieno restano fessure di un quarto di pixel: si allarga di tanto cosi', poi si stringe
        int v = k; for (j = -CHIUDI; j <= CHIUDI; j++) for (i = -CHIUDI; i <= CHIUDI; i++) if (y + j >= 0 && y + j < L_ && x + i >= 0 && x + i < L_) { if (k) v &= p[1][y + j][x + i]; else v |= p[0][y + j][x + i]; }
        if (k) n[y / FIT][x / FIT] += v; else p[1][y][x] = v; }
    for (y = 0; y < lato; y++) for (x = 0; x < lato; x++) o[y * lato + x] = (n[y][x] * 255 + FIT * FIT / 2) / (FIT * FIT);
}
static int codice(const char *nome)             // il numero di un simbolo, dal file .codepoints
{
    FILE *f = fopen(CPS, "r"); char n[80]; unsigned c;
    if (!f) { fprintf(stderr, "manca %s\n", CPS); exit(1); }
    while (fscanf(f, "%79s %x", n, &c) == 2) if (!strcmp(n, nome)) { fclose(f); return c; }
    fprintf(stderr, "nessun simbolo si chiama %s\n", nome); exit(1);
}
static void simboli(const char *lista, const char *nome, int base)     // 24 pixel, solo contorno; un nome che finisce con + e' pieno. Il numero di ognuno e' il suo posto nell'elenco, e le app gia' installate lo sanno: mai cambiare l'ordine
{
    static struct { int cp; char n[40]; } s[400]; int n = 0, i, x, y, off = 0; FILE *f = fopen(lista, "r"); char r[80]; static int g[400][5];
    FT_Face a = apri(MSY, 24 * FIT); static unsigned char o[24 * 24];
    if (!f) { fprintf(stderr, "manca %s\n", lista); exit(1); }
    while (fscanf(f, "%79s", r) == 1) {
        int k = strlen(r), pieno = r[k-1] == '+';
        if (r[0] == '#') { while ((k = fgetc(f)) != '\n' && k != EOF) ; continue; }
        if (pieno) r[k-1] = 0;
        s[n].cp = codice(r) + (pieno ? 0x10000 : 0); snprintf(s[n].n, sizeof s[n].n, "%s%s", r, pieno ? "_f" : ""); n++;
    }
    printf("// generato da genfont.c (genfont simboli %s): Material Symbols Rounded di Google, licenza Apache 2.0\nstatic const unsigned char f_%s_px[] = {\n", strrchr(lista, '/') ? strrchr(lista, '/') + 1 : lista, nome);
    for (i = 0; i < n; i++) {
        for (x = 0; x < i; x++) if (s[x].cp == s[i].cp) { fprintf(stderr, "%s c'e' due volte\n", s[i].n); exit(1); }
        int x0 = 24, y0 = 24, x1 = 0, y1 = 0; assi(a, 500, s[i].cp > 0xFFFF, 24); ridotto(a, s[i].cp & 0xFFFF, 24, o);
        for (y = 0; y < 24; y++) for (x = 0; x < 24; x++) if (o[y * 24 + x]) { if (x < x0) x0 = x; if (y < y0) y0 = y; if (x >= x1) x1 = x + 1; if (y >= y1) y1 = y + 1; }      // solo la parte disegnata
        g[i][0] = off; g[i][1] = x1 - x0; g[i][2] = y1 - y0; g[i][3] = x0; g[i][4] = 24 - y0;
        for (y = y0; y < y1; y++) for (x = x0; x < x1; x++) printf("%d,%s", o[y * 24 + x], ++off % 32 ? "" : "\n");
    }
    printf("0};\nstatic const struct glyph f_%s_g[] = {\n", nome);  // il codice qui e' il posto nell'elenco: nel testo i simboli sono i caratteri da U+E000 in poi
    for (i = 0; i < n; i++) printf("{%d,%d,%d,%d,%d,%d,24},\n", g[i][0], base + i, g[i][1], g[i][2], g[i][3], g[i][4]);
    printf("};\nstatic const struct font f_%s = {f_%s_g, f_%s_px, %d, 24, 24};\n", nome, nome, nome, n);
    if (base == 0xE000) for (i = 0; i < n; i++) printf("#define SY_%s \"\\%o\\%o\\%o\"\n", s[i].n, 0xE0 | (0xE000 + i) >> 12, 0x80 | ((0xE000 + i) >> 6 & 63), 0x80 | ((0xE000 + i) & 63));
    fprintf(stderr, "%d simboli, %d byte\n", n, off);
}
static void icona(const char *nome)             // il simbolo di un'app: ICON x ICON, pieno
{
    FT_Face a = apri(MSY, ICON * FIT); int x, y, n = 0; static unsigned char o[ICON][ICON]; char id[80]; char *p;
    assi(a, 500, 1, 48); ridotto(a, codice(nome), ICON, o[0]);
    strcpy(id, nome); for (p = id; *p; p++) if (*p == '-') *p = '_';
    printf("static const struct icon ic_%s = {{      // %s, Material Symbols Rounded di Google, licenza Apache 2.0\n", id, nome);
    for (y = 0; y < ICON; y++) for (x = 0; x < ICON; x++) printf("%d,%s", o[y][x], ++n % 52 ? "" : "\n");
    printf("}};\n");
}
int main(int argc, char **argv)
{
    const char *d = getenv("FONTI"); int i;
    if (!d) d = "../../terzi/lavoro/font";
    snprintf(ROB, sizeof ROB, "%s/Roboto.ttf", d); snprintf(MSY, sizeof MSY, "%s/MaterialSymbolsRounded.ttf", d); snprintf(CPS, sizeof CPS, "%s/MaterialSymbolsRounded.codepoints", d);
    FT_Init_FreeType(&L);
    if (argc > 2 && !strcmp(argv[1], "simboli")) { simboli(argv[2], argc > 4 ? argv[3] : "sy", argc > 4 ? (int)strtol(argv[4], 0, 16) : 0xE000); return 0; }
    if (argc > 2 && !strcmp(argv[1], "icona")) { for (i = 2; i < argc; i++) icona(argv[i]); return 0; }
    if (argc > 1 && !strcmp(argv[1], "libri")) {        // > font_book.h
        printf("// generato da genfont.c (genfont libri): caratteri con le grazie per l'app Libri\n");
        gen("f_bk1", NOTO_S, 0, DJV ".ttf", 19, 0); gen("f_bk2", NOTO_S, 0, DJV ".ttf", 22, 0); gen("f_bk3", NOTO_S, 0, DJV ".ttf", 27, 0);
        fprintf(stderr, "%d byte di glifi\n", total); return 0;
    }
    if (argc > 1) { printf("// generato da genfont.c (genfont num): cifre grandi (Roboto, licenza OFL)\n"); gen("f_num", ROB, 300, 0, 150, 2); gen("f_mid", ROB, 400, 0, 48, 2); return 0; }     // > font_num.h
    // La scala dei testi (Material Design 3, ridotta): f_big = headline, f_title = title, f_lab = label (bottoni, nomi), f_txt = body, f_small = body piccolo
    printf("// generato da genfont.c: non modificare a mano. Roboto (OFL) e DejaVu (libera)\n"
           "struct glyph { unsigned off; unsigned short cp; unsigned char w, h; signed char x, y; unsigned char adv; };\n"
           "struct font { const struct glyph *g; const unsigned char *px; int n, asc, h; };\n"
           "#define ICON %d\nstruct icon { unsigned char px[ICON * ICON]; };\n", ICON);
    gen("f_txt",   ROB, 400, DJV ".ttf", 18, 0);
    gen("f_lab",   ROB, 500, DJV ".ttf", 17, 0);
    gen("f_small", ROB, 400, DJV ".ttf", 15, 0);
    gen("f_title", ROB, 500, DJV ".ttf", 21, 0);
    gen("f_big",   ROB, 400, DJV ".ttf", 29, 0);
    gen("f_m8",  DJV "Mono.ttf", 0, 0, 13.3, 1);
    gen("f_m10", DJV "Mono.ttf", 0, 0, 16.6, 1);
    gen("f_m13", DJV "Mono.ttf", 0, 0, 21.6, 1);
    fprintf(stderr, "%d byte di glifi\n", total);
    return 0;
}
