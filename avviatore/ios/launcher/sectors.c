/* SPDX-License-Identifier: GPL-2.0-only */
/* Any bytes of a raw device, which itself takes only whole sectors: 4 KiB on some
 * iPads, 8 KiB on others (gpt_plan.h); ext4's and the sparse format's blocks are 4 KiB. Included by the helper, and by its
 * host test, after they define
 *
 *   int sectors_io(unsigned long long off, void *buf, unsigned long len, int writing)
 *                                               whole sectors at a sector's start: 0
 */
static unsigned char sector_edge[GPT_SECTOR_MAX];

static int bytes_read(unsigned long long off, void *buf, unsigned long len)
{
	unsigned char *out = buf;
	while (len) {
		unsigned long skip = (unsigned long)off & (GPT_SECTOR - 1), n;
		if (!skip && len >= GPT_SECTOR) {
			n = len & ~(unsigned long)(GPT_SECTOR - 1);
			if (sectors_io(off, out, n, 0))
				return -1;
		} else {
			n = GPT_SECTOR - skip < len ? GPT_SECTOR - skip : len;
			if (sectors_io(off - skip, sector_edge, GPT_SECTOR, 0))
				return -1;
			for (unsigned long i = 0; i < n; i++)
				out[i] = sector_edge[skip + i];
		}
		off += n;
		out += n;
		len -= n;
	}
	return 0;
}

/* a sector written in part keeps the rest of what it held */
static int bytes_write(unsigned long long off, const unsigned char *in, unsigned long len)
{
	while (len) {
		unsigned long skip = (unsigned long)off & (GPT_SECTOR - 1), n;
		if (!skip && len >= GPT_SECTOR) {
			n = len & ~(unsigned long)(GPT_SECTOR - 1);
			if (sectors_io(off, (void *)in, n, 1))
				return -1;
		} else {
			n = GPT_SECTOR - skip < len ? GPT_SECTOR - skip : len;
			if (sectors_io(off - skip, sector_edge, GPT_SECTOR, 0))
				return -1;
			for (unsigned long i = 0; i < n; i++)
				sector_edge[skip + i] = in[i];
			if (sectors_io(off - skip, sector_edge, GPT_SECTOR, 1))
				return -1;
		}
		off += n;
		in += n;
		len -= n;
	}
	return 0;
}
