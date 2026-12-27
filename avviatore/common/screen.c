// SPDX-License-Identifier: GPL-2.0-only
/* The boot prompt's screens (screen.h), in the look of the Linux they start: the light colours
 * of its interface (desktop/tinte.py, first hue), cards, pill buttons. No division: the A4 has
 * no divide instruction and no division helper is linked. */
#include "screen.h"

#define BACKGROUND RGB(0xf5, 0xf8, 0xfa)
#define LABEL RGB(0x19, 0x1e, 0x20)
#define SECONDARY RGB(0x45, 0x4f, 0x53)
#define PANEL RGB(0xff, 0xfd, 0xfd)
#define SEPARATOR RGB(0xbe, 0xc8, 0xcc)
#define TRACK RGB(0xc2, 0xdf, 0xe9)
#define ACCENT RGB(0x1f, 0xa5, 0xc3)            /* the colour of the main button and of the progress bar: dark letters on it */
#define ACCENT_PRESSED RGB(0x1c, 0x93, 0xae)
#define ON_ACCENT RGB(0x06, 0x1e, 0x25)
#define CHOSEN RGB(0xbf, 0xe9, 0xf8)            /* the row that will start */
#define ON_CHOSEN RGB(0x00, 0x3a, 0x47)
#define BUTTON RGB(0xd6, 0xe8, 0xef)
#define BUTTON_PRESSED RGB(0xbd, 0xd0, 0xd7)
#define ON_BUTTON RGB(0x1d, 0x34, 0x3a)
#define OFF RGB(0xff, 0xda, 0xd5)               /* switching off */
#define OFF_PRESSED RGB(0xed, 0xbf, 0xba)
#define ON_OFF RGB(0x77, 0x14, 0x11)

/* N / D, by shifts and subtractions */
static unsigned divide(unsigned n, unsigned d)
{
    unsigned q = 0, r = 0;
    if (!d)
        return 0;
    for (int i = 31; i >= 0; i--) {
        r = r << 1 | ((n >> i) & 1);
        if (r >= d)
            r -= d, q |= 1u << i;
    }
    return q;
}

/* X * A / 255 for A in 0..255, without a division */
static unsigned scale255(unsigned x, unsigned a)
{
    unsigned v = x * a + 128;
    return (v + (v >> 8)) >> 8;
}

static uint32_t *pixel(const struct canvas *c, int x, int y)
{
    if (x < 0 || y < 0 || (unsigned)x >= c->sh || (unsigned)y >= c->sw)
        return 0;
    return (uint32_t *)(c->base + (size_t)(c->sh - 1 - (unsigned)x) * c->bpr) + y;
}

/* COLOUR over the pixel with coverage A (0..255) */
static void blend(const struct canvas *c, int x, int y, uint32_t colour, unsigned a)
{
    uint32_t *p = pixel(c, x, y);
    if (!p || !a)
        return;
    if (a >= 255) {
        *p = colour;
        return;
    }
    uint32_t d = *p, out = 0xff000000u;
    for (int s = 0; s < 24; s += 8) {
        unsigned dc = (d >> s) & 0xff, sc = (colour >> s) & 0xff;
        out |= (uint32_t)(scale255(dc, 255 - a) + scale255(sc, a)) << s;
    }
    *p = out;
}

void canvas_fill(const struct canvas *c, uint32_t colour)
{
    for (unsigned r = 0; r < c->sh; r++) {
        uint32_t *row = (uint32_t *)(c->base + (size_t)r * c->bpr);
        for (unsigned i = 0; i < c->sw; i++)
            row[i] = colour;
    }
}

/* the coverage (0..16) of the pixel at (PX, PY) by the rounded rectangle: 4 x 4 samples,
 * in eighths of a pixel, each inside unless it lies in a corner square beyond the corner's
 * circle */
