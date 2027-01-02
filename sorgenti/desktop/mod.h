// mod.h - le app. Quelle del sistema sono qui dentro; le altre sono file a parte, APPDIR/ID/ID.mod, caricati dentro l'interfaccia
// (carica.h): girano veloci come se ne facessero parte, ma si aggiungono e si tolgono. Un'app usa le funzioni del sistema per
// nome: la tabella nome -> indirizzo (mod_sym.h) la genera moduli.py da questi sorgenti.
#include "app.h"
#include "carica.h"
#ifndef APPDIR
#define APPDIR "/app"
#endif
#define AP_MAX 48
static const char *const mo_vecchie[] = {"gleam", "navigatore", 0};       // app che il sistema non usa piu': non si caricano ne' si mostrano, e dopo un po' si tolgono (gleam.h)
static int mo_vecchia(const char *id) { int i; for (i = 0; mo_vecchie[i]; i++) if (!strcmp(mo_vecchie[i], id)) return 1; return 0; }
static int nil(void) { return 0; }              // al posto di quello che manca
static struct app *AP[AP_MAX], no_app, *A = &no_app; static int ap_n;       // le app presenti, in ordine; A: quella a schermo
static struct mod { char id[24]; struct elfmod e; struct app a; int on; unsigned long ino, when; } MO[AP_MAX];  // id vuoto: posto libero. ino, when: di quale file e' (se cambia, l'app e' stata aggiornata)
static struct { char id[24], why[96]; } MB[AP_MAX]; static int mb_n, mo_safe;       // le app che ci sono ma non vanno, e il perche'; mo_safe: avviata senza app (ui-run)
static int scr, rd_from, rd_gen;                // la schermata; su S_READ, di chi e' la pagina (la schermata della sua app) e il suo numero (leggi.h)
#define SERV(r, n, a) static r (*n) a = (r (*) a)nil;
#include "servizi.h"
#undef SERV
static const struct { const char *n; void **p; } mo_srv[] = {
#define SERV(r, n, a) {#n, (void **)&n},
#include "servizi.h"
#undef SERV
    {0, 0}};
extern const struct mo_sym { const char *n; const void *p; } mo_sym[]; extern const int mo_syms;       // in fondo a ipadui.c

static struct app *ap_of(int s) { int i, k; if (s == S_READ) s = rd_from; for (i = 0; i < ap_n && s; i++) for (k = 0; k < 8 && AP[i]->scr[k]; k++) if (AP[i]->scr[k] == s) return AP[i]; return &no_app; }
static struct app *ap_id(const char *id) { int i; for (i = 0; i < ap_n; i++) if (!strcmp(AP[i]->id, id)) return AP[i]; return 0; }
static struct app *ap_tile(int b) { int i; for (i = 0; i < ap_n && b; i++) if (AP[i]->home == b) return AP[i]; return 0; }
static void ap_fill(struct app *a) { void **p = (void **)&a->icon, **e = (void **)(a + 1); static int no = -1; int i; for (i = 0; i < 2; i++) if (!a->ev[i]) a->ev[i] = &no; for (; p < e; p++) if (!*p) *p = (void *)nil; }
static void ap_add(struct app *a) { int i; if (ap_n == AP_MAX) return; ap_fill(a); for (i = ap_n++; i > 0 && AP[i-1]->ord > a->ord; i--) AP[i] = AP[i-1]; AP[i] = a; A = ap_of(scr); }
static void ap_del(struct app *a) { int i, k = 0; for (i = 0; i < ap_n; i++) if (AP[i] != a) AP[k++] = AP[i]; ap_n = k; A = ap_of(scr); }

