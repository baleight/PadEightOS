// fbdesk - desktop Linux a framebuffer per iPad 1 (Apple A4 / S5L8930).
// nolibc, statico. Double-buffering: disegna l'intera scena in un backbuffer
// anonimo e lo copia su /dev/fb0 in un colpo solo (niente flicker, niente
// race durante gli screenshot). Mostra dati reali da /proc, orologio uptime,
// grafici RAM/load, dock e cursore.
#include <nolibc.h>
#include "font8x16.h"

// percorsi ridefinibili per provare il binario su PC (test/)
#ifndef FBDEV
#define FBDEV "/dev/fb0"
#endif
#ifndef TOUCHDAT
#define TOUCHDAT "/tmp/touch.dat"
#endif

#define W 1024
#define H 768
#define KDSETMODE 0x4B3A
#define KD_GRAPHICS 1
#define FBIOBLANK 0x4611
#define FB_BLANK_UNBLANK 0

static unsigned int *fb;    // framebuffer reale (mmap /dev/fb0)
static unsigned int *bb;    // backbuffer (mmap anonimo)

#define RGB(r,g,b) (((unsigned)(r)<<16)|((unsigned)(g)<<8)|(unsigned)(b))

static void px(int x,int y,unsigned c){ if((unsigned)x<W&&(unsigned)y<H) bb[y*W+x]=c; }
static void fillrect(int x,int y,int w,int h,unsigned c){
    int i,j; for(j=0;j<h;j++){int yy=y+j; if((unsigned)yy>=H)continue;
        unsigned *row=bb+yy*W; for(i=0;i<w;i++){int xx=x+i; if((unsigned)xx<W)row[xx]=c;}}
}
static void frame(int x,int y,int w,int h,unsigned c){
    fillrect(x,y,w,1,c); fillrect(x,y+h-1,w,1,c);
    fillrect(x,y,1,h,c); fillrect(x+w-1,y,1,h,c);
}
static void vgrad(int x,int y,int w,int h,unsigned top,unsigned bot){
    int j; int tr=(top>>16)&255,tg=(top>>8)&255,tb=top&255;
    int br=(bot>>16)&255,bg=(bot>>8)&255,bb_=bot&255;
    for(j=0;j<h;j++){
        int r=tr+(br-tr)*j/h, g=tg+(bg-tg)*j/h, b=tb+(bb_-tb)*j/h;
        fillrect(x,y+j,w,1,RGB(r,g,b));
    }
}
static void glyph(int x,int y,int ch,unsigned fg,int sc){
    if(ch<0||ch>255) ch='?';
    const unsigned char *g=font8x16+ch*16;
    int r,c,sx,sy;
    for(r=0;r<16;r++){unsigned char bits=g[r];
        for(c=0;c<8;c++) if(bits&(0x80>>c))
            for(sy=0;sy<sc;sy++)for(sx=0;sx<sc;sx++) px(x+c*sc+sx,y+r*sc+sy,fg);
    }
}
static int text(int x,int y,const char*s,unsigned fg,int sc){
    int x0=x; while(*s){ if(*s=='\n'){y+=16*sc;x=x0;} else {glyph(x,y,(unsigned char)*s,fg,sc);x+=8*sc;} s++; }
    return x;
}
// testo con a-capo automatico in una colonna di larghezza cols caratteri
static int text_wrap(int x,int y,const char*s,unsigned fg,int cols){
    int col=0,xx=x; while(*s&&*s!='\n'){ glyph(xx,y,(unsigned char)*s,fg,1); xx+=8; col++;
        if(col>=cols){col=0;xx=x;y+=16;} s++; }
    return y;
}

// --- util ---
static int rdfile(const char*p,char*buf,int max){
    int fd=open(p,O_RDONLY); if(fd<0){ buf[0]=0; return 0; }
    int n=read(fd,buf,max-1); close(fd); if(n<0)n=0; buf[n]=0; return n;
}
static long getnum(const char*s){
    while(*s&&(*s<'0'||*s>'9')&&*s!='-')s++;
    long v=0,sg=1; if(*s=='-'){sg=-1;s++;} while(*s>='0'&&*s<='9'){v=v*10+(*s-'0');s++;} return v*sg;
}
static long findkey(const char*txt,const char*key){
    const char*p=txt; int kl=0; while(key[kl])kl++;
    while(*p){ int i=0; while(i<kl&&p[i]==key[i])i++; if(i==kl) return getnum(p+kl); p++; }
    return -1;
}
static char* u2s(unsigned long v,char*b){ char t[24]; int i=0; if(!v){b[0]='0';b[1]=0;return b;}
    while(v){t[i++]='0'+v%10;v/=10;} int j=0; while(i)b[j++]=t[--i]; b[j]=0; return b; }
