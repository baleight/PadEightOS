// zframe.h - decodifica dei frame Zephyr2 e inseguimento di un dito (piu' un secondo, per i gesti a due dita).
// Solo logica, nessun accesso all'hardware: si prova su PC con catture reali.
#ifndef ZFRAME_H
#define ZFRAME_H

// Risposta: [0]=EA [1]=seq [2..3]=len [4]=checksum, poi len byte:
//   intestazione 24 byte: [0]=0x44 [1]=n.frame [2]=24 [4..7]=ms [16]=n.dita [17]=28
//   per ogni dito 28 byte: [0]=id [1]=stato [4..5]=x [6..7]=y (int16 LE)
#define ZF_OFF 5
enum { ZS_MAKE = 3, ZS_TOUCH = 4 };      // stati "a contatto"; 5,7,0 = sollevato, 1,2 = vicino

struct touch {
    int x, y, down;      // ultima posizione a contatto
    int count, x0, y0;   // numero di pressioni e inizio dell'ultima
    int id;              // dito inseguito
    int hold;            // dopo il rilascio: ignora le dita rimaste appoggiate
    int x2, y2, down2, id2;     // secondo dito a contatto, solo finche' il primo resta giu'
};

static int zf_s16(const unsigned char *p) { return (short)(p[0] | (p[1] << 8)); }

// Intestazione integra? (la somma dei primi 5 byte e' 0 modulo 256)
static int zf_valid(const unsigned char *f, int n)
{
    return n >= ZF_OFF + 24 && (f[0] & 0xF0) == 0xE0
        && ((f[0] + f[1] + f[2] + f[3] + f[4]) & 0xFF) == 0
        && (f[ZF_OFF] == 0x44 || f[ZF_OFF] == 0x43)
        && f[ZF_OFF + 2] >= 18;
}

// Il secondo dito: lo stesso di prima se c'e' ancora, altrimenti il primo diverso da quello inseguito.
static void zf_second(struct touch *t, const unsigned char *f, int n)
{
    int hl = f[ZF_OFF + 2], nf = f[ZF_OFF + 16], fl = f[ZF_OFF + 17], i;
    const unsigned char *s = 0;
    for (i = 0; i < nf; i++) {
        const unsigned char *p = f + ZF_OFF + hl + i * fl;
        if (ZF_OFF + hl + i * fl + 8 > n) { if (!s) return; break; }      // troncato: resta com'era
        if ((p[1] == ZS_MAKE || p[1] == ZS_TOUCH) && p[0] != t->id && (!s || (t->down2 && p[0] == t->id2))) s = p;
    }
    t->down2 = s != 0;
    if (s) { t->id2 = s[0]; t->x2 = zf_s16(s + 4); t->y2 = zf_s16(s + 6); }
}

// Aggiorna lo stato con un frame valido. Ritorna 1 se qualcosa e' cambiato.
static int zf_update(struct touch *t, const unsigned char *f, int n)
{
    int hl = f[ZF_OFF + 2], nf = f[ZF_OFF + 16], fl = f[ZF_OFF + 17];
    const unsigned char *mine = 0, *first = 0;
    int i, contacts = 0, cut = 0;
    if (nf && fl < 8) return 0;
    for (i = 0; i < nf; i++) {
        int o = ZF_OFF + hl + i * fl;
        if (o + 8 > n) { cut = 1; break; }
        if (f[o + 1] != ZS_MAKE && f[o + 1] != ZS_TOUCH) continue;
        contacts++;
        if (!first) first = f + o;
        if (t->down && f[o] == t->id) mine = f + o;
    }
    if (t->down) {
        if (mine) { t->x = zf_s16(mine + 4); t->y = zf_s16(mine + 6); zf_second(t, f, n); return 1; }
        if (cut) return 0;                       // frame troncato: non si sa
        t->down = t->down2 = 0; t->hold = contacts > 0;
        return 1;
    }
    if (!contacts) { if (!cut) t->hold = 0; return 0; }
    if (t->hold) return 0;
    t->id = first[0]; t->down = 1; t->count++;
    t->x = t->x0 = zf_s16(first + 4); t->y = t->y0 = zf_s16(first + 6);
    t->down2 = 0; zf_second(t, f, n);
    return 1;
}
#endif