static unsigned corner_cover(int px, int py, int x, int y, int w, int h, int r)
{
    if (px >= x + r && px < x + w - r)
        return 16;
    if (py >= y + r && py < y + h - r)
        return 16;
    int left = 8 * (x + r), right = 8 * (x + w - r), top = 8 * (y + r), bottom = 8 * (y + h - r), rr = 64 * r * r;
    unsigned n = 0;
    for (int sy = 0; sy < 4; sy++)
        for (int sx = 0; sx < 4; sx++) {
            int qx = 8 * px + 2 * sx + 1, qy = 8 * py + 2 * sy + 1;
            int dx = qx < left ? left - qx : qx > right ? qx - right : 0;
            int dy = qy < top ? top - qy : qy > bottom ? qy - bottom : 0;
            n += dx * dx + dy * dy <= rr;
        }
    return n;
}

void canvas_round_rect(const struct canvas *c, int x, int y, int w, int h, int r, uint32_t colour)
{
    if (2 * r > w)
        r = w >> 1;
    if (2 * r > h)
        r = h >> 1;
    for (int py = y; py < y + h; py++)
        for (int px = x; px < x + w; px++) {
            unsigned n = corner_cover(px, py, x, y, w, h, r);
            blend(c, px, py, colour, n >= 16 ? 255 : n * 16);
        }
}

/* the glyph of the UTF-8 character at *TEXT, moving *TEXT past it */
static const struct glyph *glyph_next(const struct font *f, const char **text)
{
    const unsigned char *u = (const unsigned char *)*text;
    unsigned code = u[0], n = 1;
    if (code >= 0xc0) {
        code &= code < 0xe0 ? 0x1f : code < 0xf0 ? 0x0f : 0x07;
        while ((u[n] & 0xc0) == 0x80)
            code = code << 6 | (u[n++] & 0x3f);
    }
    *text += n;
    for (unsigned i = 0; i < FONT_EXTRA; i++)
        if (font_extra[i] == code)
            return &f->glyphs[0x7f - 0x20 + i];
    return &f->glyphs[code >= 0x20 && code <= 0x7e ? code - 0x20 : 0];
}

unsigned text_width(const struct font *f, const char *text)
{
    unsigned w = 0;
    while (*text)
        w += glyph_next(f, &text)->advance;
    return w;
}

void canvas_text(const struct canvas *c, const struct font *f, int x, int y, uint32_t colour, const char *text)
{
    if (x < 0)
        x = (int)(canvas_width(c) - text_width(f, text)) >> 1;
    while (*text) {
        const struct glyph *g = glyph_next(f, &text);
        const unsigned char *d = f->data + g->offset;
        unsigned i = 0;
        for (int gy = 0; gy < g->h; gy++)
            for (int gx = 0; gx < g->w; gx++, i++) {
                unsigned v = i & 1 ? d[i >> 1] & 15 : d[i >> 1] >> 4;
                blend(c, x + g->x + gx, y + g->y + gy, colour, v * 17);
            }
        x += g->advance;
    }
}

/* ---- the screens: portrait 768 x 1024 ------------------------------------------------ */

#define BAR_W 240
#define BAR_H 8

static void bar(const struct canvas *c, int y, unsigned done, unsigned total)
{
    int x = (int)(canvas_width(c) - BAR_W) >> 1;
    unsigned fill = done >= total ? BAR_W : divide(BAR_W * done, total);
    canvas_round_rect(c, x, y, BAR_W, BAR_H, BAR_H >> 1, TRACK);
    if (fill)
        canvas_round_rect(c, x, y, (int)(fill < BAR_H ? BAR_H : fill), BAR_H, BAR_H >> 1, ACCENT);
}

/* the Home button: a ring with a rounded square inside, centred at (X, Y) */
static void home_button(const struct canvas *c, int x, int y)
{
    canvas_round_rect(c, x - 26, y - 26, 52, 52, 26, SECONDARY);
    canvas_round_rect(c, x - 23, y - 23, 46, 46, 23, BACKGROUND);
    canvas_round_rect(c, x - 9, y - 9, 18, 18, 5, SECONDARY);
    canvas_round_rect(c, x - 7, y - 7, 14, 14, 3, BACKGROUND);
}

