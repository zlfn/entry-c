/* stdio.h positioning and buffering, stdlib.h additions, math.h additions, inttypes.h, uchar.h, locale.h,
   signal.h, fenv.h and tgmath.h */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <inttypes.h>
#include <uchar.h>
#include <locale.h>
#include <signal.h>
#include <fenv.h>
#include <tgmath.h>
#include <errno.h>
#include <limits.h>

static int hits;
void on_term(int s) { hits += s; }
void q1(void) { printf("q1\n"); }
void q2(void) { printf("q2\n"); }
#define T(x) _Generic((x), float: "f", double: "d", long double: "l", int: "i", long: "L", default: "?")

int main(void) {
    char nm[L_tmpnam];
    printf("%d %d\n", setvbuf(stdout, NULL, _IONBF, 0), setvbuf(stdout, NULL, 99, 0) != 0);
    char *t = tmpnam(nm);
    printf("tmpnam %d %d %d\n", t == nm, strlen(nm) > 0, TMP_MAX >= 25);
    printf("%s %s %s\n", T(sqrt(2.0f)), T(pow(2, 3.0f)), T(fmax(1.0L, 2)));
    printf("%s %s %s\n", T(ilogb(8.0)), T(lrint(2.5f)), T(atan2(1.0f, 1.0f)));
    printf("%d %d %d %ld %lld\n", ilogb(8.0), ilogb(0.75), ilogb(1e300), lrint(2.5), llrint(-3.5));
    printf("%g %g %g %g\n", logb(8.0), logb(0.1), scalbn(3.0, 4), scalbln(1.0, -2));
    printf("%.12f %.12f %.12f\n", asinh(0.5), acosh(2.0), atanh(0.5));
    printf("%.12f %.12f %.12f\n", asinh(-1e10), acosh(1e10), atanh(-0.25));
    int q; double r = remquo(29.0, 3.0, &q);
    printf("%g %d ", r, q);
    r = remquo(-29.0, 3.0, &q);
    printf("%g %d\n", r, q);
    errno = 0; acosh(0.5); printf("%d ", errno == EDOM);
    errno = 0; atanh(1.0); printf("%d\n", errno == ERANGE);
    wchar_t ws[] = L"  -42xyz"; wchar_t *we;
    intmax_t wv = wcstoimax(ws, &we, 10);
    printf("%" PRIdMAX " %d %" PRIuMAX "\n", wv, (int)(we - ws), wcstoumax(L"ff", NULL, 16));
    char16_t c16; char32_t c32; mbstate_t st = {0}; char out[4];
    size_t k = mbrtoc32(&c32, "A", 1, &st);
    printf("%zu %u ", k, (unsigned)c32);
    k = mbrtoc16(&c16, "B", 1, &st);
    printf("%zu %u ", k, (unsigned)c16);
    k = c32rtomb(out, 'C', &st);
    printf("%zu %c\n", k, out[0]);
    printf("%s %s %d\n", setlocale(LC_ALL, NULL), setlocale(LC_ALL, "C"), setlocale(LC_ALL, "xx_YY") == NULL);
    struct lconv *lc = localeconv();
    printf("[%s] [%s] %d %d\n", lc->decimal_point, lc->thousands_sep, lc->frac_digits == CHAR_MAX, lc->int_n_sign_posn == CHAR_MAX);
    signal(SIGTERM, on_term);
    raise(SIGTERM);
    signal(SIGINT, SIG_IGN);
    raise(SIGINT);
    printf("hits %d %d\n", hits, signal(SIGTERM, SIG_DFL) == SIG_DFL);
    printf("fe %d %d %d %d\n", fegetround() == FE_TONEAREST, feclearexcept(FE_ALL_EXCEPT), fetestexcept(FE_ALL_EXCEPT), fesetround(FE_TONEAREST));
    int ml = mblen("x", 1); wchar_t wc; mbtowc(&wc, "y", 1); char mb[4]; int wl = wctomb(mb, L'z');
    wchar_t wbuf[8]; size_t n1 = mbstowcs(wbuf, "hey", 8); char cbuf[8]; size_t n2 = wcstombs(cbuf, wbuf, 8);
    printf("mb %d %c %d %c %zu %zu %s %zu\n", ml, (int)wc, wl, mb[0], n1, n2, cbuf, mbstowcs(NULL, "four", 0));
    int *al = aligned_alloc(4, 4 * sizeof(int)); al[3] = 7; printf("al %d\n", al[3]); free(al);
    printf("isg %d %d\n", isgreater(1.0, 2.0), islessequal(1.0, 1.0));
    at_quick_exit(q1);
    at_quick_exit(q2);
    quick_exit(3);
}
