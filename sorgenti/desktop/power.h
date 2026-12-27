// power.h - tasti fisici e tempo di spegnimento dello schermo.
// Pin dal device tree di iOS (nodo "buttons"): 0 Home, 1 Power, 2 volume su, 3 volume giu', 4 levetta laterale. A riposo il livello
// (bit 0 del registro del pin) e' 1, premuto e' 0. Qui si legge soltanto, senza driver.
enum { PB_HOME = 1, PB_POWER = 2, PB_UP = 4, PB_DOWN = 8 };
#ifndef UI_TEST
static volatile unsigned *pb_gpio;
#endif
static void pb_init(void)
{
#ifndef UI_TEST
    int fd = open("/dev/mem", O_RDONLY | O_SYNC | O_CLOEXEC); long p;
    if (fd < 0) return;
    p = my_syscall6(__NR_mmap2, 0, 4096, PROT_READ, MAP_SHARED, fd, 0xbfa00000ul >> 12); close(fd);
    if ((unsigned long)p < (unsigned long)-4095) pb_gpio = (volatile unsigned *)p;
#endif
}
static int pb_read(void)
{
#ifdef UI_TEST
    char b[16]; return rdfile(RUNDIR "/tasti", b, sizeof b) ? atoi(b) & 15 : 0;
#else
    int i, m = 0;
    if (pb_gpio) for (i = 0; i < 4; i++) if (!(pb_gpio[i] & 1)) m |= 1 << i;
#ifdef PROVA_TASTI                              // solo per le prove dal PC: RUNDIR/tasti contiene la somma dei tasti premuti
    { char b[16]; if (rdfile(RUNDIR "/tasti", b, sizeof b)) m |= atoi(b) & 15; }
#endif
    return m;
#endif
}
static int sw_inv;              // letta al contrario: lo scopre il collaudo (check.h)
static int pb_switch(void)      // la levetta sul fianco (pin 4, "ringerab"): 1 inserita, 0 no, -1 non si sa
{
#ifdef UI_TEST
    char b[16]; return rdfile(RUNDIR "/tasti", b, sizeof b) ? !!(atoi(b) & 16) ^ sw_inv : -1;
#else
    return pb_gpio ? (int)!(pb_gpio[4] & 1) ^ sw_inv : -1;
#endif
}
#ifdef UI_TEST
#define AUTO_U 40                               // prove: un "minuto" dura 40 ms
#else
#define AUTO_U 60000
#endif
#define AUTO_N 6
static const short auto_min[AUTO_N] = {5, 1, 2, 10, 30, 0}; static int auto_i, asleep;
static long auto_ms(void)
{
#ifdef UI_TEST
    char b[16]; if (!rdfile(RUNDIR "/auto", b, sizeof b)) return 0;     // solo quando la prova lo chiede
#endif
    return (long)auto_min[auto_i] * AUTO_U;
}
static int locked;
static long idle_ms(void) { long a = auto_ms(); return locked && a > 30000 ? 30000 : a; }      // bloccata: si rispegne presto
static const char *auto_lab(void) { static const char *const l[AUTO_N] = {"5 minuti", "1 minuto", "2 minuti", "10 minuti", "30 minuti", "Mai"}; return l[auto_i]; }
