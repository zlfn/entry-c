#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <errno.h>

FILE __stdin = {0, 0}, __stdout = {1, 0}, __stderr = {2, 0};

/* Output of the formatting functions: the console, or a string when __out_str is 1. */
int __out_str;
char *__out_buf;
size_t __out_cap, __out_len;

void __out(int c) {
    if (__out_str) {
        if (__out_len + 1 < __out_cap)
            __out_buf[__out_len] = c;
        __out_len++;
    } else {
        __sys_putc(c);
    }
}

int putchar(int c) {
    __sys_putc(c);
    return c & 255;
}

int puts(const char *s) {
    while (*s)
        __sys_putc(*s++);
    __sys_putc('\n');
    return 0;
}

int __pad(int c, int n) {
    int k = 0;
    while (k < n) {
        __out(c);
        k++;
    }
    return k;
}

/* Digits of |v| into buf, last digit first; returns their count. */
int __sdigits(int v, char *buf) {
    int n = 0;
    if (v < 0) {
        do {
            buf[n++] = '0' - v % 10;
            v = v / 10;
        } while (v != 0);
    } else {
        do {
            buf[n++] = '0' + v % 10;
            v = v / 10;
        } while (v != 0);
    }
    return n;
}

/* Digits of v in base 8, 10 or 16, last digit first; returns their count. */
int __udigits(unsigned int v, unsigned int base, char *buf, int upper) {
    const char *digits = upper ? "0123456789ABCDEF" : "0123456789abcdef";
    int n = 0;
    do {
        buf[n++] = digits[v % base];
        v = v / base;
    } while (v != 0);
    return n;
}

/* Digits of v in base 8, 10 or 16, last digit first; returns their count. */
int __wdigits(unsigned long long v, unsigned int base, char *buf, int upper) {
    const char *digits = upper ? "0123456789ABCDEF" : "0123456789abcdef";
    unsigned *w = (unsigned *)&v;
    unsigned limb[4], c, cur;
    int n = 0, i;
    limb[0] = w[0] & 65535;
    limb[1] = w[0] >> 16;
    limb[2] = w[1] & 65535;
    limb[3] = w[1] >> 16;
    do {
        c = 0;
        for (i = 3; i >= 0; i--) {
            cur = c << 16 | limb[i];
            limb[i] = cur / base;
            c = cur % base;
        }
        buf[n++] = digits[c];
    } while (limb[0] || limb[1] || limb[2] || limb[3]);
    return n;
}

/* Significant decimal digits of the value being printed; __dg[0] is the digit at 10^e. */
char __dg[17];

double __pow10(int p) {
    double r = 1;
    while (p > 0) {
        r *= 10;
        p--;
    }
    while (p < 0) {
        r *= 0.1;
        p++;
    }
    return r;
}

/* 17 significant digits of x >= 0 into __dg; returns e. */
int __digits(double x) {
    int e = 0, i;
    double p = 1, lo;
    unsigned a, b;
    for (i = 0; i < 17; i++)
        __dg[i] = 0;
    if (x == 0)
        return 0;
    if (x < 1e-290) {
        x *= 1e100;
        e = -100;
    }
    while (x >= p * 10) {
        p *= 10;
        e++;
    }
    while (x < p) {
        p *= 0.1;
        e--;
    }
    p *= 1e-8;
    a = (unsigned)(x / p);
    lo = x - a * p;
    if (lo < 0) {
        a--;
        lo += p;
    }
    b = (unsigned)(lo / (p * 1e-8) + 0.5);
    if (b > 99999999)
        b = 99999999;
    for (i = 16; i >= 9; i--) {
        __dg[i] = b % 10;
        b /= 10;
    }
    for (i = 8; i >= 0; i--) {
        __dg[i] = a % 10;
        a /= 10;
    }
    return e;
}

/* Rounds the base b digits in __dg to k significant digits (ties to even); returns 1 if a new leading
   digit appeared. */
