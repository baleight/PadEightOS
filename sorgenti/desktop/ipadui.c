// ipadui - interfaccia a tocco per iPad 1: Home, Sistema, disegno, tocco e tastiera. Il resto e' nei file .h (README.md dice che cosa
// c'e' in ognuno); le app aggiuntive sono moduli a parte (mod.h).
// nolibc, statico, disegna su /dev/fb0. Il framebuffer e' lento (copiarlo tutto
// costa ~0,3 s): ogni modifica segna un rettangolo con inval(), e solo quello
// viene ridisegnato in bb e copiato, saltando i pixel uguali.
// Se si blocca, un allarme la termina e init.sh la rilancia (o passa a fbdesk).
#include <nolibc.h>
#include <linux/fb.h>
#include "font_aa.h"
#include "font_num.h"
#include "font_book.h"
#include "font_sy.h"
#include "tema_dati.h"

// percorsi ridefinibili per le prove su PC (test/)
#ifndef FBDEV
#define FBDEV "/dev/fb0"
#endif
#ifndef PROCDIR
#define PROCDIR "/proc"
#endif
#ifndef SYSDIR
#define SYSDIR "/sys/class"
#endif
#define BATT SYSDIR "/power_supply/battery/"
#define BLDEV SYSDIR "/backlight/backlight/"
#ifndef RUNDIR
#define RUNDIR "/tmp"
#endif
#ifndef SUONOBIN
#ifdef UI_TEST
#define SUONOBIN RUNDIR "/ns/suono"
#else
#define SUONOBIN "/bin/suono"
#endif
#endif
#ifndef MEMOBIN
#ifdef UI_TEST
#define MEMOBIN RUNDIR "/ns/memo"
#else
#define MEMOBIN "/bin/memo"
#endif
#endif
#ifndef POWERBIN
#ifdef UI_TEST
#define POWERBIN RUNDIR "/ns/alim"
#else
#define POWERBIN "/bin/alim"
#endif
#endif
#ifdef UI_TEST                                  // prove: i segnali si scrivono soltanto
static int KILL(int p, int s)
{
    char b[32]; int fd = open(RUNDIR "/kills", O_WRONLY | O_CREAT | O_APPEND, 0644);
    write(fd, b, snprintf(b, sizeof b, "%d %d\n", p, s));
    return close(fd);
}
#else
#define KILL kill
#endif

#define PW 1024                                 // lo schermo vero
#define PH 768
#define PIXN (PW * PH)
static int W = PW, H = PH, orient;              // schermo come lo si guarda. orient: 0 diritto, 1 capovolto, 2 e 3 in verticale
#define PORT (orient >= 2)
#define OX ((W - 1024) / 2)                     // spostano cio' che sta al centro
#define OY ((H - 768) / 2)
#define TOPH 36
#define NAVH 56
#define NAVY (H - NAVH)
#define RGB(r,g,b) (((unsigned)(r)<<16)|((unsigned)(g)<<8)|(unsigned)(b))
static const unsigned *as_c = as_roles[0][0];   // i colori di adesso: li sceglie tema.h
#define C(ruolo) as_c[C_##ruolo]                // C(PRIMARY), C(ON_SURFACE)...: l'elenco e' in tema_dati.h

static unsigned *fb, bb[PIXN];                  // fb: lo schermo vero; bb: la copia in cui si disegna
static int cx0, cy0, cx1, cy1;                  // ritaglio corrente [x0,x1) [y0,y1)

// ------------------------------------------------------------ utilita'
static int imin(int a, int b) { return a < b ? a : b; }
static int imax(int a, int b) { return a > b ? a : b; }
static int iabs(int v) { return v < 0 ? -v : v; }
static long now_ms(void)                        // usare solo differenze
{
    struct { long long s, ns; } t = {0, 0};
    my_syscall2(__NR_clock_gettime64, 1, &t);
    return (long)((unsigned long)t.s * 1000u + (unsigned long)t.ns / 1000000u);
}
#ifdef UI_TEST
static long wall_fix;
#endif
static long wall(void)                          // secondi dal 1970 (ora locale: vedi ora.py)
{
#ifdef UI_TEST
    if (wall_fix) return wall_fix;
#endif
    struct { long long s, ns; } t = {0, 0};
    my_syscall2(__NR_clock_gettime64, 0, &t);
    return (long)t.s;
}
static int rdfile(const char *p, char *b, int max)
{
    int n = 0, r, fd = open(p, O_RDONLY | O_CLOEXEC);
    if (fd >= 0) { while (n < max - 1 && (r = read(fd, b + n, max - 1 - n)) > 0) n += r; close(fd); }
    b[n] = 0;
    return n;
}
static const char *skip(const char *s, int n)   // salta n campi separati da spazi
{
    while (n-- > 0) { while (*s == ' ') s++; while (*s && *s != ' ') s++; }
    while (*s == ' ') s++;
    return s;
}
static unsigned long num(const char *s)
{
    unsigned long v = 0;
    while (*s && (*s < '0' || *s > '9')) s++;
    while (*s >= '0' && *s <= '9') v = v * 10 + *s++ - '0';
    return v;
}
static unsigned long key(const char *t, const char *k) { const char *p = strstr(t, k); return p ? num(p + strlen(k)) : 0; }
static void hhmm(char *o, long s) { int h = s / 3600 % 100, m = s / 60 % 60; o[0]='0'+h/10; o[1]='0'+h%10; o[2]=':'; o[3]='0'+m/10; o[4]='0'+m%10; o[5]=0; }

// ------------------------------------------------------------ disegno
#include "neon.h"
static void fill(int x, int y, int w, int h, unsigned c)
{
    int x1 = imin(x + w, cx1), y1 = imin(y + h, cy1);
    x = imax(x, cx0); y = imax(y, cy0);
    if (x < x1) for (; y < y1; y++) set32(bb + y * W + x, c, x1 - x);
}
static void fill_a(int x, int y, int w, int h, unsigned c, int a)
{
    int x1 = imin(x + w, cx1), y1 = imin(y + h, cy1);
    if (a >= 256) { fill(x, y, w, h, c); return; }
    x = imax(x, cx0); y = imax(y, cy0);
    if (x < x1 && a > 0) for (; y < y1; y++) mix32(bb + y * W + x, c, a, x1 - x);
}
// Copertura (0..256) del pixel i,j di un angolo di raggio r, bordo sfumato.
static int cover(int r, int a, int b)
{
    int in = 0, k, l;
    for (k = 0; k < 8; k++) for (l = 0; l < 8; l++) {
        int dx = r * 16 - (a * 16 + l * 2 + 1), dy = r * 16 - (b * 16 + k * 2 + 1);
        in += dx * dx + dy * dy <= r * r * 256;
    }
    return in * 4;
}
// Gli angoli sono precalcolati per ogni raggio fino a RMAX (0..255 per pixel); la tabella di r comincia dopo quelle piu' piccole.
#define RMAX 32
static unsigned char co_t[RMAX * (RMAX + 1) * (2 * RMAX + 1) / 6]; static char co_ok[RMAX + 1];
static const unsigned char *corner(int r)
{
    unsigned char *t = co_t + (r - 1) * r * (2 * r - 1) / 6; int i, j;
    if (!co_ok[r]) { for (j = 0; j < r; j++) for (i = 0; i < r; i++) t[j * r + i] = imin(255, cover(r, i, j)); co_ok[r] = 1; }
    return t;
}
static int isqrt(int v) { int r = 0, b; for (b = 1 << 11; b; b >>= 1) if ((r + b) * (r + b) <= v) r += b; return r; }
static void dot(int x, int y, unsigned c, int a) { if (x >= cx0 && x < cx1 && a > 0) { unsigned *p = bb + y * W + x; *p = a >= 256 ? c : mix(*p, c, a); } }      // y e' gia' dentro
static void rrect(int x, int y, int w, int h, int r, unsigned c, int a)         // r: 4, 8, 12, 16, 28 o meta' del lato (pillola)
{
    int i, i0, j, k, v; const unsigned char *t;
    if (w <= 0 || h <= 0 || a <= 0 || x >= cx1 || y >= cy1 || x + w <= cx0 || y + h <= cy0) return;
    r = imax(0, imin(r, imin(w, h) / 2)); fill_a(x, y + r, w, h - 2 * r, c, a);
    if (!r) return;
    t = r <= RMAX ? corner(r) : 0;
    for (j = 0; j < r; j++) {
        int yy[2] = {y + j, y + h - 1 - j}, in = (yy[0] >= cy0 && yy[0] < cy1) | (yy[1] >= cy0 && yy[1] < cy1) << 1;
        if (!in) continue;
        i0 = t ? 0 : imax(0, r - 1 - isqrt(r * r - (r - 1 - j) * (r - 1 - j)));       // raggi piu' grandi: si calcolano solo i pixel sul bordo
        for (i = i0; i < r && (v = t ? t[j * r + i] : imin(255, cover(r, i, j))) < 255; i++) if (v)
            for (k = 0; k < 2; k++) if (in >> k & 1) { int q = (v + (v >> 7)) * a >> 8; dot(x + i, yy[k], c, q); dot(x + w - 1 - i, yy[k], c, q); }
        for (k = 0; k < 2; k++) if (in >> k & 1) fill_a(x + i, yy[k], w - 2 * i, 1, c, a);
    }
}
static void edge(int x, int y, int w, int h, int r, int t, unsigned c)          // solo il contorno, spesso t (r al massimo RMAX)
{
    int i, j, k; const unsigned char *o, *n;
    if (w <= 0 || h <= 0 || x >= cx1 || y >= cy1 || x + w <= cx0 || y + h <= cy0) return;
    if (2 * t >= imin(w, h)) { rrect(x, y, w, h, r, c, 256); return; }          // cosi' piccola che dentro non resta niente
    r = imax(0, imin(RMAX, imin(r, imin(w, h) / 2))); o = corner(r); n = r > t ? corner(r - t) : 0;
    fill(x + r, y, w - 2 * r, t, c); fill(x + r, y + h - t, w - 2 * r, t, c); fill(x, y + r, t, h - 2 * r, c); fill(x + w - t, y + r, t, h - 2 * r, c);
    for (j = 0; j < r; j++) for (k = 0; k < 2; k++) {
        int yy = k ? y + h - 1 - j : y + j; if (yy < cy0 || yy >= cy1) continue;
        for (i = 0; i < r; i++) { int v = o[j * r + i] - (n && i >= t && j >= t ? n[(j - t) * (r - t) + i - t] : 0); if (v > 0) { v += v >> 7; dot(x + i, yy, c, v); dot(x + w - 1 - i, yy, c, v); } }
    }
}
static const struct glyph *find(const struct font *f, int cp)
{
    int i;
    if (cp >= 0xE000 && cp < 0xE000 + f_sy.n) return f_sy.g + cp - 0xE000;      // un simbolo (font_sy.h), uguale in tutti i caratteri
    if (f->g->cp != 32) { for (i = 0; i < f->n; i++) if (f->g[i].cp == cp) return f->g + i; return f->g; }      // f_num e f_mid: solo cifre
    if (cp >= 32 && cp < 127) return f->g + cp - 32;
    if (cp >= 160 && cp < 256) return f->g + 95 + cp - 160;
    for (i = 191; i < f->n; i++) if (f->g[i].cp == cp) return f->g + i;
    return f->g + '?' - 32;
}
static void glyph(const struct font *f, const struct glyph *g, int x, int base, unsigned c)
{
    int gx = x + g->x, gy = base - g->y, j;
    int x0 = imax(gx, cx0), x1 = imin(gx + g->w, cx1), y0 = imax(gy, cy0), y1 = imin(gy + g->h, cy1);
    for (j = y0; j < y1; j++) {
        const unsigned char *s = f->px + g->off + (j - gy) * g->w - gx;
        unsigned *p = bb + j * W;
        if (x0 < x1) testo32(p + x0, s + x0, c, x1 - x0);
    }
}
static int utf8(const char **s)
{
    const unsigned char *p = (const unsigned char *)*s; int c = *p++;
    if (c >= 0xE0 && p[0] && p[1]) { c = (c & 15) << 12 | (p[0] & 63) << 6 | (p[1] & 63); p += 2; }
    else if (c >= 0xC0 && p[0]) { c = (c & 31) << 6 | (*p++ & 63); }
    *s = (const char *)p;
    return c;
}
static int width(const struct font *f, const char *s) { int w = 0; while (*s) w += find(f, utf8(&s))->adv; return w; }
static int text(const struct font *f, int x, int y, const char *s, unsigned c)      // y = cima della riga
{
    while (*s) {
        int cp = utf8(&s); const struct glyph *g = find(f, cp);
        if (cp >= 0xE000 && cp < 0xE000 + f_sy.n) glyph(&f_sy, g, x, y + (f->h - 24) / 2 + 24, c); else glyph(f, g, x, y + f->asc, c);
        x += g->adv;
    }
    return x;
}
static void textc(const struct font *f, int x, int y, int w, int h, const char *s, unsigned c)
{ text(f, x + (w - width(f, s)) / 2, y + (h - f->h) / 2, s, c); }
static void textr(const struct font *f, int x1, int y, const char *s, unsigned c) { text(f, x1 - width(f, s), y, s, c); }
static const char *clip(const struct font *f, const char *s, int w)      // accorcia con i puntini quel che non ci sta
{
    static char o[256]; int l;
    strlcpy(o, s, sizeof o - 4); l = strlen(o);
    if (width(f, o) <= w) return o;
    do { while (l > 0 && (o[l-1] & 0xC0) == 0x80) l--; if (l > 0) l--; strcpy(o + l, "…"); } while (l > 0 && width(f, o) > w);
    return o;
}

