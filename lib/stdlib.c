#include <stdlib.h>
#include <signal.h>
#include <string.h>
#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <inttypes.h>

int errno;

/* Heap blocks: word 0 is the size in words including this header; a free block keeps the next free block
   in word 1. The free list is sorted by address. */
unsigned *__heap_free;

void *malloc(size_t size) {
    unsigned need = size + 1, *prev = NULL, *b = __heap_free;
    if (need < 2)
        need = 2;
    while (b) {
        if (b[0] >= need) {
            unsigned *next = (unsigned *)b[1];
            if (b[0] - need >= 2) {
                unsigned *rest = b + need;
                rest[0] = b[0] - need;
                rest[1] = (unsigned)next;
                next = rest;
                b[0] = need;
            }
            if (prev)
                prev[1] = (unsigned)next;
            else
                __heap_free = next;
            return b + 1;
        }
        prev = b;
        b = (unsigned *)b[1];
    }
    b = __sbrk(need);
    if (!b)
        return NULL;
    b[0] = need;
    return b + 1;
}

void free(void *p) {
    unsigned *b, *prev = NULL, *next = __heap_free;
    if (!p)
        return;
    b = (unsigned *)p - 1;
    while (next && next < b) {
        prev = next;
        next = (unsigned *)next[1];
    }
    if (next && b + b[0] == next) {
        b[0] += next[0];
        b[1] = next[1];
    } else {
        b[1] = (unsigned)next;
    }
    if (prev && prev + prev[0] == b) {
        prev[0] += b[0];
        prev[1] = b[1];
    } else if (prev) {
        prev[1] = (unsigned)b;
    } else {
        __heap_free = b;
    }
}

void *calloc(size_t n, size_t size) {
    size_t total = n * size;
    void *p;
    if (size && total / size != n)
        return NULL;
    p = malloc(total);
    if (p)
        memset(p, 0, total);
    return p;
}

void *realloc(void *p, size_t size) {
    unsigned *b;
    void *q;
    if (!p)
        return malloc(size);
    if (size == 0) {
        free(p);
        return NULL;
    }
    b = (unsigned *)p - 1;
    if (b[0] - 1 >= size)
        return p;
    q = malloc(size);
    if (q) {
        memcpy(q, p, b[0] - 1);
        free(p);
    }
    return q;
}

void (*__atexit_fn[32])(void);
int __atexit_n;

int atexit(void (*f)(void)) {
    if (__atexit_n >= 32)
        return -1;
    __atexit_fn[__atexit_n++] = f;
    return 0;
}

_Noreturn void exit(int status) {
    while (__atexit_n > 0)
        __atexit_fn[--__atexit_n]();
    __exit(status);
}

_Noreturn void _Exit(int status) {
    __exit(status);
}

/* at_quick_exit functions; the table is allocated on first use */
void (**__quick_fn)(void);
int __quick_n;

int at_quick_exit(void (*f)(void)) {
    if (!__quick_fn)
        __quick_fn = malloc(32 * sizeof *__quick_fn);
    if (!__quick_fn || __quick_n >= 32)
        return -1;
    __quick_fn[__quick_n++] = f;
    return 0;
}

_Noreturn void quick_exit(int status) {
    while (__quick_n > 0)
        __quick_fn[--__quick_n]();
    __exit(status);
}

void *aligned_alloc(size_t alignment, size_t size) {
    return malloc(size);
}

/* There is no command processor. */
int system(const char *command) {
    return command ? -1 : 0;
}

/* The only locale is "C": every character is one multibyte character. */
int mblen(const char *s, size_t n) {
    if (!s)
        return 0;
    if (n == 0)
        return -1;
    return *s != 0;
}

int mbtowc(wchar_t *pwc, const char *s, size_t n) {
    if (!s)
        return 0;
    if (n == 0)
        return -1;
    if (pwc)
        *pwc = *s;
    return *s != 0;
}