int __dround(int k, int b) {
    int i, up = 0, h = b / 2;
    if (k >= 17)
        return 0;
    if (k >= 0) {
        up = __dg[k] > h || (__dg[k] == h && k > 0 && __dg[k - 1] % 2);
        for (i = k + 1; i < 17; i++)
            if (__dg[k] == h && __dg[i])
                up = 1;
    }
    for (i = k < 0 ? 0 : k; i < 17; i++)
        __dg[i] = 0;
    if (up) {
        for (i = k - 1; i >= 0 && __dg[i] == b - 1; i--)
            __dg[i] = 0;
        if (i < 0) {
            __dg[0] = 1;
            return 1;
        }
        __dg[i]++;
    }
    return 0;
}

/* Hexadecimal digits of x >= 0 into __dg: the leading digit (1, or 0 for zero and subnormals), then 13
   fraction digits; returns the binary exponent. */
int __hexdigits(double x) {
    int e = -1022, i;
    unsigned hi, lo;
    double f;
    for (i = 0; i < 17; i++)
        __dg[i] = 0;
    if (x == 0)
        return 0;
    if (x < 2.2250738585072014e-308) {
        /* a multiple of 2^-1074: scale by 2^1074 with exact powers of two and round */
        for (i = 0; i < 20; i++)
            x *= 4503599627370496.0;
        f = x * 17179869184.0 + 0.5;
    } else {
        e = 0;
        while (x >= 2) {
            x *= 0.5;
            e++;
        }
        while (x < 1) {
            x *= 2;
            e--;
        }
        __dg[0] = 1;
        /* the 52 fraction bits as an integer */
        f = x * 4503599627370496.0 - 4503599627370496.0;
    }
    hi = (unsigned)(f / 268435456);
    lo = (unsigned)(f - hi * 268435456.0);
    for (i = 13; i >= 7; i--) {
        __dg[i] = lo % 16;
        lo /= 16;
    }
    for (i = 6; i >= 1; i--) {
        __dg[i] = hi % 16;
        hi /= 16;
    }
    return e;
}

/* Digit i of __dg as a character, in base 16 when it is above 9. */
int __fdig(int i, int upper) {
    int d = i >= 0 && i < 17 ? __dg[i] : 0;
    return d < 10 ? '0' + d : (upper ? 'A' : 'a') + d - 10;
}

/* Prints the digits in the style 'f', 'e' or 'a' with p fraction digits. */
void __femit(int style, int e, int p, int dot, int upper) {
    char buf[8];
    int i, n;
    if (style == 'f') {
        for (i = e > 0 ? e : 0; i >= -p; i--) {
            __out(__fdig(e - i, upper));
            if (i == 0 && dot)
                __out('.');
        }
        return;
    }
    for (i = 0; i <= p; i++) {
        __out(__fdig(i, upper));
        if (i == 0 && dot)
            __out('.');
    }
    __out((style == 'a' ? 'p' : 'e') - (upper ? 32 : 0));
    __out(e < 0 ? '-' : '+');
    n = __sdigits(e, buf);
    if (style == 'e' && n < 2)
        __out('0');
    while (n > 0)
        __out(buf[--n]);
}

