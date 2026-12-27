/* SPDX-License-Identifier: GPL-2.0-only */
/* flash_check(): what iOS 5.1.1 reports on the tested iPads passes, as does every chip of the table; any
 * other flash is refused, with the reason. */
#include <stdio.h>
#include <string.h>
#include "../flash_check.h"

/* as a 64 GB iPad reports it, the lines that matter among some that do not */
static const char SAMSUNG_64[] =
    "write-pre-clks=00000000\necc-correctable=30\n#page-sectors=16\ndevice_type=nand\n#page-bytes=8192\n"
    "device-readid=1926618860\n#ce=8\nmetadata-whitening=01000000\n#databus=2\nppn-device=false\n#spare-bytes=436\n"
    "name=disk\nmeta-per-logical-page=12\n#block-pages=128\nbbt-format=8\n#ce-blocks=8304\ntoggle-device=false\n"
    "banks-per-ce=2\nlogical-page-size=8192\nchannels.count=2\nce-bitmap=3855\nvendor-type=1048596\n";
/* and a 16 GB one with Micron's */
static const char MICRON_16[] =
    "ppn-device=false\ntoggle-device=false\ndevice-readid=1174693932\nvendor-type=1179668\n#databus=2\n#ce=4\n"
    "ce-bitmap=1285\n#ce-blocks=4096\n#block-pages=256\n#page-bytes=4096\n#spare-bytes=224\nlogical-page-size=4096\n"
    "meta-per-logical-page=12\nbanks-per-ce=2\necc-correctable=30\nbbt-format=7\n";
static int failures;

static void refused(const char *name, const char *have, const char *why_part)
{
    char why[256];
    struct flash_found f = {0};
    int r = flash_check(have, &f, why, sizeof(why));
    if (r != -1 || !strstr(why, why_part) || f.chip) {
        printf("FAIL %s: result %d, why \"%s\"\n", name, r, why);
        failures++;
    }
}

static void known(const char *have, const char *name, unsigned enables, unsigned sector, unsigned tested)
{
    char why[256];
    struct flash_found f = {0};
    int r = flash_check(have, &f, why, sizeof(why));
    if (r || strcmp(f.chip->name, name) || f.enables != enables || f.sector != sector || f.chip->tested != tested) {
        printf("FAIL %s: result %d, why \"%s\"\n", name, r, why);
        failures++;
    }
}

/* SAMSUNG_64 with one line replaced (or removed when to is NULL) */
static const char *variant(const char *from, const char *to)
{
    static char out[FLASH_TEXT_MAX];
    const char *at = strstr(SAMSUNG_64, from);
    snprintf(out, sizeof(out), "%.*s%s%s", (int)(at - SAMSUNG_64), SAMSUNG_64, to ? to : "", at + strlen(from));
    return out;
}

int main(void)
{
    char have[FLASH_TEXT_MAX], small[12];
    struct flash_found f;
    known(SAMSUNG_64, "Samsung, 8 GB", 8, 8192, 2);
    known(MICRON_16, "Micron, 4 GB", 4, 4096, 1);
    for (unsigned i = 0; i < sizeof(FLASH_CHIPS) / sizeof(FLASH_CHIPS[0]); i++)
        for (unsigned k = 0; k < 3 && FLASH_CHIPS[i].enables[k]; k++) {
            const struct flash_chip *c = &FLASH_CHIPS[i];
            snprintf(have, sizeof(have), "ppn-device=false\ntoggle-device=false\ndevice-readid=%u\nvendor-type=%u\n#ce=%u\n#ce-blocks=%u\n"
                     "#block-pages=%u\n#page-bytes=%u\n#spare-bytes=%u\nlogical-page-size=%u\n", c->id, c->vendor, c->enables[k], c->blocks,
                     c->pages, c->page, c->spare, c->page);
            known(have, c->name, c->enables[k], c->page, c->tested);
        }

    refused("another chip", variant("device-readid=1926618860\n", "device-readid=3634960556\n"), "device-readid: iOS reports 3634960556, not one of");
    refused("a number too long", variant("device-readid=1926618860\n", "device-readid=19266188600\n"), "device-readid");
    refused("no chip", variant("device-readid=1926618860\n", NULL), "device-readid: not reported by iOS");
    refused("fewer blocks", variant("#ce-blocks=8304\n", "#ce-blocks=8192\n"), "#ce-blocks: iOS reports 8192");
    refused("another layout", variant("#ce=8\n", "#ce=4\n"), "#ce: iOS reports 4");
    refused("a value that only starts the same", variant("#ce=8\n", "#ce=80\n"), "#ce: iOS reports 80");
    refused("an empty value", variant("#ce=8\n", "#ce=\n"), "#ce");
    refused("a missing property", variant("#spare-bytes=436\n", NULL), "#spare-bytes: not reported by iOS");
    refused("another vendor", variant("vendor-type=1048596\n", "vendor-type=1048597\n"), "vendor-type");
    refused("sectors of two pages", variant("logical-page-size=8192\n", "logical-page-size=16384\n"), "logical-page-size: iOS reports 16384");
    refused("a PPN device", variant("ppn-device=false\n", "ppn-device=true\n"), "ppn-device: iOS reports true");
    refused("nothing reported", "", "not reported by iOS");
    if (!flash_check("", &f, small, sizeof(small)) || strlen(small) != sizeof(small) - 1) /* a short buffer */
        failures++;

    if (failures)
        return 1;
    printf("flash_check: every known chip passes, with its sector; other chips, geometry, layouts and missing properties are refused\n");
    return 0;
}
