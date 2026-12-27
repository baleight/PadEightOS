// carica.h - carica nel programma che gira un modulo ELF, cioe' una libreria fatta con -fPIC -shared. I programmi dell'iPad sono
// statici e non hanno dlopen: qui c'e' solo quello che serve. Lo usano ipadui (mod.h) e nsfb (../browser/ipad_run.h).
#include <elf.h>
#if defined(__x86_64__)
#define EM_(t) Elf64_##t
#define EM_CLASS 2
#define EM_MACH 62
#define EM_SYM(i) ((i) >> 32)
#define EM_TYPE(i) ((i) & 0xffffffff)
enum { EM_ABS = 1, EM_GLOB = 6, EM_JUMP = 7, EM_REL = 8 };
#define EM_RELA 1                               // la parte da sommare sta nella tabella, non nel posto da correggere
#else
#define EM_(t) Elf32_##t
#define EM_CLASS 1
#define EM_SYM(i) ((i) >> 8)
#define EM_TYPE(i) ((i) & 255)
#define EM_RELA 0
#ifdef __arm__
#define EM_MACH 40
enum { EM_ABS = 2, EM_GLOB = 21, EM_JUMP = 22, EM_REL = 23 };
#else
#define EM_MACH 3
enum { EM_ABS = 1, EM_GLOB = 6, EM_JUMP = 7, EM_REL = 8 };
#endif
#endif
#if EM_RELA
#define EM_R EM_(Rela)
#else
#define EM_R EM_(Rel)
#endif
#define EM_PAGE 4096ul
struct elfmod { unsigned char *b; unsigned long len; const char *str; const EM_(Sym) *sym; int nsym; const EM_R *rel[2]; int nrel[2]; };
static char em_err[120];

