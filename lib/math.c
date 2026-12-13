#include <math.h>
#include <errno.h>

double __inf(void) {
    double x = 1e308;
    return x * 10;
}

double fabs(double x) { return x < 0 ? -x : x; }

double trunc(double x) { return (double)(int)x; }

double floor(double x) {
    double t = (double)(int)x;
    return t > x ? t - 1 : t;
}

double ceil(double x) {
    double t = (double)(int)x;
    return t < x ? t + 1 : t;
}

double round(double x) {
    double t = (double)(int)x, d = x - t;
    if (d >= 0.5)
        t += 1;
    else if (d <= -0.5)
        t -= 1;
    return t;
}

double rint(double x) {
    double t = (double)(int)x, d = x - t, h;
    if (d > 0.5 || d < -0.5 || d == 0.5 || d == -0.5) {
        h = t / 2;
        if (d > 0.5 || (d == 0.5 && h != (double)(int)h))
            t += 1;
        else if (d < -0.5 || (d == -0.5 && h != (double)(int)h))
            t -= 1;
    }
    return t;
}

double nearbyint(double x) { return rint(x); }
long lround(double x) { return (long)round(x); }
long long llround(double x) { return (long long)round(x); }

double fmod(double x, double y) {
    double r = fabs(x), ay = fabs(y), s;
    if (ay == 0)
        return 0;
    while (r >= ay) {
        s = ay;
        while (s * 2 <= r)
            s = s * 2;
        r = r - s;
    }
    return x < 0 ? -r : r;
}

double remainder(double x, double y) {
    return x - rint(x / y) * y;
}

double fmin(double x, double y) { return x < y ? x : y; }
double fmax(double x, double y) { return x > y ? x : y; }
double fdim(double x, double y) { return x > y ? x - y : 0; }
double copysign(double x, double y) { return (y < 0) != (x < 0) ? -x : x; }

double frexp(double x, int *e) {
    int k = 0;
    double a = fabs(x);
    if (a == 0 || a > 1.7976931348623157e308) {
        *e = 0;
        return x;
    }
    while (a >= 1) {
        a = a / 2;
        k++;
    }
    while (a < 0.5) {
        a = a * 2;
        k--;
    }
    *e = k;
    return x < 0 ? -a : a;
}

double ldexp(double x, int e) {
    while (e > 0 && x != 0) {
        x = x * 2;
        e--;
    }
    while (e < 0 && x != 0) {
        x = x / 2;
        e++;
    }
    return x;
}

double modf(double x, double *ip) {
    *ip = trunc(x);
    return x - *ip;
}

double sqrt(double x) {
    double g, s = 1;
    int i;
    if (x <= 0) {
        if (x < 0)
            errno = EDOM;
        return 0;
    }
    if (x > 1.7976931348623157e308)
        return x;
    while (x >= 4) {
        x = x / 4;
        s = s * 2;
    }
    while (x < 1) {
        x = x * 4;
        s = s / 2;
    }
    g = (1 + x) / 2;
    for (i = 0; i < 6; i++)
        g = (g + x / g) / 2;
    return g * s;
}

double exp(double x) {
    double r, t, s;
    int k, i;
    if (x > 709.782712893384)
        return __inf();
    if (x < -745.2)
        return 0;
    k = (int)(x < 0 ? x * 1.4426950408889634 - 0.5 : x * 1.4426950408889634 + 0.5);
    r = x - k * 0.6931471803691238 - k * 1.9082149292705877e-10;
    t = 1;
    s = 1;
    for (i = 1; i < 30; i++) {
        t = t * r / i;
        s = s + t;
        if (t < 1e-17 && t > -1e-17)
            break;
    }
    return ldexp(s, k);
}

double exp2(double x) { return exp(x * 0.6931471805599453); }

double expm1(double x) {
    double t = x, s = x;
    int i;
    if (x > 0.001 || x < -0.001)
        return exp(x) - 1;
    for (i = 2; i < 10; i++) {
        t = t * x / i;
        s = s + t;
    }
    return s;
}

double log(double x) {
    double s, s2, t, sum;
    int e = 0, i;
    if (x <= 0) {
        errno = x == 0 ? ERANGE : EDOM;
        return -__inf();
    }
    if (x > 1.7976931348623157e308)
        return x;
    while (x >= 1.4142135623730951) {
        x = x / 2;
        e++;
    }
    while (x < 0.7071067811865476) {
        x = x * 2;
        e--;
    }
    s = (x - 1) / (x + 1);
    s2 = s * s;
    t = s;
    sum = 0;
    for (i = 1; i < 60; i += 2) {
        sum = sum + t / i;
        t = t * s2;
        if (t < 1e-18 && t > -1e-18)
            break;
    }
    return 2 * sum + e * 0.6931471803691238 + e * 1.9082149292705877e-10;
}

double log10(double x) { return log(x) / 2.302585092994046; }
double log2(double x) { return log(x) / 0.6931471805599453; }

