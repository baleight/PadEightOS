/* SPDX-License-Identifier: GPL-2.0-only */
/* ios/launcher/sectors.c and image.c against a disk in memory that, as the iPad's raw device,
 * takes only whole sectors, of 4 or 8 KiB: every offset and length mix, and what lies around is kept. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../../partition/gpt_plan.h"
unsigned gpt_sector, gpt_sector_shift;
enum { DISK = 6 << 20 };
static unsigned char disk[DISK], want[DISK], buf[DISK], *back;
static const unsigned char *in;
static unsigned long in_n;
static unsigned long ops;
static int sectors_io(unsigned long long off, void *p, unsigned long len, int writing)
{
	assert(!(off % GPT_SECTOR) && len && !(len % GPT_SECTOR) && off + len <= DISK);
	ops++;
	if (writing) memcpy(disk + off, p, len); else memcpy(p, disk + off, len);
	return 0;
}
#include "../sectors.c"
static long image_in(void *p, unsigned long n)
{
	if (n > in_n) n = in_n;
	memcpy(p, in, n); in += n; in_n -= n;
	return (long)n;
}
static int image_out(unsigned long long at, const unsigned char *p, unsigned long n)
{
	return bytes_write(at, p, n) || bytes_read(at, back, n) || memcmp(back, p, n) ? -1 : 0;
}
#include "../image.c"
static void put32(unsigned char *p, unsigned v) { for (int i = 0; i < 4; i++) p[i] = (unsigned char)(v >> 8 * i); }
static void all(void)
{
	static unsigned char img[DISK], piece[IMAGE_PIECE];
	unsigned long long done;
	srand(1);
	for (long i = 0; i < DISK; i++) want[i] = disk[i] = (unsigned char)rand();
	for (int t = 0; t < 20000; t++) {
		unsigned long off = (unsigned long)rand() % (DISK - 70000), n = 1 + (unsigned long)rand() % 70000;
		if (t & 1) { off &= ~4095ul; n = (n + 4095) & ~4095ul; if (off + n > DISK) continue; }
		if (t & 2) {
			for (unsigned long i = 0; i < n; i++) buf[i] = (unsigned char)rand();
			assert(!bytes_write(off, buf, n)); memcpy(want + off, buf, n);
		} else { assert(!bytes_read(off, buf, n)); assert(!memcmp(buf, want + off, n)); }
	}
	assert(!memcmp(disk, want, DISK));
	/* raw images: an odd number of 4 KiB blocks, and one that is no whole block */
	static const unsigned long sizes[] = {28, 4096, 12288, (1 << 20) + 4096, 3 * (1 << 20) + 5000};
	for (unsigned k = 0; k < sizeof(sizes) / sizeof(*sizes); k++) {
		for (unsigned long i = 0; i < sizes[k]; i++) img[i] = (unsigned char)(rand() | 1);
		in = img; in_n = sizes[k];
		assert(!image_write(DISK, piece, &done) && !memcmp(disk, img, sizes[k]));
		unsigned long end = (sizes[k] + 4095) & ~4095ul;
		assert(done == end);
		for (unsigned long i = sizes[k]; i < end; i++) assert(!disk[i]);
		memcpy(want, disk, end); assert(!memcmp(disk, want, DISK));
	}
	/* sparse: 1 raw block, 1 to leave, 1 filled, at 4 KiB steps */
	memset(img, 0, 28); put32(img, 0xed26ff3a); img[4] = 1; img[8] = 28; img[10] = 12; put32(img + 12, 4096); put32(img + 16, 3); put32(img + 20, 3);
	unsigned char *p = img + 28;
	put32(p, 0xcac1); put32(p + 4, 1); put32(p + 8, 12 + 4096); memset(p + 12, 0xaa, 4096); p += 12 + 4096;
	put32(p, 0xcac3); put32(p + 4, 1); put32(p + 8, 12); p += 12;
	put32(p, 0xcac2); put32(p + 4, 1); put32(p + 8, 16); put32(p + 12, 0x55555555); p += 16;
	in = img; in_n = (unsigned long)(p - img);
	assert(!image_write(DISK, piece, &done) && done == 8192);
	memset(want, 0xaa, 4096); memset(want + 8192, 0x55, 4096);
	assert(!memcmp(disk, want, DISK));
}
int main(void)
{
	back = malloc(IMAGE_PIECE);
	for (gpt_sector = 4096; gpt_sector <= 8192; gpt_sector *= 2) all();
	printf("sectors: any bytes through whole sectors of 4 and 8 KiB, raw and sparse images: passed (%lu operations)\n", ops);
	return 0;
}
