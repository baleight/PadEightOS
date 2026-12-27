// zephyr2.h - accesso al controller touch Zephyr2 dell'iPad 1 (S5L8930):
// I2C0/PMU, SPI1, NOR (sola lettura), bootloader HBPP e protocollo Z2.
// Codice comune a touchd.c (daemon) e mtprobe.c (diagnostica).
#ifndef ZEPHYR2_H
#define ZEPHYR2_H

#define GPIO_BASE 0xBFA00000u
#define PMGR_BASE 0xBF100000u
#define SPI1_BASE 0x82100000u
#define SPI0_BASE 0x82000000u
#define I2C0_BASE 0x83200000u
#define CLKGATE   (PMGR_BASE + 0x1010u)

static volatile unsigned int *gpio, *pmgr, *spi1, *spi0, *i2c0;
static unsigned char fwbuf[65536];

// Pin touch (lineari) e latch interrupt GPIO (base+0x880, blocco 0).
#define T_RST 20
#define T_ATN 21
#define T_CS  49
#define T_ENDL 15
#define T_ATNBIT (1u<<(T_ATN&31))
static volatile unsigned int *t_icsts;

#ifdef Z2_MOCK
#include "../test/z2_mock.h"          // controller simulato (solo test su PC)
#else
// Latch ATN: si azzera scrivendo 1. Il pin e' attivo basso.
static int  atn_latched(void) { return (t_icsts[0] & T_ATNBIT) ? 1 : 0; }
static void atn_clear(void)   { t_icsts[0] = T_ATNBIT; }
static int  atn_pin(void)     { return gpio[T_ATN] & 1; }
static long now_ms(void)      // orologio monotono (32 bit: usare solo differenze)
{
    struct { long long s, ns; } t = {0, 0};
    my_syscall2(__NR_clock_gettime64, 1 /* CLOCK_MONOTONIC */, &t);
    return (long)((unsigned long)t.s * 1000u + (unsigned long)t.ns / 1000000u);
}
#endif

#ifndef Z2_MOCK
// --- I2C0 (A4), polling. Registri: 0x0 addr, 0x10 cmd, 0x14, 0x18 len, 0x20 fifo, 0x24 go, 0xC stato
#define I2C_ADDR   (i2c0[0x0/4])
#define I2C_R8     (i2c0[0x8/4])
#define I2C_RC     (i2c0[0xC/4])
#define I2C_R10    (i2c0[0x10/4])
#define I2C_R14    (i2c0[0x14/4])
#define I2C_R18    (i2c0[0x18/4])
#define I2C_R20    (i2c0[0x20/4])
#define I2C_R24    (i2c0[0x24/4])

// Legge 'len' byte dal registro 'reg' del PMU (addr 7-bit 0x74). Ritorna reg C finale.
static unsigned int i2c_read(unsigned int addr7, unsigned int reg, unsigned char *out, int len)
{
    I2C_RC = I2C_RC;        // ack eventuale pending
    I2C_ADDR = addr7;
    I2C_R14 = 0;
    I2C_R10 = reg;
    I2C_R18 = len;
    I2C_R24 = 4;            // read | 4
    // attende completamento
    int i;
    unsigned int st = 0;
    for (i = 0; i < 200000; i++) {
        st = I2C_RC;
        if (st & 0x100) break;    // ipotesi: bit done
        if (i == 60000) usleep(3000);
    }
    for (i = 0; i < len; i++)
        out[i] = I2C_R20 & 0xFF;
    return st;
}

// Scrive un byte 'data' nel registro 'reg' del PMU (addr 7-bit 0x74).
static unsigned int i2c_write(unsigned int addr7, unsigned int reg, unsigned int data)
{
    I2C_RC = I2C_RC;
    I2C_ADDR = addr7;
    I2C_R14 = 0;
    I2C_R10 = reg;
    I2C_R18 = 1;
    I2C_R20 = data;
    I2C_R24 = 5;           // write | 4
    int i; unsigned int st = 0;
    for (i = 0; i < 200000; i++) {
        st = I2C_RC;
        if (st & 0x10) break;
        if (i == 60000) usleep(3000);
    }
    usleep(1000);
    return st;
}

