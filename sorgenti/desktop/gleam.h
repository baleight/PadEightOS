// gleam.h - l'aspetto di GleamOS (licenza MIT), l'unico del sistema: gli accenti (tema_dati.h), le icone, gli sfondi e i pannelli di vetro. I file
// stanno in GLDIR (../gleam: build.sh, icone.sh); senza, restano i colori e le icone fatte col simbolo. Le scelte sono nei Documenti, in .gleam:
// "1 ACCENTO SFONDO VETRO 1" e sotto la foto dell'utente, come le scriveva l'app Tema Gleam 1.0: chi l'aveva ritrova tutto, e tornando a un
// Linux di prima la ritrova anche lei. La foto dell'utente sta pure in .sfondo (SF_SET); quale sfondo si vede lo dice .gleam.
#include "icone_dati.h"
enum { B_GLSF = B_ROW + 600 };                  // gli sfondi, in Aspetto
#define GL_SET DOCDIR "/.gleam"
#define GL_MINI RUNDIR "/gleam.mini"
#define GL_APP APPDIR "/gleam"                  // la vecchia app: il sistema non la carica piu' (store.h)
#define GL_SFONDI 4                             // Gleam (chiaro o scuro, come il tema), Aurora, Patagonia, e la foto dell'utente
#define MW 136                                  // le miniature
#define MH 84
static const char *const gl_sf[GL_SFONDI] = {"Gleam", "Aurora", "Patagonia", "La mia foto"}, *const gl_file[4] = {"chiaro", "scuro", "aurora", "patagonia"};
#define GL_PULISCI 600000                       // ms: dopo quanto si tolgono le app vecchie
static long gl_nata; static int gl_quale, gl_rotta;                  // gl_rotta: la foto dell'utente non si apre, intanto si vede Gleam
static unsigned gl_mini[4][MW * MH]; static char gl_fatta[4]; static int gl_pid, gl_fa, gl_pulito;
static const char *gl_path(char *b, int n, int i) { snprintf(b, n, GLDIR "/%s.jpg", gl_file[i]); return b; }
static int gl_nostro(const char *p) { return !strncmp(p, GLDIR "/", sizeof GLDIR) || !strncmp(p, GL_APP "/", sizeof GL_APP); }
static void gl_salva(void)
{ char b[360]; int n = snprintf(b, sizeof b, "1 %d %d %d 1\n%s", as_hue, gl_quale, as_vetro, sf_mia); put_file(GL_SET, b, n); }
static void gl_sfondo(void)                     // quello che ci vuole adesso
{
    char b[128];
    if (gl_quale == 3 && sf_mia[0] && !gl_rotta) { if (strcmp(sf_path, sf_mia)) sf_mostra(sf_mia); return; }
    gl_path(b, sizeof b, gl_quale % 3 ? gl_quale + 1 : as_dark); if (strcmp(b, sf_path)) sf_mostra(b);
}
static void sf_usa(const char *p)               // una foto dell'utente, senza dire niente
{ strlcpy(sf_mia, p, sizeof sf_mia); put_file(SF_SET, sf_mia, strlen(sf_mia)); gl_quale = 3; gl_rotta = 0; gl_salva(); sf_mostra(sf_mia); }
static void sf_set(const char *p) { sf_usa(p); say("Sfondo impostato"); }
static void sf_clear(void) { unlink(SF_SET); sf_mia[0] = 0; if (gl_quale == 3) gl_quale = 0; gl_rotta = 0; gl_salva(); gl_sfondo(); inval_all(); }
// Le icone di GleamOS: icone.raw (../gleam/icone.sh) sta in GLDIR e si legge da li'. La figura e' LATO x LATO e il quadrato ne occupa 91.
#define IG_TOT (IG_N * IG_L * IG_L * 4 + 7 * IG_GW * IG_GH + 10 * IG_CW * IG_CH)
static const unsigned *ig; static unsigned ig_ag[IG_L * IG_L]; static int ig_oggi = -1;
static void ig_apri(void)
{
    int fd = open(GLDIR "/icone.raw", O_RDONLY | O_CLOEXEC); void *p; if (fd < 0) return;
    if (lseek(fd, 0, SEEK_END) == IG_TOT && (p = mmap(0, IG_TOT, PROT_READ, MAP_PRIVATE, fd, 0)) != MAP_FAILED) ig = p;
    close(fd);
}
static void ig_scrivi(const unsigned char *m, int w, int h, int x, int y, unsigned c)      // una maschera sul foglio dell'Agenda
{ int i, j; for (j = 0; j < h; j++) for (i = 0; i < w; i++) if (m[j * w + i]) { unsigned *q = ig_ag + (y + j) * IG_L + x + i; *q = 0xff000000 | mix(*q & 0xffffff, c, m[j * w + i] + (m[j * w + i] >> 7)); } }
static const unsigned *ig_agenda(const unsigned *p)     // col giorno di oggi, dove lo mette GleamOS
{
    int t = today(), y, m, d; const unsigned char *g = (const unsigned char *)(ig + IG_N * IG_L * IG_L), *c = g + 7 * IG_GW * IG_GH;
    if (t == ig_oggi) return ig_ag;
    ig_oggi = t; memcpy(ig_ag, p, sizeof ig_ag); d_civil(t, &y, &m, &d); ig_scrivi(g + (t + 4) % 7 * IG_GW * IG_GH, IG_GW, IG_GH, (IG_L - IG_GW) / 2, 20, IG_ROSSO);
    if (d > 9) { ig_scrivi(c + d / 10 * IG_CW * IG_CH, IG_CW, IG_CH, IG_L / 2 - IG_CW, 47, IG_NERO); ig_scrivi(c + d % 10 * IG_CW * IG_CH, IG_CW, IG_CH, IG_L / 2, 47, IG_NERO); }
    else ig_scrivi(c + d * IG_CW * IG_CH, IG_CW, IG_CH, (IG_L - IG_CW) / 2, 47, IG_NERO);
    return ig_ag;
}
static inline void ig_punto(unsigned *q, unsigned e, int down)         // e: ARGB con l'alfa gia' moltiplicata
{
    unsigned a = 255 - (e >> 24), d; if (a == 255) return;
    if (down) e = (e & 0x00fcfcfc) / 4 * 3;
    if (a) { a += a >> 7; d = *q; e = (e & 0xffffff) + (((d & 0x00ff00ff) * a >> 8 & 0x00ff00ff) | ((d & 0xff00) * a >> 8 & 0xff00)); }
    *q = e & 0xffffff;
}
static int gl_logo(int x, int y)                // l'"8" di PadEightOS, col centro in x, y (../gleam/logo.sh); 0 = il file non c'e'
{
    static struct { unsigned short w, h; unsigned c[256]; unsigned char p[2 * 160 * 240]; } l; int n, i, j, fd = open(GLDIR "/logo.raw", O_RDONLY | O_CLOEXEC); if (fd < 0) return 0;
    n = read(fd, &l, sizeof l); close(fd); if (n < 1028 || l.w > 160 || l.h > 240 || n != 1028 + 2 * l.w * l.h) return 0;
    for (j = 0; j < l.h; j++) for (i = 0; i < l.w; i++) { unsigned *q = bb + (y - l.h / 2 + j) * W + x - l.w / 2 + i, a = l.p[l.w * l.h + j * l.w + i]; *q = mix(*q, l.c[l.p[j * l.w + i]], a + (a >> 7)); }
    return 1;
}
// Rimpicciolire costa, e un elenco che scorre lo rifarebbe a ogni fotogramma: le ultime 32 icone rimpicciolite restano pronte (al massimo 1,1 MB, e solo la memoria toccata)
static const unsigned *ig_piccola(const unsigned *p, int n, int l, const unsigned char *m, const char *nome, unsigned c, int s)       // m: il simbolo da mettere sulla piastra, se la figura non c'e'
{
    static struct { short n, l; int oggi; unsigned id; unsigned px[IG_L * IG_L]; } pc[32]; static int giro; int i, j, u, v, k; unsigned id = 0; static unsigned inv[26];
    if (m) { for (id = c | 1u << 31; *nome; ) id = id * 33 ^ (unsigned char)*nome++; }
    for (k = 0; k < 32; k++) if (pc[k].l == l && pc[k].n == n && pc[k].id == id && (p != ig_ag || pc[k].oggi == ig_oggi)) return pc[k].px;
    k = giro++ & 31; pc[k].n = n; pc[k].l = l; pc[k].oggi = ig_oggi; pc[k].id = id; if (!inv[1]) for (i = 1; i < 26; i++) inv[i] = 65536 / i + 1;
    for (j = 0; j < l; j++) {                   // questo processore non ha la divisione: qui se ne fanno poche
        int v0 = j * IG_L / l, v1 = imax(v0 + 1, (j + 1) * IG_L / l), z = (IG_L << 16) / l;
        for (i = 0; i < l; i++) {
            int u0 = i * z >> 16, u1 = imax(u0 + 1, (i + 1) * z >> 16); unsigned a = 0, r = 0, g = 0, b = 0, t = (u1 - u0) * (v1 - v0);
            for (v = v0; v < v1; v++) for (u = u0; u < u1; u++) { unsigned e = p[v * IG_L + u]; a += e >> 24; r += e >> 16 & 255; g += e >> 8 & 255; b += e & 255; }
            if (t > 1) { t = t < 26 ? inv[t] : 65536 / t; a = a * t >> 16; r = r * t >> 16; g = g * t >> 16; b = b * t >> 16; }
            pc[k].px[j * l + i] = a << 24 | r << 16 | g << 8 | b;
        }
    }
    if (m) { int t = (s * ICON + 46) / 92, o = (l - s) / 2 + (s - t) / 2; for (j = 0; j < t; j++) for (i = 0; i < t; i++) { unsigned *q = pc[k].px + (o + j) * l + o + i, a = mask_px(m, ICON, i, j, t); if (a) *q = (*q & 0xff000000) | mix(*q & 0xffffff, c, a + (a >> 7)); } }
    return pc[k].px;
}
static int ig_disegna(const struct icon *ic, int hue, const char *name, int x, int y, int s, int down)
{
    int n = 0, l = (s * IG_L + 45) / 91, i, j, k = (s * ICON + 46) / 92; const unsigned *p; unsigned c; int fatto = 0;
    while (n < IG_N - 1 && strcmp(name, ig_nomi[n])) n++;       // chi non c'e' ha la piastra, col suo simbolo
    p = ig + n * IG_L * IG_L; if (!strcmp(ig_nomi[n], "Agenda")) p = ig_agenda(p);
    if (l > IG_L - 3 && l < IG_L + 3) l = IG_L;
    x -= (l - s) / 2; y -= (l - s) / 2;
    c = as_vive[hue % AS_HUES][0]; if (l < IG_L) { const unsigned char *m = n == IG_N - 1 && ic ? ic->px : 0; p = ig_piccola(p, n, l, m, name, c, s); if (m) fatto = 1; }      // gia' rimpicciolita, col suo simbolo
    for (j = imax(0, cy0 - y); j < l && y + j < cy1; j++) {
        unsigned *q = bb + (y + j) * W + x; const unsigned *f = p + j * imin(l, IG_L); int i1 = imin(l, cx1 - x); i = imax(0, cx0 - x);
        if (l <= IG_L) { if (!down) { if (i < i1) sopra32(q + i, f + i, i1 - i); } else for (; i < i1; i++) ig_punto(q + i, f[i], down); continue; }
        for (f = p + j * IG_L / l * IG_L; i < i1; i++) ig_punto(q + i, f[i * ((IG_L << 16) / l) >> 16], down);
    }
    if (n < IG_N - 1 || fatto) return 1;
    x += (l - s) / 2; y += (l - s) / 2;
    if (ic) mask_at(ic->px, ICON, x + (s - k) / 2, y + (s - k) / 2, k, c); else { char b[8]; const char *e = name; utf8(&e); strlcpy(b, name, e - name + 1); textc(&f_big, x, y, s, s, b, c); }
    return 1;
}
static void gl_miniature(void)                  // una alla volta, la prima volta che si apre Aspetto
{
    static char cmd[] = "sfondo", w[8], h[8], f[128]; static char *av[] = {(char *)GLDIR "/sfondo", cmd, w, h, (char *)GL_MINI, f, 0};
    if (gl_pid || scr != S_LOOK) return;
    for (gl_fa = 0; gl_fa < 4 && gl_fatta[gl_fa]; gl_fa++) ;
    if (gl_fa == 4 || !exists(av[0])) return;
    snprintf(w, sizeof w, "%d", MW); snprintf(h, sizeof h, "%d", MH); gl_path(f, sizeof f, gl_fa); unlink(GL_MINI);
    gb_file(GB_LETTURA, GL_MINI, 0); sp_gabbia = GB_LETTURA; gl_pid = run_bg(av, 0); sp_gabbia = 0; if (gl_pid <= 0) { gl_pid = 0; gl_fatta[gl_fa] = 2; }
}
static void gl_finito(int pid)
{
    int fd; if (!pid || pid != gl_pid) return;
    gl_pid = 0; gl_fatta[gl_fa] = 2;            // se non va non si riprova: resta il riquadro vuoto
    if ((fd = open(GL_MINI, O_RDONLY | O_CLOEXEC)) >= 0) { if (read(fd, gl_mini[gl_fa], sizeof gl_mini[0]) == (int)sizeof gl_mini[0]) gl_fatta[gl_fa] = 1; close(fd); }
    unlink(GL_MINI); if (scr == S_LOOK) inval_all(); gl_miniature();
}
static void gl_foto(int x, int y, const unsigned *p)    // una miniatura, con gli angoli tondi
{
    int i, j; for (j = imax(0, cy0 - y); j < MH && y + j < cy1; j++) for (i = imax(0, cx0 - x); i < MW && x + i < cx1; i++) {
        int u = imin(i, MW - 1 - i), v = imin(j, MH - 1 - j), a = 12 - u, b = 12 - v, d = a > 0 && b > 0 ? a * a + b * b : 0;
        if (d < 145) { unsigned *q = bb + (y + j) * W + x + i; *q = d > 120 ? mix(*q, p[j * MW + i] & 0xffffff, (145 - d) * 10) : p[j * MW + i] & 0xffffff; } }
}
static void gl_avvio(void)                      // prima di ogni disegno
{
    char b[400], *p; const char *q; int v[5] = {1, 0, 0, 1, 1}, i, c = rdfile(GL_SET, b, sizeof b); static char prima[300];
    gl_nata = t_ms; ig_apri(); as_figura = ig ? ig_disegna : 0;
    rdfile(SF_SET, sf_mia, sizeof sf_mia); if ((p = strchr(sf_mia, '\n'))) *p = 0;
    if (c) {
        if ((p = strchr(b, '\n'))) { *p++ = 0; strlcpy(prima, p, sizeof prima); if ((p = strchr(prima, '\n'))) *p = 0; }
        for (i = 0, q = b; i < 5 && *q; i++) { v[i] = atoi(q); q = skip(q, 1); }
        as_hue = v[1] >= 0 && v[1] < AS_ACC ? v[1] : 0; gl_quale = v[2] >= 0 && v[2] < GL_SFONDI ? v[2] : 0; as_vetro = v[3] != 0;
    }
    if (gl_nostro(sf_mia)) strlcpy(sf_mia, prima, sizeof sf_mia);       // era acceso il tema dell'app 1.0
    if (gl_nostro(sf_mia)) sf_mia[0] = 0;
    if (sf_mia[0] && (!c || v[0] != 1)) gl_quale = 3;                   // senza il tema si vedeva la sua foto: resta quella
    if (!sf_mia[0] && gl_quale == 3) gl_quale = 0;
    as_pick(); gl_sfondo();
}
static void gl_secondo(void)                    // con "automatico" lo sfondo segue l'ora
{
    static char *av[] = {(char *)APPBIN, (char *)"togli", 0, 0}; static int k; char b[64]; int i;
    if (gl_quale == 3 && sf_try >= 120 && !sf_px && !sf_pid && !gl_rotta) gl_rotta = 1;
    gl_sfondo(); sf_second(); gl_miniature();
    // Le app che il sistema non usa piu' (mo_vecchie) se ne vanno quando questa versione e' confermata: finche' e' in prova si puo' ancora tornare a quella di
    // prima, che le usa. Una ogni minuto: bin/app ne tratta una alla volta
    if (gl_pulito || dlg_on) return;
#ifdef UI_TEST
    if (!exists(RUNDIR "/pulisci"))             // la prova non aspetta
#endif
    if (t_ms - gl_nata < GL_PULISCI + k * 60000L) return;
    if (rdfile(RUNDIR "/sistema.stato", b, sizeof b) && (strstr(b, " prova") || strstr(b, " nuovo"))) return;
    for (i = k; mo_vecchie[i]; i++) { char p[64]; snprintf(p, sizeof p, APPDIR "/%s/app.txt", mo_vecchie[i]); if (exists(p)) break; }
    if (!mo_vecchie[i]) { gl_pulito = 1; return; }
    av[2] = (char *)mo_vecchie[i]; k = i + 1; run_bg(av, 0);
}
