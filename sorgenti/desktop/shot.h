// shot.h - istantanea dello schermo (Power + Home): un PNG non compresso nei Documenti, che si guarda in Foto.
static unsigned sh_crc(unsigned c, const unsigned char *p, int n)
{
    static unsigned t[256]; int i, k;
    if (!t[1]) for (i = 0; i < 256; i++) { unsigned v = i; for (k = 0; k < 8; k++) v = v & 1 ? 0xEDB88320u ^ v >> 1 : v >> 1; t[i] = v; }
    while (n-- > 0) c = t[(c ^ *p++) & 255] ^ c >> 8;
    return c;
}
static void sh_be(unsigned char *p, unsigned v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }
static int sh_put(int fd, unsigned *crc, const void *d, int n) { if (crc) *crc = sh_crc(*crc, d, n); return write(fd, d, n) == n; }
static void render(void);
static void shot_png(void)
{
    static unsigned char row[6 + PW * 3]; unsigned char h[25]; char path[256]; int fd, x, y, ok, len = 1 + W * 3; unsigned a = 1, b = 0, c = ~0u, i;
    new_name(path, sizeof path, "schermata-", ".png");
    mkdir(DOCDIR, 0755);
    if ((fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) < 0) { say("Istantanea non salvata"); return; }
    ok = sh_put(fd, 0, "\x89PNG\r\n\x1a\n", 8);
    sh_be(h, 13); memcpy(h + 4, "IHDR", 4); sh_be(h + 8, W); sh_be(h + 12, H); h[16] = 8; h[17] = 2; h[18] = h[19] = h[20] = 0;
    sh_be(h + 21, ~sh_crc(~0u, h + 4, 17)); ok &= sh_put(fd, 0, h, 25);
    sh_be(h, 2 + H * (5 + len) + 4); memcpy(h + 4, "IDAT", 4); ok &= sh_put(fd, 0, h, 4) && sh_put(fd, &c, h + 4, 4) && sh_put(fd, &c, "\x78\x01", 2);
    for (y = 0; y < H && ok; y++) {             // una riga per blocco, presa dallo schermo vero (anche il video)
        row[0] = y == H - 1; row[1] = len; row[2] = len >> 8; row[3] = ~len; row[4] = ~len >> 8; row[5] = 0;
        for (x = 0; x < W; x++) {
            unsigned v = orient == 0 ? fb[y * PW + x] : orient == 1 ? fb[(PH - 1 - y) * PW + PW - 1 - x] : orient == 2 ? fb[(PH - 1 - x) * PW + y] : fb[x * PW + PW - 1 - y];
            row[6 + x * 3] = v >> 16; row[7 + x * 3] = v >> 8; row[8 + x * 3] = v;
        }
        for (i = 5; i < (unsigned)len + 5; i++) { a += row[i]; if (a >= 65521) a -= 65521; b += a; if (b >= 65521) b -= 65521; }
        ok &= sh_put(fd, &c, row, len + 5);
    }
    sh_be(h, b << 16 | a); ok &= sh_put(fd, &c, h, 4); sh_be(h, ~c); ok &= sh_put(fd, 0, h, 4);
    ok &= sh_put(fd, 0, "\0\0\0\0IEND\xae\x42\x60\x82", 12);
    close(fd);
    if (!ok) { unlink(path); say("Istantanea non salvata"); return; }
    say(ap_id("foto") ? "Istantanea salvata: si vede in Foto" : "Istantanea salvata nei Documenti");
}
static void shot_save(void)                     // coi colori veri anche se c'e' la luce calda
{
    int w = warm;
    if (w) { warm = 0; inval_all(); render(); }
    shot_png();
    if (w) { warm = w; inval_all(); }
}