double log1p(double x) {
    double t = x, s = x;
    int i;
    if (x > 0.0001 || x < -0.0001)
        return log(1 + x);
    for (i = 2; i < 8; i++) {
        t = -t * x;
        s = s + t / i;
    }
    return s;
}

double pow(double x, double y) {
    double r = 1, b = x;
    long long n;
    int neg = 0;
    if (y == 0)
        return 1;
    if (x == 0)
        return y > 0 ? 0 : __inf();
    if (y == (double)(long long)y && y < 9e18 && y > -9e18) {
        n = (long long)y;
        if (n < 0) {
            n = -n;
            neg = 1;
        }
        while (n > 0) {
            if (n & 1)
                r = r * b;
            b = b * b;
            n >>= 1;
        }
        return neg ? 1 / r : r;
    }
    if (x < 0) {
        errno = EDOM;
        return 0;
    }
    return exp(y * log(x));
}

/* sin (q even) or cos (q odd) of r, |r| <= pi/4, Taylor series */
double __sincos(double r, int q) {
    double r2 = r * r, t, s;
    int i;
    if (q % 2 == 0) {
        t = r;
        s = r;
        for (i = 2; i < 40; i += 2) {
            t = -t * r2 / (i * (i + 1));
            s = s + t;
            if (t < 1e-18 && t > -1e-18)
                break;
        }
    } else {
        t = 1;
        s = 1;
        for (i = 1; i < 40; i += 2) {
            t = -t * r2 / (i * (i + 1));
            s = s + t;
            if (t < 1e-18 && t > -1e-18)
                break;
        }
    }
    return s;
}

/* x - n * pi/2 with n the nearest integer; the quadrant n mod 4 goes to *q */
double __reduce(double x, int *q) {
    double n = round(x * 0.6366197723675814);
    double r = x - n * 1.5707963267341256 - n * 6.077100506506192e-11;
    double m = fmod(n, 4);
    if (m < 0)
        m += 4;
    *q = (int)m;
    return r;
}

double sin(double x) {
    int q;
    double r = __reduce(x, &q), v = __sincos(r, q);
    return q >= 2 ? -v : v;
}

double cos(double x) {
    int q;
    double r = __reduce(x, &q), v = __sincos(r, q + 1);
    return q == 1 || q == 2 ? -v : v;
}

double tan(double x) { return sin(x) / cos(x); }

double atan(double x) {
    double a = fabs(x), base = 0, s, s2, t, sum;
    int inv = 0, i;
    if (a > 1.7976931348623157e308)
        return x < 0 ? -1.5707963267948966 : 1.5707963267948966;
    if (a > 1) {
        a = 1 / a;
        inv = 1;
    }
    if (a > 0.4142135623730951) {
        a = (a - 1) / (a + 1);
        base = 0.7853981633974483;
    }
    s = a;
    s2 = s * s;
    t = s;
    sum = 0;
    for (i = 1; i < 80; i += 2) {
        sum = sum + t / i;
        t = -t * s2;
        if (t < 1e-18 && t > -1e-18)
            break;
    }
    sum = sum + base;
    if (inv)
        sum = 1.5707963267948966 - sum;
    return x < 0 ? -sum : sum;
}

double atan2(double y, double x) {
    double a;
    if (x == 0) {
        if (y == 0)
            return 0;
        return y < 0 ? -1.5707963267948966 : 1.5707963267948966;
    }
    a = atan(y / x);
    if (x > 0)
        return a;
    return y < 0 ? a - 3.141592653589793 : a + 3.141592653589793;
}

double asin(double x) {
    if (x > 1 || x < -1) {
        errno = EDOM;
        return 0;
    }
    return atan2(x, sqrt(1 - x * x));
}

double acos(double x) {
    if (x > 1 || x < -1) {
        errno = EDOM;
        return 0;
    }
    return atan2(sqrt(1 - x * x), x);
}

double sinh(double x) {
    double e;
    if (x < 0.001 && x > -0.001)
        return x + x * x * x / 6;
    e = exp(x);
    return (e - 1 / e) / 2;
}

double cosh(double x) {
    double e = exp(x);
    return (e + 1 / e) / 2;
}

double tanh(double x) {
    double e;
    if (x > 20)
        return 1;
    if (x < -20)
        return -1;
    if (x < 0.001 && x > -0.001)
        return x - x * x * x / 3;
    e = exp(2 * x);
    return (e - 1) / (e + 1);
}

double hypot(double x, double y) { return sqrt(x * x + y * y); }

double cbrt(double x) {
    double a = fabs(x), g;
    int i;
    if (a == 0 || a > 1.7976931348623157e308)
        return x;
    g = exp(log(a) / 3);
    for (i = 0; i < 2; i++)
        g = g - (g * g * g - a) / (3 * g * g);
    return x < 0 ? -g : g;
}
