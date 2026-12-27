/* SPDX-License-Identifier: GPL-2.0-only */
/* The flash chips iPad1,1 was made with, as iOS 5.1.1 describes them in its IOFlashStorageDevice entry
 * (ios/lib/flash_check.h). The table is that of Apple's own driver for this board, as openiBoot copied it
 * (plat-a4/h2fmi.c). The installer and the launcher only use the disk iOS presents, so all they need from
 * the flash is that it is one of these and the size of its page, which is the sector of that disk: 4096
 * bytes on some, 8192 on others. On anything else they stop before they touch a disk.
 *
 * id: the four bytes of READ ID, the first one lowest. enables: how many chips (chip enables) an iPad may
 * have of it. tested: 1, an iPad with this flash was installed and starts Linux; 2, Linux also saves its
 * documents there (sorgenti/nand/memoria.c, provato()); the installer says when it is the first of its kind. */
#ifndef FLASH_PROFILE_H
#define FLASH_PROFILE_H

struct flash_chip {
    const char *name;
    unsigned id, vendor, blocks, pages, page, spare, enables[3], tested;
};

static const struct flash_chip FLASH_CHIPS[] = {
    /* name              id          vendor    blocks pages page  spare  enables    tested */
    {"Samsung, 4 GB",   0x7294d7ec, 0x100014, 4152,  128,  8192, 436, {2, 4, 8}, 0},
    {"Samsung, 8 GB",   0x72d5deec, 0x100014, 8304,  128,  8192, 436, {8, 0, 0}, 2},
    {"Hynix, 2 GB",     0xb614d5ad, 0x100014, 4096,  128,  4096, 128, {4, 8, 0}, 0},
    {"Hynix, 4 GB",     0x2594d7ad, 0x100014, 8192,  128,  4096, 224, {4, 0, 0}, 0},
    {"Toshiba, 4 GB",   0x3294e798, 0x150011, 4100,  128,  8192, 448, {4, 8, 0}, 0},
    {"Toshiba, 4 GB",   0x3294d798, 0x150011, 4148,  128,  8192, 376, {4, 8, 0}, 0},
    {"Toshiba, 8 GB",   0x3295de98, 0x150011, 8296,  128,  8192, 376, {8, 0, 0}, 0},
    {"Toshiba, 8 GB",   0x3295ee98, 0x150011, 8200,  128,  8192, 448, {8, 0, 0}, 0},
    {"Micron, 4 GB",    0x4604682c, 0x120014, 4096,  256,  4096, 224, {4, 8, 0}, 1},
};
#endif