int wctomb(char *s, wchar_t wc) {
    if (!s)
        return 0;
    *s = wc;
    return 1;
}

size_t mbstowcs(wchar_t *dst, const char *src, size_t n) {
    size_t i;
    for (i = 0; !dst || i < n; i++) {
        if (dst)
            dst[i] = src[i];
        if (!src[i])
            return i;
    }
    return n;
}

size_t wcstombs(char *dst, const wchar_t *src, size_t n) {
    size_t i;
    for (i = 0; !dst || i < n; i++) {
        if (dst)
            dst[i] = src[i];
        if (!src[i])
            return i;
    }
    return n;
}

_Noreturn void abort(void) {
    raise(SIGABRT);
    __exit(134);
}

char *getenv(const char *name) {
    return NULL;
}

int abs(int x) { return x < 0 ? -x : x; }
long labs(long x) { return x < 0 ? -x : x; }
long long llabs(long long x) { return x < 0 ? -x : x; }

div_t div(int a, int b) {
    div_t r;
    r.quot = a / b;
    r.rem = a % b;
    return r;
}

ldiv_t ldiv(long a, long b) {
    ldiv_t r;
    r.quot = a / b;
    r.rem = a % b;
    return r;
}

lldiv_t lldiv(long long a, long long b) {
    lldiv_t r;
    r.quot = a / b;
    r.rem = a % b;
    return r;
}

intmax_t imaxabs(intmax_t x) { return x < 0 ? -x : x; }

imaxdiv_t imaxdiv(intmax_t a, intmax_t b) {
    imaxdiv_t r;
    r.quot = a / b;
    r.rem = a % b;
    return r;
}

intmax_t strtoimax(const char *s, char **end, int base) { return strtoll(s, end, base); }
uintmax_t strtoumax(const char *s, char **end, int base) { return strtoull(s, end, base); }

/* A char and a wchar_t both take one cell, so a wide string reads as a narrow one. */
intmax_t wcstoimax(const wchar_t *s, wchar_t **end, int base) {
    return strtoll((const char *)s, (char **)end, base);
}

uintmax_t wcstoumax(const wchar_t *s, wchar_t **end, int base) {
    return strtoull((const char *)s, (char **)end, base);
}

/* Digits of an integer in base (0: by prefix); *neg gets the sign, *over 1 on overflow of unsigned long long. */
unsigned long long __strtoint(const char *s, char **end, int base, int *neg, int *over) {
    const char *p = s, *start;
    unsigned long long v = 0, limit;
    int d, any = 0;
    *neg = 0;
    *over = 0;
    while (isspace(*p))
        p++;
    if (*p == '-' || *p == '+') {
        *neg = *p == '-';
        p++;
    }
    if ((base == 0 || base == 16) && p[0] == '0' && (p[1] == 'x' || p[1] == 'X') && isxdigit(p[2])) {
        p += 2;
        base = 16;
    } else if (base == 0) {
        base = *p == '0' ? 8 : 10;
    }
    start = p;
    limit = ULLONG_MAX / base;
    while (1) {
        if (isdigit(*p))
            d = *p - '0';
        else if (*p >= 'a' && *p <= 'z')
            d = *p - 'a' + 10;
        else if (*p >= 'A' && *p <= 'Z')
            d = *p - 'A' + 10;
        else
            break;
        if (d >= base)
            break;
        if (v > limit || (v == limit && (unsigned)d > ULLONG_MAX % base))
            *over = 1;
        v = v * base + d;
        any = 1;
        p++;
    }
    if (end)
        *end = (char *)(any ? p : s);
    if (!any)
        return 0;
    if (p == start)
        return 0;
    return v;
}

long long strtoll(const char *s, char **end, int base) {
    int neg, over;
    unsigned long long v = __strtoint(s, end, base, &neg, &over);
    if (over || (!neg && v > LLONG_MAX) || (neg && v > (unsigned long long)LLONG_MAX + 1)) {
        errno = ERANGE;
        return neg ? LLONG_MIN : LLONG_MAX;
    }
    return neg ? -(long long)(v - 1) - 1 : (long long)v;
}