// ---- SPI1 (0x82100000) PIO. Offsets/4: ctrl0 cfg1 stat2 pin3 txd4 rxd8 clkdiv12 rxcnt13 txcnt19
#define SPI_CTRL   (spi1[0])
#define SPI_CFG    (spi1[1])
#define SPI_STAT   (spi1[2])
#define SPI_PIN    (spi1[3])
#define SPI_TXD    (spi1[4])
#define SPI_RXD    (spi1[8])
#define SPI_CLKDIV (spi1[12])
#define SPI_RXCNT  (spi1[13])
#define SPI_TXCNT  (spi1[19])

static void spi1_setup(unsigned div, int cpol, int cpha)
{
    SPI_CTRL = 0;
    SPI_CFG  = 0x38 | ((cpha&1)<<1) | ((cpol&1)<<2);  // MASTER|ENSCK|0x20 | cpha | cpol | word8 (come openiBoot)
    SPI_CLKDIV = div;
    SPI_PIN  = 2;
    SPI_CTRL = 1;          // enable
}

// Transfer full-duplex PIO: scrive outLen byte, legge inLen byte (<=31).
static void spi1_txrx(const unsigned char *out, int outLen, unsigned char *in, int inLen)
{
    SPI_CTRL |= (1u<<2);    // flush TX fifo
    SPI_CTRL |= (1u<<3);    // flush RX fifo
    SPI_RXCNT = inLen;
    SPI_TXCNT = outLen;
    int i;
    for (i = 0; i < outLen; i++) SPI_TXD = out[i];
    SPI_CFG = SPI_CFG;      // ricommit
    SPI_CTRL = 1;          // start
    int got = 0, guard = 0;
    while (got < inLen && guard++ < 2000000) {
        unsigned st = SPI_STAT;
        int avail = (st >> 11) & 0x1f;     // RX_BUFFER_LEFT
        while (avail > 0 && got < inLen) { in[got++] = SPI_RXD & 0xff; avail--; }
    }
    for (; got < inLen; got++) in[got] = 0;
}

// Transfer PIO fedele al driver kernel A4 (spi-s5l8930): FIFO 16 word,
// TXCNT/RXCNT prima di riempire, full-duplex arbitrario, attesa DONE.
static int spi1_xfer(const unsigned char *tx, int txn, unsigned char *rx, int rxn, unsigned div)
{
    SPI_CTRL = 0;
    SPI_CLKDIV = div;
    SPI_CFG  = 0x4018;
    SPI_PIN  = 2;
    SPI_CTRL = 1;
    SPI_CTRL = 1 | (1u<<2) | (1u<<3);
    SPI_STAT = SPI_STAT;
    SPI_TXCNT = txn;
    SPI_RXCNT = rx ? rxn : 0;
    SPI_CTRL = 1;
    unsigned txi = 0, rxi = 0;
    long stalled = 0;
    while (rx ? (rxi < (unsigned)rxn) : 1) {
        unsigned st = SPI_STAT;
        unsigned done = txi + rxi;
        int room = 16 - (int)((st >> 6) & 0x1f);
        if (rx) {
            int free_rx = 16 - (int)(txi - rxi) - (int)((st >> 11) & 0x1f);
            if (room > free_rx) room = free_rx;
        }
        while (room-- > 0 && txi < (unsigned)txn) { SPI_TXD = tx ? tx[txi] : 0; txi++; }
        if (rx) {
            int n = (st >> 11) & 0x1f;
            while (n-- > 0 && rxi < (unsigned)rxn) rx[rxi++] = SPI_RXD;
        } else {
            unsigned st2 = SPI_STAT;
            if (txi >= (unsigned)txn && (((st2 >> 6) & 0x1f) == 0)) break;
        }
        if (txi + rxi == done) { if (++stalled > 200000L) return -1; } else stalled = 0;
    }
    if (!rx) { long sp; for (sp = 0; sp < 200000L; sp++) if (SPI_STAT & 0x400002) break; }
    SPI_STAT = SPI_STAT;
    return 0;
}

#endif  // !Z2_MOCK

// Stampa hex a 2 cifre per byte (nolibc non supporta il flag '0' in %02x).
static void phex2(const unsigned char *p, int n)
{
    int i;
    for (i = 0; i < n; i++) printf("%x%x", p[i] >> 4, p[i] & 0xf);
}

