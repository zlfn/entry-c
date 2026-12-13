#include <stdio.h>
#include <limits.h>
#include <stdint.h>

struct pair {
    int tag;
    long long value;
};

long long g = -5000000000LL;
unsigned long long gu = 0xFFFFFFFFFFFFFFFFULL;
long long table[4] = {1, -1, 1LL << 40, LLONG_MIN};
static long long folded = (3LL << 33) / 7 - 100;

long long fact(int n) {
    return n <= 1 ? 1 : n * fact(n - 1);
}

long long add3(long long a, int b, long long c) {
    return a + b + c;
}

struct pair make(long long v) {
    struct pair p;
    p.tag = 7;
    p.value = v;
    return p;
}

long long twice(long long x) {
    return x * 2;
}

const char *size_name(long long v) {
    switch (v) {
    case 0:
        return "zero";
    case 5000000000LL:
        return "five billion";
    case -1:
        return "minus one";
    case 1LL << 32:
        return "two to the 32";
    default:
        return "other";
    }
}

int main(void) {
    long long a = 123456789012345LL, b = -987654321LL, c;
    unsigned long long u = 18446744073709551615ULL, v = 3;
    int i;
    long long arr[3];
    long long *p = arr;
    long long (*fp)(long long) = twice;
    struct pair s;

    printf("%lld %lld %llu\n", LLONG_MAX, LLONG_MIN, ULLONG_MAX);
    printf("%lld %lld %lld\n", 0x7fffffffLL + 1, -2147483648LL - 1, 4294967296LL * 4294967295LL);
    printf("%lld %lld %lld\n", 1000000000000LL / 7, -1000000000000LL % 7, (1LL << 62) >> 61);
    printf("%d %d %d %d\n", -1LL < 0LL, -1LL < 0ULL, 5000000000LL > 4999999999LL, (1LL << 32) == 0);
    printf("%lld %lld\n", g, folded);
    printf("%llu %lld %lld %lld %lld\n", gu, table[0], table[1], table[2], table[3]);

    printf("%lld %lld %lld\n", a + b, a - b, a * b);
    printf("%lld %lld %lld %lld\n", a / b, a % b, b / 7, b % 7);
    printf("%lld %lld\n", a / 1000, a % 65535);
    printf("%lld %lld\n", a / 4294967311LL, a % 4294967311LL);
    printf("%llu %llu %llu\n", u / v, u % 10, u / 0x100000001ULL);
    printf("%llu %llu\n", u * u, u + 2);
    c = 0xFFFFFFFFLL;
    c = c + 1;
    printf("%lld %llx\n", c, (unsigned long long)(c - 2));

    for (i = 0; i < 64; i += 9)
        printf("%d: %llx %llx %llx\n", i, 1ULL << i, u >> i, (unsigned long long)(LLONG_MIN >> i));
    printf("%lld %lld\n", -1LL >> 63, -1000LL >> 3);

    c = a;
    printf("%d %d %d %d\n", a < b, a > b, a <= c, b >= a);
    printf("%d %d %d\n", 0x100000000LL < 0xFFFFFFFFLL, (unsigned long long)b > 1ULL, -b > a);
    printf("%d %d\n", a == 123456789012345LL, a != c);

    i = 100;
    c = i + a;
    printf("%lld %lld\n", c, i * 30000000000LL);
    printf("%lld\n", (long long)-7 * 3000000000U);
    printf("%llu\n", 1ULL + -2LL);
    printf("%d %u %d\n", (int)a, (unsigned)a, (int)(a >> 32));
    printf("%.1f %d %d\n", (double)a, (double)LLONG_MIN == -9223372036854775808.0, (double)u == 18446744073709551616.0);
    printf("%lld %lld %llu\n", (long long)1e15, (long long)-123456789012.75, (unsigned long long)1.5e19);
    {
        double ds[5] = {9007199254740993.0, 1e18, 123456789012345678.0, -9.2e18, 4503599627370497.5};
        double big = 1.8446744073709550e19;
        unsigned long long vs[5] = {9007199254740993ULL, 9223372036854775807ULL, 0x123456789ABCDEF1ULL,
                                    18446744073709550591ULL, 0x20000000000003ULL};
        long long ns = -0x123456789ABCDEFLL;
        for (i = 0; i < 5; i++)
            printf("%lld ", (long long)ds[i]);
        printf("%llu\n", (unsigned long long)big);
        for (i = 0; i < 5; i++)
            printf("%llu ", (unsigned long long)(double)vs[i]);
        printf("%lld %d\n", (long long)(double)ns, (double)vs[2] == 1311768467463790336.0);
    }
    c = (long long)(a * 0.5);
    printf("%lld %d\n", c, (_Bool)(1LL << 40));

    c = 1LL << 32;
    printf("%d %d %d %d\n", !c, c && 1, c || 0, c ? 1 : 2);
    if (c)
        printf("nonzero\n");
    while (c) {
        c >>= 8;
        printf("%lld ", c);
    }
    printf("\n");

    c = 0xFFFFFFFFLL;
    printf("%lld ", c++);
    printf("%lld ", c);
    printf("%lld ", --c);
    printf("%lld\n", -c);
    g++;
    ++g;
    printf("%lld ", g--);
    printf("%lld\n", g);
    arr[0] = -1;
    arr[1] = 0;
    arr[2] = 4294967295LL;
    arr[0]++;
    p[1]--;
    ++*(p + 2);
    printf("%lld %lld %lld\n", arr[0], arr[1], arr[2]);

    c = 1000;
    c += a;
    printf("%lld ", c);
    c -= 2 * a;
    printf("%lld ", c);
    c *= -3;
    printf("%lld ", c);
    c /= 1000;
    printf("%lld ", c);
    c %= 1000;
    printf("%lld\n", c);
    c = 0x123456789ABCDEFLL;
    c <<= 4;
    printf("%llx ", c);
    c >>= 8;
    printf("%llx ", c);
    c &= 0xFF00FF00FF00FFLL;
    printf("%llx ", c);
    c |= 1LL << 50;
    printf("%llx ", c);
    c ^= -1;
    printf("%llx %llx\n", c, ~c);
    i = 10;
    i += a;
    printf("%d\n", i);

    printf("%lld %lld\n", fact(20), fact(15));
    printf("%lld %lld\n", add3(1LL << 40, -1, -(1LL << 40)), fp(a));
    s = make(-123456789123LL);
    printf("%d %lld\n", s.tag, s.value);
    printf("%lld\n", make(42).value + 1);

    printf("%s %s %s %s %s\n", size_name(0), size_name(5000000000LL), size_name(-1), size_name(1LL << 32),
           size_name(2));
    i = 3;
    c = i > 2 ? a : i;
    printf("%lld ", c);
    c = i > 5 ? a : i;
    printf("%lld ", c);
    printf("%lld %f\n", i > 2 ? -1 : 1LL, i > 2 ? 2LL : 0.5);

    printf("[%20lld] [%-20lld] [%+lld] [%025lld]\n", a, b, a, b);
    printf("[%#llx] [%#llo] [%llX] [%.20llu]\n", (unsigned long long)a, 8ULL, 0xABCDEF0123ULL, 5ULL);
    printf("%jd %ju %lld\n", (intmax_t)-5, UINTMAX_MAX, (long long)INT64_C(1234567890123));
    printf("%lld %llu %lld\n", (long long)INT64_MIN, (unsigned long long)UINT64_MAX, (long long)(int64_t)(uint64_t)-1);

    {
        long long f0 = 0, f1 = 1, t;
        for (i = 0; i < 90; i++) {
            t = f0 + f1;
            f0 = f1;
            f1 = t;
        }
        printf("%lld\n", f0);
    }
    {
        unsigned long long h = 14695981039346656037ULL;
        const char *str = "hello";
        while (*str) {
            h ^= *str++;
            h *= 1099511628211ULL;
        }
        printf("%llx\n", h);
    }
    return 0;
}