unsigned long long strtoull(const char *s, char **end, int base) {
    int neg, over;
    unsigned long long v = __strtoint(s, end, base, &neg, &over);
    if (over) {
        errno = ERANGE;
        return ULLONG_MAX;
    }
    return neg ? -v : v;
}

long strtol(const char *s, char **end, int base) {
    int neg, over;
    unsigned long long v = __strtoint(s, end, base, &neg, &over);
    if (over || (!neg && v > LONG_MAX) || (neg && v > (unsigned long long)LONG_MAX + 1)) {
        errno = ERANGE;
        return neg ? LONG_MIN : LONG_MAX;
    }
    return neg ? -(long)(v - 1) - 1 : (long)v;
}

unsigned long strtoul(const char *s, char **end, int base) {
    int neg, over;
    unsigned long long v = __strtoint(s, end, base, &neg, &over);
    if (over || v > ULONG_MAX) {
        errno = ERANGE;
        return ULONG_MAX;
    }
    return neg ? -(unsigned long)v : (unsigned long)v;
}

int atoi(const char *s) { return (int)strtol(s, NULL, 10); }
long atol(const char *s) { return strtol(s, NULL, 10); }
long long atoll(const char *s) { return strtoll(s, NULL, 10); }

/* m * 10^e */
double __scale10(double m, int e) {
    double p = 1;
    if (e < -300) {
        m = __scale10(m, -300);
        e += 300;
    }
    if (e > 0) {
        if (e > 400)
            e = 400;
        while (e-- > 0)
            p = p * 10;
        return m * p;
    }
    if (e < -400)
        e = -400;
    while (e++ < 0)
        p = p * 0.1;
    return m * p;
}

int __match_word(const char *p, const char *w) {
    int n = 0;
    while (w[n]) {
        if (tolower(p[n]) != w[n])
            return 0;
        n++;
    }
    return n;
}

double strtod(const char *s, char **end) {
    const char *p = s;
    unsigned long long m = 0;
    int neg = 0, e = 0, digits = 0, any = 0, n;
    double v;
    while (isspace(*p))
        p++;
    if (*p == '-' || *p == '+') {
        neg = *p == '-';
        p++;
    }
    n = __match_word(p, "infinity");
    if (!n)
        n = __match_word(p, "inf");
    if (n) {
        if (end)
            *end = (char *)(p + n);
        v = 1e308;
        v = v * 10;
        return neg ? -v : v;
    }
    if (p[0] == '0' && (p[1] == 'x' || p[1] == 'X') && (isxdigit(p[2]) || (p[2] == '.' && isxdigit(p[3])))) {
        double h = 0;
        int be = 0;
        p += 2;
        while (isxdigit(*p)) {
            h = h * 16 + (isdigit(*p) ? *p - '0' : tolower(*p) - 'a' + 10);
            p++;
        }
        if (*p == '.') {
            p++;
            while (isxdigit(*p)) {
                h = h * 16 + (isdigit(*p) ? *p - '0' : tolower(*p) - 'a' + 10);
                be -= 4;
                p++;
            }
        }
        if ((*p == 'p' || *p == 'P') && (isdigit(p[1]) || ((p[1] == '-' || p[1] == '+') && isdigit(p[2])))) {
            int en = 0, es = 1;
            p++;
            if (*p == '-' || *p == '+')
                es = *p++ == '-' ? -1 : 1;
            while (isdigit(*p))
                en = en * 10 + *p++ - '0';
            be += es * en;
        }
        while (be > 0 && h != 0) {
            h = h * 2;
            be--;
        }
        while (be < 0 && h != 0) {
            h = h * 0.5;
            be++;
        }
        if (end)
            *end = (char *)p;
        return neg ? -h : h;
    }
    while (isdigit(*p)) {
        if (digits < 19) {
            m = m * 10 + (*p - '0');
            if (m)
                digits++;
        } else {
            e++;
        }
        any = 1;
        p++;
    }
    if (*p == '.') {
        p++;
        while (isdigit(*p)) {
            if (digits < 19) {
                m = m * 10 + (*p - '0');
                if (m)
                    digits++;
                e--;
            }
            any = 1;
            p++;
        }
    }
    if (!any) {
        if (end)
            *end = (char *)s;
        return 0;
    }
    if ((*p == 'e' || *p == 'E') && (isdigit(p[1]) || ((p[1] == '-' || p[1] == '+') && isdigit(p[2])))) {
        int en = 0, es = 1;
        p++;
        if (*p == '-' || *p == '+')
            es = *p++ == '-' ? -1 : 1;
        while (isdigit(*p)) {
            if (en < 10000)
                en = en * 10 + *p - '0';
            p++;
        }
        e += es * en;
    }
    if (end)
        *end = (char *)p;
    v = __scale10((double)m, e);
    if (v > 1.7976931348623157e308 || (m && v < 2.2250738585072014e-308))
        errno = ERANGE;
    return neg ? -v : v;
}