void screen_autoboot_line(char line[32], unsigned ms, unsigned total)
{
    static const char head[] = "Linux parte tra ";
    unsigned n = 0, h = 0, t = 0, left = total > ms ? total - ms : 0, s = 0;
    while (left > 0 && s < 999)
        left = left > 1000 ? left - 1000 : 0, s++;
    for (unsigned i = 0; head[i]; i++)
        line[n++] = head[i];
    while (s >= 100)
        s -= 100, h++;
    while (s >= 10)
        s -= 10, t++;
    if (h)
        line[n++] = (char)('0' + h);
    if (h || t)
        line[n++] = (char)('0' + t);
    line[n++] = (char)('0' + s);
    line[n++] = ' ';
    line[n++] = 's';
    line[n] = 0;
}

static void stop_hint(const struct canvas *c, int y)
{
    home_button(c, (int)canvas_width(c) >> 1, y);
    canvas_text(c, &font_body, -1, y + 80, LABEL, "Premi Home per fermare l'avvio");
}

void screen_countdown(const struct canvas *c, unsigned ms, unsigned total)
{
    char line[32];
    canvas_fill(c, BACKGROUND);
    canvas_text(c, &font_title, -1, 440, LABEL, "Avvio di Linux");
    bar(c, 486, ms, total);
    screen_autoboot_line(line, ms, total);
    canvas_text(c, &font_small, -1, 540, SECONDARY, line);
    stop_hint(c, 800);
}

/* ---- the buttons ---- */

struct place {
    enum button button;
    int x, y, w, h;
    const char *label;
};
#define PLACES 3
static const struct place places[][PLACES] = {
    [BUTTONS_STOPPED] = {{BUTTON_BOOT, 72, 400, 624, 104, "Avvia Linux"},
                         {BUTTON_RESTART, 72, 524, 624, 104, "Riavvia l'iPad"},
                         {BUTTON_OFF, 72, 648, 624, 104, "Spegni l'iPad"}},
    [BUTTONS_NOTHING] = {{BUTTON_RESTART, 72, 560, 624, 104, "Riavvia l'iPad"},
                         {BUTTON_OFF, 72, 684, 624, 104, "Spegni l'iPad"}},
    [BUTTONS_FASTBOOT] = {{BUTTON_BOOT, 72, 880, 200, 84, "Avvia Linux"},
                          {BUTTON_RESTART, 284, 880, 200, 84, "Riavvia"},
                          {BUTTON_OFF, 496, 880, 200, 84, "Spegni"}},
};

enum button screen_button_hit(enum button_screen s, int x, int y)
{
    for (int i = 0; i < PLACES; i++) {
        const struct place *p = &places[s][i];
        if (p->button && x >= p->x && x < p->x + p->w && y >= p->y && y < p->y + p->h)
            return p->button;
    }
    return BUTTON_NONE;
}

static void buttons(const struct canvas *c, enum button_screen s, enum button pressed)
{
    for (int i = 0; i < PLACES && places[s][i].button; i++) {
        const struct place *p = &places[s][i];
        int down = p->button == pressed, boot = p->button == BUTTON_BOOT, off = p->button == BUTTON_OFF;
        canvas_round_rect(c, p->x, p->y, p->w, p->h, p->h >> 1,
                          boot ? down ? ACCENT_PRESSED : ACCENT : off ? down ? OFF_PRESSED : OFF : down ? BUTTON_PRESSED : BUTTON);
        canvas_text(c, &font_label, p->x + ((p->w - (int)text_width(&font_label, p->label)) >> 1), p->y + (p->h >> 1) + 11,
                    boot ? ON_ACCENT : off ? ON_OFF : ON_BUTTON, p->label);
    }
}

