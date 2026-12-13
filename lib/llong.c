/* long long runtime; a value is two words, the low word first. */

/* High word of a * b. */
unsigned __mulhi(unsigned a, unsigned b) {
    unsigned a0 = a & 65535, a1 = a >> 16, b0 = b & 65535, b1 = b >> 16;
    unsigned m1 = a0 * b1, m2 = a1 * b0;
    unsigned t = (a0 * b0 >> 16) + (m1 & 65535) + (m2 & 65535);
    return a1 * b1 + (m1 >> 16) + (m2 >> 16) + (t >> 16);
}

long long __mulll(long long a, long long b) {
    unsigned *x = (unsigned *)&a, *y = (unsigned *)&b;
    long long r;
    unsigned *z = (unsigned *)&r;
    z[0] = x[0] * y[0];
    z[1] = __mulhi(x[0], y[0]) + x[0] * y[1] + x[1] * y[0];
    return r;
}

/* a / b, and a % b in *rem. */
unsigned long long __udivmod(unsigned long long a, unsigned long long b, unsigned long long *rem) {
    unsigned *x = (unsigned *)&a, *y = (unsigned *)&b;
    unsigned long long q = 0, r = 0;
    unsigned *qw = (unsigned *)&q, *rw = (unsigned *)&r;
    unsigned d, c, cur, out;
    int i, zero = 0;
    if (y[0] == 0 && y[1] == 0)
        i = 1 / zero;
    if (y[1] == 0 && x[1] == 0) {
        qw[0] = x[0] / y[0];
        rw[0] = x[0] % y[0];
    } else if (y[1] == 0 && y[0] <= 65535) {
        d = y[0];
        c = 0;
        for (i = 1; i >= 0; i--) {
            cur = c << 16 | x[i] >> 16;
            qw[i] = cur / d << 16;
            c = cur % d;
            cur = c << 16 | (x[i] & 65535);
            qw[i] = qw[i] | cur / d;
            c = cur % d;
        }
        rw[0] = c;
    } else {
        for (i = 63; i >= 0; i--) {
            out = rw[1] >> 31;
            rw[1] = rw[1] << 1 | rw[0] >> 31;
            rw[0] = rw[0] << 1 | (x[i >> 5] >> (i & 31) & 1);
            qw[1] = qw[1] << 1 | qw[0] >> 31;
            qw[0] = qw[0] << 1;
            if (out || r >= b) {
                r = r - b;
                qw[0] = qw[0] | 1;
            }
        }
    }
    *rem = r;
    return q;
}

unsigned long long __udivll(unsigned long long a, unsigned long long b) {
    unsigned long long r;
    return __udivmod(a, b, &r);
}

unsigned long long __umodll(unsigned long long a, unsigned long long b) {
    unsigned long long r;
    __udivmod(a, b, &r);
    return r;
}

long long __divll(long long a, long long b) {
    unsigned long long ua = a, ub = b, r, q;
    int neg = 0;
    if (a < 0) {
        ua = -ua;
        neg = 1;
    }
    if (b < 0) {
        ub = -ub;
        neg = !neg;
    }
    q = __udivmod(ua, ub, &r);
    if (neg)
        q = -q;
    return q;
}

long long __modll(long long a, long long b) {
    unsigned long long ua = a, ub = b, r;
    if (a < 0)
        ua = -ua;
    if (b < 0)
        ub = -ub;
    __udivmod(ua, ub, &r);
    if (a < 0)
        r = -r;
    return r;
}

long long __shlll(long long a, int n) {
    unsigned *x = (unsigned *)&a;
    n = n & 63;
    if (n >= 32) {
        x[1] = x[0] << (n - 32);
        x[0] = 0;
    } else if (n > 0) {
        x[1] = x[1] << n | x[0] >> (32 - n);
        x[0] = x[0] << n;
    }
    return a;
}

unsigned long long __shrull(unsigned long long a, int n) {
    unsigned *x = (unsigned *)&a;
    n = n & 63;
    if (n >= 32) {
        x[0] = x[1] >> (n - 32);
        x[1] = 0;
    } else if (n > 0) {
        x[0] = x[0] >> n | x[1] << (32 - n);
        x[1] = x[1] >> n;
    }
    return a;
}

long long __shrll(long long a, int n) {
    unsigned *x = (unsigned *)&a;
    int h = x[1];
    n = n & 63;
    if (n >= 32) {
        x[0] = h >> (n - 32);
        x[1] = h >> 31;
    } else if (n > 0) {
        x[0] = x[0] >> n | x[1] << (32 - n);
        x[1] = h >> n;
    }
    return a;
}

double __ulltod(unsigned long long a) {
    unsigned *x = (unsigned *)&a;
    unsigned long long m;
    unsigned *w = (unsigned *)&m;
    unsigned rem, half;
    double scale = 1;
    int k = 0;
    while (x[1] >> k >= 2097152)
        k++;
    if (k == 0)
        return x[1] * 4294967296.0 + x[0];
    m = a >> k;
    rem = x[0] & ((1u << k) - 1);
    half = 1u << (k - 1);
    if (rem > half || (rem == half && (w[0] & 1)))
        m = m + 1;
    while (k-- > 0)
        scale = scale * 2;
    return (w[1] * 4294967296.0 + w[0]) * scale;
}

double __lltod(long long a) {
    if (a < 0)
        return -__ulltod(-(unsigned long long)a);
    return __ulltod(a);
}

unsigned long long __dtoull(double x) {
    unsigned long long r;
    unsigned *w = (unsigned *)&r;
    double m = x, u = 1, h;
    int k = 0;
    while (x >= 9007199254740992.0 * u) {
        u = u * 2;
        k++;
    }
    if (k > 0)
        m = x / u;
    h = (unsigned)(m * 2.3283064365386963e-10);
    m = m - h * 4294967296.0;
    if (m < 0) {
        h = h - 1;
        m = m + 4294967296.0;
    } else if (m >= 4294967296.0) {
        h = h + 1;
        m = m - 4294967296.0;
    }
    w[1] = (unsigned)h;
    w[0] = (unsigned)m;
    return r << k;
}

long long __dtoll(double x) {
    unsigned long long r;
    if (x < 0) {
        r = __dtoull(-x);
        return -r;
    }
    return __dtoull(x);
}