// HBPP: costruisce i comandi readRegister / writeRegister (come openiBoot z2).
static void hbpp_read_tx(unsigned addr, unsigned char *tx)
{
    tx[0]=0x1C; tx[1]=0x73;
    tx[2]=(addr>>8)&0xFF; tx[3]=addr&0xFF; tx[4]=(addr>>24)&0xFF; tx[5]=(addr>>16)&0xFF;
    unsigned ck=0; int i; for(i=2;i<6;i++) ck+=tx[i];
    tx[6]=(ck>>8)&0xFF; tx[7]=ck&0xFF;
}
static void hbpp_write_tx(unsigned addr, unsigned val, unsigned mask, unsigned char *tx)
{
    tx[0]=0x1E; tx[1]=0x33;
    tx[2]=(addr>>8)&0xFF; tx[3]=addr&0xFF; tx[4]=(addr>>24)&0xFF; tx[5]=(addr>>16)&0xFF;
    tx[6]=(mask>>8)&0xFF; tx[7]=mask&0xFF; tx[8]=(mask>>24)&0xFF; tx[9]=(mask>>16)&0xFF;
    tx[10]=(val>>8)&0xFF; tx[11]=val&0xFF; tx[12]=(val>>24)&0xFF; tx[13]=(val>>16)&0xFF;
    unsigned ck=0; int i; for(i=2;i<14;i++) ck+=tx[i];
    tx[14]=(ck>>8)&0xFF; tx[15]=ck&0xFF;
}

// ============ Transport touch (SPI1 + ATN latch) ============
static unsigned char blobbuf[0x410];   // area di lavoro pacchetto dati HBPP
static unsigned char calbuf[4096];     // calibrazione reale letta da NOR

static void t_cs_xfer(const unsigned char *tx, int txn, unsigned char *rx, int rxn, unsigned div, unsigned pre_us)
{
    spi1_setup(div, 0, 0);
    gpio[T_CS] &= ~1;
    if (pre_us) usleep(pre_us);
    spi1_xfer(tx, txn, rx, rxn, div);
    gpio[T_CS] |= 1;
}
static int t_wait_atn(int max_ms)
{
    int k;
    for (k = 0; k < max_ms * 4 && !atn_latched(); k++) usleep(250);
    return atn_latched();
}
static int t_short_ack(unsigned char *r2)
{
    unsigned char a2[2] = {0x1A, 0xA1};
    t_cs_xfer(a2, 2, r2, 2, 289, 10000);
    return (r2[0] << 8) | r2[1];
}
static int t_bl_read(unsigned addr, unsigned *val)
{
    unsigned char tx[8], r1[8], ra[8];
    hbpp_read_tx(addr, tx);
    atn_clear();
    t_cs_xfer(tx, 8, r1, 8, 289, 5000);
    int atn = t_wait_atn(100);
    unsigned char ack[8] = {0x1A,0xA1,0x18,0xE1,0x18,0xE1,0x18,0xE1};
    t_cs_xfer(ack, 8, ra, 8, 289, 10000);
    *val = (ra[2]<<8) | ra[3] | (ra[4]<<24) | (ra[5]<<16);
    return atn;
}
static int t_bl_write(unsigned addr, unsigned value, unsigned mask)
{
    unsigned char tx[16], r[16], r2[2];
    hbpp_write_tx(addr, value, mask, tx);
    atn_clear();
    t_cs_xfer(tx, 16, r, 16, 289, 5000);
    int atn = t_wait_atn(100);
    int res = t_short_ack(r2);
    (void)atn;
    return res;
}
// Carica 'len' byte da 'src' (NULL => zeri) a 'addr' come MTSPIBootloader_Z2:
// pacchetti dati <=0x3F0, header + dati con byte-swap middle-endian + checksum.
// (Fedele a openiBoot makeBootloaderDataPacket; il byte-swap conta per dati veri.)
static int t_load_blob(const unsigned char *src, int len, unsigned addr)
{
    int left = (len + 3) & ~3;
    unsigned cur = addr;
    unsigned srcoff = 0;
    int chunks = 0;
    unsigned char *o = blobbuf;
    while (left > 0) {
        int to = left > 0x3F0 ? 0x3F0 : left;
        int i; unsigned ck;
        o[0] = 0x18; o[1] = 0xE1;
        o[2] = 0x30; o[3] = 0x01;
        o[4] = ((to >> 2) >> 10) & 0xFF;
        o[5] = (to >> 2) & 0xFF;
        o[6] = (cur >> 8) & 0xFF;
        o[7] = cur & 0xFF;
        o[8] = (cur >> 24) & 0xFF;
        o[9] = (cur >> 16) & 0xFF;
        ck = 0; for (i = 4; i < 10; i++) ck += o[i];
        o[10] = (ck >> 8) & 0xFF; o[11] = ck & 0xFF;
        for (i = 0; i < to; i += 4) {
            unsigned char d0=0,d1=0,d2=0,d3=0;
            if (src) {
                if ((int)(srcoff+i+0) < len) d0 = src[srcoff+i+0];
                if ((int)(srcoff+i+1) < len) d1 = src[srcoff+i+1];
                if ((int)(srcoff+i+2) < len) d2 = src[srcoff+i+2];
                if ((int)(srcoff+i+3) < len) d3 = src[srcoff+i+3];
            }
            o[12+i+0] = d1; o[12+i+1] = d0; o[12+i+2] = d3; o[12+i+3] = d2;
        }
        ck = 0; for (i = 12; i < 12 + to; i++) ck += o[i];
        o[12+to+0] = (ck >> 8) & 0xFF; o[12+to+1] = ck & 0xFF;
        o[12+to+2] = (ck >> 24) & 0xFF; o[12+to+3] = (ck >> 16) & 0xFF;
        atn_clear();
        gpio[T_CS] &= ~1;
        spi1_setup(5, 0, 0);
        spi1_xfer(o, to + 16, 0, 0, 5);
        gpio[T_CS] |= 1;
        int atn = t_wait_atn(500);
        unsigned char r2[2];
        int ack = t_short_ack(r2);
        printf("blob %d @%x len=%d ATN=%d ACK=%x%s\n", chunks, cur, to, atn, ack, (ack==0x4BC1)?" OK":"");
        if (ack != 0x4BC1) return ack;
        cur += to; left -= to; srcoff += to; chunks++;
    }
    return 0x4BC1;
}
static int t_load_zero_blob(int len, unsigned addr) { return t_load_blob(0, len, addr); }

