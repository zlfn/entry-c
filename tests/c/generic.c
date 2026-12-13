/* distinct basic types, _Generic, extern arrays of unknown size, # in object-like macros */
#include <stdio.h>
#include <math.h>
#include <stdint.h>
#include <uchar.h>
#define T(x) _Generic((x), char: "char", signed char: "schar", unsigned char: "uchar", short: "short", \
    unsigned short: "ushort", int: "int", unsigned: "uint", long: "long", unsigned long: "ulong", \
    long long: "llong", float: "float", double: "double", long double: "ldouble", default: "other")

#define hash_hash # ## #
#define mkstr(a) # a
#define in_between(a) mkstr(a)
#define join(c, d) in_between(c hash_hash d)

extern int table[];
int sum(int n) {
    int s = 0;
    for (int i = 0; i < n; i++)
        s += table[i];
    return s;
}
int table[] = {1, 2, 3, 4};

long twice(long);
long twice(long x) { return 2 * x; }

int main(void) {
    char c = 0; signed char sc = 0; unsigned char uc = 0; short s = 0; unsigned short us = 0;
    long l = 0; unsigned long ul = 0; float f = 1; long double ld = 0; unsigned u = 0;
    printf("%s %s %s %s %s %s\n", T(c), T(sc), T(uc), T(s), T(us), T(l));
    printf("%s %s %s %s %s\n", T(ul), T(f), T(ld), T(1.0), T(1.0f));
    printf("%s %s %s %s %s\n", T(1L), T(1UL), T(0xFFFFFFFFL), T(1.0L), T(L'a'));
    printf("%s %s %s %s %s\n", T(c + c), T(s * 2), T(uc + 1), T(l + u), T(l << 2));
    printf("%s %s %s %s %s\n", T(f + 1), T(f + 1.0), T(ld + f), T(-s), T(u ? l : s));
    printf("%s %s %s %s\n", T(sinf(f)), T(sqrtl(ld)), T(lroundf(f)), T((int_least16_t)0));
    printf("%s %s\n", T((char16_t)0), T(twice(3)));
    printf("%s %d %ld\n", join(x, y), sum(4), twice(21));
    return 0;
}