int __vformat(const char *format, va_list ap) {
    int count = 0;
    char buf[24];
    while (*format) {
        int c = *format++;
        int left = 0, zero = 0, plus = 0, space = 0, alt = 0;
        int width = 0, prec = -1;
        int v = 0, n = 0, zeros, len, plen, wide = 0;
        unsigned int uv;
        const char *prefix = "";
        if (c != '%') {
            __out(c);
            count++;
            continue;
        }
        while (1) {
            c = *format;
            if (c == '-')
                left = 1;
            else if (c == '0')
                zero = 1;
            else if (c == '+')
                plus = 1;
            else if (c == ' ')
                space = 1;
            else if (c == '#')
                alt = 1;
            else
                break;
            format++;
        }
        if (*format == '*') {
            width = va_arg(ap, int);
            format++;
            if (width < 0) {
                left = 1;
                width = -width;
            }
        } else {
            while (*format >= '0' && *format <= '9')
                width = width * 10 + *format++ - '0';
        }
        if (*format == '.') {
            format++;
            prec = 0;
            if (*format == '*') {
                prec = va_arg(ap, int);
                format++;
                if (prec < 0)
                    prec = -1;
            } else {
                while (*format >= '0' && *format <= '9')
                    prec = prec * 10 + *format++ - '0';
            }
        }
        while (*format == 'h' || *format == 'l' || *format == 'L' || *format == 'j' || *format == 'z'
               || *format == 't') {
            if (*format == 'j' || (*format == 'l' && format[1] == 'l'))
                wide = 1;
            format++;
        }
        c = *format;
        if (c == 0)
            break;
        format++;
        if (c == '%') {
            __out('%');
            count++;
            continue;
        }
        if (c == 'c') {
            if (!left)
                count += __pad(' ', width - 1);
            __out(va_arg(ap, int));
            count++;
            if (left)
                count += __pad(' ', width - 1);
            continue;
        }
        if (c == 's') {
            const char *s = va_arg(ap, char *);
            if (!s)
                s = "(null)";
            len = 0;
            while ((prec < 0 || len < prec) && s[len])
                len++;
            if (!left)
                count += __pad(' ', width - len);
            for (n = 0; n < len; n++)
                __out(s[n]);
            count += len;
            if (left)
                count += __pad(' ', width - len);
            continue;
        }
        if (c == 'f' || c == 'F' || c == 'e' || c == 'E' || c == 'g' || c == 'G' || c == 'a' || c == 'A') {
            double x = va_arg(ap, double);
            int upper = c < 'a', style = c | 32, e, dot, finite = 1;
            if (x < 0) {
                prefix = "-";
                x = -x;
            } else if (plus)
                prefix = "+";
            else if (space)
                prefix = " ";
            if (prec < 0 && style != 'a')
                prec = 6;
            if (x > 1.7976931348623157e308) {
                finite = 0;
                n = 3;
            } else if (style == 'a') {
                e = __hexdigits(x);
                if (prec < 0)
                    for (prec = 13; prec > 0 && __dg[prec] == 0; prec--)
                        ;
                else
                    __dround(prec + 1, 16);
                dot = prec > 0 || alt;
                v = __sdigits(e, buf);
                n = 3 + dot + prec + v;
            } else {
                e = __digits(x);
                if (style == 'g') {
                    if (prec == 0)
                        prec = 1;
                    e += __dround(prec, 10);
                    if (e < -4 || e >= prec) {
                        style = 'e';
                        prec--;
                    } else {
                        style = 'f';
                        prec = prec - 1 - e;
                    }
                    if (!alt) {
                        for (v = 16; v >= 0 && __dg[v] == 0; v--)
                            ;
                        if (style == 'f')
                            v -= e;
                        if (prec > v)
                            prec = v > 0 ? v : 0;
                    }
                } else {
                    e += __dround(style == 'f' ? e + 1 + prec : prec + 1, 10);
                }
                dot = prec > 0 || alt;
                if (style == 'f')
                    n = (e > 0 ? e + 1 : 1) + dot + prec;
                else
                    n = 5 + dot + prec + (e >= 100 || e <= -100);
            }
            plen = 0;
            while (prefix[plen])
                plen++;
            if (style == 'a' && finite)
                plen += 2;
            len = plen + n;
            if (!left && !(zero && finite))
                count += __pad(' ', width - len);
            while (*prefix)
                __out(*prefix++);
            if (style == 'a' && finite) {
                __out('0');
                __out(upper ? 'X' : 'x');
            }
            if (zero && !left && finite)
                count += __pad('0', width - len);
            if (finite)
                __femit(style, e, prec, dot, upper);
            else {
                __out(upper ? 'I' : 'i');
                __out(upper ? 'N' : 'n');
                __out(upper ? 'F' : 'f');
            }
            count += len;
            if (left)
                count += __pad(' ', width - len);
            continue;
        }
        if (c == 'n') {
            if (wide)
                *va_arg(ap, long long *) = count;
            else
                *va_arg(ap, int *) = count;
            continue;
        }
        if (c == 'd' || c == 'i') {
            int neg;
            if (wide) {
                long long w = va_arg(ap, long long);
                unsigned long long m = w;
                neg = w < 0;
                if (neg)
                    m = -m;
                v = w != 0;
                n = __wdigits(m, 10, buf, 0);
            } else {
                v = (int)va_arg(ap, unsigned int);
                n = __sdigits(v, buf);
                neg = v < 0;
            }
            if (neg)
                prefix = "-";
            else if (plus)
                prefix = "+";
            else if (space)
                prefix = " ";
        } else if (c == 'u' || c == 'o' || c == 'x' || c == 'X' || c == 'p') {
            unsigned int base = c == 'o' ? 8 : (c == 'u' ? 10 : 16);
            if (wide && c != 'p') {
                unsigned long long w = va_arg(ap, unsigned long long);
                v = w != 0;
                n = __wdigits(w, base, buf, c == 'X');
            } else {
                uv = (unsigned int)va_arg(ap, int);
                v = uv != 0;
                n = __udigits(uv, base, buf, c == 'X');
            }
            if (c == 'p')
                prefix = "0x";
            else if (alt && v != 0 && c == 'x')
                prefix = "0x";
            else if (alt && v != 0 && c == 'X')
                prefix = "0X";
            else if (alt && v != 0 && c == 'o' && prec <= n)
                prefix = "0";
            else if (alt && c == 'o' && prec == 0)
                prec = 1;
        } else {
            __out('%');
            __out(c);
            count += 2;
            continue;
        }
        if (prec == 0 && v == 0)
            n = 0;
        zeros = prec > n ? prec - n : 0;
        plen = 0;
        while (prefix[plen])
            plen++;
        len = plen + zeros + n;
        if (zero && !left && prec < 0 && width > len) {
            zeros += width - len;
            len = width;
        }
        if (!left)
            count += __pad(' ', width - len);
        while (*prefix)
            __out(*prefix++);
        __pad('0', zeros);
        while (n > 0)
            __out(buf[--n]);
        count += len;
        if (left)
            count += __pad(' ', width - len);
    }
    return count;
}

