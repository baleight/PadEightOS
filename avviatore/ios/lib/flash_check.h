/* SPDX-License-Identifier: GPL-2.0-only */
/* The flash of this iPad, checked against the known ones before anything touches the disk.
 *
 * iOS describes its flash in the IORegistry entry of class
 * IOFlashStorageDevice. ioreg_text() writes that entry's properties as text,
 * one "key=value" line each: numbers in decimal, booleans as true/false,
 * data as text when printable (up to its first NUL) and as hex otherwise;
 * an array gives "key.count=N" and its dictionaries' properties as
 * "key[i].name=value". flash_check() is pure computation, shared by the iOS
 * programs and the host tests. */
#ifndef FLASH_CHECK_H
#define FLASH_CHECK_H
#include "flash_profile.h"

#define FLASH_TEXT_MAX 8192

struct flash_found {
    const struct flash_chip *chip;
    unsigned enables;                   /* chips of it in this iPad */
    unsigned sector;                    /* of the disk iOS presents: 4096 or 8192 bytes */
};

/* 0 when the flash described in HAVE is one of FLASH_CHIPS, every number as in the table, in a layout an
 * iPad 1 has, with FOUND filled in. Else -1, with why set to what is missing or different. */
int flash_check(const char *have, struct flash_found *found, char *why, unsigned long why_size);
#endif