static const struct glyph *nfind(int c) { int i; for (i = 0; i < f_num.n; i++) if (f_num.g[i].cp == c) return f_num.g + i; return f_num.g; }       // le cifre grandi
static void disk(int cx, int cy, int r, unsigned c) { rrect(cx - r, cy - r, 2 * r, 2 * r, r, c, 256); }

// ------------------------------------------------------------ date
static long d_from(int y, int m, int d)         // giorni dal 1/1/1970
{
    int e; unsigned yoe, doy, doe; y -= m <= 2; e = (y < 0 ? y - 399 : y) / 400; yoe = y - e * 400; doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1; doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return e * 146097L + (long)doe - 719468;
}
static void d_civil(long z, int *y, int *m, int *d)
{
    long e; unsigned doe, yoe, doy, mp; z += 719468; e = (z < 0 ? z - 146096 : z) / 146097; doe = z - e * 146097; yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; doy = doe - (365 * yoe + yoe / 4 - yoe / 100); mp = (5 * doy + 2) / 153;
    *d = doy - (153 * mp + 2) / 5 + 1; *m = mp < 10 ? mp + 3 : mp - 9; *y = yoe + e * 400 + (*m <= 2);
}
static int d_wd(long day) { return ((day + 3) % 7 + 7) % 7; }       // 0 = lunedi' (il 1/1/1970 era giovedi'); vale anche prima del 1970
static long today(void) { return wall() / 86400; }
static char *two(char *o, int v) { *o++ = '0' + v / 10 % 10; *o++ = '0' + v % 10; return o; }

static void mmss(char *o, int n, int ms)
{ int s = ms / 1000; if (s >= 3600) snprintf(o, n, "%d:%d%d:%d%d", s / 3600, s / 600 % 6, s / 60 % 10, s % 60 / 10, s % 10); else snprintf(o, n, "%d:%d%d", s / 60, s % 60 / 10, s % 10); }   // %02d qui mette uno spazio

// ------------------------------------------------------------ zone da ridisegnare
static struct { int x0, y0, x1, y1; } dr[16];
static int ndr;
static void inval(int x, int y, int w, int h)
{
    int i, x1 = imin(x + w, W), y1 = imin(y + h, H);
    x = imax(x, 0); y = imax(y, 0);
    if (x >= x1 || y >= y1) return;
again:
    for (i = 0; i < ndr; i++)                   // unisce le zone che si toccano
        if ((x <= dr[i].x1 && x1 >= dr[i].x0 && y <= dr[i].y1 && y1 >= dr[i].y0) || ndr == 16) {
            x = imin(x, dr[i].x0); y = imin(y, dr[i].y0); x1 = imax(x1, dr[i].x1); y1 = imax(y1, dr[i].y1);
            dr[i] = dr[--ndr];
            goto again;
        }
    dr[ndr].x0 = x; dr[ndr].y0 = y; dr[ndr].x1 = x1; dr[ndr].y1 = y1; ndr++;
}
static void inval_all(void) { ndr = 0; inval(0, 0, W, H); }
static void px_secondo(int ora);                 // anima.h: libera la foto tenuta da parte
#include "tema.h"

// ------------------------------------------------------------ stato
enum { S_HOME, S_TERM, S_MON, S_SYS, S_FILE, S_DRAW, S_NOTE, S_NET, S_WEB, S_VID, S_CALC, S_WIFI, S_CLOCK, S_PHOTO, S_CAL, S_MUSIC, S_BOOKS, S_READ, S_AGENDA, S_VIDEOS, S_GAMES, S_GAME, S_METEO, S_MAPS, S_NEWS, S_WIKI, S_LIB, S_CHECK, S_POD, S_FIND, S_MAIL, S_COMP, S_MACC, S_CONT, S_TABS, S_FILM, S_STORE, S_LOOK, S_WSET, S_NOTES, S_APP = 100 };
static int scr = S_HOME;
static int show_cur, fast_chg;                  // impostazioni (RUNDIR/ui.conf)
static int mt_md, mt_indietro;                  // il movimento in corso, e se si sta tornando (moto.h)
static int mt_poco;                             // "Riduci movimento", in Aspetto (moto.h)
static int pc_off;                              // "Accesso dal PC" spento in Rete: dal cavo non si entra (bin/entra)
static long t_ms;                               // istante del giro corrente
static int flip, locked;                        // lo schermo e' capovolto; c'e' la schermata di blocco (lock.h)

enum { B_NONE, B_HOME, B_BACK, B_TERM, B_MON, B_SYS, B_KBD, B_FONT, B_CLEAR, B_BOTTOM,
       B_SORT, B_KILL, B_CURSOR, B_CALIB, B_RTOUCH, B_RUI, B_YES, B_NO,
       B_FILE, B_DRAW, B_NOTE, B_NET, B_NKBD, B_NNEW, B_NOPEN, B_NDEL, B_UNDO, B_DNEW, B_DOPEN, B_DSAVE, B_ERASE,
       B_FDOC, B_FOPEN, B_FCOPY, B_FDEL, B_WEB, B_PING, B_NAVI, B_WFWD, B_WREL, B_WADDR, B_WHOME, B_WFAV, B_WCLR, B_WGO,
       B_TUBE, B_CALC, B_VPAUSE, B_VM10, B_VP10, B_VSND, B_VSIZE,
       B_WIFI, B_WFSCAN, B_WFOFF, B_WFGO, B_WFDEL, B_PCIN, B_CKEY = 60,
       B_POWER = 80, B_PSLEEP, B_PBOOT, B_POFF, B_AUTOS, B_VOLT, B_COL = 90, B_SIZE = 100,
       B_CLOCK = 104, B_PHOTO, B_AUTOBL, B_ROT, B_LOCK, B_RING, B_CTAB, B_CACT = B_CTAB + 4, B_PHP = B_CACT + 8, B_PHN, B_PHDEL, B_FAST, B_FARC,
       B_MUSIC = 130, B_MPREV, B_MPLAY, B_MNEXT, B_MSHUF, B_LIBRI, B_BPREV, B_BNEXT, B_BFM, B_BFP, B_BTHEME, B_AGENDA, B_APREV, B_ANEXT, B_ATODAY, B_ANEW, B_ADEL,
       B_CCWIFI, B_CCROT, B_CCABL, B_CCSLEEP, B_CCLOCK, B_CCSYS, B_CCPOWER, B_CCMUSIC, B_CCPREV, B_CCPLAY, B_CCNEXT, B_CCWARM, B_VIDEOS, B_GAMES, B_GNEW, B_GFLAG, B_PHWALL, B_PHSHOW, B_GM, B_SWMODE = B_GM + 8, B_METEO, B_WXCITY, B_WXREF, B_MAPS, B_MCERCA, B_MPIU, B_MMENO, B_MRADIO, B_NEWS, B_WIKI, B_NWREF, B_WKFIELD, B_WKSEARCH, B_BWEB, B_GUNDO, B_GLEV, B_WREAD, B_LIB, B_LBTOP, B_BKDEL, B_PFTXT, B_PFPAG, B_IXOPEN, B_IXFIND, B_IXCH, B_IXBACK, B_BKEEP, B_WKDICT, B_CHECK = B_WKDICT + 3, B_POD, B_PDMINE, B_PDFOL, B_TMQ, B_NLIST, B_FIND, B_FDFIELD, B_FDGO, B_SG = B_FDGO + 5, B_CM = B_SG + 3, B_NUNDO = B_CM + 11, B_CPST, B_CURL,
       B_FM, B_POSTA = B_FM + 12, B_POREF, B_POFIND, B_POMORE, B_PONEW, B_POSEL, B_POALL, B_POSEEN, B_PODEL, B_POACC, B_MSUP, B_MSDN, B_MSRE, B_MSALL, B_MSFW, B_MSMORE, B_MSDEL, B_MSUNR, B_MSADD, B_MSORIG, B_MSANX, B_MSATT, B_MSOPEN, B_MSSAVE,
       B_CPSEND, B_CPATT, B_CPCC, B_CPDEL, B_CPNEW, B_ACSAVE, B_ACDEL, B_CONT, B_CONEW, B_COEDIT, B_COSAVE, B_CODEL, B_FSEND, B_FNOPICK, B_PHSEND, B_DLOPEN, B_DLSAVE, B_WTAB, B_WTNEW, B_DLNO, B_STORE, B_STREF, B_STALL, B_STTAB, B_STGO = B_STTAB + 3, B_STDEL, B_STOPEN, B_GUIDE, B_LOOK, B_LKMODE, B_LKICON = B_LKMODE + 3, B_LKHOUR = B_LKICON + 2, B_LKRESET = B_LKHOUR + 4, B_LKHUE, B_CCDARK = B_LKHUE + 9, B_LKPHOTO, B_ACC, B_ACCIN, B_ACCOUT, B_ACCNV, B_ACCSV, B_PIN = B_ACCSV + 9, B_KEY = 340, B_ROW = 420, B_APP = 2000 };       // da B_APP e da S_APP: i numeri delle app nuove (vedi il README di AppStorEight)
enum { ST_NORM, ST_ACC, ST_RED, ST_KEY, ST_MOD, ST_ON, ST_TILE, ST_ROW, ST_SW, ST_OFF,          // tonale; pieno; pericoloso; tasto; tasto speciale; scelto; app della Home; area da toccare che si disegna da sola (ROW, SW); non si puo'
       ST_OUT, ST_TXT, ST_ICO, ST_FIND, ST_CHIP, ST_CHON, ST_FAB, ST_DIS };                      // contornato; solo testo; solo simbolo, tondo; casella di ricerca; etichetta da scegliere, e scelta; il pulsante che sta sopra al contenuto; solo testo, ma adesso non si puo'
struct btn { short x, y, w, h, id, st; const char *lab; };
static struct btn B[160];
static int nb;
static int press, press_in, flash; static long flash_t;
static int cc_on, sl_who, nbs, nbd, gst;          // centro di controllo (cc.h) e gesti dai bordi; dove cominciano i bottoni del centro e quelli di un dialogo
static int rc_on; static void rc_keep(int to);   // app recenti (recent.h)
static void rt_go(int s); static int rt_here(void); static int rt_thru;       // "Indietro" verso l'app da cui si viene (torna.h)
static void cc_inval(void); static void cc_close(void); static void cc_layout(void);
static int wifi_on(void);
static struct btn *btn(int id) { int i; for (i = 0; i < nb; i++) if (B[i].id == id) return B + i; return 0; }
static void add(int id, int x, int y, int w, int h, int st, const char *lab)
{ if (nb < 160) { struct btn b = {x, y, w, h, id, st, lab}; B[nb++] = b; } }
// Barra in basso: posizioni pensate per 292-1016; in verticale Home e Indietro si stringono e il resto si adatta.
static int nvx(int x) { return PORT ? 134 + (x - 292) * 626 / 724 : x; }
static int down_on(int id) { return (press == id && press_in) || flash == id; }           // il dito e' su questo bottone
static void nav(int id, int x, int w, int st, const char *lab) { add(id, nvx(x), NAVY + 6, nvx(x + w) - nvx(x), 44, st, lab); }
static void nav_inval(int x, int w) { inval(nvx(x), NAVY + 6, nvx(x + w) - nvx(x), 44); }
static void inval_btn(int id) { struct btn *b = btn(id); if (b) inval(b->x, b->y, b->w, b->h); }
static int touch_btn(int from, int x, int y)    // il dito si posa: il pulsante che c'e' sotto. I piccoli si toccano comunque per 48 pixel, quelli della barra in basso per tutta la sua altezza
{
    int i, k;
    for (k = 0; k < 2; k++) for (i = from; i < nb; i++) {
        struct btn *b = B + i; int own = !k || b->st == ST_ROW || b->st == ST_SW, e = own ? 0 : imax(0, 49 - b->h) / 2, f = own ? 0 : imax(0, 49 - b->w) / 2;
        if (b->st == ST_OFF || b->st == ST_DIS || x < b->x - f || x >= b->x + b->w + f || (b->y >= NAVY ? y < NAVY : y < b->y - e || y >= b->y + b->h + e)) continue;
        press = b->id; press_in = 1; inval_btn(press); return 1;
    }
    return 0;
}
static int sg_on(void);
#define KBH 296
#define KBY (NAVY - KBH - (sg_on() ? 46 : 0))   // sopra i tasti c'e' la riga delle parole suggerite (sugg.h)
#include "pezzi.h"