#define FROM_COMPUTER "Dal PC, col cavo: ./ipad-ssh apre il terminale di iOS"

void screen_bootloader(const struct canvas *c, const char *reason, enum button pressed)
{
    canvas_fill(c, BACKGROUND);
    canvas_text(c, &font_title, -1, 260, LABEL, "Avvio fermato");
    canvas_text(c, &font_small, -1, 316, SECONDARY, reason);
    buttons(c, BUTTONS_STOPPED, pressed);
    canvas_text(c, &font_small, -1, 860, SECONDARY, FROM_COMPUTER);
}

void screen_starting(const struct canvas *c, const char *what)
{
    canvas_fill(c, BACKGROUND);
    canvas_text(c, &font_title, -1, 440, LABEL, what);
    bar(c, 486, 1, 1);
}

/* TEXT cut to fit WIDTH in F, with "..." when cut, into OUT */
static const char *fit(const struct font *f, const char *text, unsigned width, char *out, unsigned size)
{
    unsigned n = 0, w = 0, dots = text_width(f, "...");
    if (text_width(f, text) <= width)
        return text;
    while (*text) {
        const char *next = text;
        unsigned advance = glyph_next(f, &next)->advance;
        if (w + advance + dots > width || n + (unsigned)(next - text) + 4 > size)
            break;
        for (w += advance; text < next;)
            out[n++] = *text++;
    }
    out[n++] = '.', out[n++] = '.', out[n++] = '.', out[n] = 0;
    return out;
}

void screen_fastboot(const struct canvas *c, const char *reason, const char *activity, const struct partition_row *rows,
                     unsigned n, enum button pressed)
{
    int px = 72, pw = (int)canvas_width(c) - 2 * px, tx = px + 32, right = px + pw - 32, y = 262;
    char line[96];
    canvas_fill(c, BACKGROUND);
    canvas_text(c, &font_title, -1, 132, LABEL, "Comandi dal PC");
    canvas_text(c, &font_small, -1, 178, SECONDARY, reason);
    if (n > SCREEN_FASTBOOT_ROWS)
        n = SCREEN_FASTBOOT_ROWS;
    if (n) {
        canvas_text(c, &font_small, tx, y - 18, SECONDARY, "Partizioni");
        canvas_round_rect(c, px, y, pw, (int)n * 76, 28, PANEL);
        for (unsigned i = 0; i < n; i++, y += 76) {
            const char *access = rows[i].writable ? "Si può scrivere" : "Solo lettura";
            if (i)
                canvas_round_rect(c, tx, y, pw - 32, 1, 0, SEPARATOR);
            canvas_text(c, &font_label, tx, y + 47, LABEL, fit(&font_label, rows[i].name, 230, line, sizeof(line)));
            canvas_text(c, &font_small, tx + 250, y + 46, SECONDARY, rows[i].size);
            canvas_text(c, &font_small, right - (int)text_width(&font_small, access), y + 46,
                        rows[i].writable ? LABEL : SECONDARY, access);
        }
        y += 44;
    }
    canvas_round_rect(c, px, y, pw, 92, 28, PANEL);
    canvas_text(c, &font_label, -1, y + 56, activity ? LABEL : SECONDARY,
                fit(&font_label, activity ? activity : "Aspetto fastboot, dal cavo USB", (unsigned)pw - 64, line, sizeof(line)));
    if (!activity)
        buttons(c, BUTTONS_FASTBOOT, pressed);
    else
        canvas_text(c, &font_small, -1, 932, SECONDARY, "Non staccare il cavo");
}

