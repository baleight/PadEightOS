// fbshot - cattura /dev/fb0 (1024x768 XRGB8888) in un PPM (P6) su file.
// Uso: fbshot [file]   (default /tmp/fb.ppm)
#include <nolibc.h>
#define W 1024
#define H 768
int main(int argc, char **argv){
    const char *out = (argc>1)? argv[1] : "/tmp/fb.ppm";
    int fd=open("/dev/fb0",O_RDONLY);
    if(fd<0){ printf("no fb0\n"); return 1; }
    long p=my_syscall6(__NR_mmap2,0,(unsigned long)W*H*4,PROT_READ,MAP_SHARED,fd,0);
    if((unsigned long)p>=(unsigned long)-4095){ printf("mmap fail\n"); return 1; }
    unsigned int *fb=(unsigned int*)p;
    int of=open(out,O_WRONLY|O_CREAT|O_TRUNC,0644);
    if(of<0){ printf("no out\n"); return 1; }
    char hdr[64]; int hl=0;
    const char *h="P6\n1024 768\n255\n";
    while(h[hl]){ hdr[hl]=h[hl]; hl++; }
    write(of,hdr,hl);
    // buffer riga RGB
    static unsigned char row[W*3];
    int x,y;
    for(y=0;y<H;y++){
        unsigned int *src=fb+y*W;
        for(x=0;x<W;x++){
            unsigned int v=src[x];
            row[x*3+0]=(v>>16)&255;
            row[x*3+1]=(v>>8)&255;
            row[x*3+2]=v&255;
        }
        write(of,row,W*3);
    }
    close(of);
    printf("wrote %s\n", out);
    return 0;
}