#include "mod.h"
static struct { const char *title, *l1; char l2[96]; const char *yes; int act, danger; void (*more)(void); int tall; } dlg; static int dlg_on;     // more: dispone altri bottoni, che arrivano ad action(); tall: quanto e' piu' alto
static char toast[96]; static long toast_t; static int toast_v;       // toast_v: 0 = testo, altrimenti barra del volume
static int toast_up(void);                      // web.h: sopra la striscia di un file che si scarica
static void toast_inval(void) { inval(162 + OX, H - 188, 700, 120); }
static void say(const char *s) { strlcpy(toast, s, sizeof toast); toast_v = 0; toast_t = t_ms; toast_inval(); }
static int ap_want(const char *name);           // store.h: quello che si chiede lo fa un'app che non c'e'

// ------------------------------------------------------------ dati di sistema
static int cpu_pct, ram_pct; static unsigned long mem_tot, mem_used, net_rx, net_tx, uptime_s;
static int usb_up; static char ip[20];
struct proc { int pid, ppid, cpu; unsigned long rss, tick, start; char st, name[20]; };
static unsigned long cpu_ticks(const char *s)   // tick totali, dalla prima riga di /proc/stat
{ unsigned long t = 0; int i; for (i = 1; i <= 8; i++) t += num(skip(s, i)); return t; }

static int parse_stat(int pid, struct proc *p)
{
    char f[64], b[512], *e, *q; const char *r; int n;
    snprintf(f, sizeof f, PROCDIR "/%d/stat", pid);
    if (!rdfile(f, b, sizeof b) || !(q = strchr(b, '(')) || !(e = strrchr(b, ')'))) return -1;
    n = imin(e - q - 1, (int)sizeof p->name - 1);
    memcpy(p->name, q + 1, n); p->name[n] = 0;
    r = e + 2; p->pid = pid; p->st = *r;
    p->ppid = num(skip(r, 1)); p->tick = num(skip(r, 11)) + num(skip(r, 12));
    p->start = num(skip(r, 19)); p->rss = num(skip(r, 21)) * 4;
    return 0;
}
// Batteria e luminosita': solo col kernel 6.12; altrimenti bat = -1 e bl_max = 0.
static int bat = -1, bat_mv, bat_dc, bl_max, bl_now, bl_dim; static char bat_st;       // bat_st: C in carica, D in uso, F piena
static int sysint(const char *p) { char b[32]; b[0] = 0; return rdfile(p, b, sizeof b) > 0 && (b[0] == '-' || (b[0] >= '0' && b[0] <= '9')) ? atoi(b) : -1; }
static int exists(const char *p);
static void bat_read(void)
{
    static unsigned long ok; char b[80]; int v;
    // Il chip della batteria risponde in 0,1 s: per non fermare lo schermo lo legge usb-guardia, ogni 15 s circa, e lascia
    // qui "secondi carica stato tensione temperatura". Se il file manca o e' vecchio si legge direttamente.
    if (rdfile(RUNDIR "/batteria", b, sizeof b) > 9 && strchr(b, '\n')) {
        unsigned long t = num(b); if (t <= uptime_s + 1 && uptime_s < t + 45) { ok = uptime_s; bat = imin(100, num(skip(b, 1))); bat_st = *skip(b, 2); bat_mv = num(skip(b, 3)) / 1000; bat_dc = atoi(skip(b, 4)); return; }
    }
    else if (ok && uptime_s < ok + 45 && exists(RUNDIR "/batteria")) return;       // lo sta riscrivendo proprio ora
    v = sysint(BATT "capacity");
    bat = v > 100 ? 100 : v; if (bat < 0) return;
    b[0] = 0; rdfile(BATT "status", b, sizeof b); bat_st = b[0];
    bat_mv = sysint(BATT "voltage_now") / 1000; bat_dc = sysint(BATT "temp");
}
static void bl_write(int v)
{
    char b[16]; int fd = open(BLDEV "brightness", O_WRONLY | O_CLOEXEC), n = snprintf(b, sizeof b, "%d\n", v);
    if (fd >= 0) { write(fd, b, n); close(fd); }
}
static int abl_active(void); static int abl_ofs;
// Audio: lo suona /bin/suono (sorgenti/audio); qui si sceglie solo il volume, da 0 a VMAX, in RUNDIR/suono.vol.
#define VMAX 16
static int vol = 10, muted, sw_mute; static void save_conf(void); static void save_ints(const char *p, const int *v, int n);
static void vol_out(void) { int v = muted ? 0 : vol; save_ints(RUNDIR "/suono.vol", &v, 1); }     // muto: la levetta laterale
static int snd_state(void)                      // -1 servizio assente, 0 errore, 1 pronto
{ char b[16]; return !rdfile(RUNDIR "/suono.stato", b, sizeof b) ? -1 : b[0] != 'e'; }
static void sl_inval(void); static void snd_test(void); static void vol_step(int d)
{
    vol = imax(0, imin(VMAX, vol + d)); vol_out(); save_conf();
    if (snd_state() < 0) say("Audio non disponibile"); else if (muted) say("Audio muto (levetta laterale)"); else { say("Volume"); toast_v = vol + 1; }
    cc_inval();
    sl_inval();
}
static void sample(void)
{
    static char b[4096]; static unsigned long o_all, o_idle, o_rx, o_tx; static int first = 1;
    unsigned long all, idle, dt, v; const char *p;
    rdfile(PROCDIR "/uptime", b, sizeof b); uptime_s = num(b);
    rdfile(PROCDIR "/stat", b, sizeof b);
    all = cpu_ticks(b);
    idle = num(skip(b, 4)) + num(skip(b, 5));
    dt = first ? 0 : all - o_all;
    cpu_pct = dt ? 100 - (int)imin(100, (idle - o_idle) * 100 / dt) : 0;
    o_all = all; o_idle = idle;
    rdfile(PROCDIR "/meminfo", b, sizeof b);
    mem_tot = key(b, "MemTotal:"); v = key(b, "MemAvailable:"); mem_used = mem_tot > v ? mem_tot - v : 0;
    ram_pct = mem_tot ? mem_used * 100 / mem_tot : 0;
    rdfile(PROCDIR "/net/dev", b, sizeof b);
    if ((p = strstr(b, "usb0:"))) {
        unsigned long rx = num(skip(p + 5, 0)), tx = num(skip(p + 5, 8));
        net_rx = first ? 0 : rx - o_rx; net_tx = first ? 0 : tx - o_tx; o_rx = rx; o_tx = tx;
    } else net_rx = net_tx = 0;
    rdfile(SYSDIR "/net/usb0/carrier", b, sizeof b); usb_up = b[0] == '1';
    if (first || uptime_s % 15 == 0) bat_read();
    {   struct { char n[16]; unsigned short fam, port; unsigned char a[4]; char pad[24]; } rq;
        int s = my_syscall3(__NR_socket, 2, 2, 0);
        memset(&rq, 0, sizeof rq); strcpy(rq.n, "usb0"); rq.fam = 2; ip[0] = 0;
        if (s >= 0) { if (my_syscall3(__NR_ioctl, s, 0x8915, &rq) == 0)
                          snprintf(ip, sizeof ip, "%d.%d.%d.%d", rq.a[0], rq.a[1], rq.a[2], rq.a[3]);
                      close(s); } }
    first = 0;
}

// ------------------------------------------------------------ scorrimento con inerzia
struct scroll { int x, y, w, h, pos, max, v, dir; };            // dir=-1: cresce verso il basso
static void el_segna(void);                     // moto.h: la barretta si vede di nuovo
static int scroll_to(struct scroll *s, int p) { p = imax(0, imin(p, s->max)); if (p == s->pos) return 0; s->pos = p; el_segna(); inval(s->x, s->y, s->w, s->h); return 1; }
static struct scroll *scroller(void);
static struct scroll *scroll_at(int x, int y)
{
    struct scroll *s = scroller();
    return s && !dlg_on && x >= s->x && x < s->x + s->w && y >= s->y && y < s->y + s->h ? s : 0;
}