static void hms(long sec,char*out){
    long h=sec/3600,m=(sec/60)%60,s=sec%60; int i=0;
    out[i++]='0'+(h/10)%10; out[i++]='0'+h%10; out[i++]=':';
    out[i++]='0'+m/10; out[i++]='0'+m%10; out[i++]=':';
    out[i++]='0'+s/10; out[i++]='0'+s%10; out[i]=0;
}
static int slen(const char*s){int n=0;while(s[n])n++;return n;}
static void scpy(char*d,const char*s){while((*d++=*s++));}
static void scat(char*d,const char*s){while(*d)d++;while((*d++=*s++));}
static void first_line(const char*in,char*out,int max){
    int i=0; while(in[i]&&in[i]!='\n'&&i<max-1){out[i]=in[i];i++;} out[i]=0;
}
// Esegue un comando reale (fork+exec di busybox) e cattura stdout+stderr in out.
// Dimostra che lo userspace Linux e' pienamente funzionante (multitasking).
static int run_cmd(char *const argv[], char *out, int max){
    int fds[2];
    if(pipe(fds)<0){ out[0]=0; return -1; }
    int pid=fork();
    if(pid<0){ close(fds[0]); close(fds[1]); out[0]=0; return -1; }
    if(pid==0){
        close(fds[0]);
        dup2(fds[1],1); dup2(fds[1],2);
        close(fds[1]);
        char *envp[]={ (char*)"PATH=/bin:/sbin", 0 };
        execve(argv[0], argv, envp);
        _exit(127);
    }
    close(fds[1]);
    int n=0,r;
    while(n<max-1 && (r=read(fds[0],out+n,max-1-n))>0) n+=r;
    out[n]=0; close(fds[0]);
    int st; waitpid(pid,&st,0);
    return n;
}

static unsigned WALL_TOP, WALL_BOT, PANEL, ACCENT;

static void draw_window(int x,int y,int w,int h,const char*title,unsigned titlebg,unsigned bodybg){
    fillrect(x+6,y+6,w,h,RGB(0,0,0));          // ombra
    fillrect(x,y,w,h,bodybg);                   // corpo
    fillrect(x,y,w,22,titlebg);                 // barra titolo
    frame(x,y,w,h,RGB(0,0,0));
    fillrect(x+10,y+8,8,8,RGB(237,106,94));     // bottoni mac-like
    fillrect(x+24,y+8,8,8,RGB(245,191,79));
    fillrect(x+38,y+8,8,8,RGB(98,197,84));
    text(x+58,y+4,title,RGB(245,245,245),1);
}
static void cursor(int x,int y){
    int a; for(a=0;a<16;a++){ int wl=(a<12)?(a+1):1; fillrect(x,y+a,wl,1,RGB(255,255,255));
        px(x,y+a,RGB(0,0,0)); if(a<12)px(x+a,y+a,RGB(0,0,0)); }
}

