/* json.h - legge una risposta JSON in un albero (e' lo stesso di AppStorEight/youtube/json.h: vanno cambiati insieme). Le stringhe restano nel testo, che viene modificato: vive quanto l'albero.
 *   struct js *r = js_leggi(&m, testo);  js_testo(js_in(r, "a.b.0.c"), "")  js_ogni(r, "videoRenderer", funzione, dato) */
#include <stdlib.h>
#include <string.h>
struct js { char t; int n; const char *k, *s; struct js *figlio, *dopo; };       /* t: { [ " 0 (numero) t f n; k: il nome, dentro un oggetto; n: quante voci, o la lunghezza */
struct js_mem { struct js_pezzo { struct js_pezzo *prima; int n; struct js v[500]; } *p; const char *err; };

static struct js *js_nuovo(struct js_mem *m)
{
    if (!m->p || m->p->n == 500) { struct js_pezzo *q = malloc(sizeof *q); if (!q) return 0; q->prima = m->p; q->n = 0; m->p = q; }
    return memset(&m->p->v[m->p->n++], 0, sizeof(struct js));
}
static void js_libera(struct js_mem *m) { while (m->p) { struct js_pezzo *q = m->p->prima; free(m->p); m->p = q; } }
static char *js_spazi(char *p) { while (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') p++; return p; }
static int js_esa(const char *p) { int v = 0, i; for (i = 0; i < 4; i++) { int c = p[i]; c = c >= '0' && c <= '9' ? c - '0' : (c | 32) >= 'a' && (c | 32) <= 'f' ? (c | 32) - 'a' + 10 : -1; if (c < 0) return -1; v = v * 16 + c; } return v; }
static char *js_stringa(char *p, const char **s, int *n)        /* p: dopo le virgolette. Ritorna dopo quelle di chiusura, o 0 */
{
    char *o = p, *i = p;
    for (*s = p; *p != '"'; ) {
        if (!*p) return 0;
        if (*p != '\\') { *o++ = *p++; continue; }
        switch (*++p) {
        case 'n': *o++ = '\n'; p++; break;
        case 't': *o++ = '\t'; p++; break;
        case 'r': case 'b': case 'f': *o++ = ' '; p++; break;
        case 'u': {
            int c = js_esa(p + 1), d;
            if (c < 0) return 0;
            p += 5;
            if (c >= 0xD800 && c < 0xDC00) { if (p[0] == '\\' && p[1] == 'u' && (d = js_esa(p + 2)) >= 0xDC00 && d < 0xE000) { c = 0x10000 + ((c - 0xD800) << 10) + (d - 0xDC00); p += 6; } else c = 0xFFFD; }
            else if (c >= 0xDC00 && c < 0xE000) c = 0xFFFD;
            if (!c) c = ' ';                    /* uno zero in mezzo troncherebbe il testo */
            if (c < 0x80) *o++ = c;
            else if (c < 0x800) { *o++ = 0xC0 | c >> 6; *o++ = 0x80 | (c & 63); }
            else if (c < 0x10000) { *o++ = 0xE0 | c >> 12; *o++ = 0x80 | (c >> 6 & 63); *o++ = 0x80 | (c & 63); }
            else { *o++ = 0xF0 | c >> 18; *o++ = 0x80 | (c >> 12 & 63); *o++ = 0x80 | (c >> 6 & 63); *o++ = 0x80 | (c & 63); }
            break; }
        case 0: return 0;
        default: *o++ = *p++;
        }
    }
    p++; *o = 0; *n = o - i; return p;           /* il testo che esce non e' mai piu' lungo: o non supera p */
}
static char *js_valore(struct js_mem *m, char *p, struct js **r, int fondo)
{
    struct js *x = js_nuovo(m), **u;
    if (!x || fondo > 120) { m->err = "memoria o troppi livelli"; return 0; }
    *r = x; p = js_spazi(p); x->t = *p;
    switch (*p) {
    case '"': return js_stringa(p + 1, &x->s, &x->n);
    case '{': case '[': {
        char fine = *p == '{' ? '}' : ']';
        u = &x->figlio; p = js_spazi(p + 1);
        if (*p == fine) return p + 1;
        for (;;) {
            const char *k = 0; int kn; struct js *v;
            p = js_spazi(p);
            if (fine == '}') { if (*p != '"' || !(p = js_stringa(p + 1, &k, &kn))) return 0; p = js_spazi(p); if (*p++ != ':') return 0; }
            if (!(p = js_valore(m, p, &v, fondo + 1))) return 0;
            v->k = k; *u = v; u = &v->dopo; x->n++; p = js_spazi(p);
            if (*p == fine) return p + 1;
            if (*p++ != ',') return 0;
        } }
    case 't': if (strncmp(p, "true", 4)) return 0; return p + 4;
    case 'f': if (strncmp(p, "false", 5)) return 0; return p + 5;
    case 'n': if (strncmp(p, "null", 4)) return 0; return p + 4;
    default:
        if (*p != '-' && (*p < '0' || *p > '9')) return 0;
        x->t = '0'; x->s = p; p += strspn(p, "+-0123456789.eE"); x->n = p - x->s; return p;            /* non finisce con uno zero: js_num si ferma da se' */
    }
}
static struct js *js_leggi(struct js_mem *m, char *testo)
{
    struct js *r = 0; m->p = 0; m->err = 0;
    if (!js_valore(m, testo, &r, 0)) { js_libera(m); return 0; }
    return r;
}
static struct js *js_in(const struct js *x, const char *via)   /* "a.b.0.c": 0 se manca qualcosa */
{
    while (x && *via) {
        const char *e = strchr(via, '.'); int l = e ? e - via : (int)strlen(via), i; const struct js *f = x->figlio;
        if (x->t == '[') { for (i = atoi(via); f && i > 0; i--) f = f->dopo; }
        else for (; f && (strncmp(f->k, via, l) || f->k[l]); f = f->dopo) ;
        x = f; via = e ? e + 1 : via + l;
    }
    return (struct js *)x;
}
static const char *js_testo(const struct js *x, const char *senno) { return x && x->t == '"' ? x->s : senno; }
static long long js_num(const struct js *x, long long senno) { return !x || (x->t != '"' && x->t != '0') ? senno : atoll(x->s); }        /* YouTube scrive certi numeri fra virgolette */
/* chiama f per ogni valore di nome k, dovunque sia, nell'ordine in cui compare; se f ritorna 1 non guarda dentro quello; -1: basta */
static int js_ogni(struct js *x, const char *k, int (*f)(struct js *, void *), void *d)
{
    struct js *v;
    for (v = x ? x->figlio : 0; v; v = v->dopo) {
        int r = 0;
        if (v->k && !strcmp(v->k, k)) r = f(v, d);
        if (r < 0 || (!r && js_ogni(v, k, f, d) < 0)) return -1;
    }
    return 0;
}
static int js_primo_(struct js *v, void *d) { *(struct js **)d = v; return -1; }
static struct js *js_primo(struct js *x, const char *k) { struct js *r = 0; js_ogni(x, k, js_primo_, &r); return r; }