static void em_free(struct elfmod *m) { if (m->b) munmap(m->b, m->len); memset(m, 0, sizeof *m); }
static int em_bad(struct elfmod *m, int fd, const char *why) { strncpy(em_err, why, sizeof em_err - 1); if (fd >= 0) close(fd); em_free(m); return -1; }
static int em_load(struct elfmod *m, const char *path)          // 0 = in memoria, da collegare con em_link; -1: il perche' e' in em_err
{
    static union { unsigned char c[4096]; EM_(Ehdr) e; } h; const EM_(Ehdr) *e = &h.e; const EM_(Phdr) *p; const EM_(Dyn) *d = 0; const unsigned *hash = 0;
    unsigned long end = 0, k; int fd = open(path, O_RDONLY | O_CLOEXEC), n, i; void *a;
    memset(m, 0, sizeof *m);
    if (fd < 0) return em_bad(m, fd, "manca il file");
    n = read(fd, h.c, sizeof h.c);
    if (n < (int)sizeof *e || memcmp(e->e_ident, "\177ELF", 4) || e->e_ident[4] != EM_CLASS || e->e_type != 3 || e->e_machine != EM_MACH
        || e->e_phentsize != sizeof *p || !e->e_phnum || e->e_phoff + e->e_phnum * sizeof *p > (unsigned long)n) return em_bad(m, fd, "non è un modulo per questo iPad");
    p = (const EM_(Phdr) *)(h.c + e->e_phoff);
    for (i = 0; i < e->e_phnum; i++) if (p[i].p_type == PT_LOAD) {
        if (p[i].p_vaddr > 64ul << 20 || p[i].p_memsz > 64ul << 20 || p[i].p_filesz > p[i].p_memsz || (p[i].p_vaddr ^ p[i].p_offset) & (EM_PAGE - 1)) return em_bad(m, fd, "modulo rovinato");
        if (p[i].p_vaddr + p[i].p_memsz > end) end = p[i].p_vaddr + p[i].p_memsz;
    }
    end = (end + EM_PAGE - 1) & -EM_PAGE;
    if (!end || (a = mmap(0, end, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0)) == MAP_FAILED) return em_bad(m, fd, "memoria finita");
    m->b = a; m->len = end;
    for (i = 0; i < e->e_phnum; i++) {
        unsigned long v = p[i].p_vaddr & -EM_PAGE, o = p[i].p_vaddr - v, f = p[i].p_filesz ? o + p[i].p_filesz : 0, t = o + p[i].p_memsz;
        int pr = (p[i].p_flags & 4 ? PROT_READ : 0) | (p[i].p_flags & 2 ? PROT_WRITE : 0) | (p[i].p_flags & 1 ? PROT_EXEC : 0);
        if (p[i].p_type == PT_DYNAMIC) d = (const EM_(Dyn) *)(m->b + p[i].p_vaddr);
        if (p[i].p_type != PT_LOAD) continue;
        if (f && mmap(m->b + v, f, pr, MAP_PRIVATE | MAP_FIXED, fd, p[i].p_offset - o) == MAP_FAILED) return em_bad(m, fd, "memoria finita");
        k = (f + EM_PAGE - 1) & -EM_PAGE;       // dopo i dati del file, zeri
        if (t > f && f && k > f && (pr & PROT_WRITE)) memset(m->b + v + f, 0, k - f);
        if (t > k && mmap(m->b + v + k, t - k, pr, MAP_PRIVATE | MAP_FIXED | MAP_ANONYMOUS, -1, 0) == MAP_FAILED) return em_bad(m, fd, "memoria finita");
    }
    close(fd);
    for (; d && d->d_tag != DT_NULL; d++) {
        unsigned char *q = m->b + d->d_un.d_ptr; unsigned long v = d->d_un.d_val;
        if (d->d_tag == DT_STRTAB) m->str = (const char *)q; else if (d->d_tag == DT_SYMTAB) m->sym = (const EM_(Sym) *)q; else if (d->d_tag == DT_HASH) hash = (const unsigned *)q;
        else if (d->d_tag == DT_REL || d->d_tag == DT_RELA) m->rel[0] = (const EM_R *)q; else if (d->d_tag == DT_JMPREL) m->rel[1] = (const EM_R *)q;
        else if (d->d_tag == DT_RELSZ || d->d_tag == DT_RELASZ) m->nrel[0] = v / sizeof(EM_R); else if (d->d_tag == DT_PLTRELSZ) m->nrel[1] = v / sizeof(EM_R);
    }
    if (!m->str || !m->sym || !hash) return em_bad(m, -1, "modulo rovinato");
    m->nsym = hash[1];
    return 0;
}
static void *em_sym(const struct elfmod *m, const char *name)   // una cosa che il modulo mette a disposizione
{
    int i;
    for (i = 1; i < m->nsym; i++) if (m->sym[i].st_shndx && !strcmp(m->str + m->sym[i].st_name, name)) return m->b + m->sym[i].st_value;
    return 0;
}
// Mette gli indirizzi: quelli del modulo, e con find quelli che chiede a chi lo carica. again: era gia' collegato, si rifanno solo i secondi.
static int em_link(struct elfmod *m, void *(*find)(const char *name), int again)
{
    int k, i;
    for (k = 0; k < 2; k++) for (i = 0; i < m->nrel[k]; i++) {
        const EM_R *r = m->rel[k] + i; int t = EM_TYPE(r->r_info), s = EM_SYM(r->r_info), un = s && !m->sym[s].st_shndx; unsigned long *p = (unsigned long *)(m->b + r->r_offset), v = 0;
        if (again && (!un || t == EM_ABS)) continue;
        if (s && !(v = un ? (unsigned long)find(m->str + m->sym[s].st_name) : (unsigned long)(m->b + m->sym[s].st_value))) { snprintf(em_err, sizeof em_err, "vuole un sistema più nuovo (%s)", m->str + m->sym[s].st_name); return -1; }
#if EM_RELA
        if (t == EM_REL) *p = (unsigned long)m->b + r->r_addend; else if (t == EM_ABS) *p = v + r->r_addend; else if (t == EM_GLOB || t == EM_JUMP) *p = v;
#else
        if (t == EM_REL) *p += (unsigned long)m->b; else if (t == EM_ABS) *p += v; else if (t == EM_GLOB || t == EM_JUMP) *p = v;
#endif
        else if (t) { snprintf(em_err, sizeof em_err, "correzione %d sconosciuta", t); return -1; }
    }
    return 0;
}
