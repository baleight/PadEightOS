/* SPDX-License-Identifier: GPL-2.0-only */
#include "flash_check.h"

/* The value of KEY in the "key=value" lines of TEXT, or a null pointer; *n its length. */
static const char *value(const char *text, const char *key, unsigned long *n)
{
    while (*text) {
        unsigned long k = 0, m = 0;
        while (key[k] && text[k] == key[k])
            k++;
        while (text[m] && text[m] != '\n')
            m++;
        if (!key[k] && text[k] == '=') {
            *n = m - k - 1;
            return text + k + 1;
        }
        text += m;
        if (*text == '\n')
            text++;
    }
    return 0;
}

/* Appends s[0..n) to out, keeping a terminating NUL within size. */
static void put(char *out, unsigned long size, unsigned long *at, const char *s, unsigned long n)
{
    for (unsigned long i = 0; i < n && *at + 1 < size; i++)
        out[(*at)++] = s[i];
    if (size)
        out[*at < size ? *at : size - 1] = 0;
}

static unsigned long len(const char *s)
{
    unsigned long n = 0;
    while (s[n])
        n++;
    return n;
}

/* why: "KEY: iOS reports VALUE, WANT"; always -1 */
static int refuse(char *why, unsigned long size, const char *key, const char *got, unsigned long n, const char *want)
{
    unsigned long at = 0;
    put(why, size, &at, key, len(key));
    put(why, size, &at, got ? ": iOS reports " : ": not reported by iOS", got ? 14 : 21);
    if (got)
        put(why, size, &at, got, n);
    put(why, size, &at, ", ", 2);
    put(why, size, &at, want, len(want));
    return -1;
}

/* A decimal number that is the whole value of KEY: 1, with *out set. */
static int number(const char *text, const char *key, unsigned *out)
{
    unsigned long n = 0;
    const char *v = value(text, key, &n);
    unsigned x = 0;
    if (!v || !n || n > 10)
        return 0;
    for (unsigned long i = 0; i < n; i++) {
        unsigned d = (unsigned)(v[i] - '0');
        if (d > 9 || x > 0xffffffffu / 10 || (x == 0xffffffffu / 10 && d > 0xffffffffu % 10))
            return 0;
        x = x * 10 + d;
    }
    *out = x;
    return 1;
}

int flash_check(const char *have, struct flash_found *found, char *why, unsigned long why_size)
{
    static const char *const off[] = {"ppn-device", "toggle-device"}; /* newer flash, of later iPads */
    static const char *const keys[] = {"vendor-type", "#ce-blocks", "#block-pages", "#page-bytes", "#spare-bytes"};
    const struct flash_chip *chip = 0;
    const char *v;
    unsigned long n = 0;
    unsigned x = 0;
    if (why_size)
        why[0] = 0;
    for (unsigned i = 0; i < 2; i++) {
        v = value(have, off[i], &n);
        if (!v || n != 5 || v[0] != 'f')
            return refuse(why, why_size, off[i], v, n, "an iPad 1's is false");
    }
    v = value(have, "device-readid", &n);
    if (number(have, "device-readid", &x))
        for (unsigned i = 0; i < sizeof(FLASH_CHIPS) / sizeof(FLASH_CHIPS[0]); i++)
            if (FLASH_CHIPS[i].id == x)
                chip = &FLASH_CHIPS[i];
    if (!chip)
        return refuse(why, why_size, "device-readid", v, n, "not one of the known chips");
    const unsigned want[] = {chip->vendor, chip->blocks, chip->pages, chip->page, chip->spare};
    for (unsigned i = 0; i < 5; i++)
        if (!number(have, keys[i], &x) || x != want[i]) {
            v = value(have, keys[i], &n);
            return refuse(why, why_size, keys[i], v, n, "not what this chip has");
        }
    if (!number(have, "#ce", &x) || !x || (x != chip->enables[0] && x != chip->enables[1] && x != chip->enables[2])) {
        v = value(have, "#ce", &n);
        return refuse(why, why_size, "#ce", v, n, "not a number of these chips an iPad 1 has");
    }
    found->enables = x;
    /* the page iOS reads and writes at once: the sector of its disk */
    if (!number(have, "logical-page-size", &x) || x != chip->page) {
        v = value(have, "logical-page-size", &n);
        return refuse(why, why_size, "logical-page-size", v, n, "not this chip's page");
    }
    found->sector = x;
    found->chip = chip;
    return 0;
}
