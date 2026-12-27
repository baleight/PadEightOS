// clip.h - gli appunti: testo copiato da una parte e incollato in un'altra, e il menu che compare accanto al testo scelto.
// Come si sceglie: apps.h (Note), copy.h (Libri, Internet), pick() nelle app a parte. Gli appunti restano in RAM, fino allo spegnimento.
#define CB_MAX 60000
static unsigned short cb[CB_MAX]; static int cb_n, cb_new;      // cb_new: copiato e non ancora incollato
static int u8put(char *o, int c)                // un carattere in UTF-8; quanti byte
{
    if (c < 0x80) { o[0] = c; return 1; }
    if (c < 0x800) { o[0] = 0xC0 | c >> 6; o[1] = 0x80 | (c & 63); return 2; }
    o[0] = 0xE0 | c >> 12; o[1] = 0x80 | (c >> 6 & 63); o[2] = 0x80 | (c & 63); return 3;
}
static void cb_lab(char *o, int n, const char *pre)     // pre e poi l'inizio degli appunti, su una riga sola
{
    int i, k = strlen(pre), sp = 1;
    strlcpy(o, pre, n);
    for (i = 0; i < cb_n && k < n - 12; i++) { int c = cb[i] < 33 ? ' ' : cb[i]; if (c == ' ' && sp) continue; sp = c == ' '; k += u8put(o + k, c); }
    while (k && o[k-1] == ' ') k--;
    strcpy(o + k, i < cb_n ? "…»" : "»");
}
static void cb_said(void) { char b[72]; cb_new = 1; cb_lab(b, 60, "Copiato: «"); say(b); }
static void cb_from16(const unsigned short *s, int n) { if (n <= 0) return; cb_n = imin(n, CB_MAX); memcpy(cb, s, cb_n * sizeof cb[0]); cb_said(); }
static int cb_from8(const char *s, int n)       // da UTF-8, senza spazi in fondo ne' a capo ripetuti; 0 = non c'era niente
{
    const char *e = s + n; int k = 0, nl_ = 0;
    while (e > s && (unsigned char)e[-1] <= ' ') e--;
    while (s < e && (unsigned char)*s <= ' ') s++;
    if (s >= e) return 0;
    while (s < e && k < CB_MAX) {
        int c; if ((unsigned char)*s >= 0xF0) { for (s++; (*s & 0xC0) == 0x80; s++) ; continue; }      // faccine: qui non ci sono
        c = utf8(&s); if (c == '\r') continue;
        if (c == 0xA0) c = ' ';
        if (c == '\n') { if (++nl_ > 2) continue; while (k && cb[k-1] == ' ') k--; } else if (c == ' ' && nl_) continue; else nl_ = 0;
        cb[k++] = c < 32 && c != '\n' ? ' ' : c;
    }
    cb_n = k; cb_said(); return 1;
}

// ---------------------------------------------------------- il menu
enum { CM_COPY, CM_CUT, CM_PASTE, CM_ALL, CM_DICT, CM_TR, CM_WEB, CM_OPEN, CM_TAB, CM_URL, CM_IMG, CM_N };
#define CM(i) (1 << CM_##i)
static const char *const cm_l[CM_N] = {"Copia", "Taglia", "Incolla", "Tutto", "Dizionario", "Traduci", "Cerca", "Apri", "Nuova scheda", "Copia indirizzo", "Salva in Foto"};
static int cm_on, cm_x, cm_y, cm_w, cm_first;   // dove sta; il primo bottone
static void cm_inval(void) { if (cm_on) inval(cm_x - 7, cm_y - 7, cm_w + 14, 58); }
static void cm_put(int it, int x, int ya, int yb)       // le voci it, sopra al testo che va da ya a yb (o sotto, se non c'e' posto)
{
    int i, w = -4, y = ya - 60, bw[CM_N], bot = kb_on() ? KBY : NAVY;
    for (i = 0; i < CM_N; i++) if (it >> i & 1) w += (bw[i] = width(&f_txt, cm_l[i]) + 30) + 4;
    if (w < 0) return;
    if (y < TOPH + 8) y = yb + 28;
    if (y > bot - 54) y = TOPH + 10;
    x = imax(12, imin(x - w / 2, W - 12 - w));
    if (!cm_on || cm_x != x || cm_y != y || cm_w != w) { cm_inval(); cm_on = 1; cm_x = x; cm_y = y; cm_w = w; cm_inval(); }
    for (i = 0; !(it >> i & 1); i++) ;
    cm_first = B_CM + i;
    for (i = 0; i < CM_N; i++) if (it >> i & 1) { add(B_CM + i, x, y, bw[i], 44, ST_TXT, cm_l[i]); x += bw[i] + 4; }
#ifdef UI_TEST                                  // alle prove: le voci e il loro centro
    {   char o[400]; int n = 0, fd = open(RUNDIR "/menu", O_WRONLY | O_CREAT | O_TRUNC, 0644), b; for (b = 0; b < nb; b++) if (B[b].id >= B_CM && B[b].id < B_CM + CM_N) n += snprintf(o + n, sizeof o - n, "%s|%d|%d\n", B[b].lab, B[b].x + B[b].w / 2, y + 22); write(fd, o, n); close(fd); }
#endif
}