// ============ Protocollo post-boot Z2 (E2/GET/SET) ============
static void z2_fill_sum(unsigned char *b)
{
    unsigned s = 0; int i;
    for (i = 0; i < 14; i++) s += b[i];
    b[14] = s & 0xFF; b[15] = (s >> 8) & 0xFF;
}
static void z2_get(int id, int len, int lng, unsigned char *out)
{
    unsigned char c[16], r[16], b[64], a[64];
    int n, i;
    memset(c, 0, 16);
    c[0] = lng ? 0xE7 : 0xE6;
    c[1] = id; c[2] = 0; c[3] = len & 0xFF; c[4] = (len >> 8) & 0xFF;
    c[14] = (c[0] + c[1] + c[3] + c[4]) & 0xFF;
    c[15] = ((c[0] + c[1] + c[3] + c[4]) >> 8) & 0xFF;
    t_cs_xfer(c, 16, r, 16, 289, 1000);
    n = lng ? len + 5 : 16; if (n > 64) n = 64;
    memset(b, 0, n);
    memcpy(b, c, 4); b[2] = 1;
    b[n-2] = c[14]; b[n-1] = c[15];
    t_cs_xfer(b, n, a, n, 289, 1000);
    printf("GET %x len=%d lng=%d -> ", id, len, lng); phex2(a, n < 32 ? n : 32); printf("\n");
    if (out) { for (i = 0; i < n && i < 64; i++) out[i] = a[i]; }
}
static void z2_set(int id, const unsigned char *data, int len)
{
    unsigned char c[16], r[16];
    memset(c, 0, 16); c[0] = 0xE4; c[1] = id; c[2] = len;
    if (len > 0) memcpy(c + 3, data, len);
    z2_fill_sum(c);
    t_cs_xfer(c, 16, r, 16, 289, 1000);
    printf("SET %x -> ", id); phex2(r, 16); printf("\n");
    memset(c, 0, 16); c[0] = 0xE1;
    z2_fill_sum(c);
    t_cs_xfer(c, 16, r, 16, 289, 1000);
}