static void ap_stop(void) { int i; for (i = 0; i < ap_n; i++) AP[i]->stop(); }
static void ap_sleep(int on) { int i; for (i = 0; i < ap_n; i++) AP[i]->sleep(on); }
static void ap_hush(void) { int i; for (i = 0; i < ap_n; i++) AP[i]->hush(); }
static int ap_suona(void) { int i; if (m_playing()) return 1; for (i = 0; i < ap_n; i++) if (AP[i]->busy() & 4) return 1; return 0; }          // si sta ascoltando qualcosa: vale anche al buio
static int ap_open(const char *path, int from) { int i, r; for (i = 0; i < ap_n; i++) if ((r = AP[i]->open(path, from))) return r; return 0; }
static int ap_lines(int where, char *o, int n)  // quello che le app hanno da dire sotto la data, dall'ultima alla prima
{
    char t[120]; int i, k = 0; o[0] = 0;
    for (i = ap_n - 1; i >= 0 && k < n - 12; i--) if (AP[i]->line(where, t, sizeof t)) k = imin(n - 1, k + snprintf(o + k, n - k, "%s%s", k ? "   •   " : "", t));
    return k;
}
static void ap_save(void) { int i; for (i = 0; i < ap_n; i++) AP[i]->save(); }

static void *mo_serv(const char *n) { int i; void *p; for (i = 0; i < AP_MAX; i++) if (MO[i].on && (p = em_sym(&MO[i].e, n))) return p; return 0; }
static void *mo_find(const char *n)             // da un nome che un'app cerca al suo indirizzo
{
    int a = 0, b = mo_syms - 1, i, c; void *p;
    while (a <= b) { i = (a + b) / 2; c = strcmp(n, mo_sym[i].n); if (!c) return (void *)mo_sym[i].p; if (c < 0) b = i - 1; else a = i + 1; }
    for (i = 0; mo_srv[i].n; i++) if (!strcmp(n, mo_srv[i].n)) return (p = mo_serv(n)) ? p : (void *)nil;
    return 0;
}
static void mo_bind(void)                       // chi offre che cosa e' cambiato: si rifanno i collegamenti fra le app
{
    int i; void *p;
    for (i = 0; mo_srv[i].n; i++) *mo_srv[i].p = (p = mo_serv(mo_srv[i].n)) ? p : (void *)nil;
    for (i = 0; i < AP_MAX; i++) if (MO[i].on) em_link(&MO[i].e, mo_find, 1);
}
static struct mod *mo_id(const char *id) { int i; for (i = 0; i < AP_MAX; i++) if (!strcmp(MO[i].id, id)) return MO + i; return 0; }
static void mo_path(char *o, int n, const char *id) { snprintf(o, n, APPDIR "/%s/%s.mod", id, id); }
static struct mod *mo_load(const char *id)      // carica APPDIR/id/id.mod, da avviare con mo_start; 0: il motivo e' in em_err
{
    struct mod *m = mo_id(""); const struct app *a; char p[128]; struct stat st;
    if (!m || strlen(id) >= sizeof m->id) { strcpy(em_err, "troppe app"); return 0; }
    mo_path(p, sizeof p, id);
    if (stat(p, &st) || em_load(&m->e, p)) return 0;
    if (!(a = em_sym(&m->e, "app"))) { em_free(&m->e); strcpy(em_err, "modulo senza app"); return 0; }
    if (a->api != APP_API) { em_free(&m->e); strcpy(em_err, "è fatta per un'altra versione del sistema"); return 0; }
    strcpy(m->id, id); m->on = 0; m->ino = st.st_ino; m->when = st.st_mtim.tv_sec * 1000ul + st.st_mtim.tv_nsec / 1000000;
    return m;
}
static void mo_drop(struct mod *m)              // toglie l'app dalla memoria
{
    if (m->on) { m->a.stop(); ap_del(&m->a); m->on = 0; mo_bind(); }
    em_free(&m->e); m->id[0] = 0;
}
static int mo_start(struct mod *m)              // collega e avvia; -1: il motivo e' in em_err
{
    const struct app *a = em_sym(&m->e, "app");
    m->on = 1;
    if (em_link(&m->e, mo_find, 0)) { m->on = 0; mo_drop(m); return -1; }
    memset(&m->a, 0, sizeof m->a); memcpy(&m->a, a, imin(a->size, sizeof m->a)); m->a.id = m->id;
    mo_bind(); ap_add(&m->a); m->a.start();
    return 0;
}