void screen_nothing(const struct canvas *c, const char *const *lines, unsigned n, enum button pressed)
{
    char cut[160];
    int px = 72, pw = (int)canvas_width(c) - 2 * px, tx = px + 32, tw = pw - 64, y = 280;
    if (n > SCREEN_NOTHING_LINES)
        n = SCREEN_NOTHING_LINES;
    canvas_fill(c, BACKGROUND);
    canvas_text(c, &font_title, -1, 170, LABEL, "Nessun Linux");
    canvas_text(c, &font_small, -1, 226, SECONDARY, n ? "Nessuna partizione ha un Linux da avviare"
                                                      : "Nessuna partizione per Linux in questa memoria");
    if (n) {
        canvas_round_rect(c, px, y, pw, 40 + 48 * (int)n, 28, PANEL);
        for (unsigned i = 0; i < n; i++)
            canvas_text(c, &font_small, tx, y + 54 + 48 * (int)i, SECONDARY,
                        fit(&font_small, lines[i], (unsigned)tw, cut, sizeof(cut)));
    }
    buttons(c, BUTTONS_NOTHING, pressed);
    canvas_text(c, &font_small, -1, 860, SECONDARY, "Per installarlo: dal PC, col cavo, ./installa");
}

#define MENU_X 72
#define MENU_Y 300
#define MENU_ROW 104

int screen_menu_hit(const struct canvas *c, unsigned n, int x, int y)
{
    if (n > SCREEN_MENU_ROWS)
        n = SCREEN_MENU_ROWS;
    if (x < MENU_X || x >= (int)canvas_width(c) - MENU_X || y < MENU_Y || y >= MENU_Y + MENU_ROW * (int)n)
        return -1;
    int row = 0;
    for (y -= MENU_Y; y >= MENU_ROW; y -= MENU_ROW)
        row++;
    return row;
}

void screen_menu(const struct canvas *c, const struct menu_entry *entries, unsigned n, unsigned selected, unsigned ms,
                 unsigned total)
{
    char cut[128], line[32];
    int pw = (int)canvas_width(c) - 2 * MENU_X, tx = MENU_X + 32, tw = pw - 64;
    if (n > SCREEN_MENU_ROWS)
        n = SCREEN_MENU_ROWS;
    canvas_fill(c, BACKGROUND);
    canvas_text(c, &font_title, -1, 200, LABEL, "Scegli il sistema");
    canvas_text(c, &font_small, -1, 250, SECONDARY, "Tocca quello da avviare");
    canvas_round_rect(c, MENU_X, MENU_Y, pw, MENU_ROW * (int)n, 28, PANEL);
    for (unsigned i = 0; i < n; i++) {
        int y = MENU_Y + MENU_ROW * (int)i;
        uint32_t title = LABEL, detail = SECONDARY;
        if (i == selected) {
            canvas_round_rect(c, MENU_X, y, pw, MENU_ROW, 28, CHOSEN);
            title = detail = ON_CHOSEN;
        } else if (i && i != selected + 1) {
            canvas_round_rect(c, tx, y, pw - 32, 1, 0, SEPARATOR);
        }
        canvas_text(c, &font_label, tx, y + 46, title, fit(&font_label, entries[i].title, (unsigned)tw, cut, sizeof(cut)));
        canvas_text(c, &font_small, tx, y + 82, detail, fit(&font_small, entries[i].detail, (unsigned)tw, cut, sizeof(cut)));
    }
    if (total && selected < n) {
        int y = MENU_Y + MENU_ROW * (int)n + 70;
        char named[160];
        unsigned k = 0;
        screen_autoboot_line(line, ms, total);
        /* "TITLE parte tra N s": the highlighted system's name for "Linux" */
        for (const char *t = fit(&font_small, entries[selected].title, (unsigned)tw - 180, cut, sizeof(cut)); *t;)
            named[k++] = *t++;
        for (const char *t = line + 5; *t && k < sizeof(named) - 1;)
            named[k++] = *t++;
        named[k] = 0;
        canvas_text(c, &font_small, -1, y, SECONDARY, named);
        bar(c, y + 26, ms, total);
    }
    stop_hint(c, n > 3 ? 870 : 820);
}