// ============ NOR su SPI0 (Atmel AT25DF081A): lettura + syscfg MtCl ============
#define NOR_CS_LIN (8*5+5)   /* GPIO 0x505 */
#ifndef Z2_MOCK
static int spi0_xfer(const unsigned char *tx, int txn, unsigned char *rx, int rxn, unsigned div)
{
    spi0[0] = 0;
    spi0[12] = div;
    spi0[1] = 0x4018;
    spi0[3] = 2;
    spi0[0] = 1;
    spi0[0] = 1 | (1u<<2) | (1u<<3);
    spi0[2] = spi0[2];
    spi0[19] = txn;
    spi0[13] = rx ? rxn : 0;
    spi0[0] = 1;
    unsigned txi = 0, rxi = 0; long stalled = 0;
    while (rx ? (rxi < (unsigned)rxn) : 1) {
        unsigned st = spi0[2];
        unsigned done = txi + rxi;
        int room = 16 - (int)((st >> 6) & 0x1f);
        if (rx) {
            int free_rx = 16 - (int)(txi - rxi) - (int)((st >> 11) & 0x1f);
            if (room > free_rx) room = free_rx;
        }
        while (room-- > 0 && txi < (unsigned)txn) { spi0[4] = tx ? tx[txi] : 0; txi++; }
        if (rx) {
            int n = (st >> 11) & 0x1f;
            while (n-- > 0 && rxi < (unsigned)rxn) rx[rxi++] = spi0[8];
        } else {
            unsigned st2 = spi0[2];
            if (txi >= (unsigned)txn && (((st2 >> 6) & 0x1f) == 0)) break;
        }
        if (txi + rxi == done) { if (++stalled > 2000000L) return -1; } else stalled = 0;
    }
    spi0[2] = spi0[2];
    return 0;
}
#endif
static void nor_read(unsigned off, unsigned char *dst, int len)
{
    gpio[NOR_CS_LIN] |= 2;          // output enable
    gpio[NOR_CS_LIN] |= 1;          // deseleziona (alto)
    while (len > 0) {
        int chunk = len > 256 ? 256 : len;
        unsigned char tx[260], rx[260];
        int i;
        tx[0]=0x03; tx[1]=(off>>16)&0xFF; tx[2]=(off>>8)&0xFF; tx[3]=off&0xFF;
        for (i=0;i<chunk;i++) tx[4+i]=0;
        gpio[NOR_CS_LIN] &= ~1; usleep(10);
        spi0_xfer(tx, chunk+4, rx, chunk+4, 24);
        gpio[NOR_CS_LIN] |= 1;
        for (i=0;i<chunk;i++) dst[i]=rx[4+i];
        off += chunk; dst += chunk; len -= chunk;
    }
    spi0[0] = 0;  // lascia SPI0 fermo
}
static unsigned char nor_jedec(unsigned char *id3)
{
    unsigned char tx[4], rx[4];
    tx[0]=0x9F; tx[1]=0; tx[2]=0; tx[3]=0;
    gpio[NOR_CS_LIN] |= 2; gpio[NOR_CS_LIN] |= 1;
    gpio[NOR_CS_LIN] &= ~1; usleep(10);
    spi0_xfer(tx, 4, rx, 4, 24);
    gpio[NOR_CS_LIN] |= 1;
    spi0[0]=0;
    id3[0]=rx[1]; id3[1]=rx[2]; id3[2]=rx[3];
    return rx[1];
}
// Trova un'entry syscfg per 'type' (NOR @0x4000) e copia il blob in out. Ritorna size (-1 se assente).
// Formato identico a openiBoot syscfg.c: header 24B (magic LE 0x53436667), entry 20B,
// CNTB (0x434e5442) -> {type,size,offset}, dati a 0x4000+offset. Confronti in little-endian.
static int nor_get_syscfg(unsigned type, unsigned char *out, int maxlen)
{
    unsigned char hdr[24];
    nor_read(0x4000, hdr, 24);
    unsigned magic = hdr[0]|(hdr[1]<<8)|(hdr[2]<<16)|(hdr[3]<<24);
    if (magic != 0x53436667u) return -1;
    unsigned nent = hdr[20]|(hdr[21]<<8)|(hdr[22]<<16)|(hdr[23]<<24);
    unsigned cursor = 0x4000 + 24, i;
    for (i = 0; i < nent && i < 256; i++) {
        unsigned char e[20];
        nor_read(cursor, e, 20);
        unsigned emg = e[0]|(e[1]<<8)|(e[2]<<16)|(e[3]<<24);
        if (emg == 0x434e5442u) {   // CNTB
            unsigned ty=e[4]|(e[5]<<8)|(e[6]<<16)|(e[7]<<24);
            unsigned sz=e[8]|(e[9]<<8)|(e[10]<<16)|(e[11]<<24);
            unsigned of=e[12]|(e[13]<<8)|(e[14]<<16)|(e[15]<<24);
            if (ty == type) {
                unsigned rd = sz > (unsigned)maxlen ? (unsigned)maxlen : sz;
                nor_read(0x4000 + of, out, rd);
                return (int)rd;      // byte davvero copiati (mai oltre maxlen)
            }
        }
        cursor += 20;
    }
    return -1;
}
static int nor_get_mtcl(unsigned char *out, int maxlen){ return nor_get_syscfg(0x4D74436Cu, out, maxlen); } // 'MtCl'
static int nor_get_pxcl(unsigned char *out, int maxlen){ return nor_get_syscfg(0x5078436Cu, out, maxlen); } // 'PxCl'

