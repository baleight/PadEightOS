/* Superficie libnsfb "ipad": disegna in un file condiviso (NSIPAD_SHM), che
 * ipadui copia sullo schermo. Le zone cambiate vanno sul descrittore 3 come
 * righe "D x y w h"; i comandi li legge direttamente gui.c. Licenza MIT. */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/mman.h>

#include "libnsfb.h"
#include "libnsfb_plot.h"
#include "libnsfb_event.h"
#include "nsfb.h"
#include "surface.h"
#include "plot.h"

#define AREA (768 * 932)                /* come PG_AREA in ipadui: 1024x676 o 768x932 */
static size_t mapped;

static int ipad_defaults(nsfb_t *nsfb)
{
    nsfb->width = 1024;
    nsfb->height = 676;
    nsfb->format = NSFB_FMT_XRGB8888;
    select_plotters(nsfb);
    return 0;
}
static int ipad_initialise(nsfb_t *nsfb)
{
    const char *path = getenv("NSIPAD_SHM");
    int fd;
    void *p;
    if (nsfb->bpp != 32 || path == NULL)
        return -1;
    mapped = AREA * 4;
    if (nsfb->width * nsfb->height > AREA)
        return -1;
    fd = open(path, O_RDWR | O_CREAT | O_CLOEXEC, 0600);
    if (fd < 0)
        return -1;
    if (ftruncate(fd, mapped) != 0) {
        close(fd);
        return -1;
    }
    p = mmap(NULL, mapped, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    if (p == MAP_FAILED)
        return -1;
    nsfb->ptr = p;
    nsfb->linelen = nsfb->width * 4;
    return 0;
}
static int ipad_geometry(nsfb_t *nsfb, int width, int height, enum nsfb_format_e format)
{
    if (nsfb->ptr != NULL) {            /* gia' avviata: cambia solo la forma, il file resta quello */
        if (width < 300 || height < 200 || width * height > AREA)
            return -1;
        nsfb->width = width;
        nsfb->height = height;
        nsfb->linelen = width * 4;
        memset(nsfb->ptr, 255, mapped);
        return 0;
    }
    if (width > 0)
        nsfb->width = width;
    if (height > 0)
        nsfb->height = height;
    if (format != NSFB_FMT_ANY)
        nsfb->format = format;
    select_plotters(nsfb);
    nsfb->linelen = (nsfb->width * nsfb->bpp) / 8;
    return 0;
}
static int ipad_finalise(nsfb_t *nsfb)
{
    if (nsfb->ptr != NULL)
        munmap(nsfb->ptr, mapped);
    nsfb->ptr = NULL;
    return 0;
}
static bool ipad_input(nsfb_t *nsfb, nsfb_event_t *event, int timeout)
{
    (void)nsfb; (void)event; (void)timeout;
    return false;
}
static int ipad_update(nsfb_t *nsfb, nsfb_bbox_t *b)
{
    static bool lost;                   /* tubo pieno: poi si ridisegna tutto */
    char s[64];
    int n;
    if (lost)
        n = snprintf(s, sizeof s, "D 0 0 %d %d\n", nsfb->width, nsfb->height);
    else
        n = snprintf(s, sizeof s, "D %d %d %d %d\n", b->x0, b->y0, b->x1 - b->x0, b->y1 - b->y0);
    lost = write(3, s, n) != n;
    return 0;
}
const nsfb_surface_rtns_t ipad_rtns = {
    .defaults = ipad_defaults,
    .initialise = ipad_initialise,
    .finalise = ipad_finalise,
    .input = ipad_input,
    .geometry = ipad_geometry,
    .update = ipad_update,
};
NSFB_SURFACE_DEF(ipad, NSFB_SURFACE_ABLE, &ipad_rtns)