// ---- touch: legge TOUCHDAT, 7 int32 LE scritti da touchd: x, y, down,
//      numero di pressioni, x0, y0 (inizio dell'ultima), xor dei precedenti.
//      Il contatore permette di non perdere un tap avvenuto mentre fbdesk
//      stava ridisegnando la scena o eseguendo un comando.
#define T_SXMAX 14744
#define T_SYMAX 19660
static int touch_x=-1, touch_y=-1, touch_down=0;
static int tap_seen=-1;           // ultima pressione gia' gestita (-1 = mai letto)
static int tap_x, tap_y;
// Calibrato sugli angoli: schermo X = sensore Y invertito, Y = sensore X invertito.
static void s2scr(int sx,int sy,int*x,int*y){
    if(sx<0)sx=0; if(sx>T_SXMAX)sx=T_SXMAX;
    if(sy<0)sy=0; if(sy>T_SYMAX)sy=T_SYMAX;
    *x=(W-1)-sy*(W-1)/T_SYMAX; *y=(H-1)-sx*(H-1)/T_SXMAX;
}
static int iabs(int v){ return v<0?-v:v; }
// Ritorna 1 quando si conclude un tap (posizione in tap_x,tap_y).
static int read_touch(void){
    int d[7], i, ck=0;
    int fd=open(TOUCHDAT,O_RDONLY); if(fd<0){ if(tap_seen<0)tap_seen=0; return 0; }
    int n=read(fd,d,sizeof d); close(fd);
    if(n<(int)sizeof d){ tap_seen=0; touch_down=0; return 0; }   // daemon (ri)avviato
    for(i=0;i<7;i++) ck^=d[i];
    if(ck) return 0;                                             // letto a meta' scrittura
    s2scr(d[0],d[1],&touch_x,&touch_y); touch_down=d[2];
    if(tap_seen<0) tap_seen=d[3];
    if(touch_down || d[3]==tap_seen) return 0;
    tap_seen=d[3];
    s2scr(d[4],d[5],&tap_x,&tap_y);
    return iabs(touch_x-tap_x)<40 && iabs(touch_y-tap_y)<40;     // altrimenti e' un trascinamento
}

// ---- cursore come overlay: la scena in bb resta pulita, cosi' per muoverlo
//      basta ricopiare un rettangolo invece di ridisegnare tutto lo schermo.
#define CW 24
#define CH 28
static int cur_x=560, cur_y=470, cur_dn=0;
// Il framebuffer non e' in cache: copiarlo tutto richiede 342 ms (misurati
// sull'iPad), durante i quali il cursore resta fermo. shown[] ricorda cosa c'e'
// sullo schermo, cosi' si scrivono solo i pixel cambiati.
static unsigned int shown[W*H];
static void bb2fb(int x,int y,int w,int h){
    int i,j; for(j=y;j<y+h;j++){ if((unsigned)j>=H)continue;
        for(i=x;i<x+w;i++) if((unsigned)i<W && shown[j*W+i]!=bb[j*W+i]) fb[j*W+i]=shown[j*W+i]=bb[j*W+i]; }
}
static void draw_cursor(void){
    if(cur_dn){ fillrect(cur_x-10,cur_y-10,20,20,RGB(255,90,90)); frame(cur_x-10,cur_y-10,20,20,RGB(0,0,0)); }
    cursor(cur_x,cur_y);
}
// Disegna il cursore in bb, esegue la copia (tutto o solo la zona), ripristina bb.
static void present(int full){
    static unsigned save[CW*CH]; static int ox=560, oy=470;
    int i,j, x=cur_x-10, y=cur_y-10;
    for(j=0;j<CH;j++)for(i=0;i<CW;i++) if((unsigned)(x+i)<W&&(unsigned)(y+j)<H) save[j*CW+i]=bb[(y+j)*W+x+i];
    draw_cursor();
    if(full==2) for(i=0;i<W*H;i++) fb[i]=shown[i]=bb[i];   // prima volta: contenuto ignoto
    else if(full) bb2fb(0,0,W,H);
    else { bb2fb(ox-10,oy-10,CW,CH); bb2fb(x,y,CW,CH); }
    for(j=0;j<CH;j++)for(i=0;i<CW;i++) if((unsigned)(x+i)<W&&(unsigned)(y+j)<H) bb[(y+j)*W+x+i]=save[j*CW+i];
    ox=cur_x; oy=cur_y;
}

// ---- dock
#define DOCKW 560
#define DOCKX ((W-DOCKW)/2)
#define DOCKY (H-70)
#define NBTN 6
static int dock_hit(int x,int y){
    int i; if(y<DOCKY||y>=DOCKY+56) return -1;
    for(i=0;i<NBTN;i++){ int ix=DOCKX+20+i*90; if(x>=ix-10&&x<ix+66) return i; }
    return -1;
}