#ifndef Z2_MOCK
static void *map(int fd, unsigned int phys)
{
    // mmap2 diretta: offset in PAGINE (unsigned), evita il bug off_t firmato di nolibc.
    // Finestra 64 KB (16 pagine): PMGR espone i clock-gate a +0x1010.. (pagina 0xBF101000),
    // oltre la singola pagina base -> con 0x1000 il dump leggeva FUORI mappa (spazzatura).
    long p = my_syscall6(__NR_mmap2, 0, 0x10000, PROT_READ|PROT_WRITE,
                         MAP_SHARED, fd, phys >> 12);
    if ((unsigned long)p >= (unsigned long)-4095) {
        printf("mmap %x fallita (err=%d)\n", phys, (int)-p);
        return 0;
    }
    return (void*)p;
}

// Mappa tutti i blocchi. Ritorna 0 se ok.
static int mem_fd = -1;
static int z2_map(void)
{
    int fd = mem_fd = open("/dev/mem", O_RDWR);
    if (fd < 0) { printf("open /dev/mem fallita\n"); return -1; }
    gpio = map(fd, GPIO_BASE);
    pmgr = map(fd, PMGR_BASE);
    spi1 = map(fd, SPI1_BASE);
    spi0 = map(fd, SPI0_BASE);
    i2c0 = map(fd, I2C0_BASE);
    if (!gpio || !pmgr || !spi1 || !spi0 || !i2c0) return -1;
    t_icsts = (volatile unsigned int*)((char*)gpio + 0x880);   // GPIOIC_INTSTS blocco 0
    return 0;
}
#endif

// Un solo processo alla volta puo' usare SPI1/I2C0. Il lock cade all'uscita.
#define Z2_LOCK "/tmp/zephyr2.lock"
static int z2_lock(void)
{
    int fd = open(Z2_LOCK, O_RDWR|O_CREAT, 0644);
    if (fd < 0) return -1;
    return my_syscall2(__NR_flock, fd, 2 | 4) == -11 ? -1 : 0;   // LOCK_EX|LOCK_NB, -EAGAIN = occupato
}

// ---- PMU con verifica: una lettura I2C fallita restituisce spazzatura, e
//      riscriverla in un registro di enable spegnerebbe altri rail.
#define PMU 0x74
static int pmu_get(unsigned reg, unsigned char *v)
{
    int t; unsigned char a, b;
    for (t = 0; t < 5; t++) {
        a = 0; b = 0xFF;
        i2c_read(PMU, reg, &a, 1); i2c_read(PMU, reg, &b, 1);
        if (a == b && a != 0xFF) { *v = a; return 0; }
        usleep(2000);
    }
    return -1;
}
static int pmu_set(unsigned reg, unsigned char v)
{
    int t; unsigned char r;
    for (t = 0; t < 3; t++) {
        i2c_write(PMU, reg, v);
        if (!pmu_get(reg, &r) && r == v) return 0;
    }
    return -1;
}

// Interroga la versione di interfaccia (E2). Ritorna 1 se il firmware risponde.
static int z2_alive(void)
{
    unsigned char tx[16], rx[16];
    int i;
    memset(tx, 0, 16); tx[0] = 0xE2; z2_fill_sum(tx);
    t_cs_xfer(tx, 16, rx, 16, 289, 10000);     // la risposta arriva al giro dopo
    t_cs_xfer(tx, 16, rx, 16, 289, 10000);
    for (i = 0; i < 4; i++) if (rx[i] == 0xE2) return 1;   // tollera lo slittamento di 1-2 byte
    return 0;
}

#endif