double atof(const char *s) { return strtod(s, NULL); }
float strtof(const char *s, char **end) { return strtod(s, end); }
long double strtold(const char *s, char **end) { return strtod(s, end); }

/* rand: the additive feedback generator of glibc's random() */
int __rand_r[34];
int __rand_i = -1;

void srand(unsigned int seed) {
    int i;
    long long w;
    __rand_r[0] = seed == 0 ? 1 : (int)seed;
    for (i = 1; i < 31; i++) {
        w = 16807LL * __rand_r[i - 1] % 2147483647;
        if (w < 0)
            w += 2147483647;
        __rand_r[i] = (int)w;
    }
    for (i = 31; i < 34; i++)
        __rand_r[i] = __rand_r[i - 31];
    __rand_i = 0;
    for (i = 0; i < 310; i++)
        rand();
}

int rand(void) {
    unsigned a, b, o;
    int i;
    if (__rand_i < 0)
        srand(1);
    i = __rand_i;
    a = __rand_r[(i + 34 - 31) % 34];
    b = __rand_r[(i + 34 - 3) % 34];
    o = a + b;
    __rand_r[i] = (int)o;
    __rand_i = (i + 1) % 34;
    return (int)(o >> 1);
}

void __swap_words(char *a, char *b, size_t n) {
    char t;
    while (n--) {
        t = *a;
        *a++ = *b;
        *b++ = t;
    }
}

void __sift(char *base, size_t size, int (*cmp)(const void *, const void *), size_t root, size_t n) {
    size_t child;
    while ((child = 2 * root + 1) < n) {
        if (child + 1 < n && cmp(base + child * size, base + (child + 1) * size) < 0)
            child++;
        if (cmp(base + root * size, base + child * size) >= 0)
            return;
        __swap_words(base + root * size, base + child * size, size);
        root = child;
    }
}

void qsort(void *base, size_t n, size_t size, int (*cmp)(const void *, const void *)) {
    char *b = base;
    size_t i;
    if (n < 2)
        return;
    i = n / 2;
    while (i-- > 0)
        __sift(b, size, cmp, i, n);
    for (i = n - 1; i > 0; i--) {
        __swap_words(b, b + i * size, size);
        __sift(b, size, cmp, 0, i);
    }
}

void *bsearch(const void *key, const void *base, size_t n, size_t size, int (*cmp)(const void *, const void *)) {
    const char *b = base;
    size_t lo = 0, hi = n;
    while (lo < hi) {
        size_t mid = lo + (hi - lo) / 2;
        int c = cmp(key, b + mid * size);
        if (c == 0)
            return (void *)(b + mid * size);
        if (c < 0)
            hi = mid;
        else
            lo = mid + 1;
    }
    return NULL;
}