// ------------------------------------------------------------ tastiera (US, 15 unita' per riga)
static int kbd_on = 1, tsz = 1, shift, ctrl;    // kbd_on e tsz: tastiera e corpo del Terminale, restano nelle impostazioni; shift: 1 = una lettera, 2 = fisso
static int sg_on(void); static int kb_on(void);
#define KU (PORT ? 50 : 67)                     // larghezza di un tasto
enum { K_SHIFT = 1, K_CTRL, K_UP, K_DOWN, K_LEFT, K_RIGHT, K_INT, K_HIDE, K_DEL = 14 };    // mai 9, 13 o 27: sono Tab, Invio, Esc
struct keydef { short w; unsigned short a, b; const char *lab; };    // w in quarti di unita'; a<32 e lab: speciale
static const struct keydef k_us[] = {
    {4,'`','~'},{4,'1','!'},{4,'2','@'},{4,'3','#'},{4,'4','$'},{4,'5','%'},{4,'6','^'},{4,'7','&'},{4,'8','*'},{4,'9','('},{4,'0',')'},{4,'-','_'},{4,'=','+'},{8,127,127,SY_backspace},{0},
    {6,'\t','\t',"Tab"},{4,'q','Q'},{4,'w','W'},{4,'e','E'},{4,'r','R'},{4,'t','T'},{4,'y','Y'},{4,'u','U'},{4,'i','I'},{4,'o','O'},{4,'p','P'},{4,'[','{'},{4,']','}'},{6,'\\','|'},{0},
    {7,K_CTRL,0,"Ctrl"},{4,'a','A'},{4,'s','S'},{4,'d','D'},{4,'f','F'},{4,'g','G'},{4,'h','H'},{4,'j','J'},{4,'k','K'},{4,'l','L'},{4,';',':'},{4,'\'','"'},{9,'\r','\r',"Invio"},{0},
    {8,K_SHIFT,0,SY_shift},{4,'z','Z'},{4,'x','X'},{4,'c','C'},{4,'v','V'},{4,'b','B'},{4,'n','N'},{4,'m','M'},{4,',','<'},{4,'.','>'},{4,'/','?'},{4,'~','~'},{4,K_UP,0,SY_keyboard_arrow_up},{4,K_DEL,0,"Canc"},{0},
    {6,27,27,"Esc"},{4,'|','|'},{6,K_INT,0,"^C"},{28,' ',' '},{4,K_HIDE,0,SY_keyboard_hide},{4,K_LEFT,0,SY_keyboard_arrow_left},{4,K_DOWN,0,SY_keyboard_arrow_down},{4,K_RIGHT,0,SY_keyboard_arrow_right},{0},
};
static const struct keydef k_it[] = {            // Note: disposizione italiana
    {4,'\\','|'},{4,'1','!'},{4,'2','"'},{4,'3',0xA3},{4,'4','$'},{4,'5','%'},{4,'6','&'},{4,'7','/'},{4,'8','('},{4,'9',')'},{4,'0','='},{4,'\'','?'},{4,0xEC,'^'},{8,127,127,SY_backspace},{0},
    {6,'\t','\t',"Tab"},{4,'q','Q'},{4,'w','W'},{4,'e','E'},{4,'r','R'},{4,'t','T'},{4,'y','Y'},{4,'u','U'},{4,'i','I'},{4,'o','O'},{4,'p','P'},{4,0xE8,0xE9},{4,'+','*'},{6,0xF9,0xA7},{0},
    {7,'@','#'},{4,'a','A'},{4,'s','S'},{4,'d','D'},{4,'f','F'},{4,'g','G'},{4,'h','H'},{4,'j','J'},{4,'k','K'},{4,'l','L'},{4,0xF2,0xE7},{4,0xE0,0xB0},{9,'\r','\r',"Invio"},{0},
    {8,K_SHIFT,0,SY_shift},{4,'z','Z'},{4,'x','X'},{4,'c','C'},{4,'v','V'},{4,'b','B'},{4,'n','N'},{4,'m','M'},{4,',',';'},{4,'.',':'},{4,'-','_'},{4,'<','>'},{4,K_UP,0,SY_keyboard_arrow_up},{4,K_DEL,0,"Canc"},{0},
    {6,'/','['},{4,':',']'},{6,'{','}'},{4,'~','`'},{24,' ',' '},{4,K_HIDE,0,SY_keyboard_hide},{4,K_LEFT,0,SY_keyboard_arrow_left},{4,K_DOWN,0,SY_keyboard_arrow_down},{4,K_RIGHT,0,SY_keyboard_arrow_right},{0},
};
#define ITKB (!(A->flags & APP_USKB))
#define keys (ITKB ? k_it : k_us)
#define NKEYS ((int)(ITKB ? sizeof k_it / sizeof k_it[0] : sizeof k_us / sizeof k_us[0]))
static int special(const struct keydef *k) { return k->lab && k->a != 127 && k->a != '\t' && k->a != '\r' && k->a != 27; }
static int sh_man, sh_keep;                     // sh_man: la maiuscola l'ha chiesta chi scrive, e vale anche per cifre e segni; sh_keep: messa adesso, vale per il prossimo tasto
static int sh_on(const struct keydef *k) { return shift && (sh_man || (k->a >= 'a' && k->a <= 'z')); }
static void sh_press(void) { if (shift == 1 && !sh_man) shift = 0; else { shift = (shift + 1) % 3; sh_man = 1; } inval(0, NAVY - KBH, W, KBH); }
static int modifier(int i) { return special(keys + i) && (keys[i].a == K_SHIFT || keys[i].a == K_CTRL); }
static int d_x, d_y;                             // dove e' iniziato il tocco
static int tx, ty, drag; static struct scroll *d_sc;
static int nb; static int kb_on(void); static void add(int id, int x, int y, int w, int h, int st, const char *lab);
static void action(int id); static void layout(void);
#include "clip.h"
static void pipe_sig(int ignora) { long a[5] = {ignora, 0, 0, 0, 0}; my_syscall4(__NR_rt_sigaction, 13, a, 0, 8); }    // 1 = SIG_IGN, 0 = SIG_DFL
#include "apps.h"
#include "web.h"
static int next_pair(char **s, char **name, char **url, int max)  // la prossima riga "Nome|indirizzo" (http/https) di un file
{
    char *l, *e, *u; int n;
    for (l = *s; *l; l = e) {
        if ((e = strchr(l, '\n'))) *e++ = 0; else e = l + strlen(l);
        if (!(u = strchr(l, '|'))) continue;
        *u++ = 0; while (*u == ' ') u++; n = strlen(u); while (n && (u[n-1] == '\r' || u[n-1] == ' ')) u[--n] = 0;
        if (!*l || *l == '#' || (strncmp(u, "http://", 7) && strncmp(u, "https://", 8)) || n >= max) continue;
        *name = l; *url = u; *s = e; return 1;
    }
    *s = l; return 0;
}
static int m_shuf, r_last;                      // Musica: brani a caso, l'ultima radio. Restano nelle impostazioni
static void sf_set(const char *p);
#include "zoom.h"
#include "leggi.h"
#include "sfondo.h"
#include "wifi.h"
#include "power.h"
static void sleep_off(void); static void ck_status(char *o, int n);
#include "sens.h"
#include "lock.h"
#include "clock.h"
#include "form.h"
#include "sugg.h"
#include "check.h"
#include "find.h"
#include "down.h"
_Static_assert(B_LKPHOTO < B_KEY && B_LKHUE + AS_ACC <= B_CCDARK && B_KEY + sizeof k_it / sizeof k_it[0] < B_ROW && FM_N <= B_POSTA - B_FM && B_CM + CM_N <= B_NUNDO && B_WFDEL < B_CKEY && B_CKEY + 20 <= B_COL, "identificativi dei bottoni");
static int kb_on(void) { return scr == S_WEB ? w_kbd || w_edit : scr == S_WIFI ? wf_sel >= 0 : scr == S_READ ? ix_edit : scr == S_FIND ? fd_edit : fm_on >= 0 ? 1 : A->kb() || (N_SCR && n_kbd && !n_ro); }
static struct scroll *scroller(void)
{ return scr == S_FILE ? &sc_file : N_SCR ? &sc_note : scr == S_READ ? ix_on && (!bk_img || ix_n) ? &sc_ix : 0 : scr == S_FIND ? &sc_fd : A->scroller(); }
static void note_key(const struct keydef *k)
{
    int ch = !special(k) || k->a == K_DEL;      // cambia il testo
    if (n_sa >= 0 && ch) { nu_snap(1); n_seldel(); if (k->a == 127 || k->a == K_DEL) return; }          // si scrive al posto di cio' che era scelto
    else if (n_sa >= 0 && k->a >= K_UP && k->a <= K_RIGHT) { nc = k->a == K_UP || k->a == K_LEFT ? n_sa : n_sb; n_unsel(); n_show(0); return; }
    else if (ch) nu_snap(0);
    if (!special(k) || k->a != K_SHIFT) n_unsel();
    if (special(k)) switch (k->a) {
        case K_SHIFT: sh_press(); return;
        case K_HIDE: n_kbd = 0; n_size(); inval_all(); return;
        case K_DEL: n_delete(nc); return;
        default: if (n_emb && k->a == K_UP && !n_line(nc)) fm_focus(fm_k - 1, -1); else n_move(k->a);          // dalla prima riga si sale ai campi
            return;
    }
    if (k->a == 127) n_delete(nc - 1); else if (k->a == '\r') n_enter(); else n_insert(sh_on(k) ? k->b : k->a);
    if (shift == 1) { shift = 0; inval(0, NAVY - KBH, W, KBH); }
}
static void key_do(const struct keydef *k, int c)       // un carattere (o 127, che cancella) nel campo in uso
{
    if (N_BODY) { nu_snap(0); if (c == 127) n_delete(nc - 1); else n_insert(c); return; }
    if (fm_on >= 0) { fm_key(k, 0, c); return; }
    (scr == S_WEB ? web_key : scr == S_WIFI ? wf_key : scr == S_READ ? ix_key : A->key)(k, 0, c);
}
static void send_key(int i)
{
    const struct keydef *k = keys + i;
    sh_keep = 0;
    if (sg_sp && !(special(k) && k->a == K_SHIFT)) {                        // la punteggiatura va attaccata alla parola appena suggerita
        int c = sh_on(k) ? k->b : k->a; sg_sp = 0;
        if (!special(k) && c && c < 128 && strchr(".,;:!?)", c) && sg_on()) { struct keydef d = {4, 127, 127, 0}; key_do(&d, 127); }
    }
    if (N_BODY) { note_key(k); return; }
    {
        if (special(k) && k->a == K_SHIFT) { sh_press(); return; }
        (fm_on >= 0 ? fm_key : scr == S_WEB ? web_key : scr == S_WIFI ? wf_key : scr == S_READ ? ix_key : scr == S_FIND ? fd_key : A->key)(k, special(k), sh_on(k) ? k->b : k->a);
        if (shift == 1 && !sh_keep) { shift = 0; inval(0, NAVY - KBH, W, KBH); }
    }
}

// ------------------------------------------------------------ disposizione dei bottoni
#include "copy.h"
static void ss_layout(void); static void ax_layout(void); static void draw_sys(void); static void ax_draw(void);
#include "icone.h"
static const struct { short id, o, hue; const char *l; const struct icon *ic; } home_f[] = {{B_NAVI, 10, 3, "Internet", &ic_public}, {B_NOTE, 110, 17, "Note", &ic_sticky_note_2}, {B_CLOCK, 160, 10, "Orologio", &ic_schedule},
    {B_FILE, 190, 14, "File", &ic_folder}, {B_NET, 200, 22, "Rete", &ic_lan}, {B_SYS, 210, 5, "Sistema", &ic_settings}};
