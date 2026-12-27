// torna.h - "Indietro" riporta a chi ha aperto: da un messaggio si apre un PDF, dal PDF una pagina di Internet, e a ritroso si rifa' la
// stessa strada. Le app non devono farci caso: quando la schermata non ha altro da chiudere, back() torna 0 e qui si trova dove andare.
#define RT_N 8
static struct ret { int at, own, from, fown, gen; } RT[RT_N];   // at: la schermata aperta, from: quella da cui; own, fown: di chi e' la pagina, se sono S_READ; gen: quale pagina
static int rt_n, rt_on, rt_thru, rt_held;       // rt_on: si sta tornando; rt_thru: la schermata di adesso non conta, si tornera' a chi l'ha aperta; rt_held: l'ultima pagina messa da parte
static int rt_id(int s) { return s == S_FIND ? -1 : s == S_CAL || s == S_CHECK ? B_SYS : rc_tile(s); }         // schermate con lo stesso numero sono della stessa app
static void rt_file(char *o, int n, int gen) { snprintf(o, n, RUNDIR "/pagina%d", gen); }
static void rt_lose(int gen) { char p[96]; if (gen) { rt_file(p, sizeof p, gen); unlink(p); } }
static void rt_clear(void) { while (rt_n) rt_lose(RT[--rt_n].gen); rt_lose(rt_held); rt_held = 0; }
static int rt_here(void) { return rt_n && RT[rt_n-1].at == scr && (scr != S_READ || RT[rt_n-1].own == rd_from); }       // questa schermata l'ha aperta un'altra app
static int rt_by(int tile) { int i; for (i = 0; i < rt_n; i++) if (rt_id(RT[i].fown) == tile) return 1; return 0; }     // si puo' ancora tornare a quell'app
static void rt_go(int s)                        // da go(): si sta per passare alla schermata s
{
    int o = scr == S_READ ? rd_from : scr, t = s == S_READ ? bk_from : s, thru = rt_thru; struct ret *r;
    rt_thru = 0; if (rt_on) return;
    if (s == S_HOME || scr == S_HOME || rc_on) { rt_clear(); return; }
    if (thru && rt_here()) { RT[rt_n-1].at = s; RT[rt_n-1].own = t; return; }
    if (rt_id(o) == rt_id(t)) return;
    if (rt_n == RT_N) { rt_lose(RT[0].gen); memmove(RT, RT + 1, sizeof RT - sizeof RT[0]); rt_n--; }
    r = RT + rt_n++; r->at = s; r->own = t; r->from = scr; r->fown = o; r->gen = scr == S_READ ? rd_gen : 0;
}
static void rt_hold(int from)                   // la pagina in bk_txt sta per cambiare: se serve per tornarci si mette da parte, in RAM
{
    char p[96], h[560]; int i, n, fd, k = !rt_on && scr == S_READ && rt_id(from) != rt_id(rd_from);
    for (i = 0; i < rt_n; i++) k |= RT[i].from == S_READ && RT[i].gen == bk_gen;
    if (!k) return;
    rt_file(p, sizeof p, bk_gen); n = snprintf(h, sizeof h, "%d %d %d %d %d\n%s\n%s\n", bk_from, bk_img, bk_one, bk_kept, bk_img ? bk_page : bk_pos, bk_kind, bk_url);
    if ((fd = open(p, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600)) < 0) return;
    k = write(fd, h, n) == n; if (!bk_img) for (i = 0; i < bk_len && k; i += n) k = (n = write(fd, bk_txt + i, bk_len - i)) > 0;
    close(fd); if (!k) { unlink(p); return; }
    for (i = 0; i < rt_n && RT[i].gen != rt_held; i++) ;
    if (i == rt_n && rt_held != bk_gen) rt_lose(rt_held);       // quella di prima non serviva piu'
    rt_held = bk_gen;
}
static int rt_unhold(int gen)                   // di nuovo in bk_txt; 0 = non c'e' piu'
{
    char p[96], *s = bk_txt, *e; int fd, n = 0, r, v[5] = {0, 0, 0, 0, 0}, i;
    rt_file(p, sizeof p, gen); if ((fd = open(p, O_RDONLY | O_CLOEXEC)) < 0) return 0;
    bk_take(0);
    while (n < BK_TXT && (r = read(fd, bk_txt + n, BK_TXT - n)) > 0) n += r;
    close(fd); unlink(p); memset(bk_txt + n, 0, 8);
    for (i = 0; i < 5; i++) v[i] = atoi(skip(s, i));
    for (i = 0; i < 3; i++) { if (!(e = strchr(s, '\n'))) return 0; *e = 0; if (i) strlcpy(i == 1 ? bk_kind : bk_url, s, i == 1 ? sizeof bk_kind : sizeof bk_url); s = e + 1; }
    n -= s - bk_txt; memmove(bk_txt, s, n + 8); bk_len = n;
    bk_from = v[0]; bk_img = v[1]; bk_one = v[2]; bk_kept = v[3]; bk_low = bk_free = bk_np = bk_lw = bk_page = bk_pos = 0; ix_reset();
    if (bk_img) { bk_page = v[4]; bk_len = 0; bk_txt[0] = 0; } else bk_pos = v[4];
    bk_gen = gen; return 1;
}
static void go_ret(void)                        // si esce dalla schermata: a chi l'ha aperta, o a quella da cui dipende, o alla Home
{
    struct ret r; struct app *a; int k;
    if (!rt_here()) { go(scr == S_READ ? rd_from : scr == S_TABS ? S_WEB : scr == S_WIFI ? S_NET : scr == S_CHECK ? S_SYS : S_HOME); return; }
    r = RT[--rt_n]; a = ap_of(r.fown); rt_on = 1;
    if (r.from == S_READ) {
        k = (r.gen == bk_gen && !bk_free) || rt_unhold(r.gen);
        if (a->reopen(S_READ)) ; else if (k) bk_again(); else go(r.fown);
        rt_lose(r.gen);
    } else if (a->reopen(r.from)) ; else if (a->home) action(a->home); else go(r.from);
    rt_on = 0;
}
static void f_chose(const char *p)              // File: scelto p (0 = niente). Si torna all'app che l'aveva chiesto con f_choose()
{
    struct app *a = ap_of(f_pick);
    if (rt_here()) rt_lose(RT[--rt_n].gen);
    rt_on = 1; a->file(p); rt_on = 0;
}
