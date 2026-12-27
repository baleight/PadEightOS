// SPDX-License-Identifier: GPL-2.0-only
/* Host test of screen.c: the portrait mapping measured on the iPad 1 (the surface's first
 * pixel at the top right of the upright iPad), the countdown's text, every screen inside
 * the display. With a directory argument it also writes each screen there as a portrait
 * PPM, to look at. */
#include "screen.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failed;
#define CHECK(x) do { if (!(x)) { printf("%s:%d: failed: %s\n", __FILE__, __LINE__, #x); failed = 1; } } while (0)

#define SW 1024
#define SH 768
static uint32_t px[SH][SW + 16];       /* rows of SW pixels and padding, as bytes-per-row allows */
static const struct canvas c = {(uint8_t *)px, SW, SH, sizeof(px[0])};

static uint32_t at(unsigned x, unsigned y) { return px[SH - 1 - x][y]; }

/* the portrait bounding box of what is drawn over the background, which is the colour of the
 * bottom right corner; the padding never written */
static unsigned box(unsigned *x0, unsigned *x1, unsigned *y0, unsigned *y1)
{
    unsigned n = 0;
    uint32_t background = at(SH - 1, SW - 1);
    *x0 = *y0 = ~0u, *x1 = *y1 = 0;
    for (unsigned x = 0; x < SH; x++)
        for (unsigned y = 0; y < SW; y++)
            if (at(x, y) != background) {
                n++;
                if (x < *x0) *x0 = x;
                if (x > *x1) *x1 = x;
                if (y < *y0) *y0 = y;
                if (y > *y1) *y1 = y;
            }
    for (unsigned r = 0; r < SH; r++)
        for (unsigned i = SW; i < SW + 16; i++)
            CHECK(px[r][i] == 0x5a5a5a5au);
    return n;
}

static void save(const char *dir, const char *name)
{
    char path[512];
    if (!dir)
        return;
    snprintf(path, sizeof(path), "%s/%s.ppm", dir, name);
    FILE *f = fopen(path, "wb");
    if (!f)
        return;
    fprintf(f, "P6 %u %u 255\n", SH, SW);
    for (unsigned y = 0; y < SW; y++)
        for (unsigned x = 0; x < SH; x++) {
            uint32_t p = at(x, y);
            unsigned char rgb[3] = {(unsigned char)(p >> 16), (unsigned char)(p >> 8), (unsigned char)p};
            fwrite(rgb, 1, 3, f);
        }
    fclose(f);
}