int main(int argc, char**argv){
    int oneshot = (argc>1 && argv[1][0]=='o');
    int pf=open("/proc/sys/kernel/printk",O_WRONLY); if(pf>=0){write(pf,"1 1 1 1\n",8);close(pf);}
    int ttyfd=open("/dev/tty0",O_RDWR);
    if(ttyfd>=0) my_syscall3(__NR_ioctl,ttyfd,KDSETMODE,KD_GRAPHICS);

    int fd=open(FBDEV,O_RDWR);
    if(fd<0){ printf("no framebuffer\n"); return 1; }
    long p=my_syscall6(__NR_mmap2,0,(unsigned long)W*H*4,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if((unsigned long)p>=(unsigned long)-4095){ printf("mmap fb fallita\n"); return 1; }
    fb=(unsigned int*)p;
    my_syscall3(__NR_ioctl,fd,FBIOBLANK,FB_BLANK_UNBLANK);  // tieni acceso il pannello
    // backbuffer anonimo
    long q=my_syscall6(__NR_mmap2,0,(unsigned long)W*H*4,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if((unsigned long)q>=(unsigned long)-4095){ printf("mmap bb fallita\n"); return 1; }
    bb=(unsigned int*)q;

    WALL_TOP=RGB(36,52,92); WALL_BOT=RGB(12,16,34);
    PANEL=RGB(24,26,34); ACCENT=RGB(240,146,38);

    // dati statici da /proc
    static char version[512], cpuinfo[2048], cmdline[512], ver1[256], cpu1[256];
    rdfile("/proc/version",version,sizeof version);
    rdfile("/proc/cpuinfo",cpuinfo,sizeof cpuinfo);
    rdfile("/proc/cmdline",cmdline,sizeof cmdline);
    first_line(version,ver1,sizeof ver1);
    { const char*hit=0; const char*keys[3]={"model name","Processor","Hardware"}; int k;
      for(k=0;k<3;k++){ const char*q2=cpuinfo; int kl=slen(keys[k]);
        while(*q2){int i=0;while(i<kl&&q2[i]==keys[k][i])i++; if(i==kl){hit=q2;break;} q2++;} if(hit)break; }
      if(hit){ const char*c=hit; while(*c&&*c!=':')c++; if(*c)c++; while(*c==' ')c++; first_line(c,cpu1,sizeof cpu1);}
      else scpy(cpu1,"ARMv7 Processor (Apple A4 / S5L8930)");
    }

    int tx=60,ty=90,tw=560,th=360;
    int mx=650,my=90,mw=320,mh=360;
    unsigned grn=RGB(120,230,120), wht=RGB(210,220,220);
    unsigned dk=RGB(40,44,58), MONBG=RGB(245,246,250);

    long frameno=0; int first=1;
    int pinned=-1, active=NBTN-1;   // comando scelto col dock (-1 = rotazione), pulsante attivo
    // In oneshot: "fbdesk once N" sceglie il comando N nel terminale (screenshot).
    if(oneshot && argc>2){ const char*a=argv[2]; int v=0; while(*a>='0'&&*a<='9'){v=v*10+(*a-'0');a++;} frameno=(long)v*8; }
    for(;;){
        char nb[24];
        // ---------- wallpaper ----------
        vgrad(0,0,W,H,WALL_TOP,WALL_BOT);
        { int gx,gy; for(gy=40;gy<H;gy+=48) for(gx=40;gx<W;gx+=48) px(gx,gy,RGB(70,90,140)); }

        // ---------- pannello superiore ----------
        fillrect(0,0,W,30,PANEL);
        fillrect(0,30,W,2,RGB(0,0,0));
        fillrect(10,7,16,16,ACCENT);
        text(34,7,"Applications    Places    System",RGB(235,235,235),1);
        { char ub[64]; rdfile("/proc/uptime",ub,sizeof ub); long up=getnum(ub); char clk[16]; hms(up,clk);
          text(W-330,7,"iPad 1 Linux",RGB(150,210,255),1);
          text(W-210,7,"uptime",RGB(180,190,210),1);
          text(W-150,7,clk,RGB(255,255,255),1); }

        // ---------- finestra Terminale: comando reale a rotazione ----------
        // Ogni comando e' eseguito davvero via `busybox sh -c "..."` (fork+exec),
        // con output catturato da pipe: prova di uno userspace Linux funzionante.
        #define NROT 8              // comandi in rotazione automatica
        #define NCMD 12             // + quelli dei pulsanti del dock
        static const char *cmdstr[NCMD] = {
          "/bin/busybox ps",
          "/bin/busybox free",
          "/bin/busybox df -h",
          "/bin/busybox ifconfig usb0",
          "/bin/busybox dmesg | /bin/busybox tail -18",
          "/bin/busybox cat /proc/interrupts",
          "/bin/busybox uptime; echo; /bin/busybox cat /proc/loadavg",
          "/bin/busybox ls -l /dev | /bin/busybox head -18",
          "cd /sys/class/graphics/fb0; for f in name virtual_size bits_per_pixel stride; do echo $f: $(/bin/busybox cat $f); done",
          "/bin/busybox tail -16 /tmp/touchd.log",
          "/bin/busybox ifconfig usb0",
          "/bin/busybox free; echo; /bin/busybox uptime",
        };
        static const char *cmdlabel[NCMD]={
          "ps","free","df -h","ifconfig usb0","dmesg | tail -18",
          "cat /proc/interrupts","uptime","ls -l /dev",
          "cat /sys/class/graphics/fb0/*","tail /tmp/touchd.log","ifconfig usb0","free; uptime" };
        static char liveout[6000]; static char livecmd[96]; static int cmdidx=-1;
        { int want = pinned>=0 ? pinned : (int)((frameno/8)%NROT);
          if(want!=cmdidx || (pinned>=0 && frameno%4==0)){ cmdidx=want;
            char *av[]={(char*)"/bin/busybox",(char*)"sh",(char*)"-c",(char*)cmdstr[cmdidx],0};
            run_cmd(av,liveout,sizeof liveout);
            scpy(livecmd,"root@ipad1:~# "); scat(livecmd,(char*)cmdlabel[cmdidx]); } }

        draw_window(tx,ty,tw,th,"Terminal  -  live",RGB(48,54,70),RGB(14,16,20));
        { int cy=ty+30;
          text(tx+12,cy,"root@ipad1:~# uname -a",grn,1); cy+=18;
          cy=text_wrap(tx+12,cy,ver1,wht,66)+20;
          text(tx+12,cy,livecmd,grn,1); cy+=18;
          // output reale del comando, righe troncate a 66 col, fino al fondo
          const char*p=liveout; int yy=cy, bottom=ty+th-16;
          while(*p && yy<bottom){ int col=0;
            while(*p && *p!='\n' && col<66){ glyph(tx+12+col*8,yy,(unsigned char)(*p=='\t'?' ':*p),wht,1); col++; p++; }
            while(*p && *p!='\n') p++;
            if(*p=='\n') p++;
            yy+=16;
          }
          if((frameno)&1){ int cyy=(yy<bottom?yy:bottom); fillrect(tx+12,cyy,9,15,grn); }
        }

        // ---------- finestra System Monitor ----------
        draw_window(mx,my,mw,mh,"System Monitor",RGB(60,70,90),MONBG);
        text(mx+14,my+30,"Apple iPad 1",dk,2);
        text(mx+14,my+64,"model iPad1,1",RGB(90,96,110),1);
        text(mx+14,my+84,"SoC : Apple A4  S5L8930",dk,1);
        text(mx+14,my+102,"CPU : Cortex-A8  ARMv7l",dk,1);
        text(mx+14,my+120,"GPU : PowerVR SGX535",dk,1);
        { int yy=my+150; unsigned ac=RGB(70,150,240);
          static char mi[2048]; rdfile("/proc/meminfo",mi,sizeof mi);
          long memtot=findkey(mi,"MemTotal:"); long memfree=findkey(mi,"MemFree:");
          long memav=findkey(mi,"MemAvailable:"); if(memav<0)memav=memfree;
          long used=(memtot>0)?(memtot-memav):0; long pct=(memtot>0)?(used*100/memtot):0;
          { char line[96]; scpy(line,"RAM : "); u2s(used/1024,nb); scat(line,nb); scat(line," / ");
            u2s(memtot/1024,nb); scat(line,nb); scat(line," MB"); text(mx+14,yy,line,dk,1);} yy+=22;
          fillrect(mx+14,yy,mw-28,16,RGB(220,222,230));
          fillrect(mx+14,yy,(int)((mw-28)*pct/100),16, pct>80?RGB(230,90,70):ac);
          frame(mx+14,yy,mw-28,16,RGB(120,125,140));
          { char line[48]; u2s(pct,nb); scpy(line,nb); scat(line,"% used"); text(mx+mw/2-30,yy+1,line,RGB(20,20,20),1);} yy+=30;
          static char la[128]; rdfile("/proc/loadavg",la,sizeof la);
          { char line[96]; scpy(line,"Load: "); int i=0; while(la[i]&&i<14){line[6+i]=la[i];i++;} line[6+i]=0; text(mx+14,yy,line,dk,1);} yy+=20;
          { char ub2[64]; rdfile("/proc/uptime",ub2,sizeof ub2); long upc=getnum(ub2); char cb[16]; hms(upc,cb);
            char line[64]; scpy(line,"Up  : "); scat(line,cb); text(mx+14,yy,line,dk,1);} yy+=20;
          { long procs=0; const char*pp=la; int sl=0; while(*pp&&sl<3){if(*pp==' ')sl++;pp++;}
            while(*pp&&*pp!='/')pp++; if(*pp=='/'){pp++; procs=getnum(pp);}
            char line[48]; scpy(line,"Tasks: "); u2s(procs,nb); scat(line,nb); text(mx+14,yy,line,dk,1);} yy+=28;
          text(mx+14,yy,"Storage: RAM only (no NAND)",RGB(150,90,40),1); yy+=18;
          { char st[24]; int up; rdfile("/sys/class/net/usb0/carrier",st,sizeof st); up=(st[0]=='1');
            text(mx+14,yy,up?"Net : usb0  192.168.7.2":"Net : usb0  scollegata",up?RGB(40,110,70):RGB(170,60,50),1); } yy+=18;
          { char tb[64]; scpy(tb,"Touch: ");
            if(touch_x<0) scat(tb,"in attesa");
            else { u2s((unsigned)touch_x,nb); scat(tb,nb); scat(tb,","); u2s((unsigned)touch_y,nb); scat(tb,nb);
                   scat(tb,"  tocchi "); u2s((unsigned)tap_seen,nb); scat(tb,nb); }
            text(mx+14,yy,tb,dk,1); }
        }

        // ---------- dock ----------
        { int dockw=DOCKW, dockx=DOCKX, docky=DOCKY;
          text(dockx, docky-26, "Linux in RAM su Apple A4 - framebuffer diretto dell'iPad", RGB(200,210,230),1);
          fillrect(dockx,docky,dockw,56,RGB(32,34,44));
          frame(dockx,docky,dockw,56,RGB(0,0,0));
          unsigned iconc[6]={RGB(231,76,60),RGB(241,196,15),RGB(46,204,113),RGB(52,152,219),RGB(155,89,182),RGB(230,126,34)};
          const char* icl[6]={"sh","fb","mt","net","sys","auto"};
          int di; for(di=0;di<NBTN;di++){ int ix=dockx+20+di*90; fillrect(ix,docky+8,56,40,iconc[di]);
            frame(ix,docky+8,56,40,RGB(0,0,0));
            if(di==active){ frame(ix-3,docky+5,62,46,RGB(255,255,255)); frame(ix-4,docky+4,64,48,RGB(255,255,255)); }
            text(ix+28-slen(icl[di])*4,docky+20,icl[di],RGB(255,255,255),1); } }

        present(first?2:1); first=0;

        // ogni ~60s riafferma lo stato "acceso" del pannello (anti-blank)
        if((frameno % 120)==0) my_syscall3(__NR_ioctl,fd,FBIOBLANK,FB_BLANK_UNBLANK);

        frameno++;
        if(oneshot){ for(;;) usleep(1000000); }   // frame fisso per screenshot stabile

        // ---------- ~0,5 s di input, poi si ridisegna la scena ----------
        { int k; for(k=0;k<32;k++){
            int tap=read_touch();
            if(touch_x>=0 && (touch_x!=cur_x||touch_y!=cur_y||touch_down!=cur_dn)){
                cur_x=touch_x; cur_y=touch_y; cur_dn=touch_down; present(0); }
            if(tap){
                int hit=dock_hit(tap_x,tap_y), old=pinned;
                if(hit==NBTN-1){ pinned=-1; active=hit; frameno=0; }       // auto
                else if(hit==0 || (hit<0 && tap_x>=tx&&tap_x<tx+tw&&tap_y>=ty&&tap_y<ty+th)){
                    pinned = (old>=0&&old<NROT) ? (old+1)%NROT             // sh / terminale: comando successivo
                                                : (int)((frameno/8+1)%NROT);
                    active=0; }
                else if(hit>0){ pinned=NROT+hit-1; active=hit; }           // fb mt net sys
                else continue;
                break;                                                     // ridisegna subito
            }
            usleep(16000); } }
    }
    return 0;
}