int printf(const char *format, ...) {
    va_list ap;
    int n;
    va_start(ap, format);
    n = __vformat(format, ap);
    va_end(ap);
    return n;
}

int vprintf(const char *format, va_list ap) {
    return __vformat(format, ap);
}

int vfprintf(FILE *stream, const char *format, va_list ap) {
    return __vformat(format, ap);
}

int fprintf(FILE *stream, const char *format, ...) {
    va_list ap;
    int n;
    va_start(ap, format);
    n = __vformat(format, ap);
    va_end(ap);
    return n;
}

int vsnprintf(char *s, size_t n, const char *format, va_list ap) {
    int r;
    __out_str = 1;
    __out_buf = s;
    __out_cap = n;
    __out_len = 0;
    r = __vformat(format, ap);
    if (n > 0)
        s[__out_len < n ? __out_len : n - 1] = 0;
    __out_str = 0;
    return r;
}

int snprintf(char *s, size_t n, const char *format, ...) {
    va_list ap;
    int r;
    va_start(ap, format);
    r = vsnprintf(s, n, format, ap);
    va_end(ap);
    return r;
}

int vsprintf(char *s, const char *format, va_list ap) {
    return vsnprintf(s, 2147483647u, format, ap);
}

int sprintf(char *s, const char *format, ...) {
    va_list ap;
    int r;
    va_start(ap, format);
    r = vsnprintf(s, 2147483647u, format, ap);
    va_end(ap);
    return r;
}

int fputc(int c, FILE *stream) {
    return putchar(c);
}

int putc(int c, FILE *stream) {
    return fputc(c, stream);
}

int fputs(const char *s, FILE *stream) {
    while (*s)
        __sys_putc(*s++);
    return 0;
}

size_t fwrite(const void *ptr, size_t size, size_t n, FILE *stream) {
    const char *p = ptr;
    size_t i, total = size * n;
    for (i = 0; i < total; i++)
        __sys_putc(p[i]);
    return size ? n : 0;
}