int main(int argc, char **argv)
{
    const char *dir = argc > 1 ? argv[1] : 0;
    unsigned x0, x1, y0, y1;
    char line[32];
    memset(px, 0x5a, sizeof(px));

    /* the mapping: a 2 x 2 square at portrait (0, 0), the top left, lands at the surface's
     * last row, first column */
    canvas_fill(&c, RGB(0, 0, 0));
    CHECK(box(&x0, &x1, &y0, &y1) == 0);
    canvas_round_rect(&c, 0, 0, 2, 2, 0, RGB(255, 255, 255));
    CHECK(box(&x0, &x1, &y0, &y1) == 4 && x0 == 0 && x1 == 1 && y0 == 0 && y1 == 1);
    CHECK(px[SH - 1][0] == RGB(255, 255, 255) && px[SH - 2][1] == RGB(255, 255, 255));

    screen_autoboot_line(line, 0, 5000);
    CHECK(!strcmp(line, "Linux parte tra 5 s"));
    screen_autoboot_line(line, 1, 5000);
    CHECK(!strcmp(line, "Linux parte tra 5 s"));
    screen_autoboot_line(line, 1000, 5000);
    CHECK(!strcmp(line, "Linux parte tra 4 s"));
    screen_autoboot_line(line, 4999, 5000);
    CHECK(!strcmp(line, "Linux parte tra 1 s"));
    screen_autoboot_line(line, 6000, 5000);
    CHECK(!strcmp(line, "Linux parte tra 0 s"));
    screen_autoboot_line(line, 0, 305000);
    CHECK(!strcmp(line, "Linux parte tra 305 s"));
    screen_autoboot_line(line, 0, 4000000);
    CHECK(!strcmp(line, "Linux parte tra 999 s"));

    /* every screen within the display with a margin */
    screen_countdown(&c, 1800, 5000);
    CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17 && y1 < SW - 16);
    save(dir, "countdown");
    /* accented letters are drawn, and a character the font lacks is a space */
    CHECK(text_width(&font_small, "\u00e8") > 0 && text_width(&font_small, "\u00e8") != text_width(&font_small, " "));
    CHECK(text_width(&font_small, "\u4e2d") == text_width(&font_small, " ") && text_width(&font_small, "\u2026a") == text_width(&font_small, " a"));
    CHECK(text_width(&font_body, "pi\u00f9") == text_width(&font_body, "pi") + text_width(&font_body, "\u00f9"));
    screen_bootloader(&c, "Hai premuto il tasto Home", BUTTON_NONE);
    CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17 && y1 < SW - 16);
    save(dir, "bootloader");
    {
        /* what is drawn lighter under the finger is the button that is hit there, on every screen */
        static uint32_t up[SH][SW + 16];
        static const struct { enum button_screen s; enum button b[3]; int x[3], y[3]; } all[] = {
            {BUTTONS_STOPPED, {BUTTON_BOOT, BUTTON_RESTART, BUTTON_OFF}, {384, 384, 384}, {452, 576, 700}},
            {BUTTONS_NOTHING, {BUTTON_RESTART, BUTTON_OFF, BUTTON_NONE}, {384, 384, 0}, {612, 736, 0}},
            {BUTTONS_FASTBOOT, {BUTTON_BOOT, BUTTON_RESTART, BUTTON_OFF}, {172, 384, 596}, {922, 922, 922}}};
        for (int k = 0; k < 3; k++)
            for (int i = 0; i < 3 && all[k].b[i] != BUTTON_NONE; i++) {
                for (int pass = 0; pass < 2; pass++) {
                    enum button b = pass ? all[k].b[i] : BUTTON_NONE;
                    if (k == 0) screen_bootloader(&c, "perch\u00e9", b);
                    if (k == 1) screen_nothing(&c, 0, 0, b);
                    if (k == 2) screen_fastboot(&c, "perch\u00e9", 0, 0, 0, b);
                    if (!pass) memcpy(up, px, sizeof(px));
                }
                CHECK(screen_button_hit(all[k].s, all[k].x[i], all[k].y[i]) == all[k].b[i]);
                unsigned changed = 0;
                for (int x = 0; x < SH; x++)
                    for (int y = 0; y < SW; y++)
                        if (up[SH - 1 - x][y] != px[SH - 1 - x][y]) {
                            changed++;
                            if (screen_button_hit(all[k].s, x, y) != all[k].b[i]) { CHECK(!"a pixel outside the button changed"); y = SW, x = SH; }
                        }
                CHECK(changed > 10000);
            }
        CHECK(screen_button_hit(BUTTONS_STOPPED, 384, 390) == BUTTON_NONE && screen_button_hit(BUTTONS_STOPPED, 384, 514) == BUTTON_NONE);
        CHECK(screen_button_hit(BUTTONS_STOPPED, 60, 452) == BUTTON_NONE && screen_button_hit(BUTTONS_STOPPED, 700, 452) == BUTTON_NONE);
        CHECK(screen_button_hit(BUTTONS_NOTHING, 384, 800) == BUTTON_NONE && screen_button_hit(BUTTONS_NOTHING, 0, 0) == BUTTON_NONE);
    }
    {
        static const struct partition_row rows[] = {
            {"System", "1.0 GB", 0}, {"Data", "12.7 GB", 0}, {"Nerves", "1.0 GB", 1},
            {"A name as long as they come, 36 chars", "256 MB", 1}, {"Fifth", "64 MB", 1}, {"Sixth", "64 MB", 1},
            {"Seventh", "not shown", 1}};
        for (unsigned n = 0; n <= 7; n++) {
            screen_fastboot(&c, "Linux non si \u00e8 avviato per 3 volte", n & 1 ? "Leggo un nome lungo quanto si pu\u00f2: 12 di 13104 MB" : 0,
                            rows, n, BUTTON_NONE);
            CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17 && y1 < SW - 16);
        }
        screen_fastboot(&c, "Richiesto dal computer", "Leggo Nerves: 448 di 1024 MB", rows, 3, BUTTON_NONE);
        save(dir, "fastboot");
    }
    screen_starting(&c, "Spegnimento...");
    CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17);
    screen_starting(&c, "Avvio Linux...");
    CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17);
    save(dir, "starting");
    {
        static const char *const why[] = {"Linux (partizione 3): manca /boot/payload.bin",
                                          "Debian (partizione 4): non \u00e8 stato chiuso bene (il journal \u00e8 "
                                          "da recuperare), troppo lungo per una riga",
                                          "Alpine (partizione 5): /boot/payload.bin non va bene", "four", "five"};
        screen_nothing(&c, why, 5, BUTTON_NONE);
        CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17 && y1 < SW - 16);
        save(dir, "nothing");
        screen_nothing(&c, why, 0, BUTTON_NONE);
        CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17 && y1 < SW - 16);
    }
    {
        static const struct menu_entry systems[] = {
            {"Nerves", "Partizione 3 (Linux)"},
            {"Buildroot", "Partizione 4 (Root)"},
            {"Debian bookworm with a very long label that will not fit in one row", "Partizione 5 (Debian)"},
            {"Alpine", "Partizione 6 (Alpine)"},
            {"Fifth", "not shown"},
        };
        for (unsigned n = 1; n <= 5; n++) {
            screen_menu(&c, systems, n, n > 1 ? 1 : 0, 1800, 5000);
            CHECK(box(&x0, &x1, &y0, &y1) > 0 && x0 >= 16 && x1 <= SH - 17 && y1 < SW - 16);
        }
        screen_menu(&c, systems, 3, 1, 1800, 5000);
        save(dir, "menu");
        /* each row's middle hits that row; above, below, beside and the fifth row miss */
        for (int r = 0; r < 4; r++)
            CHECK(screen_menu_hit(&c, 4, 384, 300 + 104 * r + 52) == r);
        CHECK(screen_menu_hit(&c, 4, 384, 299) == -1 && screen_menu_hit(&c, 4, 384, 300 + 104 * 4) == -1);
        CHECK(screen_menu_hit(&c, 4, 40, 352) == -1 && screen_menu_hit(&c, 4, 730, 352) == -1);
        CHECK(screen_menu_hit(&c, 5, 384, 300 + 104 * 4 + 52) == -1);
        CHECK(screen_menu_hit(&c, 2, 384, 300 + 104 * 2 + 52) == -1);
    }
    if (!failed)
        printf("screen: the portrait mapping, the countdown's text and the buttons and every screen within the display\n");
    return failed;
}
