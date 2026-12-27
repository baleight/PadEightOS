// mtprobe - ricognizione hardware touch iPad1 (S5L8930) via /dev/mem (nolibc).
#include <nolibc.h>

#include "zephyr2.h"

static unsigned int gpio_reg(int port, int pin) { return gpio[(8*port+pin)]; }

int main(int argc, char **argv)
{
    const char *cmd = argc > 1 ? argv[1] : "dump";
    if (strcmp(cmd, "dump") && strcmp(cmd, "peek") && z2_lock()) {
        printf("bus del touch occupato (touchd attivo?). Per usare mtprobe:\n"
               "  touch /tmp/touch.off; busybox pkill touchd     (poi: rm /tmp/touch.off)\n");
        return 1;
    }
    if (z2_map()) return 1;
    int fd = mem_fd;

    if (!strcmp(cmd, "dump")) {
        printf("== GPIO pin config (port.pin = valore, bit0=livello, bit1=out) ==\n");
        int port, pin;
        for (port = 0; port < 22; port++) {
            printf("P%02d:", port);
            for (pin = 0; pin < 8; pin++)
                printf(" %03x", gpio_reg(port, pin) & 0xfff);
            printf("\n");
        }
        printf("== GPIO pin noti touch ==\n");
        printf("reset   0x204 = %03x\n", gpio_reg(2,4) & 0xfff);
        printf("en_cs   0x601 = %03x\n", gpio_reg(6,1) & 0xfff);
        printf("en_dl   0x107 = %03x\n", gpio_reg(1,7) & 0xfff);
        printf("== clock gate ==\n");
        printf("gate0x2c SPI1 = %08x\n", *(volatile unsigned int*)((char*)pmgr + 0x1010 + 0x2c*4));
        printf("== SPI1 regs ==\n");
        printf("ctrl=%08x cfg=%08x stat=%08x pin=%08x clkdiv=%08x\n",
               spi1[0], spi1[1], spi1[2], spi1[3], spi1[12]);
    } else if (!strcmp(cmd, "peek")) {
        // peek <addr_fisico> [n_word]  -- SOLA LETTURA di n word da 32 bit.
        unsigned a0 = argc>2 ? (unsigned)strtoul(argv[2],0,0) : 0;
        int n = argc>3 ? (int)strtoul(argv[3],0,0) : 1;
        if (n < 1) n = 1; if (n > 1024) n = 1024;
        int i;
        for (i = 0; i < n; i++) {
            unsigned a = a0 + 4u*(unsigned)i;
            volatile unsigned int *p = (volatile unsigned int*)map(fd, a);
            if (!p) { printf("%08x = (map fallita)\n", a); break; }
            printf("%08x = %08x\n", a, p[(a & 0xFFFu)/4]);
        }
    } else if (!strcmp(cmd, "poke")) {
        // poke <addr_fisico> <val32>  -- scrittura MMIO singola (usare con cautela).
        unsigned a = argc>2 ? (unsigned)strtoul(argv[2],0,0) : 0;
        unsigned v = argc>3 ? (unsigned)strtoul(argv[3],0,0) : 0;
        volatile unsigned int *p = (volatile unsigned int*)map(fd, a);
        if (p) {
            unsigned old = p[(a & 0xFFFu)/4];
            p[(a & 0xFFFu)/4] = v;
            unsigned nw = p[(a & 0xFFFu)/4];
            printf("poke %08x: %08x -> %08x (riletto %08x)\n", a, old, v, nw);
        }
    } else if (!strcmp(cmd, "watch")) {
        // Campiona i livelli input di tutti i pin, pulsa reset, ricampiona.
        unsigned char before[176], after[176];
        int i;
        for (i = 0; i < 176; i++) before[i] = gpio[i] & 1;
        printf("== pulso reset (0x204): basso 250ms, alto, attendo ATN 800ms ==\n");
        gpio[8*2+4] = (gpio[8*2+4] & ~1);      // reset basso
        usleep(250000);
        gpio[8*2+4] = (gpio[8*2+4] | 1);       // reset alto
        // campiona ripetutamente per catturare transizioni
        int rounds;
        for (rounds = 0; rounds < 8; rounds++) {
            usleep(100000);
            for (i = 0; i < 176; i++) {
                unsigned char v = gpio[i] & 1;
                if (v != before[i]) after[i] = v; else after[i] = before[i];
            }
        }
        printf("== pin con livello cambiato dopo reset ==\n");
        int any = 0;
        for (i = 0; i < 176; i++) {
            if ((gpio[i] & 1) != before[i]) {
                printf("  pin %d (P%d.%d): %d -> %d  reg=%03x\n",
                       i, i/8, i%8, before[i], gpio[i]&1, gpio[i]&0xfff);
                any = 1;
            }
        }
        if (!any) printf("  (nessun pin input cambiato)\n");
    } else if (!strcmp(cmd, "pmu")) {
        // Legge i registri PMU D1815 (addr 0x74) e decodifica gli LDO.
        static const unsigned char ldo_reg[19] = {
            0x14,0x14,0x14,0x14,0x14,0x14, 0x15,0x15,0x15,0x15,0x15,0x15,
            0x16,0x16,0x16,0x16,0x16, 0x18,0x18 };
        static const unsigned char ldo_mask[19] = {
            0x04,0x08,0x10,0x20,0x40,0x80, 0x01,0x02,0x04,0x08,0x10,0x20,
            0x02,0x01,0x10,0x20,0x08, 0x04,0x80 };
        static const short ldo_mv[19] = {
            2500,1650,2500,1800,2500,2500, 1500,2000,1200,1700,1700,600,
            0,0,0,0,0, 0,0 };
        unsigned char b[4];
        unsigned int st;
        unsigned char regs_to_show[7] = {0x00,0x01,0x14,0x15,0x16,0x18,0x5f};
        unsigned char vals[0x60];
        int i;
        printf("== PMU D1815 (I2C0 0x83200000, addr 0x74) ==\n");
        st = i2c_read(0x74, 0x00, b, 1);
        printf("probe reg0x00: stato_regC=%08x dato=%02x\n", st, b[0]);
        for (i = 0; i < 7; i++) {
            i2c_read(0x74, regs_to_show[i], b, 1);
            vals[regs_to_show[i]] = b[0];
            printf("  reg %02x = %02x\n", regs_to_show[i], b[0]);
        }
        printf("== PMU GPIO regs 0x50-0x59 (clock_enable touch = GPIO0/reg0x50) ==\n");
        for (i = 0; i < 10; i++) {
            i2c_read(0x74, 0x50 + i, b, 1);
            printf("  pmugpio%-2d reg%02x = %02x%s\n", i, 0x50+i, b[0],
                   (i==0) ? "   <-- clock_enable touch" : "");
        }
        printf("== Stato LDO (idx: reg.mask mV = ON/off) ==\n");
        for (i = 0; i < 19; i++) {
            unsigned char rv = vals[ldo_reg[i]];
            int on = (rv & ldo_mask[i]) ? 1 : 0;
            printf("  LDO%-2d reg%02x m%02x %4dmV = %s%s\n",
                   i, ldo_reg[i], ldo_mask[i], ldo_mv[i],
                   on ? "ON " : "off", (i==10) ? "   <-- TOUCH" : "");
        }
    } else if (!strcmp(cmd, "pmur")) {
        unsigned reg = argc>2 ? (unsigned)strtoul(argv[2],0,0) : 0;
        unsigned char b[4]; i2c_read(0x74, reg, b, 1);
        printf("PMU reg %x = %x%x\n", reg, b[0]>>4, b[0]&0xf);
    } else if (!strcmp(cmd, "pmuw")) {
        unsigned reg = argc>2 ? (unsigned)strtoul(argv[2],0,0) : 0;
        unsigned val = argc>3 ? (unsigned)strtoul(argv[3],0,0) : 0;
        unsigned char b[4]; i2c_read(0x74, reg, b, 1);
        printf("PMU reg %x: %x%x -> ", reg, b[0]>>4, b[0]&0xf);
        i2c_write(0x74, reg, val & 0xFF); usleep(5000);
        i2c_read(0x74, reg, b, 1); printf("%x%x\n", b[0]>>4, b[0]&0xf);
    } else if (!strcmp(cmd, "pmuor") || !strcmp(cmd, "pmuand")) {
        unsigned reg = argc>2 ? (unsigned)strtoul(argv[2],0,0) : 0;
        unsigned m   = argc>3 ? (unsigned)strtoul(argv[3],0,0) : 0;
        unsigned char b[4]; i2c_read(0x74, reg, b, 1);
        unsigned nv = (cmd[3]=='o') ? (b[0] | m) : (b[0] & m);
        printf("PMU reg %x: %x%x -> ", reg, b[0]>>4, b[0]&0xf);
        i2c_write(0x74, reg, nv & 0xFF); usleep(5000);
        i2c_read(0x74, reg, b, 1); printf("%x%x\n", b[0]>>4, b[0]&0xf);
    } else if (!strcmp(cmd, "pmudump")) {
        unsigned char b[4]; int i;
        printf("== PMU dump 0x00..0x5f ==\n");
        for(i=0;i<0x60;i++){ i2c_read(0x74,i,b,1); printf("%x%x%s", b[0]>>4, b[0]&0xf, ((i&0xf)==0xf)?"\n":" "); }
    } else if (!strcmp(cmd, "ldoon")) {
        // Accende LDO10 (touch): 3000mV (reg 0x27 low5=0x1a), enable reg 0x15 |= 0x10.
        unsigned char b[2];
        i2c_read(0x74, 0x15, b, 1);
        printf("reg0x15 prima = %02x\n", b[0]);
        i2c_read(0x74, 0x27, b, 1);
        printf("reg0x27 (LDO10 V) prima = %02x\n", b[0]);
        // imposta tensione 3000mV -> steps 0x1a (valore iBSS/iOS; a 1700mV l'AFE si blocca -> watchdog)
        unsigned char v = (b[0] & ~0x1F) | 0x1A;
        i2c_write(0x74, 0x27, v);
        // abilita
        i2c_read(0x74, 0x15, b, 1);
        i2c_write(0x74, 0x15, b[0] | 0x10);
        usleep(20000);
        i2c_read(0x74, 0x15, b, 1);
        printf("reg0x15 dopo  = %02x  (bit0x10 = %s)\n", b[0], (b[0]&0x10)?"ON":"off");
        i2c_read(0x74, 0x27, b, 1);
        printf("reg0x27 dopo  = %02x\n", b[0]);
    } else if (!strcmp(cmd, "bringup")) {
        unsigned char b[2];
        // 1) LDO10 touch ON (idempotente)
        i2c_read(0x74, 0x15, b, 1);
        i2c_write(0x74, 0x27, 0x1a); if (!(b[0] & 0x10)) { i2c_read(0x74,0x15,b,1); i2c_write(0x74, 0x15, b[0]|0x10); usleep(20000); }
        printf("LDO10: reg0x15=%02x\n", ({i2c_read(0x74,0x15,b,1); b[0];}));
        // 2) clock_enable: PMU GPIO0 (reg 0x50) output HIGH
        i2c_read(0x74, 0x50, b, 1);
        printf("pmugpio0 prima=%02x -> ", b[0]);
        i2c_write(0x74, 0x50, (b[0] & 0x1D) | 2);
        usleep(10000);
        i2c_read(0x74, 0x50, b, 1);
        printf("dopo=%02x\n", b[0]);
        // 3) snapshot livelli input GPIO
        unsigned char before[176], after[176]; int i;
        for (i = 0; i < 176; i++) before[i] = gpio[i] & 1;
        printf("m3 snapshot t=%d\n", (int)time(0));
        // 4) reset basso 300ms, alto
        gpio[8*2+4] &= ~1;   // reset basso (P2.4)
        printf("m4 reset basso t=%d\n", (int)time(0));
        usleep(300000);
        gpio[8*2+4] |= 1;    // reset alto (rilascio)
        printf("m5 reset alto t=%d\n", (int)time(0));
        usleep(400000);
        printf("m6 post-sleep t=%d\n", (int)time(0));
        for (i = 0; i < 176; i++) after[i] = gpio[i] & 1;
        printf("m7 sampled t=%d\n", (int)time(0));
        printf("== pin input cambiati (candidati ATN) ==\n");
        int any = 0;
        for (i = 0; i < 176; i++) {
            if (after[i] != before[i]) {
                printf("  pin%d P%d.%d 0x%x%x: %d->%d reg=%03x\n",
                       i, i/8, i%8, i/8, i%8, before[i], after[i], gpio[i]&0xfff);
                any = 1;
            }
        }
        if (!any) printf("  (nessun cambiamento)\n");
        // 5) rimetto reset basso (sicurezza: evita eventuale storm)
        gpio[8*2+4] &= ~1;
        printf("m8 reset ri-basso, fine t=%d\n", (int)time(0));
    } else if (!strcmp(cmd, "atn")) {
        // Test di liveness: alimenta + clocka il touch, rilascia il reset e
        // guarda se il controller Zephyr2 asserisce ATN (P2.5 = linear 21).
        // Uso il LATCH dell'interrupt controller GPIO (sticky) oltre al livello.
        unsigned char b[2];
        // basi interrupt controller GPIO (offset da GPIO_BASE)
        volatile unsigned int *IC_STS  = (volatile unsigned int*)((char*)gpio + 0x880);
        volatile unsigned int *IC_INT  = (volatile unsigned int*)((char*)gpio + 0xC00);
        volatile unsigned int *INTSTAT = (volatile unsigned int*)((char*)gpio + 0xA0);
        const unsigned RST=20, ATN=21;          // linear: P2.4 reset, P2.5 ATN
        const unsigned ATNBIT=(1u<<(ATN&31)), ATNBLK=(ATN>>5);
        // 1) LDO10 (touch) ON
        i2c_read(0x74,0x15,b,1);
        i2c_write(0x74,0x27,0x1a); if(!(b[0]&0x10)){ i2c_read(0x74,0x15,b,1); i2c_write(0x74,0x15,b[0]|0x10); usleep(30000); }
        i2c_read(0x74,0x15,b,1); printf("LDO10 reg15=%02x (%s)\n", b[0], (b[0]&0x10)?"ON":"OFF");
        // 2) clock_enable: PMU GPIO0 output HIGH
        i2c_read(0x74,0x50,b,1); i2c_write(0x74,0x50,(b[0]&0x1D)|2); usleep(10000);
        i2c_read(0x74,0x50,b,1); printf("pmugpio0 reg50=%02x\n", b[0]);
        // 3) configura ATN (P2.5) come input + interrupt edge (mode 0xA | 0x200)
        printf("ATN cfg(P2.5) prima=%03x  reset cfg(P2.4)=%03x\n", gpio[ATN]&0xfff, gpio[RST]&0xfff);
        // IMPORTANTE: configuro solo l'edge-detect del pin e leggo il LATCH
        // (IC_STS). NON abilito la consegna CPU (IC_EN): il kernel non ha un
        // handler per questo GPIO e si bloccherebbe (storm).
        gpio[ATN] = (gpio[ATN] & ~0xE) | 0xA | 0x200;
        IC_STS[ATNBLK] = ATNBIT;                 // pulisci pending
        printf("ATN level pre-reset=%d  INTSTS0=%08x\n", gpio[ATN]&1, IC_STS[0]);
        // 4) pulse reset P2.4: basso 300ms, poi alto (rilascio)
        gpio[RST] &= ~1; usleep(300000);
        IC_STS[ATNBLK] = ATNBIT;                 // pulisci latch della fase basso
        gpio[RST] |= 1;                          // rilascio reset
        // 5) poll ATN (latch + livello) per ~1.2s
        int j; unsigned int sts=0; int lvlhi=0;
        for(j=0;j<240;j++){
            usleep(5000);
            sts=IC_STS[ATNBLK];
            if(gpio[ATN]&1) lvlhi=1;
            if(sts & ATNBIT) break;
        }
        printf("DOPO reset (t=%dms): INTSTS0=%08x bit21=%s | ATN livello visto alto=%d, ora=%d\n",
               j*5, sts, (sts&ATNBIT)?"SET (ATN ASSERITA!)":"clear", lvlhi, gpio[ATN]&1);
        printf("GPIOIC_INT=%08x\n", *IC_INT);
        int bl; printf("INTSTS[0..6]:");
        for(bl=0;bl<7;bl++) printf(" %08x", IC_STS[bl]);
        printf("\nINTSTAT[0..6]:");
        for(bl=0;bl<7;bl++) printf(" %08x", INTSTAT[bl]);
        printf("\n");
        // confronto: livelli di TUTTI i pin input dopo reset (altra linea ATN?)
        printf("pin input != atteso dopo reset (scan completo):\n");
        int any=0,i;
        for(i=0;i<176;i++){ unsigned v=gpio[i]; if((v&2)==0 && (v&1)){ /*input alto*/
            if(i!=ATN){ printf("  P%d.%d(lin%d)=1 reg=%03x\n", i/8,i%8,i,v&0xfff); any=1; } } }
        if(!any) printf("  (nessun altro input alto rilevante)\n");
        // DISARMO: ripristino il pin ATN a input semplice e pulisco il latch,
        // cosi' non resta nessun edge-detect armato dopo l'uscita.
        gpio[ATN] = (gpio[ATN] & ~0xE);
        IC_STS[ATNBLK] = ATNBIT;
        gpio[RST] &= ~1;    // reset basso (sicurezza)
    } else if (!strcmp(cmd, "spidiag")) {
        // Diagnostica pura del controller SPI1: il TX FIFO si svuota? (=> clocka)
        unsigned div = (argc>2)? (unsigned)atoi(argv[2]) : 256;
        spi1_setup(div, 1, 1);
        printf("SPI1 dopo setup: ctrl=%08x cfg=%08x stat=%08x\n", SPI_CTRL, SPI_CFG, SPI_STAT);
        SPI_CTRL |= (1u<<2); SPI_CTRL |= (1u<<3);     // flush fifo
        SPI_RXCNT = 8; SPI_TXCNT = 8;
        printf("stat pre-TX=%08x (TXleft=%d RXleft=%d)\n", SPI_STAT, (SPI_STAT>>6)&0x1f, (SPI_STAT>>11)&0x1f);
        int i; for(i=0;i<8;i++) SPI_TXD = 0xA5;
        printf("stat post-write=%08x (TXleft=%d)\n", SPI_STAT, (SPI_STAT>>6)&0x1f);
        SPI_CFG = SPI_CFG; SPI_CTRL = 1;               // start
        int g; for(g=0; g<100000 && ((SPI_STAT>>6)&0x1f); g++) ;  // attendi svuotamento TX
        printf("stat post-start=%08x (TXleft=%d RXleft=%d) wait=%d\n",
               SPI_STAT, (SPI_STAT>>6)&0x1f, (SPI_STAT>>11)&0x1f, g);
        printf(g<100000 ? "=> TX si svuota: SPI1 CLOCCA.\n" : "=> TX NON si svuota: SPI1 fermo (config?).\n");
    } else if (!strcmp(cmd, "ver")) {
        // readRegister(0x10008FFC) fedele al riferimento (openiBoot multitouch-z2):
        // SPI mode3 (cpol=1,cpha=1), cfg 0x3E (include bit 0x20), ~83kHz (div=24MHz/83000=289)
        // CS basso -> 5ms setup -> tx/rx -> CS alto; ATN -> CS basso -> 10ms -> ACK -> CS alto.
        unsigned char b[2], rx1[8], rx2[8];
        volatile unsigned int *IC_STS = (volatile unsigned int*)((char*)gpio + 0x880);
        const unsigned RST=20, ATN=21, CS=49, ENDL=15;    // P2.4,P2.5,P6.1,P1.7
        const unsigned ATNBIT=(1u<<(ATN&31));
        // power + clock
        i2c_read(0x74,0x15,b,1);
        i2c_write(0x74,0x27,0x1a); if(!(b[0]&0x10)){ i2c_read(0x74,0x15,b,1); i2c_write(0x74,0x15,b[0]|0x10); usleep(30000); }
        i2c_read(0x74,0x50,b,1); i2c_write(0x74,0x50,(b[0]&0x1D)|2); usleep(10000);
        // ATN edge-detect SENZA abilitare la consegna CPU (mai IC_EN: sarebbe storm).
        gpio[ATN] = (gpio[ATN] & ~0xE) | 0xA | 0x200;
        IC_STS[0] = ATNBIT;
        gpio[CS] = (gpio[CS] | 2) | 1;           // CS output, alto (idle)
        gpio[ENDL] = (gpio[ENDL] | 2);           // enable_download output basso
        gpio[ENDL] &= ~1;
        // reset pulse
        gpio[RST] &= ~1; usleep(300000);
        IC_STS[0] = ATNBIT;
        gpio[RST] |= 1;
        int j; for(j=0;j<240 && !(IC_STS[0]&ATNBIT); j++) usleep(5000);
        printf("boot ATN dopo reset: %s (t=%dms)\n", (IC_STS[0]&ATNBIT)?"SI":"NO", j*5);
        // --- consumo ATN di boot con lo short-ACK 1A A1 (2 byte) ---
        {
            unsigned char a2[2]={0x1A,0xA1}, r2[2]={0,0};
            spi1_setup(289, 1, 1);
            IC_STS[0]=ATNBIT;
            gpio[CS] &= ~1; usleep(5000);
            spi1_txrx(a2,2,r2,2);
            gpio[CS] |= 1;
            printf("shortACK 1A A1 -> "); phex2(r2,2); printf("\n");
            usleep(5000);
            printf("ATN dopo shortACK: %d\n", (IC_STS[0]&ATNBIT)?1:0);
        }
        unsigned addr = 0x10008FFC;
        unsigned char tx[8];
        tx[0]=0x1C; tx[1]=0x73;
        tx[2]=(addr>>8)&0xFF; tx[3]=addr&0xFF; tx[4]=(addr>>24)&0xFF; tx[5]=(addr>>16)&0xFF;
        unsigned ck=0; int i; for(i=2;i<6;i++) ck+=tx[i];
        tx[6]=(ck>>8)&0xFF; tx[7]=ck&0xFF;
        unsigned char ack[8]={0x1A,0xA1,0x18,0xE1,0x18,0xE1,0x18,0xE1};
        // prove: mode3 a divisori attorno a 289 + controllo mode0/div512
        unsigned char modes[6]={3,3,3,3,3,0};
        unsigned divs[6]={289,150,450,700,1000,512};
        int ti;
        for(ti=0; ti<6; ti++){
            int cp=(modes[ti]>>1)&1, ch=modes[ti]&1;
            spi1_setup(divs[ti], cp, ch);
            IC_STS[0]=ATNBIT;
            gpio[CS] &= ~1; usleep(5000);
            spi1_txrx(tx,8,rx1,8);
            gpio[CS] |= 1;
            int k; for(k=0;k<800 && !(IC_STS[0]&ATNBIT); k++) usleep(250);
            int atn_ok = (IC_STS[0]&ATNBIT)?1:0;
            gpio[CS] &= ~1; usleep(10000);
            spi1_txrx(ack,8,rx2,8);
            gpio[CS] |= 1;
            unsigned val = (rx2[2]<<8) | rx2[3] | (rx2[4]<<24) | (rx2[5]<<16);
            printf("cpol%d cpha%d div%u ATNr=%d rxcmd=", cp, ch, divs[ti], atn_ok);
            phex2(rx1,8);
            printf(" rxack="); phex2(rx2,8);
            printf(" ver=%x%s\n", val, (val==0x5A020028)?"  <== VIVO!":"");
        }
        // DISARMO: ATN a input semplice, pulisco il latch, reset basso.
        gpio[ATN] = (gpio[ATN] & ~0xE);
        IC_STS[0] = ATNBIT;
        gpio[RST] &= ~1;
    } else if (!strcmp(cmd, "ver2")) {
        // Diagnostica completa: per ogni (mode, div) reset pulito del chip,
        // shortACK di boot, readRegister(0x10008FFC), stampa livelli pin e latch.
        unsigned char b[2], r2[2], r1[8], ra[8];
        volatile unsigned int *IC_STS = (volatile unsigned int*)((char*)gpio + 0x880);
        const unsigned RST=20, ATN=21, CS=49, ENDL=15;
        const unsigned ATNBIT=(1u<<(ATN&31));
        i2c_read(0x74,0x15,b,1);
        i2c_write(0x74,0x27,0x1a); if(!(b[0]&0x10)){ i2c_read(0x74,0x15,b,1); i2c_write(0x74,0x15,b[0]|0x10); usleep(30000); }
        i2c_read(0x74,0x50,b,1); i2c_write(0x74,0x50,(b[0]&0x1D)|2); usleep(10000);
        gpio[ATN] = (gpio[ATN] & ~0xE) | 0xA | 0x200;
        gpio[CS] = (gpio[CS] | 2) | 1;
        gpio[ENDL] = (gpio[ENDL] | 2); gpio[ENDL] &= ~1;
        unsigned addr = 0x10008FFC;
        unsigned char tx[8];
        tx[0]=0x1C; tx[1]=0x73;
        tx[2]=(addr>>8)&0xFF; tx[3]=addr&0xFF; tx[4]=(addr>>24)&0xFF; tx[5]=(addr>>16)&0xFF;
        unsigned ck=0; int i; for(i=2;i<6;i++) ck+=tx[i];
        tx[6]=(ck>>8)&0xFF; tx[7]=ck&0xFF;
        unsigned char ack[8]={0x1A,0xA1,0x18,0xE1,0x18,0xE1,0x18,0xE1};
        unsigned char a2[2]={0x1A,0xA1};
        unsigned char modes[6]={3,0,3,0,1,2};
        unsigned divs[6]={289,289,512,512,289,289};
        int ti;
        for(ti=0; ti<6; ti++){
            int cp=(modes[ti]>>1)&1, ch=modes[ti]&1;
            printf("--- cpol%d cpha%d div%u ---\n", cp, ch, divs[ti]);
            gpio[RST] &= ~1; usleep(120000);
            IC_STS[0]=ATNBIT; gpio[RST] |= 1;
            int j; for(j=0;j<200 && !(IC_STS[0]&ATNBIT); j++) usleep(1000);
            printf("  boot ATN=%s t=%dms pin=%d\n", (IC_STS[0]&ATNBIT)?"SI":"NO", j, gpio[ATN]&1);
            spi1_setup(divs[ti], cp, ch);
            // shortACK di boot
            IC_STS[0]=ATNBIT;
            gpio[CS] &= ~1; usleep(5000);
            spi1_txrx(a2,2,r2,2);
            gpio[CS] |= 1;
            printf("  shortACK rx="); phex2(r2,2);
            printf(" pin=%d\n", gpio[ATN]&1);
            usleep(20000);
            printf("  dopo20ms latch=%d pin=%d\n", (IC_STS[0]&ATNBIT)?1:0, gpio[ATN]&1);
            // readRegister
            IC_STS[0]=ATNBIT;
            gpio[CS] &= ~1; usleep(5000);
            spi1_txrx(tx,8,r1,8);
            gpio[CS] |= 1;
            int k; for(k=0;k<400 && !(IC_STS[0]&ATNBIT); k++) usleep(250);
            printf("  cmd rx="); phex2(r1,8);
            printf(" ATNr=%d t=%dms pin=%d\n", (IC_STS[0]&ATNBIT)?1:0, k/4, gpio[ATN]&1);
            gpio[CS] &= ~1; usleep(10000);
            spi1_txrx(ack,8,ra,8);
            gpio[CS] |= 1;
            unsigned val = (ra[2]<<8) | ra[3] | (ra[4]<<24) | (ra[5]<<16);
            printf("  ack rx="); phex2(ra,8);
            printf(" ver=%x%s\n", val, (val==0x5A020028)?"  <== VIVO!":"");
            usleep(10000);
        }
        gpio[ATN] = (gpio[ATN] & ~0xE);
        IC_STS[0] = ATNBIT;
        gpio[RST] &= ~1;
    } else if (!strcmp(cmd, "ver3")) {
        // Verifica accesso reale ai registri: letture multiple + writeRegister + read-back.
        unsigned char b[2], r2[2], r1[8], ra[8], r16[16];
        volatile unsigned int *IC_STS = (volatile unsigned int*)((char*)gpio + 0x880);
        const unsigned RST=20, ATN=21, CS=49, ENDL=15;
        const unsigned ATNBIT=(1u<<(ATN&31));
        i2c_read(0x74,0x15,b,1);
        i2c_write(0x74,0x27,0x1a); if(!(b[0]&0x10)){ i2c_read(0x74,0x15,b,1); i2c_write(0x74,0x15,b[0]|0x10); usleep(30000); }
        i2c_read(0x74,0x50,b,1); i2c_write(0x74,0x50,(b[0]&0x1D)|2); usleep(10000);
        gpio[ATN] = (gpio[ATN] & ~0xE) | 0xA | 0x200;
        gpio[CS] = (gpio[CS] | 2) | 1;
        gpio[ENDL] = (gpio[ENDL] | 2); gpio[ENDL] &= ~1;
        spi1_setup(289, 0, 0);            // mode0, 83kHz
        gpio[RST] &= ~1; usleep(120000);
        IC_STS[0]=ATNBIT; gpio[RST] |= 1;
        int j; for(j=0;j<200 && !(IC_STS[0]&ATNBIT); j++) usleep(1000);
        printf("boot ATN=%s t=%dms pin=%d\n", (IC_STS[0]&ATNBIT)?"SI":"NO", j, gpio[ATN]&1);
        // shortACK di boot
        { unsigned char a2[2]={0x1A,0xA1};
          IC_STS[0]=ATNBIT; gpio[CS]&=~1; usleep(5000); spi1_txrx(a2,2,r2,2); gpio[CS]|=1;
          printf("shortACK boot -> "); phex2(r2,2); printf(" pin=%d\n", gpio[ATN]&1); }
        // letture di piu' indirizzi
        unsigned addrs[5]={0x10008FFC,0x10008FF0,0x10000000,0x10000004,0x10001C04};
        int ai;
        for(ai=0; ai<5; ai++){
            unsigned char tx[8]; hbpp_read_tx(addrs[ai], tx);
            IC_STS[0]=ATNBIT;
            gpio[CS]&=~1; usleep(5000); spi1_txrx(tx,8,r1,8); gpio[CS]|=1;
            int k; for(k=0;k<400 && !(IC_STS[0]&ATNBIT); k++) usleep(250);
            int atn=(IC_STS[0]&ATNBIT)?1:0;
            if(atn || 1){
                gpio[CS]&=~1; usleep(10000); spi1_txrx((unsigned char[]){0x1A,0xA1,0x18,0xE1,0x18,0xE1,0x18,0xE1},8,ra,8); gpio[CS]|=1;
            }
            unsigned val=(ra[2]<<8)|ra[3]|(ra[4]<<24)|(ra[5]<<16);
            printf("read %x: ATNr=%d t=%dms rxack=", addrs[ai], atn, k/4);
            phex2(ra,8); printf(" val=%x pin=%d\n", val, gpio[ATN]&1);
        }
        // writeRegister(0x10001C04, 0x16E4, 0x1FFF) -> atteso ACK 0x4AD1
        {
            unsigned char txw[16]; hbpp_write_tx(0x10001C04, 0x16E4, 0x1FFF, txw);
            IC_STS[0]=ATNBIT;
            gpio[CS]&=~1; usleep(5000); spi1_txrx(txw,16,r16,16); gpio[CS]|=1;
            int k; for(k=0;k<400 && !(IC_STS[0]&ATNBIT); k++) usleep(250);
            int atn=(IC_STS[0]&ATNBIT)?1:0;
            gpio[CS]&=~1; usleep(10000); spi1_txrx((unsigned char[]){0x1A,0xA1},2,r2,2); gpio[CS]|=1;
            unsigned res=(r2[0]<<8)|r2[1];
            printf("write 10001C04: ATNr=%d ack=", atn); phex2(r2,2);
            printf(" res=%x%s pin=%d\n", res, (res==0x4AD1)?"  <== OK 4AD1!":"", gpio[ATN]&1);
        }
        // read-back 0x10001C04 -> atteso (val & mask)=0x16E4
        {
            unsigned char tx[8]; hbpp_read_tx(0x10001C04, tx);
            IC_STS[0]=ATNBIT;
            gpio[CS]&=~1; usleep(5000); spi1_txrx(tx,8,r1,8); gpio[CS]|=1;
            int k; for(k=0;k<400 && !(IC_STS[0]&ATNBIT); k++) usleep(250);
            gpio[CS]&=~1; usleep(10000); spi1_txrx((unsigned char[]){0x1A,0xA1,0x18,0xE1,0x18,0xE1,0x18,0xE1},8,ra,8); gpio[CS]|=1;
            unsigned val=(ra[2]<<8)|ra[3]|(ra[4]<<24)|(ra[5]<<16);
            printf("readback 10001C04: rxack="); phex2(ra,8); printf(" val=%x%s\n", val, (val==0x16E4)?"  <== ROUNDTRIP OK!":"");
        }
        gpio[ATN] = (gpio[ATN] & ~0xE);
        IC_STS[0] = ATNBIT;
        gpio[RST] &= ~1;       // reset basso: chip in reset, nessun ATN
    } else if (!strcmp(cmd, "boot")) {
        const char *fwpath = argc>2 ? argv[2] : "/tmp/fw1.bin";
        int ffd = open(fwpath, O_RDONLY);
        if (ffd < 0) { printf("boot: non apro %s\n", fwpath); return 1; }
        int n = 0, rr;
        while ((rr = read(ffd, fwbuf + n, sizeof(fwbuf) - n)) > 0) n += rr;
        close(ffd);
        printf("boot: fw %s: %d byte\n", fwpath, n);

        unsigned char b[2], r2[2], r16[16];
        // 1) power: LDO10 ON + PMU GPIO0 (reg0x50) = 0x53 (valore ESATTO iOS)
        i2c_read(0x74,0x15,b,1);
        i2c_write(0x74,0x27,0x1a); if(!(b[0]&0x10)){ i2c_read(0x74,0x15,b,1); i2c_write(0x74,0x15,b[0]|0x10); usleep(30000); }
        i2c_read(0x74,0x50,b,1); printf("pmugpio0 prima=%x%x -> ", b[0]>>4, b[0]&0xf);
        i2c_write(0x74,0x50,0x53); usleep(10000);
        i2c_read(0x74,0x50,b,1); printf("dopo=%x%x\n", b[0]>>4, b[0]&0xf);
        // 2) pin: ATN input+int, CS out alto, enable_download out basso
        gpio[T_ATN] = (gpio[T_ATN] & ~0xE) | 0xA | 0x200;
        gpio[T_CS]  = (gpio[T_CS] | 2) | 1;
        gpio[T_ENDL] = (gpio[T_ENDL] | 2); gpio[T_ENDL] &= ~1;
        // 3) reset + boot shortACK
        gpio[T_RST] &= ~1; usleep(120000);
        atn_clear(); gpio[T_RST] |= 1;
        int atn0 = t_wait_atn(200);
        { unsigned char a2[2]={0x1A,0xA1}; t_cs_xfer(a2,2,r2,2,289,5000); }
        printf("reset: ATN=%d shortACK=", atn0); phex2(r2,2); printf(" pin=%d\n", gpio[T_ATN]&1);
        usleep(20000);
        // 4) upload firmware (stream unico, div5 ~4.8MHz)
        spi1_setup(5,0,0);
        gpio[T_CS] &= ~1;
        spi1_xfer(fwbuf, n, 0, 0, 5);
        gpio[T_CS] |= 1;
        int atn1 = t_wait_atn(500);
        int ackFw = t_short_ack(r2);
        printf("fw upload: ATN=%d ACK=%x%s\n", atn1, ackFw, (ackFw==0x4BC1)?" OK":"");
        if (ackFw != 0x4BC1) goto boot_out;
        // 5) opzioni + calibrazione. Default = flusso openiBoot iPad1G (PROVATO FUNZIONANTE):
        //    PxCl -> 0x400180, MtCl -> 0x400200 (reali da NOR syscfg).
        //    mode&0x80 = cal reale da NOR; mode&0x100 = NON caricare prox cal;
        //    mode&0x200 = fll-mval Cascadia 0x18DA invece di openiBoot 0x16E4.
        unsigned caladdr = (argc>3) ? (unsigned)strtoul(argv[3],0,0) : 0x1000c000u;
        unsigned mode = (argc>4) ? (unsigned)strtoul(argv[4],0,0) : 0x3D1u; // 3.0V+cal reale+noprox+fll18da+report-mode(ab+bf/af)
        unsigned proxaddr = 0x400180u;
        printf("opts: caladdr=%x proxaddr=%x mode=%x\n", caladdr, proxaddr, mode);
        if (mode & 0x80) {
            if (!(mode & 0x100)) {
                int px = nor_get_pxcl(calbuf, sizeof(calbuf));
                if (px <= 0) printf("PxCl non trovata (px=%d) -> salto prox cal\n", px);
                else { printf("PxCl reale %d byte -> carico @%x\n", px, proxaddr);
                       if (t_load_blob(calbuf, px, proxaddr) != 0x4BC1) goto boot_out; }
            }
            int cl = nor_get_mtcl(calbuf, sizeof(calbuf));
            if (cl <= 0) { printf("MtCl non trovata (cl=%d) -> zeri\n", cl); if (t_load_zero_blob(1024, caladdr) != 0x4BC1) goto boot_out; }
            else { printf("MtCl reale %d byte -> carico @%x\n", cl, caladdr); if (t_load_blob(calbuf, cl, caladdr) != 0x4BC1) goto boot_out; }
        } else if (caladdr) {
            if (t_load_zero_blob(1024, caladdr) != 0x4BC1) goto boot_out;
        }
        // 6) version + patch registri (calibrate() di openiBoot).
        //    fll-mval 0x10001C04: openiBoot iPad1G = 0x16E4 (default), Cascadia K93 = 0x18DA (mode&0x200)
        unsigned ver=0; int atnr = t_bl_read(0x10008FFC, &ver);
        printf("version=%x ATN=%d\n", ver, atnr);
        if (mode & 0x800) printf("patch registri SALTATE (mode&0x800)\n");
        if (ver != 0x5A020028 && !(mode & 0x800)) {
            unsigned fllmval = (mode & 0x200) ? 0x18DAu : 0x16E4u;
            printf("fll-mval 0x10001C04 = %x (%s)\n", fllmval, (mode&0x200)?"Cascadia":"openiBoot");
            unsigned addrs[4]={0x10001C04,0x10001C08,0x1000300C,0x1000304C};
            unsigned vals[4] ={fllmval, 0x840000, 0x05, 0x20};
            unsigned masks[4]={0x1FFF, 0xFF0000, 0x85, 0xFFFFFFFF};
            int i;
            for(i=0;i<4;i++){
                int res=t_bl_write(addrs[i], vals[i], masks[i]);
                printf("  write %x=%x mask %x -> ack=%x%s\n", addrs[i], vals[i], masks[i], res, (res==0x4AD1)?" OK":"");
                if (res != 0x4AD1) { printf("write fallita\n"); goto boot_out; }
            }
        }
        // 7) 1F01 (richiesta calibrazione) + 65ms + shortACK (atteso 4969)
        {
            unsigned char c2[2]={0x1F,0x01}, rc[2];
            atn_clear();
            t_cs_xfer(c2,2,rc,2,289,10000);
            printf("1f01: rx="); phex2(rc,2); printf(" latch=%d pin=%d\n", atn_latched(), gpio[T_ATN]&1);
            usleep(65000);
            int atc = t_wait_atn(500);
            printf("after 65ms: latch=%d pin=%d ATN=%d\n", atn_latched(), gpio[T_ATN]&1, atc);
            if (atc) { int ackc = t_short_ack(r2); printf("calib shortACK="); phex2(r2,2); printf(" =%x\n", ackc); }
        }
        // 8) EXECUTE (addr 0x10001800) + rilascio enable_download + 40ms quiete
        {
            unsigned char ex[12]={0x1D,0x53,0x18,0x00,0x10,0x00,0x00,0x01,0x00,0x00,0,0};
            unsigned ck=0; int i; for(i=2;i<10;i++) ck+=ex[i];
            ex[10]=(ck>>8)&0xFF; ex[11]=ck&0xFF;
            atn_clear();
            t_cs_xfer(ex,12,r16,12,289,10000);
            printf("execute rx="); phex2(r16,12); printf(" latch=%d pin=%d\n", atn_latched(), gpio[T_ATN]&1);
            if (mode & 1) { gpio[T_ENDL] |= 1; printf("enable_download rilasciato pin=%d\n", gpio[T_ENDL]&1); }
            usleep(40000);
            printf("post-40ms: latch=%d pin=%d\n", atn_latched(), gpio[T_ATN]&1);
        }
        // 9) interface version E2
        {
            unsigned char tx[16], rx[16], rxd[16];
            int i, ok=0, tr;
            memset(tx,0,16); tx[0]=0xE2;
            unsigned ck=0; for(i=0;i<14;i++) ck+=tx[i];
            tx[14]=ck&0xFF; tx[15]=(ck>>8)&0xFF;
            for(tr=0; tr<5 && !ok; tr++){
                t_cs_xfer(tx,16,rxd,16,289,10000);
                t_cs_xfer(tx,16,rx,16,289,10000);
                if (rx[0]==0xE2) {
                    unsigned c2=0; for(i=0;i<14;i++) c2+=rx[i];
                    if ((rx[14]|(rx[15]<<8))==(c2&0xFFFF)) {
                        printf("interface: ver=%d maxpkt=%d rx=", rx[2], (rx[4]<<8)|rx[3]); phex2(rx,16); printf("\n");
                        ok=1;
                    }
                }
                if(!ok) usleep(3000);
            }
            if (!ok) printf("interface FAIL\n");
        }
        // 10) getReport d1/d3/d0/a1/d9 + (opz mode&0x40) bf/af + poll frame su ATN
        {
            unsigned char out[64];
            unsigned char bf[4] = {0x9f, 0x0b, 0x0b, 0x02};
            unsigned char af[1] = {0x00};
            z2_get(0xd1, 1, 0, out);
            z2_get(0xd3, 12, 1, out);
            z2_get(0xd0, 8, 0, out);
            z2_get(0xa1, 6, 0, out);
            z2_get(0xd9, 16, 1, out);
            if (mode & 0x40) {
                if (mode & 0x10) { unsigned char ab0[1]={0x00}; z2_set(0xab, ab0, 1); }
                z2_set(0xbf, bf, 4); z2_set(0xaf, af, 1);
                z2_set(0xbf, bf, 4); z2_set(0xaf, af, 1);
                printf("bf/af inviati (flusso iOS)\n");
            } else printf("bf/af SALTATI (flusso openiBoot)\n");
            (void)bf; (void)af;
            unsigned pollsec = (argc>5) ? (unsigned)strtoul(argv[5],0,0) : 6u;
            unsigned char fcmd = (mode & 0x20) ? 0xEA : 0xEB;
            // mode&0x400: monitor "quieto" della liveness via E2 (NIENTE EB) per capire
            // SE/QUANDO il firmware muore da solo (auto-scan) senza il mio polling.
            if (mode & 0x400) {
                unsigned char tx[16], rx[16]; int i, k;
                memset(tx,0,16); tx[0]=0xE2; { unsigned ck=0; for(i=0;i<14;i++) ck+=tx[i]; tx[14]=ck&0xFF; tx[15]=(ck>>8)&0xFF; }
                printf("quiet-liveness: E2 ogni 50ms per %us (nessun EB)\n", pollsec);
                int dead_at = -1;
                int deadcount=0;
                for (k=0; k < (int)pollsec*20; k++) {
                    t_cs_xfer(tx,16,rx,16,289,3000);   // throwaway
                    t_cs_xfer(tx,16,rx,16,289,3000);   // reale
                    // tollerante al disallineamento di 1 byte: 0xE2 nei primi 4 byte = vivo
                    int alive = (rx[0]==0xE2||rx[1]==0xE2||rx[2]==0xE2||rx[3]==0xE2);
                    if ((k%4)==0 || !alive)
                        printf("  t=%dms E2=%x%x%x%x pin=%d %s\n", k*50, rx[0],rx[1],rx[2],rx[3], gpio[T_ATN]&1, alive?"VIVO":"MORTO");
                    if (!alive) { if(++deadcount>=3 && dead_at<0){ dead_at=k*50; printf("  >>> MORTO a ~%dms (auto-crash, senza EB)\n", dead_at); break; } }
                    else deadcount=0;
                    usleep(50000);
                }
                if (dead_at<0) printf("  >>> VIVO per tutti i %us SENZA EB!\n", pollsec);
                else {
                    // Il controller e' tornato in HBPP bootloader? Sonda shortACK (atteso 1f01)
                    unsigned char a2[2]={0x1A,0xA1}, r2[2];
                    t_cs_xfer(a2,2,r2,2,289,8000);
                    printf("  post-morte shortACK="); phex2(r2,2);
                    printf(" (1f01=reset->HBPP) pin=%d\n", gpio[T_ATN]&1);
                    unsigned v=0; int ar=t_bl_read(0x10008FFC,&v);
                    printf("  HBPP regread 0x10008FFC=%x ATN=%d (se valido => bootloader vivo)\n", v, ar);
                }
                goto after_poll;
            }
            usleep(150000); atn_clear();
            printf("start poll %us (cmd=%x)... TOCCA LO SCHERMO\n", pollsec, fcmd);
            unsigned seq = 1; unsigned t = 0; int nfr = 0, natn = 0;
            unsigned iters = pollsec * 200;
            for (;; t++) {
                if (pollsec && t >= iters) break;
                int pin = gpio[T_ATN]&1;
                int latched = atn_latched();
                if (!latched && pin) {
                    usleep(5000); continue;
                }
                natn++;
                atn_clear();
                unsigned char q[16], r[16]; int j;
                memset(q, 0, 16); q[0]=fcmd; q[1]=seq; z2_fill_sum(q);
                t_cs_xfer(q, 16, r, 16, 289, 1000);
                unsigned len = r[1] | (r[2] << 8);
                unsigned cs = 0; for (j=0;j<14;j++) cs += r[j];
                int good = ((r[0] & 0xF0)==0xE0) && ((r[14]|(r[15]<<8))==(cs&0xFFFF));
                if (natn <= 40 || good) { printf("atn%d pin=%d len=%u hdr=", natn, pin, len); phex2(r,16); printf(" good=%d\n", good); }
                if (good && len > 0 && len < 0x800) {
                    unsigned nn = len + 5; if (nn < 16) nn = 16; if (nn > 2048) nn = 2048;
                    unsigned char pkt[2056], fr[2056];
                    memset(pkt, 0, nn);
                    pkt[0]=fcmd; pkt[1]=seq; pkt[2]=1; z2_fill_sum(pkt);
                    pkt[nn-2]=pkt[14]; pkt[nn-1]=pkt[15];
                    t_cs_xfer(pkt, nn, fr, nn, 289, 1000);
                    nfr++;
                    printf("FRAME %d seq=%u len=%u data=", nfr, seq, len); phex2(fr, nn); printf("\n");
                }
                seq = (seq==1)?2:1;
                usleep(3000);
            }
            printf("poll done atn=%d frames=%d pin=%d latch=%d\n", natn, nfr, gpio[T_ATN]&1, atn_latched());
after_poll:
            {
                unsigned char tx[16], rx[16]; int i;
                memset(tx,0,16); tx[0]=0xE2;
                unsigned ck=0; for(i=0;i<14;i++) ck+=tx[i];
                tx[14]=ck&0xFF; tx[15]=(ck>>8)&0xFF;
                t_cs_xfer(tx,16,rx,16,289,2000);
                t_cs_xfer(tx,16,rx,16,289,2000);
                printf("post-poll E2="); phex2(rx,16); printf(" pin=%d\n", gpio[T_ATN]&1);
            }
        }
boot_out:
        gpio[T_ATN] = (gpio[T_ATN] & ~0xE);
        atn_clear();
        gpio[T_RST] &= ~1;
    } else if (!strcmp(cmd, "norid")) {
        unsigned char id[3];
        nor_jedec(id);
        printf("NOR JEDEC: vendor=%x device=%x%x\n", id[0], id[1], id[2]);
    } else if (!strcmp(cmd, "norread")) {
        unsigned off = argc>2 ? (unsigned)strtoul(argv[2],0,0) : 0x4000u;
        int len = argc>3 ? (int)strtoul(argv[3],0,0) : 256;
        static unsigned char nb[8192];
        int i, j;
        if (len > (int)sizeof(nb)) len = sizeof(nb);
        nor_read(off, nb, len);
        printf("NOR @%x len=%d:\n", off, len);
        for (i=0;i<len;i+=16){
            printf("%x: ", off+i);
            for(j=0;j<16&&i+j<len;j++) printf("%x%x ", nb[i+j]>>4, nb[i+j]&0xf);
            printf("\n");
        }
    } else if (!strcmp(cmd, "syscfg")) {
        unsigned char hdr[24];
        nor_read(0x4000, hdr, 24);
        unsigned magic = hdr[0]|(hdr[1]<<8)|(hdr[2]<<16)|(hdr[3]<<24);
        unsigned nent = hdr[20]|(hdr[21]<<8)|(hdr[22]<<16)|(hdr[23]<<24);
        printf("SCfg magic=%x (atteso 53436667) entries=%u\n", magic, nent);
        if (magic == 0x53436667u) {
            unsigned cursor = 0x4000 + 24, i;
            for (i=0;i<nent && i<256;i++){
                unsigned char e[20];
                nor_read(cursor, e, 20);
                unsigned emg = e[0]|(e[1]<<8)|(e[2]<<16)|(e[3]<<24);
                unsigned ty = (emg==0x434e5442u) ? (e[4]|(e[5]<<8)|(e[6]<<16)|(e[7]<<24)) : emg;
                char c4[5]; c4[0]=(ty>>24)&0xFF; c4[1]=(ty>>16)&0xFF; c4[2]=(ty>>8)&0xFF; c4[3]=ty&0xFF; c4[4]=0;
                if (emg==0x434e5442u) {
                    unsigned sz=e[8]|(e[9]<<8)|(e[10]<<16)|(e[11]<<24);
                    unsigned of=e[12]|(e[13]<<8)|(e[14]<<16)|(e[15]<<24);
                    printf("  [%u] CNTB %s size=%u off=%x\n", i, c4, sz, of);
                } else {
                    printf("  [%u] %s inline\n", i, c4);
                }
                cursor += 20;
            }
            int cl = nor_get_mtcl(calbuf, sizeof(calbuf));
            if (cl > 0) {
                int rd = cl > (int)sizeof(calbuf) ? (int)sizeof(calbuf) : cl;
                int k, m;
                printf("MtCl size=%d (primi %d byte):\n", cl, rd);
                for(k=0;k<rd;k+=32){ for(m=0;m<32&&k+m<rd;m++) printf("%x%x", calbuf[k+m]>>4, calbuf[k+m]&0xf); printf("\n"); }
            } else printf("MtCl non trovata (cl=%d)\n", cl);
            int px = nor_get_pxcl(calbuf, sizeof(calbuf));
            if (px > 0) {
                int rd = px > (int)sizeof(calbuf) ? (int)sizeof(calbuf) : px;
                int k, m;
                printf("PxCl size=%d (primi %d byte):\n", px, rd);
                for(k=0;k<rd;k+=32){ for(m=0;m<32&&k+m<rd;m++) printf("%x%x", calbuf[k+m]>>4, calbuf[k+m]&0xf); printf("\n"); }
            } else printf("PxCl non trovata (px=%d)\n", px);
        }
    } else {
        printf("uso: mtprobe [dump|watch|pmu|ldoon|bringup|atn|ver|ver2|ver3|boot fw [caladdr] [mode] [pollsec]|norid|norread off len|syscfg]\n");
        printf("  boot default = caladdr=0x1000c000 mode=0x3D1 (LDO10 3.0V, MtCl reale, no-prox, fll 0x18DA, report-mode ab+bf/af)\n");
        printf("  mode bit: 1=rilascia DL, 0x80=cal reale NOR, 0x100=NO prox cal, 0x200=fll-mval Cascadia 0x18DA,\n");
        printf("            0x40=bf/af(iOS), 0x20=frame EA, 0x10=ab. Es Cascadia: boot fw 0x1000c000 0x381\n");
    }
    return 0;
}