int fflush(FILE *stream) {
    return 0;
}

/* stdin with one character of push-back */
int __unget = -2;

int getchar(void) {
    int c;
    if (__unget != -2) {
        c = __unget;
        __unget = -2;
        return c;
    }
    if (__stdin.eof)
        return EOF;
    c = __sys_getc();
    if (c == EOF)
        __stdin.eof = 1;
    return c;
}

int fgetc(FILE *stream) {
    if (stream != stdin)
        return EOF;
    return getchar();
}

int getc(FILE *stream) {
    return fgetc(stream);
}

int ungetc(int c, FILE *stream) {
    if (c == EOF || stream != stdin)
        return EOF;
    __unget = c;
    __stdin.eof = 0;
    return c;
}

char *fgets(char *s, int n, FILE *stream) {
    int i = 0, c;
    if (n <= 0)
        return NULL;
    while (i < n - 1) {
        c = fgetc(stream);
        if (c == EOF)
            break;
        s[i++] = c;
        if (c == '\n')
            break;
    }
    if (i == 0 && n > 1)
        return NULL;
    s[i] = 0;
    return s;
}

size_t fread(void *ptr, size_t size, size_t n, FILE *stream) {
    char *p = ptr;
    size_t i, total = size * n;
    int c;
    for (i = 0; i < total; i++) {
        c = fgetc(stream);
        if (c == EOF)
            break;
        p[i] = c;
    }
    return size ? i / size : 0;
}

int feof(FILE *stream) {
    return stream->eof;
}

int ferror(FILE *stream) {
    return 0;
}

void clearerr(FILE *stream) {
    stream->eof = 0;
}

void perror(const char *s) {
    if (s && *s) {
        fputs(s, stderr);
        fputs(": ", stderr);
    }
    puts(strerror(errno));
}

FILE *fopen(const char *name, const char *mode) {
    return NULL;
}

int fclose(FILE *stream) {
    return 0;
}

int remove(const char *name) {
    return -1;
}

int rename(const char *from, const char *to) {
    return -1;
}

FILE *tmpfile(void) {
    return NULL;
}

/* "tmp1" to "tmp25"; the internal buffer is allocated on first use */
char *tmpnam(char *s) {
    static char *own;
    static int count;
    int i = 3, n;
    if (count >= TMP_MAX)
        return NULL;
    if (!s) {
        if (!own)
            own = malloc(L_tmpnam);
        if (!own)
            return NULL;
        s = own;
    }
    n = ++count;
    s[0] = 't';
    s[1] = 'm';
    s[2] = 'p';
    if (n >= 10)
        s[i++] = '0' + n / 10;
    s[i++] = '0' + n % 10;
    s[i] = 0;
    return s;
}

FILE *freopen(const char *name, const char *mode, FILE *stream) {
    return NULL;
}

void setbuf(FILE *stream, char *buf) {
}

int setvbuf(FILE *stream, char *buf, int mode, size_t size) {
    return mode == _IOFBF || mode == _IOLBF || mode == _IONBF ? 0 : -1;
}

/* The streams can't be positioned: these fail with errno 29 (ESPIPE). */
int fgetpos(FILE *stream, fpos_t *pos) {
    errno = 29;
    return -1;
}

int fsetpos(FILE *stream, const fpos_t *pos) {
    errno = 29;
    return -1;
}

int fseek(FILE *stream, long offset, int whence) {
    errno = 29;
    return -1;
}

long ftell(FILE *stream) {
    errno = 29;
    return -1;
}

void rewind(FILE *stream) {
    fseek(stream, 0, SEEK_SET);
    clearerr(stream);
}

_Noreturn void __assert_fail(const char *expr, const char *file, int line, const char *func) {
    printf("%s:%d: %s: Assertion `%s' failed.\n", file, line, func, expr);
    abort();
}

/* Input of the scanning functions: stdin, or a string when __in_str is set. */
const char *__in_str;
int __in_count;

int __in(void) {
    int c;
    if (__in_str) {
        c = *__in_str ? *__in_str++ : EOF;
    } else {
        c = getchar();
    }
    if (c != EOF)
        __in_count++;
    return c;
}