static struct { short id, ord; const char *l; } home_t[AP_MAX]; static int home_n;
static void app_icon(int id, int x, int y, int s, int down)     // l'icona dell'app con quel bottone nella Home
{
    unsigned i; struct app *p = ap_tile(id);
    if (p) { app_fig(p->sym, p->hue, p->name, p->icon, x, y, s, down); return; }
    for (i = 0; i < sizeof home_f / sizeof home_f[0]; i++) if (home_f[i].id == id) app_fig(home_f[i].ic, home_f[i].hue, home_f[i].l, 0, x, y, s, down);
}
static void home_list(void)                     // le caselle della Home, in ordine
{
    int i, k, n = sizeof home_f / sizeof home_f[0], u = 0;
    for (i = 0; i < n; i++) if (!ap_tile(home_f[i].id)) { home_t[u].id = home_f[i].id; home_t[u].ord = home_f[i].o; home_t[u++].l = home_f[i].l; }
    for (i = 0; i < ap_n; i++) if (AP[i]->home && AP[i]->id && strcmp(AP[i]->id, "navigatore")) {      // quella sta dentro Internet (webconf.h)
        for (k = u++; k > 0 && home_t[k-1].ord > AP[i]->ord; k--) home_t[k] = home_t[k-1];
        home_t[k].id = AP[i]->home; home_t[k].ord = AP[i]->ord; home_t[k].l = AP[i]->tile ? AP[i]->tile : AP[i]->name;
    }
    home_n = u;
}
static void lay_dlg(void)
{
    int i;
    if (dlg.act == B_POWER) {
        add(B_PSLEEP, 262, 386, 245, 54, ST_ACC, SY_bedtime "  Sospendi"); add(B_PBOOT, 517, 386, 245, 54, ST_NORM, SY_restart_alt "  Riavvia");
        add(B_POFF, 262, 450, 245, 54, ST_RED, SY_power_settings_new "  Spegni"); add(B_NO, 517, 450, 245, 54, ST_NORM, "Annulla");
    } else if (dlg.more) dlg.more();
    else if (dlg.yes) { add(B_NO, 262, 440, 240, 60, ST_NORM, "Annulla"); add(B_YES, 522, 440, 240, 60, dlg.danger ? ST_RED : ST_ACC, dlg.yes); }
    else add(B_NO, 392, 440, 240, 60, ST_ACC, "Va bene");
    for (i = nbd; i < nb; i++) { B[i].x += OX; B[i].y += OY; }
}
static void lay_scr(void); static void ho_layout(void); static void ho_vai(int p); static void ho_prova(void); static void mt_prima(int s);       // casa.h, moto.h
#ifdef UI_TEST                                  // alle prove: i pulsanti che adesso si possono toccare: numero, aspetto, x, y, larghezza, altezza, scritta
static void lay_list(void)
{
    static char o[12000]; int n = 0, i, fd = open(RUNDIR "/pulsanti", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    for (i = dlg_on ? nbd : cc_on ? nbs : 0; i < nb && n < (int)sizeof o - 200; i++) n += snprintf(o + n, 200, "%d|%d|%d|%d|%d|%d|%s\n", B[i].id, B[i].st, B[i].x, B[i].y, B[i].w, B[i].h, B[i].lab ? B[i].lab : "");
    n += snprintf(o + n, 100, "fine|%d\n", scr); write(fd, o, n); close(fd); ho_prova();
}
#else
#define lay_list() ((void)0)
#endif
static void layout(void) { nb = nbs = 0; lay_scr(); nbd = nb; if (dlg_on) lay_dlg(); lay_list(); }
static void lay_scr(void)
{
    int i, x, y;
    if (scr == S_CAL || locked || rc_on || nt_on) return;
    if (scr != S_HOME) { int p = PORT; add(B_HOME, 8, NAVY + 6, p ? 56 : 130, 44, ST_TXT, p ? SY_home : SY_home " Home"); add(B_BACK, p ? 70 : 146, NAVY + 6, p ? 56 : 140, 44, ST_TXT, p ? SY_arrow_back : SY_arrow_back " Indietro"); }
    if (scr == S_HOME) {
        ho_layout();
        add(B_POWER, W - 72, 48, 48, 48, ST_ICO, SY_power_settings_new);
        add(B_FIND, W - 72 - (PORT ? 220 : 300), 48, PORT ? 208 : 288, 48, ST_FIND, SY_search "  Cerca");
    }
    if (kb_on()) {
        for (i = 0, x = 0, y = 0; i < NKEYS; i++) {
            if (!keys[i].w) { x = 0; y++; continue; }
            add(B_KEY + i, 10 + x * KU / 4, NAVY - KBH + 6 + y * 58, keys[i].w * KU / 4 - 6, 52,
                modifier(i) ? ((keys[i].a == K_SHIFT ? shift : ctrl) ? ST_ON : ST_MOD) : keys[i].lab ? ST_MOD : ST_KEY, keys[i].lab);
            x += keys[i].w;
        }
        sg_layout();
    }
    app_layout();
    if (scr == S_WEB) w_layout();
    if (scr == S_TABS) wt_layout();
    if (scr == S_READ) bk_layout(); else A->layout();
    if (scr == S_WIFI) wf_layout();
    if (scr == S_CLOCK) ck_layout();
    if (scr == S_CHECK) cl_layout();
    if (scr == S_SYS) ss_layout();
    if (scr == S_LOOK) ax_layout();
    if (scr == S_FIND) fd_layout();
    cm_layout();
    nbs = nb; if (cc_on && !dlg_on) cc_layout();
}
static void go(int s)
{
    static int pre_cal; int i; struct scroll *sc;
    if (s == S_HOME && scr == S_HOME && !rc_on && !locked && !nt_on) ho_vai(0);     // Home, sulla Home: la prima pagina
    mt_prima(s); el_segna(); sel_off(); nt_off(); rc_keep(s); rt_go(s);
    A->leave(s); i = scr;
    app_enter(s); fm_clear(); n_emb = 0; n_hint = 0;
    cc_on = sl_who = rc_on = 0; if ((sc = scroller())) sc->v = 0;
    if (s != S_FILE) f_pick = 0;
    if (scr == S_FIND && s != S_FIND) fd_free();
    if (s == S_FIND) fd_need = 1;
    if (s != S_FIND) fd_edit = 0;
    if (scr == S_CHECK && s != S_CHECK) cl_close();
    if (s == S_CAL) { pre_cal = orient; set_orient(0); }        // i bersagli valgono per lo schermo diritto
    else if (scr == S_CAL) set_orient(pre_cal);
    if (s == S_READ) { rd_from = bk_from; rd_gen = bk_gen; }
    scr = s; A = ap_of(s); if (s == S_WEB) w_view(); press = 0; shift = ctrl = 0; toast_t = 0; toast[0] = 0; 
    A->enter(i);                                               // dopo: puo' lasciare un messaggio
    if ((sc = scroller())) sc->v = 0;
    inval_all();
}

// ------------------------------------------------------------ touch: 7 int32 da touchd (vedi touchd.c)
static int tcal[4] = {0, 14744, 0, 19660};      // sensore X a y=767, a y=0; sensore Y a x=1023, a x=0
static int tx, ty, tdown, seen = -1, touch_ok, raw_x, raw_y;
static int tx2, ty2, tdown2; static long tap_t; static int tap_x, tap_y;       // secondo dito; ultimo tocco (doppio tocco)
static void s2scr(int sx, int sy, int *x, int *y)
{
    sx = imax(-40000, imin(sx, 60000)); sy = imax(-40000, imin(sy, 60000));
    int px = (PW - 1) - (sy - tcal[2]) * (PW - 1) / (tcal[3] - tcal[2]), py = (PH - 1) - (sx - tcal[0]) * (PH - 1) / (tcal[1] - tcal[0]);
    px = imax(0, imin(px, PW - 1)); py = imax(0, imin(py, PH - 1));
    if (orient == 0) { *x = px; *y = py; } else if (orient == 1) { *x = PW - 1 - px; *y = PH - 1 - py; }
    else if (orient == 2) { *x = PH - 1 - py; *y = px; } else { *x = py; *y = PW - 1 - px; }        // vedi render()
}
static int cal_ok(const int *c)                 // entro il 12% dai valori di fabbrica
{ return iabs(c[0]) < 1800 && iabs(c[1] - 14744) < 1800 && iabs(c[2]) < 2400 && iabs(c[3] - 19660) < 2400; }
static void load_ints(const char *p, int *v, int n)
{ char b[256]; const char *s = b; int i; rdfile(p, b, sizeof b); for (i = 0; i < n && *s; i++) { v[i] = atoi(s); s = skip(s, 1); } }
static int put_file(const char *p, const void *d, int n);
static void save_ints(const char *p, const int *v, int n)
{ char b[400]; int i, k = 0; for (i = 0; i < n && k < (int)sizeof b - 16; i++) k += snprintf(b + k, 16, "%d ", v[i]); put_file(p, b, k); }
static void save_conf(void) // gli ultimi: 0 = mai scelto, vale il valore di fabbrica
{ int v[29] = {0, show_cur, tsz, kbd_on, bl_now, auto_i + 1, vol + 1, !abl_on, !rot_on, !lock_on, abl_ofs + 10, al_code(), fast_chg ? 2 : 1, m_shuf + 1, bk_size + 1, bk_theme + 1, orient + 1, sw_mute + 1, r_last + 1, sw_inv + 1, warm_md + 1, as_mode + 1, 1, 1, as_from + 1, as_to + 1, bk_inv + 1, pc_off + 1, mt_poco + 1}; save_ints(RUNDIR "/ui.conf", v, 29); }       // il 22 e il 23 erano la tinta e le icone in tinta: l'accento adesso sta in .gleam

// ------------------------------------------------------------ calibrazione: 4 bersagli
static int cal_n, cal_v[4][2]; static long cal_t;
static const short cal_p[4][2] = {{80, 80}, {943, 80}, {943, 687}, {80, 687}};
static void cal_tap(void)
{
    cal_v[cal_n][0] = raw_x; cal_v[cal_n][1] = raw_y; cal_t = t_ms;
    if (++cal_n == 4) {                         // retta per due punti, media dei due lati
        int hi = (cal_v[0][0] + cal_v[1][0]) / 2, lo = (cal_v[2][0] + cal_v[3][0]) / 2;     // sensore X: y=80, y=687
        int le = (cal_v[0][1] + cal_v[3][1]) / 2, ri = (cal_v[1][1] + cal_v[2][1]) / 2;     // sensore Y: x=80, x=943
        int c[4] = {lo - (hi - lo) * 80 / 607, hi + (hi - lo) * 80 / 607, ri - (le - ri) * 80 / 863, le + (le - ri) * 80 / 863};
        int good = cal_ok(c) && iabs(cal_v[0][0] - cal_v[1][0]) < 900 && iabs(cal_v[2][0] - cal_v[3][0]) < 900
                && iabs(cal_v[0][1] - cal_v[3][1]) < 900 && iabs(cal_v[1][1] - cal_v[2][1]) < 900;
        if (good) { memcpy(tcal, c, sizeof c); save_ints(RUNDIR "/touch.cal", c, 4); }
        go(S_SYS); say(good ? "Calibrazione salvata" : "Tocchi imprecisi: calibrazione invariata");
    }
    inval_all();
}

// ------------------------------------------------------------ azioni
static int touch_pid(char *st)                  // il numero di touchd, e se serve il suo stato ('T' = fermato)
{
    struct dirent de, *r; struct proc p; DIR *d = opendir(PROCDIR); int k = 0;
    if (!d) return 0;
    while (!k && !readdir_r(d, &de, &r) && r) if (de.d_name[0] > '0' && de.d_name[0] <= '9' && !parse_stat(atoi(de.d_name), &p) && !strncmp(p.name, "touchd", 6)) { k = p.pid; if (st) *st = p.st; }
    closedir(d); return k;
}
static void ask(int act, const char *title, const char *l1, const char *yes, int danger)
{ dlg_on = 1; dlg.act = act; dlg.title = title; dlg.l1 = l1; dlg.l2[0] = 0; dlg.yes = yes; dlg.danger = danger; dlg.more = 0; dlg.tall = 0; cc_on = sl_who = rc_on = 0; nt_off(); inval_all(); }
static void ask_more(const char *title, const char *l1, void (*more)(void), int tall) { ask(0, title, l1, 0, 0); dlg.more = more; dlg.tall = tall; }        // un riquadro con piu' scelte
// Batteria quasi scarica: avvisi al 20, 10 e 5 per cento; al 5 si salva subito nella memoria interna.
static void bat_warn(void)
{
    static const int th[3] = {5, 10, 20}; static int lvl = 100; int i;
    if (bat < 0 || bat_st != 'D') { lvl = 100; return; }
    for (i = 0; i < 3 && bat > th[i]; i++) ;
    if (i == 3 || th[i] >= lvl) return;
    lvl = th[i];
    if (lvl == 5 && exists(MEMOBIN)) { char *av[] = {(char *)MEMOBIN, (char *)"salva", 0}; run_bg(av, 0); }
    if (lvl == 20 || dlg_on) say("Batteria quasi scarica: collega il caricatore");
    else { ask(0, "Batteria scarica", "Collega il caricatore.", 0, 0); snprintf(dlg.l2, sizeof dlg.l2, "Resta il %d%%.", bat); }
}
#include "shot.h"
#include "panel.h"
#include "sleep.h"
#include "cc.h"
#include "recent.h"
#include "torna.h"
#include "guasti.h"
#include "store.h"
#include "moto.h"
#include "casa.h"
static void charge_txt(char *v, int n); static void uptxt(char *b, int n);
#include "gleam.h"
#include "sistema.h"
#include "webset.h"
#include "notes.h"
static int ap_confirm(int act) { int i; for (i = 0; i < ap_n; i++) if (AP[i]->confirm(act)) return 1; return 0; }
static void go_back(void)                       // "Indietro": si chiude una cosa alla volta, poi si esce
{
    if (scr == S_READ && ix_edit) { ix_edit = 0; inval_all(); }
    else if (scr == S_READ && ix_on) ix_close();
    else if (scr == S_WIFI && wf_sel >= 0) { wf_sel = -1; inval_all(); }
    else if (!(scr == S_WEB && w_goback()) && !app_back() && !A->back()) { mt_indietro = 1; go_ret(); mt_indietro = 0; }
}
static void action(int id)
{
    int i;
    if (dlg_on && dlg.more) { dlg_on = 0; inval_all(); if (id == B_NO) return; }
    if (cc_action(id)) return;
    if (scr == S_HOME && (id == B_CASA || id == B_CASA + 1)) { ho_vai(ho_pg + (id == B_CASA ? -1 : 1)); return; }
    if (id >= B_FM && id < B_FM + FM_N) { fm_focus(id - B_FM, d_x); return; }
    if (scr == S_READ && ix_on && id >= B_ROW) { ix_tap(id - B_ROW); return; }
    if (scr == S_FIND && id >= B_ROW) { fd_tap(id - B_ROW); return; }
    if (scr == S_CHECK && id >= B_ROW) { cl_tap(id - B_ROW); return; }
    if (scr == S_FILE && id >= B_ROW) { app_action(id); return; }
    if (scr == S_TABS && id >= B_ROW) { wt_action(id); return; }
    if (scr == S_WEB && id >= B_ROW && id < B_APP) { w_action(id); return; }
    if (id >= B_KEY && id < B_ROW) { send_key(id - B_KEY); return; }
    if (id >= B_SG && id < B_SG + 3) { sg_apply(id - B_SG); return; }
    if (id >= B_CM && id < B_CM + CM_N) { cm_do(id - B_CM); return; }
    if (id == B_CPST) { cb_paste(); return; }
    if (id == B_CURL) { cb_from16(w_ad, w_an); return; }
    if (ax_action(id)) return;
    if (A->action(id)) return;
    if (id >= B_ROW && id < B_APP) return;
    switch (id) {
    case B_HOME: go(S_HOME); break;
    case B_CHECK: cl_open(); break;
    case B_GUIDE: bk_guide(); break;
    case B_BACK: go_back(); break;
    case B_SYS: go(S_SYS); break;
    case B_VOLT: snd_test(); break;
    case B_AUTOBL: abl_on = !abl_on; if (!abl_on) als = -1; abl_ofs = 0; save_conf(); inval_all(); break;
    case B_ROT: rot_on = !rot_on; save_conf(); inval_all(); break;
    case B_SWMODE: sw_mode(); break;
    case B_LOCK: if (cz_has) { say("C'è un codice: per farne a meno toglilo, da Codice"); break; } lock_on = !lock_on; save_conf(); inval_all(); break;
    case B_PIN: cz_set(); break;
    case B_FAST: fast_chg = !fast_chg; save_conf(); if (fast_chg) say("Carica veloce: non tutte le porte USB la reggono"); inval_all(); break;
    case B_CURSOR: show_cur = !show_cur; save_conf(); inval_all(); break;
    case B_CALIB: cal_n = 0; cal_t = t_ms; go(S_CAL); break;
    case B_RTOUCH: ask(id, "Riavviare il touch?", "Lo schermo non risponderà per circa 5 secondi.", "Riavvia", 0); break;
    case B_RUI: ask(id, "Riavviare l'interfaccia?", "La sessione del terminale verrà chiusa.", "Riavvia", 0); break;
    case B_NO: dlg_on = 0; inval_all(); break;
    case B_YES:
        dlg_on = 0; inval_all();
        if (dlg.act == B_RTOUCH) { i = touch_pid(0); if (i) KILL(i, SIGTERM); say(i ? "Riavvio del touch..." : "touchd non è in esecuzione"); }
        else if (app_confirm(dlg.act) || wf_confirm(dlg.act) || ap_confirm(dlg.act)) ;
        else if (dlg.act == B_RUI) { n_save(); ap_save(); ap_stop(); exit(0); }
        break;
    default: if (!p_action(id) && !w_action(id) && !dl_action(id) && !wf_action(id) && !ck_action(id) && !bk_action(id) && !fd_action(id) && !app_action(id)) for (i = 0; i < ap_n; i++) if (AP[i]->action(id)) break;
    }
}

// ------------------------------------------------------------ gesti
static int tc_on, tc_no;                        // il dito e' dell'app (struct app: touch); il bottone premuto non si trascina e non si tiene fermo
static int d_pos, drag, rep, held_r;            // held_r: il dito fermo sulla pagina e' gia' servito (2: ha cercato una parola)
static long d_t, m_t; static int m_y; static struct scroll *d_sc;
static int gh_x, gh_y; static long gh_t;        // il dito che sale dalla barra in basso: da quando e' fermo
static int zm_who;                              // di chi e' il pizzico in corso: 0 immagine, 1 Internet, 3 l'app
static void two_end(void) { if (zm_who == 1) w_pinch_end(); else if (zm_who == 3) A->pinch(T_UP, 0, 0, 0, 0); else zm_done(); }
static void ev_down(int x, int y)
{
    int i;
    mt_fine(); el_fermo(); ho_ferma();
    d_x = x; d_y = m_y = y; d_t = m_t = t_ms; drag = rep = tc_on = tc_no = 0; press = 0; d_sc = 0; gst = 0; zm_fing = zm_pan = 0;
    if (nt_on) { nt_off(); return; }
    if (avv_down(x, y)) return;
    if (locked && !dlg_on) { lk_down(x, y); return; }
    if (rc_on && !dlg_on) { ra_fine(); if (rc_on) { rc_down(x, y); return; } }       // un movimento in corso si conclude: se si era gia' nell'app il tocco e' suo
    if (cc_on && !dlg_on) { cc_down(x, y); return; }
    if (!dlg_on && scr != S_CAL) {                      // dai bordi: giu' dalla barra in alto, su da quella in basso
        if (y < TOPH) { gst = 1; return; }
        if (y >= (scr == S_HOME ? H - 24 : NAVY)) { gst = 2; gh_x = x; gh_y = y; gh_t = t_ms; }
    }
    if (!dlg_on && scr == S_SYS && ss_down(x, y)) return;
    layout();
    if (!dlg_on && cm_down(x, y)) return;
    if ((d_sc = scroll_at(x, y))) { d_pos = d_sc->pos; i = iabs(d_sc->v); d_sc->v = 0; if (i > 120) { drag = 1; return; } }    // ferma l'inerzia; se era quasi fermo il tocco vale
    layout();
    touch_btn(dlg_on ? nbd : 0, x, y);
    if (!press && scr == S_WEB && !dlg_on) w_down(x, y);
    if (!press && scr == S_READ && !dlg_on && ix_down(x, y)) return;
    if (!press && !dlg_on && y >= TOPH && y < NAVY && A->touch(T_DOWN, x, y)) { tc_on = 1; return; }
    if (!press && zm.z > 256 && !dlg_on && y >= TOPH && y < NAVY) zm_grab(x, y);
}
static void ev_move(int x, int y)
{
    if (avv_dito) return;
    if (locked && !dlg_on) { lk_move(x); return; }
    if (ra_md == RA_DITO) { if (iabs(x - gh_x) > 10 || iabs(y - gh_y) > 10) { gh_x = x; gh_y = y; gh_t = t_ms; } ra_dito(); return; }
    if (rc_on) return;
    if (sl_who) { sl_move(x); return; }
    if (ix_sl) { ix_slide(x); return; }
    if (cm_move(x, y)) return;
    if (zm_fing) return;
    if (zm_pan) { zm_drag(x, y); return; }
    if (tc_on) { A->touch(T_MOVE, x, y); return; }
    if (press && press_in && !dlg_on && !(tc_no & 1) && (iabs(x - d_x) > 12 || iabs(y - d_y) > 12)) { if (A->touch(T_GRAB, d_x, d_y)) { press = 0; tc_on = 1; A->touch(T_MOVE, x, y); return; } tc_no |= 1; }
    if (gst == 1) return;
    if (ho_muovi(x, y)) return;
    if (gst == 2 && (iabs(x - gh_x) > 10 || iabs(y - gh_y) > 10)) { gh_x = x; gh_y = y; gh_t = t_ms; }
    if (gst == 2 && d_y - y > 30) { if (press && press_in) { press_in = 0; inval_btn(press); } ra_segui(); return; }
    if (w_touch) { w_move(x, y); return; }
    if (d_sc) {
        if (!drag && iabs(y - d_y) > 12) { drag = 1; inval_btn(press); press = 0; }
        if (drag) {
            int dt = t_ms - m_t, p = d_pos + d_sc->dir * (y - d_y), q = imax(0, imin(p, d_sc->max));
            scroll_to(d_sc, p); if (d_sc->max && (p != q || el_y)) el_dito(d_sc, d_sc->dir * (p - q));       // oltre il bordo
            if (dt > 0 && y != m_y) { d_sc->v = (d_sc->v + d_sc->dir * (y - m_y) * 1000 / dt) / 2; m_t = t_ms; m_y = y; }
        }
    } else if (press >= B_KEY && press < B_ROW && !rep) {     // tastiera: scivolando si passa al tasto vicino
        int i;
        for (i = 0; i < nb; i++) if (B[i].id >= B_KEY && x >= B[i].x - 3 && x < B[i].x + B[i].w + 3 && y >= B[i].y - 3 && y < B[i].y + B[i].h + 3) {
            if (B[i].id != press) { inval_btn(press); press = B[i].id; d_t = t_ms; inval_btn(press); }
            return; }
    } else if (press) {
        struct btn *b = btn(press);
        int in = b && x >= b->x - 16 && x < b->x + b->w + 16 && y >= b->y - 16 && y < b->y + b->h + 16;
        if (in != press_in) { press_in = in; inval_btn(press); }
    }
}
static void ev_up(int cancel)
{
    int id = press;
    if (avv_up(cancel)) return;
    if (locked && !dlg_on) { press = 0; lk_up(cancel); return; }
    if (rc_on && !dlg_on) { gst = 0; if (!ra_su(cancel)) rc_up(cancel); return; }
    if (ho_lascia(cancel)) return;
    if (gst == 1) { gst = 0; if (!cancel && (ty - d_y > 40 || (iabs(ty - d_y) < 16 && iabs(tx - d_x) < 30))) cc_open(); return; }
    if (gst == 2 && !cancel && d_y - ty > 80) { gst = 0; if (press) inval_btn(press); press = 0; if (scr == S_HOME) rc_open(); else action(B_HOME); return; }
    gst = 0;
    if (sl_who) { sl_up(); return; }
    if (cc_on && !dlg_on) { cc_up(cancel); return; }
    if (scr == S_HOME && !dlg_on && !cancel && d_y >= TOPH && ty - d_y > 120 && iabs(tx - d_x) < 120) { if (press) inval_btn(press); press = 0; fd_open(); return; }     // dito in giu'
    if (cm_up(cancel)) return;
    if (ix_sl) { ix_up(); return; }
    if (zm_fing) { if (zm_fing == 1) two_end(); zm_fing = 0; press = 0; return; }
    if (tc_on) { tc_on = 0; press = 0; A->touch(cancel ? T_CANCEL : T_UP, tx, ty); return; }
    if (!dlg_on && !cancel && !id && d_y >= TOPH && d_y < NAVY && (zm.z > 256 || A->flags & APP_TAP2)) {
        if (zm_pan == 2) { zm_pan = 0; zm_done(); return; }        // spostata
        if (iabs(tx - d_x) < 20 && iabs(ty - d_y) < 20 && t_ms - d_t < 350) {      // un tocco; il secondo ingrandisce o torna intera
            zm_pan = 0;
            if (tap_t && t_ms - tap_t < 450 && iabs(tx - tap_x) < 60 && iabs(ty - tap_y) < 60) { tap_t = 0; if (zm.z > 256 || A->zoom(tx)) zm_toggle(tx, ty); }
            else { tap_t = t_ms; tap_x = tx; tap_y = ty; }
            return;
        }
        if (zm.z > 256) { zm_pan = 0; return; }
    }
    zm_pan = 0;
    if (scr == S_READ && !dlg_on && !cancel && !id && d_y >= TOPH && d_y < NAVY) { bk_gesture(tx - d_x, ty - d_y, d_x); return; }
    if (!drag && !dlg_on && !cancel && d_y >= TOPH && d_y < NAVY && (iabs(tx - d_x) > 24 || iabs(ty - d_y) > 24) && A->touch(T_SWIPE, tx - d_x, ty - d_y)) { press = 0; return; }
    if (w_touch) { w_up(cancel); return; }
    if (scr == S_CAL) { if (!cancel && t_ms - cal_t > 250) cal_tap(); press = 0; return; }
    if (d_sc && drag && (t_ms - m_t > 90 || cancel || el_y)) d_sc->v = 0;
    if (d_sc == &sc_note && !drag && !press && !cancel) { if (!N_BODY) n_body(); n_tap(d_x, d_y); }
    d_sc = 0; press = 0;
    if (!id) return;
    inval_btn(id);
    if (cancel || !press_in || rep) return;
    if (flash) inval_btn(flash);
    flash = id; flash_t = t_ms;                 // l'effetto resta visibile anche con tocchi brevissimi
    action(id);
}
static void two_fingers(void)                  // pizzico: nelle foto, nei PDF, in Internet e nelle Mappe
{
    if (tdown && tdown2 && !w_hold && !n_grab && held_r < 2 && !dlg_on && !locked && !cc_on && !rc_on && d_y >= TOPH && d_y < NAVY && (zm_fing == 1 || (ty2 >= TOPH && ty2 < NAVY))) {
        if (zm_fing == 1) { if (zm_who == 1) w_pinch(tx, ty, tx2, ty2); else if (zm_who == 3) A->pinch(T_MOVE, tx, ty, tx2, ty2); else zm_pinch(tx, ty, tx2, ty2, 0); return; }
        zm_who = scr == S_WEB ? 1 : A->pinch(T_DOWN, tx, ty, tx2, ty2) ? 3 : 0;
        if (!(zm_who == 1 ? w_pinch_start(tx, ty, tx2, ty2) : zm_who == 3 ? 1 : A->zoom((tx + tx2) / 2))) return;
        if (press) { inval_btn(press); press = 0; }
        zm_pan = gst = tc_on = 0; tap_t = 0; zm_fing = 1; if (!zm_who) zm_pinch(tx, ty, tx2, ty2, 1);
    } else if (zm_fing == 1) { zm_fing = 2; two_end(); }        // si e' alzato un dito: l'altro non sposta e non tocca
}
static void read_touch(void)
{
    int d[11], i, ck = 0, ox = tx, oy = ty, od = tdown, n, fd = open(RUNDIR "/touch.dat", O_RDONLY | O_CLOEXEC), bx, by;
    if (fd < 0) { n = 0; } else { n = read(fd, d, sizeof d); close(fd); }
    if (n < 28) {                               // touchd (ri)avviato
        if (tdown) { tdown = 0; ev_up(1); }
        touch_ok = 0; seen = 0; return;
    }
    for (i = 0; i < 7; i++) ck ^= d[i];
    if (ck) return;                             // letto a meta' scrittura
    touch_ok = 1;
    if (seen < 0) seen = d[3];
    if (n < (int)sizeof d) tdown2 = 0;          // 7 interi: un dito solo
    else { for (i = 0, ck = d[10]; i < 10; i++) if (i != 6) ck ^= d[i]; if (!ck) { tdown2 = d[9]; if (tdown2) s2scr(d[7], d[8], &tx2, &ty2); } }
    if (tdown && d[3] != seen) { tdown = 0; ev_up(0); }     // sfuggito il rilascio
    s2scr(d[0], d[1], &tx, &ty);
    if (d[3] != seen) {                         // nuova pressione: parte dal punto iniziale
        seen = d[3]; raw_x = d[4]; raw_y = d[5];
        if (d[4] > -30000) {
            s2scr(d[4], d[5], &bx, &by); tdown = 1; ev_down(bx, by);
            if (tx != bx || ty != by) ev_move(tx, ty);
        }
    } else if (tdown && d[2] && (tx != ox || ty != oy)) { raw_x = d[0]; raw_y = d[1]; ev_move(tx, ty); }
    two_fingers();
    if (tdown && !d[2]) { if (tx != ox || ty != oy) ev_move(tx, ty); tdown = 0; ev_up(d[4] <= -30000); }
    if (show_cur && (tx != ox || ty != oy || od != tdown)) { inval(ox - 15, oy - 15, 31, 31); inval(tx - 15, ty - 15, 31, 31); }
}

// ------------------------------------------------------------ schermate
static void draw_btn(const struct btn *b)
{
    int on = down_on(b->id), x = b->x, y = b->y, w = b->w, h = b->h, r = imin(h / 2, 28), a = 256; unsigned bg, fg; const struct font *f = &f_lab; char s[3] = {0, 0, 0}; const char *lab = b->lab;
    if (x >= cx1 || y >= cy1 || x + w <= cx0 || y + h <= cy0 || b->st == ST_ROW || b->st == ST_SW) return;
    if (b->st == ST_TILE) {
        int t = 92, iy = y + (h - t - 32) / 2;
        app_icon(b->id, x + (w - t) / 2, iy, t, on); if (b->id == B_STORE) avv_numero(x + (w + t) / 2, iy); textc(width(&f_lab, lab) > w - 4 ? &f_small : &f_lab, x, iy + t + 6, w, 26, lab, OV(ON_SURFACE)); return;
    }
    switch (b->st) {
    case ST_ACC: case ST_ON: bg = C(PRIMARY); fg = C(ON_PRIMARY); break;
    case ST_RED: if (y >= NAVY) { bg = C(ERROR_BOX); fg = C(ON_ERROR_BOX); } else { bg = C(ERROR); fg = C(ON_ERROR); } break;
    case ST_KEY: bg = as_dk ? C(BOX_HIGHEST) : C(CARD); fg = C(ON_SURFACE); r = 8; break;
    case ST_MOD: bg = C(SECONDARY_BOX); fg = C(ON_SECONDARY_BOX); r = 8; break;
    case ST_OFF: bg = C(ON_SURFACE); a = 20; fg = mix(C(SURFACE), C(ON_SURFACE), 97); break;
    case ST_OUT: bg = C(ACCENT); a = on ? 30 : 0; fg = C(ACCENT); edge(x, y, w, h, r, 1, C(OUTLINE)); break;
    case ST_TXT: bg = C(ACCENT); a = on ? 30 : 0; fg = C(ACCENT); break;
    case ST_DIS: bg = a = 0; fg = mix(y >= NAVY ? C(BOX) : C(SURFACE), C(ON_SURFACE), 97); break;
    case ST_ICO: bg = C(SECONDARY_BOX); fg = C(ON_SECONDARY_BOX); break;
    case ST_FIND: bg = y >= NAVY ? C(BOX_HIGHEST) : C(BOX_HIGH); fg = C(ON_SURFACE_VAR); f = &f_txt; break;
    case ST_CHIP: y += (h - 36) / 2; h = 36; r = 8; bg = C(ON_SURFACE); a = on ? 24 : 0; fg = C(ON_SURFACE_VAR); edge(x, y, w, h, r, 1, C(OUTLINE)); break;       // si vede alta 36, ma si tocca tutta
    case ST_CHON: y += (h - 36) / 2; h = 36; r = 8; bg = C(SECONDARY_BOX); fg = C(ON_SECONDARY_BOX); break;
    case ST_FAB: r = 16; bg = C(PRIMARY_BOX); fg = C(ON_PRIMARY_BOX); break;
    default: bg = C(SECONDARY_BOX); fg = C(ON_SECONDARY_BOX);
    }
    if (b->id >= B_CKEY && b->id < B_CKEY + 20) r = 28;
    if (on && a == 256) bg = held(bg, fg);
    if (b->id >= B_KEY && b->id < B_ROW && b->st == ST_ON) r = 8;
    if (over && as_vetro && scr == S_HOME && !cc_on && !dlg_on && (b->id == B_FIND || b->id == B_POWER)) { vetro(x, y, w, h, h / 2, on); fg = OV(ON_SURFACE); } else rrect(x, y, w, h, r, bg, a);
    if (b->st == ST_FIND) { text(f, x + 16, y + (h - f->h) / 2, clip(f, lab, w - 28), fg); return; }
    if (!lab) { const struct keydef *d = keys + b->id - B_KEY; int c1 = sh_on(d) ? d->b : d->a;
        if (c1 < 128) s[0] = c1; else { s[0] = 0xC0 | c1 >> 6; s[1] = 0x80 | (c1 & 63); }
        lab = c1 == ' ' ? "" : s; f = &f_big; }
    else if (width(f, lab) > w - 12) f = &f_small;
    if (b->st == ST_ON && b->id >= B_KEY && shift == 2 && keys[b->id - B_KEY].a == K_SHIFT) lab = SY_shift_lock;
    if (b->id >= B_CKEY && b->id < B_CKEY + 20 && b->lab[0] != '\xEE') f = &f_big;
    textc(f, x, y, w, h, lab, fg);
    if (b->id == B_WTAB) edge(x + w / 2 - 14, y + h / 2 - 14, 28, 28, 8, 2, fg);        // un foglio col numero delle schede
}
static void rate(char *o, int n, unsigned long b) { if (b < 1024) snprintf(o, n, "%lu B/s", b); else if (b < 1048576) snprintf(o, n, "%lu KB/s", b / 1024); else snprintf(o, n, "%lu,%lu MB/s", b / 1048576, b % 1048576 * 10 / 1048576); }
static void uptxt(char *b, int n) { long s = uptime_s; if (s < 3600) snprintf(b, n, "%ld min", s / 60); else snprintf(b, n, "%ld h %ld min", s / 3600, s / 60 % 60); }
// Da dove arriva la corrente e quanta se ne puo' prendere: lo scrive /bin/usb-guardia ("pc 500"), che regola il caricatore.
static void charge_txt(char *v, int n)
{
    char r[32], *q; int ma;
    if (!rdfile(RUNDIR "/carica.stato", r, sizeof r) || !(q = strchr(r, ' '))) { strlcpy(v, "non regolata", n); return; }
    *q++ = 0; ma = atoi(q);
    if (!strcmp(r, "batteria")) strlcpy(v, "cavo staccato", n);
    else snprintf(v, n, "%s, %d mA", !strcmp(r, "pc") ? "dal PC" : !strcmp(r, "alimentatore") ? "alimentatore" : "dal cavo", ma);
}
static void draw_home(void)                     // la data, e sotto: impegno di oggi, musica, sveglia o timer
{
    char b[320], t[120]; int n, w = W - (PORT ? 330 : 420) - 28;
    if (wall() > 1700000000) { date_it(b, sizeof b); b[0] -= 'a' - 'A'; } else strcpy(b, "iPad 1 con Linux");
    n = ap_lines(L_HOME, t, sizeof t); ck_status(b + 200, 100); if (b[200]) snprintf(t + n, sizeof t - n, "%s%s", n ? "   •   " : "", b + 200);
    text(&f_big, 28, t[0] ? 44 : 55, clip(&f_big, b, w), OV(ON_SURFACE));
    text(&f_txt, 28, 80, clip(&f_txt, t, w), OV(ON_SURFACE_VAR)); ho_pallini();
}
static void draw(void)
{
    int i, y; char b[40];
    if (nt_on && !dlg_on) { nt_draw(); return; }
    over = sf_px && sf_w == W && sf_h == H && (locked || rc_on || scr == S_HOME) ? 1 + (sf_chiaro == 1) : 0;
    if (over) for (y = cy0; y < cy1; y++) cpy32(bb + y * W + cx0, sf_px + y * W + cx0, cx1 - cx0);
    else fill(cx0, cy0, cx1 - cx0, cy1 - cy0, C(SURFACE));
    if (locked) { lock_draw(); goto top; }
    if (rc_on && !dlg_on) { rc_draw(); goto top; }
    if (scr == S_CAL) {
        textc(&f_big, 0, 300, W, 40, "Tocca il centro di ogni bersaglio", C(ON_SURFACE));
        snprintf(b, sizeof b, "%d di 4", imin(cal_n + 1, 4)); textc(&f_txt, 0, 350, W, 30, b, C(ON_SURFACE));
        textc(&f_txt, 0, 390, W, 30, "Senza tocchi per 15 secondi si annulla da sola.", C(ON_SURFACE_VAR));
        i = imin(cal_n, 3);
        rrect(cal_p[i][0] - 16, cal_p[i][1] - 16, 33, 33, 16, C(PRIMARY), 140);
        fill(cal_p[i][0] - 30, cal_p[i][1], 61, 1, C(ON_SURFACE)); fill(cal_p[i][0], cal_p[i][1] - 30, 1, 61, C(ON_SURFACE));
        return;
    }
    if (scr == S_SYS) draw_sys(); else if (scr == S_HOME) draw_home(); else if (scr == S_WEB) w_draw(); else if (scr == S_TABS) wt_draw(); else if (scr == S_WIFI) wf_draw(); else if (scr == S_CLOCK) ck_draw();
    else if (scr == S_READ) bk_draw(); else if (scr == S_LOOK) ax_draw(); else if (scr == S_CHECK) cl_draw(); else if (scr == S_FIND) fd_draw(); else if (A != &no_app) A->draw(); else app_draw();
    if (kb_on()) fill(0, KBY, W, NAVY - KBY, C(BOX));
    // barra in alto
    if (!over) fill(0, 0, W, TOPH, C(SURFACE));
    if (scr != S_HOME) {
        char tb[80];
        const char *ti = scr == S_SYS ? "Sistema" : scr == S_LOOK ? "Aspetto" : scr == S_WEB ? w_name(tb, sizeof tb) : scr == S_TABS ? "Schede" : scr == S_WIFI ? "Wi-Fi" : scr == S_CLOCK ? "Orologio" : scr == S_CHECK ? "Collaudo" : scr == S_FIND ? "Cerca" : scr == S_READ && A == &no_app ? (rd_from == S_SYS ? "Guida" : "Internet") : A == &no_app ? app_title(tb, sizeof tb) : A->title(tb, sizeof tb);
        if (!ti) ti = A->name;
        const struct font *tf = PORT && width(&f_lab, ti) > 340 ? &f_small : &f_lab; int z = W - 190, w;      // al centro, ma senza finire sotto la batteria
        ti = clip(tf, ti, z - 84); w = width(tf, ti); text(tf, imin((W - w) / 2, z - w), (TOPH - tf->h) / 2, ti, C(ON_SURFACE));
    }
    if (wall() > 1700000000) hhmm(b, wall() % 86400); else { strcpy(b, "acceso da "); hhmm(b + 10, uptime_s); }
    text(&f_lab, 16, (TOPH - f_lab.h) / 2, b, OV(ON_SURFACE));
    {   int x = W - 14;                         // da destra: batteria, Wi-Fi, cavo USB, musica
        if (bat >= 0) {
            int ch = bat_st == 'C' || bat_st == 'F', low = bat <= 15 && !ch; unsigned c = low ? C(ON_ERROR) : OV(ON_SURFACE_VAR);
            snprintf(b, sizeof b, "%d%%", bat); i = width(&f_small, b); if (low) rrect(x - i - 32, 4, i + 42, 28, 14, C(ERROR), 256);        // scarica: si deve vedere
            text(&f_small, x -= i, (TOPH - f_small.h) / 2, b, c); if (low) x -= 2;
            sym(x -= 25, 6, ch ? SY_battery_charging_full : low ? SY_battery_alert : SY_battery_full, ch && !over ? C(GOOD) : c); if (low) x -= 8;
        }
        if (exists(RUNDIR "/wifi.ok")) sym(x -= 30, 6, SY_wifi, OV(ON_SURFACE_VAR));
        if (usb_up) sym(x -= 28, 6, SY_usb, OV(ON_SURFACE_VAR));
        if (ap_suona()) sym(x -= 28, 6, SY_music_note, OV(ACCENT));
    }
    if (scr != S_HOME) fill(0, NAVY, W, NAVH, C(BOX));
    for (i = 0; i < (cc_on && !dlg_on ? nbs : nbd); i++) { if (cm_on && B[i].id == cm_first) { rrect(cm_x - 8, cm_y - 8, cm_w + 16, 60, 28, C(OUTLINE_VAR), 256); rrect(cm_x - 7, cm_y - 7, cm_w + 14, 58, 28, C(BOX_LOW), 256); } draw_btn(B + i); }
    if (cc_on && !dlg_on) { cc_draw(); for (i = nbs; i < nb; i++) draw_btn(B + i); }
    if (avv_vis) avv_draw();
top:
    if (toast[0] && toast_v) {                  // volume
        int x = W / 2 - 180, z = H - 124;
        rrect(x, z, 360, 56, 28, C(INV_SURFACE), 256); sym(x + 20, z + 16, toast_v == 1 ? SY_volume_off : SY_volume_up, C(ON_INV_SURFACE));
        rrect(x + 60, z + 24, 276, 8, 4, mix(C(INV_SURFACE), C(ON_INV_SURFACE), 60), 256); if (toast_v > 1) rrect(x + 60, z + 24, 276 * (toast_v - 1) / VMAX, 8, 4, C(INV_PRIMARY), 256);
    } else if (toast[0]) { int w = width(&f_txt, toast) + 48; y = H - 124 - toast_up(); rrect((W - w) / 2, y, w, 48, 8, C(INV_SURFACE), 256); textc(&f_txt, 0, y, W, 48, toast, C(ON_INV_SURFACE)); }
    if (dlg_on) {
        fill_a(0, 0, W, H, 0, 100);
        rrect(OX + 232, OY + 240, 560, 290 + dlg.tall, 28, C(BOX_LOW), 256);
        textc(&f_big, 0, OY + 262, W, 50, dlg.title, C(ON_SURFACE));
        textc(&f_txt, 0, OY + 326, W, 30, dlg.l2, C(ON_SURFACE));
        if (dlg.l1) textc(&f_txt, 0, OY + (dlg.l2[0] ? 362 : 338), W, 30, dlg.l1, C(ON_SURFACE_VAR));
        for (i = nbd; i < nb; i++) draw_btn(B + i);
    }
    if (show_cur && touch_ok) rrect(tx - 14, ty - 14, 29, 29, 14, tdown ? C(TERTIARY) : C(ON_SURFACE), tdown ? 200 : 90);
}
static int as_deep(void) { return !locked && !rc_on && !nt_on && scr != S_HOME && ((A->flags & APP_DARK) || A->dark()); }
static void render(void)
{
    int k;
    as_pick(); layout(); if (mt_passo() || mt_parte()) return;
    if (el_y) el_inval();                       // spostato: si ridisegna sempre tutto
    for (k = 0; k < ndr; k++) {
        cx0 = dr[k].x0; cy0 = dr[k].y0; cx1 = dr[k].x1; cy1 = dr[k].y1;
        draw(); el_sposta(); blit(bb, cx0, cy0, cx1, cy1, orient);
    }
    ndr = 0;
}

// "ipadui logo": subito all'accensione, mentre il resto si avvia
static int splash(void)
{
    int fd; long p;
    if ((fd = open("/dev/tty0", O_RDWR | O_CLOEXEC | O_NOCTTY)) >= 0) my_syscall3(__NR_ioctl, fd, 0x4B3A, 1);    // KD_GRAPHICS: resta
    if ((fd = open(FBDEV, O_RDWR | O_CLOEXEC)) < 0) return 1;
    p = my_syscall6(__NR_mmap2, 0, PIXN * 4, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if ((unsigned long)p >= (unsigned long)-4095) return 1;
    fb = (unsigned *)p; cx0 = cy0 = 0; cx1 = W; cy1 = H;
    fill(0, 0, W, H, C(SURFACE));
    if (!gl_logo(W / 2, 290)) { rrect(W / 2 - 72, 218, 144, 144, 44, C(PRIMARY), 256); textc(&f_big, W / 2 - 72, 218, 144, 144, "iPad", C(ON_PRIMARY)); }
    textc(&f_big, 0, 410, W, 44, "PadEightOS", C(ON_SURFACE)); textc(&f_txt, 0, 456, W, 30, "Avvio in corso...", C(ON_SURFACE_VAR));
    blit(bb, 0, 0, W, H, 0);
    return 0;
}
// ------------------------------------------------------------ ciclo principale
int main(int argc, char **argv)
{
    int np_; char st; long last_s, t_in = 0, last_v = 0; int fd, i, oc[4]; long p;
    int conf[29] = {0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 10};
    if (argc > 1 && !strcmp(argv[1], "logo")) return splash();
    ap_fill(&no_app);
#ifdef UI_TEST
    if (getenv("ADESSO")) wall_fix = atol(getenv("ADESSO"));       // l'ora ferma, per schermate sempre uguali
    if (argc > 2 && !strcmp(argv[1], "icone")) { mo_sync(1); return ae_dump(argv[2]); }
#endif
    pipe_sig(1); gb_strade();
    if ((fd = open("/proc/sys/kernel/printk", O_WRONLY)) >= 0) { write(fd, "1 1 1 1\n", 8); close(fd); }
    if ((fd = open("/dev/tty0", O_RDWR | O_CLOEXEC | O_NOCTTY)) >= 0) my_syscall3(__NR_ioctl, fd, 0x4B3A, 1);   // KD_GRAPHICS
    if ((fd = open(FBDEV, O_RDWR | O_CLOEXEC)) < 0) { printf("no framebuffer\n"); return 1; }
    p = my_syscall6(__NR_mmap2, 0, PIXN * 4, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if ((unsigned long)p >= (unsigned long)-4095) { printf("mmap fb fallita\n"); return 1; }
    fb = (unsigned *)p;
    my_syscall3(__NR_ioctl, fd, FBIOBLANK, 0);
    load_ints(RUNDIR "/ui.conf", conf, 29);
    if (conf[21] >= 1 && conf[21] <= 3) as_mode = conf[21] - 1; if (conf[24] >= 1 && conf[24] <= 24) as_from = conf[24] - 1; if (conf[25] >= 1 && conf[25] <= 24) as_to = conf[25] - 1;
    pc_off = conf[27] == 2; mt_poco = conf[28] == 2; as_pick(); if (conf[20] >= 1 && conf[20] <= 3) warm_md = conf[20] - 1; warm_tick(); sw_inv = conf[19] == 2; if (conf[18] >= 1) r_last = conf[18] - 1; sw_mute = conf[17] == 2; m_shuf = conf[13] == 2; if (conf[14] >= 1 && conf[14] <= 3) bk_size = conf[14] - 1; if (conf[15] >= 1 && conf[15] <= 3) bk_theme = conf[15] - 1; bk_inv = conf[26] ? conf[26] == 2 : bk_theme == 2; abl_on = !conf[7]; rot_on = !conf[8]; lock_on = !conf[9]; if (conf[10] >= 4 && conf[10] <= 16) abl_ofs = conf[10] - 10; al_set(conf[11]); fast_chg = conf[12] == 2; if (conf[5] > 0 && conf[5] <= AUTO_N) auto_i = conf[5] - 1;
    if (conf[6] > 0 && conf[6] <= VMAX + 1) vol = conf[6] - 1;
    vol_out();
    show_cur = conf[1] & 1; tsz = conf[2] >= 0 && conf[2] < 3 ? conf[2] : 1; kbd_on = conf[3] & 1;
    if ((bl_max = sysint(BLDEV "max_brightness")) > 0) { panel_init(); bl_now = sysint(BLDEV "brightness"); if (conf[4] > 0 && conf[4] <= bl_max) bl_write(bl_now = conf[4]); if (bl_now <= 0 || bl_now > bl_max) bl_write(bl_now = bl_max); } else bl_max = 0;
    memcpy(oc, tcal, sizeof oc); load_ints(RUNDIR "/touch.cal", oc, 4); if (cal_ok(oc)) memcpy(tcal, oc, sizeof oc);
    t_ms = now_ms(); last_s = t_in = t_ms; sample(); pb_init(); sens_power(1);
    if ((i = touch_pid(&st)) && st == 'T') KILL(i, SIGCONT);   // chiusa mentre era sospesa
    mkdir(DOCDIR, 0755); gl_avvio(); gu_init(&st); ap_add(&st_app); ap_add(&ws_app); ap_add(&nn_ap); ws_load(); mo_safe = argc > 1 && !strcmp(argv[1], "sicura"); mo_sync(1); gu_tell();
    if (!rot_on && conf[16] > 1 && conf[16] <= 4) set_orient(conf[16] - 1);       // rotazione bloccata: stesso verso di prima
    cz_load(); if (cz_has) lock_set();          // anche dopo un riavvio, o se l'interfaccia e' ripartita
    inval_all();
    for (;;) {
        if (!shift) sh_man = 0;
        int bz = 0; struct scroll *sc; struct pollfd pf[8 + 2 * AP_MAX] = {{w_ev, POLLIN, 0}}; struct { long a, b, c, d; } al = {0, 0, 20, 0};
        my_syscall3(__NR_setitimer, 0, &al, 0);         // 20 s senza giri: SIGALRM la termina
        if (asleep) { poll(0, 0, 30); t_ms = now_ms(); if (pb_poll()) { t_in = t_ms; last_s = t_ms - 1000; } else { sleep_tick(); if (asleep) continue; t_in = t_ms; last_s = t_ms - 1000; } }     // sleep_tick: puo' svegliarla la sveglia
        for (np_ = 1, i = 0; i < ap_n; i++) { int k; bz |= AP[i]->busy(); for (k = 0; k < 2; k++) if (*AP[i]->ev[k] >= 0) { pf[np_].fd = *AP[i]->ev[k]; pf[np_++].events = POLLIN; } }
        // Quando qualcosa si muove, un fotogramma ogni 16 ms: si aspetta solo quel che avanza dal giro di prima (t_ms: quando e' cominciato). Col dito giu' si
        // guarda piu' spesso: il tocco arriva ogni 16,7 ms, e con lo stesso passo ogni tanto se ne perderebbe uno
        poll(pf, np_, tdown ? imax(1, imin(4, 12 - (int)(now_ms() - t_ms))) : mt_md || ho_md || ra_md || el_k || w_v || ((sc = scroller()) && sc->v) ? imax(0, 16 - (int)(now_ms() - t_ms)) : w_wy || bz & 2 || t_ms - t_in < 60000 ? 8 : 40);
        t_ms = now_ms();
        read_touch();
        if (pb_poll()) t_in = t_ms;
        if (asleep) continue;
        sw_tick();
        if (tdown || t_in == t_ms) { t_in = t_ms; if (bl_dim) { bl_dim = 0; bl_write(bl_now); } }
        else if (nt_on || ring || bz & 1) t_in = t_ms - 1;      // il comodino, la sveglia o un filmato tengono acceso
        else if (idle_ms() && t_ms - t_in > idle_ms()) { sleep_on(); continue; }
        else if (idle_ms() && bl_max && !bl_dim && t_ms - t_in > idle_ms() - 15000) { bl_dim = 1; bl_write(imax(1, imin(bl_now, bl_max / 10))); }   // preavviso
        if (tdown && press >= B_ROW && press_in && !dlg_on && !(tc_no & 2) && t_ms - d_t > 450 && iabs(tx - d_x) < 20 && iabs(ty - d_y) < 20) { tc_no |= 2; if (A->touch(T_HOLD, d_x, d_y)) { inval_btn(press); press = 0; } }
        if (tdown && gst == 2 && (!rc_on || ra_md == RA_DITO) && d_y - ty > 80 && t_ms - gh_t > 350) { gst = 0; if (press) inval_btn(press); press = 0; rc_open(); rc_press = -2; }      // su e fermo
        if (tdown && scr == S_READ && !press && !gst && !dlg_on && !cc_on && !rc_on && !locked && !ix_sl && !zm_fing && !held_r && t_ms - d_t > 550 && iabs(tx - d_x) < 14 && iabs(ty - d_y) < 14) held_r = 1 + bk_hold(d_x, d_y);       // una parola del libro
        if (!tdown) held_r = 0;
        cm_tick(tdown && !press && !gst && !avv_dito && !dlg_on && !cc_on && !rc_on && !locked && !nt_on && !zm_fing && !drag && t_ms - d_t > 500 && iabs(tx - d_x) < 14 && iabs(ty - d_y) < 14);
        // tasto tenuto premuto: si ripete
        if (tdown && press >= B_KEY && press < B_ROW && !modifier(press - B_KEY) && t_ms - d_t > (rep ? 70 : 450)) { rep = 1; d_t = t_ms; send_key(press - B_KEY); if (!kb_on()) press = 0; }
        // inerzia
        if (!tdown && t_ms - last_v >= 8) {
            struct scroll *s = scroller(); int dt = imin(t_ms - last_v, 50);
            if (s && s->v) {                         // come su iOS: rallenta piano, e in fondo rimbalza
                static int resto; int p = (resto + s->v * dt) / 1000; resto += s->v * dt - p * 1000;
                if (iabs(s->v) < 20) s->v = resto = 0;
                else if (p && !scroll_to(s, s->pos + p)) { el_urto(s, s->dir * s->v); s->v = resto = 0; }
                else s->v -= (s->v < 0 ? -1 : 1) * imax(1, iabs(s->v) * dt / 500);
            }
            last_v = t_ms;
        }
        {   int c; while ((c = waitpid(-1, &i, WNOHANG)) > 0) { nw_reaped(c); net_reaped(c); w_reaped(c); wf_reaped(c); sf_reaped(c); gl_finito(c); lg_reaped(c); for (i = 0; i < ap_n; i++) AP[i]->reaped(c); } }
        w_tick(); wf_tick(); sens_tick(); ck_tick(); ck_anim(); nt_tick(); cl_tick(); fd_tick(); for (i = 0; i < ap_n; i++) AP[i]->tick();
        if (mo_due) { mo_due = 0; mo_sync(1); }
        net_tick();
        if (n_dirty && t_ms - n_t > 1500) n_save();
        off_tick(); ra_tick(); ho_tick(); if (!tdown && el_y && !el_k) el_lascia(); el_tick();
        // una volta al secondo
        if (t_ms - last_s >= (mt_md || ho_md || ra_md || el_k || ((sc = scroller()) && sc->v) ? 2500 : 1000)) {       // mentre qualcosa si muove puo' aspettare: sono venti file da leggere
            last_s = t_ms - last_s > 3000 ? t_ms : last_s + 1000;
            sample(); app_second(); lk_second(); bat_warn(); doc_warn(); warm_tick(); as_pick(); cc_inval(); gl_secondo(); px_secondo(0); wf_wake(); for (i = 0; i < ap_n; i++) AP[i]->second();
            mo_sync(0);
            inval(W - 340, 0, 340, TOPH); { static long mi; if (mi != wall() / 60) { mi = wall() / 60; inval(0, 0, 220, TOPH); } }     // batteria e Wi-Fi; e l'ora, quando cambia il minuto
            if (scr == S_HOME) inval(0, 40, W, 70);
            if (scr == S_SYS) { if (PORT) inval(16, 48, 736, 264); else inval(16, 48, 484, 656); }
            if (scr == S_CAL && t_ms - cal_t > 15000) { go(S_SYS); say("Calibrazione annullata"); }
        }
        if (flash && t_ms - flash_t > 90) { i = flash; flash = 0; layout(); inval_btn(i); }
        if (toast[0] && t_ms - toast_t > 2500) { toast[0] = 0; toast_inval(); }
        sg_tick();
#ifdef PROVA_TEMPI                              // solo per le prove: in /tmp/tempi, per ogni movimento: tipo (1-10 moto.h, 100 pagine della Home, 200+schermata un elenco), fotogrammi, distanza media e massima fra l'uno e l'altro, disegno medio e massimo, il primo (in microsecondi)
        {   static int tf = -1, tk, tn, tm, tdm; static long tu, tsd, tst, t1; long a, b; char s[96]; struct scroll *z = scroller(); int si = ndr || mt_md, k; long tt[2];
            my_syscall2(__NR_clock_gettime, 1, tt); a = tt[0] % 1000 * 1000000 + tt[1] / 1000; if (si) render(); my_syscall2(__NR_clock_gettime, 1, tt); b = tt[0] % 1000 * 1000000 + tt[1] / 1000;
            k = mt_md ? mt_md : ho_md ? 100 : ra_md ? 50 + ra_md : si && z && (z->v || (tdown && drag) || el_k) ? 200 + scr : !si && tk > 100 && z && z->v ? tk : 0;
            if (tf < 0) tf = open("/tmp/tempi", O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
            if (k != tk) { if (tk && tn > 1) { snprintf(s, sizeof s, "%d %d %ld %d %ld %d %ld\n", tk, tn, tst / (tn - 1), tm, tsd / tn, tdm, t1); write(tf, s, strlen(s)); } tk = k; tn = tm = tdm = 0; tsd = tst = 0; t1 = b - a; }
            if (k && si) { if (tn) { tst += a - tu; tm = imax(tm, a - tu); } tu = a; tn++; tsd += b - a; tdm = imax(tdm, b - a); } }
#else
        if (ndr || mt_md) render();
#endif
    }
}
#include "mod_sym.h"
