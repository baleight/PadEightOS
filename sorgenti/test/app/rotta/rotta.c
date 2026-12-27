// rotta.c - un'app che si rompe apposta, per test_store.py: con RUNDIR/rotta = "1" tocca memoria che non c'e' mentre si apre, "2" lo fa
// dentro una funzione del sistema, "3" non finisce mai, "4" si rompe appena caricata. Senza il file non fa niente di male.
#include "ipadui.h"
static int how(void) { char b[8]; return rdfile(RUNDIR "/rotta", b, sizeof b) ? b[0] - '0' : 0; }
static void ro_start(void) { if (how() == 4) *(volatile int *)8 = 1; }
static int ro_act(int id)
{
    volatile int n = 1;
    if (id != B_APP) return 0;
    if (how() == 1) *(volatile int *)4 = 1;
    if (how() == 2) say((const char *)12);
    if (how() == 3) while (n) ;
    go(S_APP); return 1;
}
static void ro_draw(void) { textc(&f_big, 0, 300, W, 40, "Tutto bene", C(ON_SURFACE)); }
APP = {APP_HEAD("rotta", "Rotta"), .home = B_APP, .ord = 300, .scr = {S_APP}, .hue = 11, .start = ro_start, .action = ro_act, .draw = ro_draw};