void __in_back(int c) {
    if (c == EOF)
        return;
    __in_count--;
    if (__in_str)
        __in_str--;
    else
        ungetc(c, stdin);
}

int __in_space(void) {
    int c;
    do
        c = __in();
    while (isspace(c));
    __in_back(c);
    return c;
}

/* 1 if c is in the scanset [set], which ends at *endp */
int __in_set(const char *set, int c) {
    int neg = 0, found = 0;
    if (*set == '^') {
        neg = 1;
        set++;
    }
    if (*set == ']') {
        if (c == ']')
            found = 1;
        set++;
    }
    while (*set && *set != ']') {
        if (set[1] == '-' && set[2] && set[2] != ']') {
            if (c >= set[0] && c <= set[2])
                found = 1;
            set += 3;
        } else {
            if (c == *set)
                found = 1;
            set++;
        }
    }
    return found != neg;
}

int __vscan(const char *f, va_list ap) {
    int count = 0, c;
    char buf[400];
    __in_count = 0;
    while (*f) {
        int skip = 0, width = 0, size = 0, n, conv;
        if (isspace(*f)) {
            __in_space();
            while (isspace(*f))
                f++;
            continue;
        }
        if (*f != '%' || f[1] == '%') {
            if (*f == '%') {
                f++;
                __in_space();
            }
            c = __in();
            if (c != *f) {
                __in_back(c);
                return c == EOF && count == 0 ? EOF : count;
            }
            f++;
            continue;
        }
        f++;
        if (*f == '*') {
            skip = 1;
            f++;
        }
        while (isdigit(*f))
            width = width * 10 + *f++ - '0';
        while (*f == 'h' || *f == 'l' || *f == 'L' || *f == 'j' || *f == 'z' || *f == 't') {
            if (*f == 'j' || (*f == 'l' && f[1] == 'l'))
                size = 2;
            f++;
        }
        conv = *f++;
        if (conv == 'n') {
            if (skip)
                ;
            else if (size == 2)
                *va_arg(ap, long long *) = __in_count;
            else
                *va_arg(ap, int *) = __in_count;
            continue;
        }
        if (conv != 'c' && conv != '[') {
            c = __in_space();
            if (c == EOF)
                return count == 0 ? EOF : count;
        }
        if (width <= 0)
            width = conv == 'c' ? 1 : 2147483647;
        if (width > 399 && conv != 's' && conv != '[')
            width = 399;
        n = 0;
        if (conv == 'c') {
            char *out = skip ? NULL : va_arg(ap, char *);
            while (n < width) {
                c = __in();
                if (c == EOF)
                    break;
                if (out)
                    out[n] = c;
                n++;
            }
            if (n < width)
                return count == 0 ? EOF : count;
            if (!skip)
                count++;
            continue;
        }
        if (conv == 's' || conv == '[') {
            char *out = skip ? NULL : va_arg(ap, char *);
            const char *set = f;
            if (conv == '[') {
                if (*f == '^')
                    f++;
                if (*f == ']')
                    f++;
                while (*f && *f != ']')
                    f++;
                if (*f)
                    f++;
            }
            while (n < width) {
                c = __in();
                if (c == EOF || (conv == 's' && isspace(c)) || (conv == '[' && !__in_set(set, c))) {
                    __in_back(c);
                    break;
                }
                if (out)
                    out[n] = c;
                n++;
            }
            if (n == 0)
                return count == 0 && c == EOF ? EOF : count;
            if (out) {
                out[n] = 0;
                count++;
            }
            continue;
        }
        if (conv == 'd' || conv == 'i' || conv == 'u' || conv == 'o' || conv == 'x' || conv == 'X' || conv == 'p') {
            int base = conv == 'o' ? 8 : (conv == 'x' || conv == 'X' || conv == 'p') ? 16 : (conv == 'i' ? 0 : 10);
            char *end;
            long long v;
            int hex = 0;
            c = __in();
            if ((c == '-' || c == '+') && n < width) {
                buf[n++] = c;
                c = __in();
            }
            if (c == '0' && n < width && (base == 0 || base == 16)) {
                buf[n++] = c;
                c = __in();
                if ((c == 'x' || c == 'X') && n < width) {
                    buf[n++] = c;
                    c = __in();
                    base = 16;
                    hex = n;
                } else if (base == 0) {
                    base = 8;
                }
            }
            if (base == 0)
                base = 10;
            while (n < width && c != EOF
                   && (isdigit(c) ? c - '0' < base : (base == 16 && isxdigit(c)))) {
                buf[n++] = c;
                c = __in();
            }
            __in_back(c);
            buf[n] = 0;
            v = (long long)strtoull(buf, &end, base);
            if (end == buf || hex == n)
                return count;
            if (!skip) {
                if (size == 2)
                    *va_arg(ap, long long *) = v;
                else
                    *va_arg(ap, int *) = (int)v;
                count++;
            }
            continue;
        }
        if (conv == 'f' || conv == 'F' || conv == 'e' || conv == 'E' || conv == 'g' || conv == 'G' || conv == 'a'
            || conv == 'A') {
            char *end;
            double v;
            int digits = 0, hex = 0, k = 0;
            c = __in();
            if ((c == '-' || c == '+') && n < width) {
                buf[n++] = c;
                c = __in();
            }
            if ((c | 32) == 'i') {
                while (k < 8 && n < width && (c | 32) == "infinity"[k]) {
                    buf[n++] = c;
                    c = __in();
                    k++;
                }
                if (k != 3 && k != 8)
                    return count;
                digits = 1;
            } else {
                if (c == '0' && n < width) {
                    buf[n++] = c;
                    digits++;
                    c = __in();
                    if ((c | 32) == 'x' && n < width) {
                        buf[n++] = c;
                        c = __in();
                        hex = 1;
                        digits = 0;
                    }
                }
                while (n < width && (hex ? isxdigit(c) : isdigit(c))) {
                    buf[n++] = c;
                    digits++;
                    c = __in();
                }
                if (n < width && c == '.') {
                    buf[n++] = c;
                    c = __in();
                    while (n < width && (hex ? isxdigit(c) : isdigit(c))) {
                        buf[n++] = c;
                        digits++;
                        c = __in();
                    }
                }
                if (digits > 0 && n < width && (c | 32) == (hex ? 'p' : 'e')) {
                    buf[n++] = c;
                    c = __in();
                    if ((c == '-' || c == '+') && n < width) {
                        buf[n++] = c;
                        c = __in();
                    }
                    if (!isdigit(c) || n >= width)
                        return count;
                    while (n < width && isdigit(c)) {
                        buf[n++] = c;
                        c = __in();
                    }
                }
            }
            __in_back(c);
            buf[n] = 0;
            v = strtod(buf, &end);
            if (digits == 0 || end == buf)
                return count;
            if (!skip) {
                *va_arg(ap, double *) = v;
                count++;
            }
            continue;
        }
        return count;
    }
    return count;
}

int vscanf(const char *format, va_list ap) {
    __in_str = NULL;
    return __vscan(format, ap);
}

int scanf(const char *format, ...) {
    va_list ap;
    int n;
    va_start(ap, format);
    n = vscanf(format, ap);
    va_end(ap);
    return n;
}

int vfscanf(FILE *stream, const char *format, va_list ap) {
    if (stream != stdin)
        return EOF;
    return vscanf(format, ap);
}

int fscanf(FILE *stream, const char *format, ...) {
    va_list ap;
    int n;
    va_start(ap, format);
    n = vfscanf(stream, format, ap);
    va_end(ap);
    return n;
}

int vsscanf(const char *s, const char *format, va_list ap) {
    int n;
    __in_str = s;
    n = __vscan(format, ap);
    __in_str = NULL;
    return n;
}

int sscanf(const char *s, const char *format, ...) {
    va_list ap;
    int n;
    va_start(ap, format);
    n = vsscanf(s, format, ap);
    va_end(ap);
    return n;
}
