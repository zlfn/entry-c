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
    double r = fabs(x), ay = fabs(y), s = ay;
    if (ay == 0 || r > 1.7976931348623157e308)
        return 0;
    if (ay > 1.7976931348623157e308)
        return x;
    while (s * 10 <= r)
        s = s * 10;
    while (s >= ay) {
        while (r >= s)
            r = r - s;
        s = s * 0.1;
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
        a = a * 0.5;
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
        x = x * 0.5;
        e++;
    }
    return x;
}

double modf(double x, double *ip) {
    *ip = trunc(x);
    return x - *ip;
}

double sqrt(double x) {
    double g, s = 1, x0 = x;
    int i;
    if (x <= 0) {
        if (x < 0)
            errno = EDOM;
        return 0;
    }
    if (x > 1.7976931348623157e308)
        return x;
    while (x >= 4) {
        x = x * 0.25;
        s = s * 2;
    }
    while (x < 1) {
        x = x * 4;
        s = s * 0.5;
    }
    g = (1 + x) / 2;
    for (i = 0; i < 6; i++)
        g = (g + x / g) / 2;
    g = g * s;
    s = round(g);
    return s * s == x0 ? s : g;
}

double exp(double x) {
    double r, t, s;
    int k, i;
    if (x > 709.782712893384) {
        errno = ERANGE;
        return __inf();
    }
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

double log10(double x) {
    double r = log(x) / 2.302585092994046, n = round(r);
    return n > -400 && n < 400 && pow(10, n) == x ? n : r;
}

double log2(double x) {
    double r = log(x) / 0.6931471805599453, n = round(r);
    return n > -1100 && n < 1100 && ldexp(1, (int)n) == x ? n : r;
}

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
    if (x == 0) {
        if (y > 0)
            return 0;
        errno = ERANGE;
        return __inf();
    }
    if (y < 9e18 && y > -9e18 && y == (double)(long long)y) {
        n = (long long)y;
        if (n < 0) {
            n = -n;
            neg = 1;
        }
        while (1) {
            long long k = n;
            while (k > 0) {
                if (k & 1)
                    r = r * b;
                b = b * b;
                k >>= 1;
            }
            if (!neg || fabs(r) <= 1.7976931348623157e308)
                break;
            neg = 0;
            r = 1;
            b = 1 / x;
        }
        if (neg)
            r = 1 / r;
        if (fabs(r) > 1.7976931348623157e308)
            errno = ERANGE;
        return r;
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
    double r = x - n * 1.5707 - n * 9.6326e-5 - n * 7.9489e-10 - n * 6.6192e-15 - n * 3.1321691639751e-20;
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
    if (x > 20 || x < -20) {
        e = exp(fabs(x) - 0.6931471805599453);
        return x < 0 ? -e : e;
    }
    e = exp(x);
    return (e - 1 / e) / 2;
}

double cosh(double x) {
    double e;
    if (x > 20 || x < -20)
        return exp(fabs(x) - 0.6931471805599453);
    e = exp(x);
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

double hypot(double x, double y) {
    double a = fabs(x), b = fabs(y), s = 1;
    if (a < b) {
        s = a;
        a = b;
        b = s;
        s = 1;
    }
    if (a > 1.7976931348623157e308)
        return a;
    if (a > 1e150)
        s = 1e200;
    else if (a < 1e-150)
        s = 1e-200;
    a = a / s;
    b = b / s;
    return sqrt(a * a + b * b) * s;
}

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

double scalbn(double x, int n) {
    return ldexp(x, n);
}

double scalbln(double x, long n) {
    return ldexp(x, n);
}

int ilogb(double x) {
    int e;
    if (x == 0) {
        errno = EDOM;
        return FP_ILOGB0;
    }
    if (x > 1.7976931348623157e308 || x < -1.7976931348623157e308) {
        errno = EDOM;
        return 2147483647;
    }
    frexp(x, &e);
    return e - 1;
}

double logb(double x) {
    int e;
    if (x == 0) {
        errno = ERANGE;
        return -__inf();
    }
    if (x > 1.7976931348623157e308 || x < -1.7976931348623157e308)
        return __inf();
    frexp(x, &e);
    return e - 1;
}

long lrint(double x) {
    return (long)rint(x);
}

long long llrint(double x) {
    return (long long)rint(x);
}

double asinh(double x) {
    double a = fabs(x), r;
    if (a > 1e8)
        r = log(a) + 0.6931471805599453;
    else
        r = log1p(a + a * a / (1 + sqrt(1 + a * a)));
    return x < 0 ? -r : r;
}

double acosh(double x) {
    double t;
    if (x < 1) {
        errno = EDOM;
        return 0;
    }
    if (x > 1e8)
        return log(x) + 0.6931471805599453;
    t = x - 1;
    return log1p(t + sqrt(2 * t + t * t));
}

double atanh(double x) {
    double a = fabs(x), r;
    if (a > 1) {
        errno = EDOM;
        return 0;
    }
    if (a == 1) {
        errno = ERANGE;
        return x > 0 ? __inf() : -__inf();
    }
    r = 0.5 * log1p(2 * a / (1 - a));
    return x < 0 ? -r : r;
}

/* The quotient's low 31 bits, with the sign of x / y */
double remquo(double x, double y, int *quo) {
    double r = remainder(x, y);
    int n = 0;
    if (y != 0)
        n = (int)fmod(fabs(rint((x - r) / y)), 2147483648.0);
    *quo = (x < 0) != (y < 0) ? -n : n;
    return r;
}

/* There is no NaN: the nan functions return zero. */
double nan(const char *tag) {
    return 0;
}

/* float and long double versions */

float fabsf(float x) {
    return fabs(x);
}

long double fabsl(long double x) {
    return fabs(x);
}

float floorf(float x) {
    return floor(x);
}

long double floorl(long double x) {
    return floor(x);
}

float ceilf(float x) {
    return ceil(x);
}

long double ceill(long double x) {
    return ceil(x);
}

float truncf(float x) {
    return trunc(x);
}

long double truncl(long double x) {
    return trunc(x);
}

float roundf(float x) {
    return round(x);
}

long double roundl(long double x) {
    return round(x);
}

float rintf(float x) {
    return rint(x);
}

long double rintl(long double x) {
    return rint(x);
}

float nearbyintf(float x) {
    return nearbyint(x);
}

long double nearbyintl(long double x) {
    return nearbyint(x);
}

float fmodf(float x, float y) {
    return fmod(x, y);
}

long double fmodl(long double x, long double y) {
    return fmod(x, y);
}

float remainderf(float x, float y) {
    return remainder(x, y);
}

long double remainderl(long double x, long double y) {
    return remainder(x, y);
}

float fminf(float x, float y) {
    return fmin(x, y);
}

long double fminl(long double x, long double y) {
    return fmin(x, y);
}

float fmaxf(float x, float y) {
    return fmax(x, y);
}

long double fmaxl(long double x, long double y) {
    return fmax(x, y);
}

float fdimf(float x, float y) {
    return fdim(x, y);
}

long double fdiml(long double x, long double y) {
    return fdim(x, y);
}

float copysignf(float x, float y) {
    return copysign(x, y);
}

long double copysignl(long double x, long double y) {
    return copysign(x, y);
}

float frexpf(float x, int *e) {
    return frexp(x, e);
}

long double frexpl(long double x, int *e) {
    return frexp(x, e);
}

float ldexpf(float x, int e) {
    return ldexp(x, e);
}

long double ldexpl(long double x, int e) {
    return ldexp(x, e);
}

float modff(float x, float *ip) {
    return modf(x, (double *)ip);
}

long double modfl(long double x, long double *ip) {
    return modf(x, (double *)ip);
}

float sqrtf(float x) {
    return sqrt(x);
}

long double sqrtl(long double x) {
    return sqrt(x);
}

float cbrtf(float x) {
    return cbrt(x);
}

long double cbrtl(long double x) {
    return cbrt(x);
}

float hypotf(float x, float y) {
    return hypot(x, y);
}

long double hypotl(long double x, long double y) {
    return hypot(x, y);
}

float expf(float x) {
    return exp(x);
}

long double expl(long double x) {
    return exp(x);
}

float exp2f(float x) {
    return exp2(x);
}

long double exp2l(long double x) {
    return exp2(x);
}

float expm1f(float x) {
    return expm1(x);
}

long double expm1l(long double x) {
    return expm1(x);
}

float logf(float x) {
    return log(x);
}

long double logl(long double x) {
    return log(x);
}

float log10f(float x) {
    return log10(x);
}

long double log10l(long double x) {
    return log10(x);
}

float log2f(float x) {
    return log2(x);
}

long double log2l(long double x) {
    return log2(x);
}

float log1pf(float x) {
    return log1p(x);
}

long double log1pl(long double x) {
    return log1p(x);
}

float powf(float x, float y) {
    return pow(x, y);
}

long double powl(long double x, long double y) {
    return pow(x, y);
}

float sinf(float x) {
    return sin(x);
}

long double sinl(long double x) {
    return sin(x);
}

float cosf(float x) {
    return cos(x);
}

long double cosl(long double x) {
    return cos(x);
}

float tanf(float x) {
    return tan(x);
}

long double tanl(long double x) {
    return tan(x);
}

float asinf(float x) {
    return asin(x);
}

long double asinl(long double x) {
    return asin(x);
}

float acosf(float x) {
    return acos(x);
}

long double acosl(long double x) {
    return acos(x);
}

float atanf(float x) {
    return atan(x);
}

long double atanl(long double x) {
    return atan(x);
}

float atan2f(float y, float x) {
    return atan2(y, x);
}

long double atan2l(long double y, long double x) {
    return atan2(y, x);
}

float sinhf(float x) {
    return sinh(x);
}

long double sinhl(long double x) {
    return sinh(x);
}

float coshf(float x) {
    return cosh(x);
}

long double coshl(long double x) {
    return cosh(x);
}

float tanhf(float x) {
    return tanh(x);
}

long double tanhl(long double x) {
    return tanh(x);
}

long lroundf(float x) {
    return lround(x);
}

long long llroundf(float x) {
    return llround(x);
}

float scalbnf(float x, int n) {
    return scalbn(x, n);
}

float scalblnf(float x, long n) {
    return scalbln(x, n);
}

int ilogbf(float x) {
    return ilogb(x);
}

float logbf(float x) {
    return logb(x);
}

long lrintf(float x) {
    return lrint(x);
}

long long llrintf(float x) {
    return llrint(x);
}

float asinhf(float x) {
    return asinh(x);
}

float acoshf(float x) {
    return acosh(x);
}

float atanhf(float x) {
    return atanh(x);
}

float remquof(float x, float y, int *quo) {
    return remquo(x, y, quo);
}

float nanf(const char *tag) {
    return nan(tag);
}

long double scalbnl(long double x, int n) {
    return scalbn(x, n);
}

long double scalblnl(long double x, long n) {
    return scalbln(x, n);
}

int ilogbl(long double x) {
    return ilogb(x);
}

long double logbl(long double x) {
    return logb(x);
}

long lrintl(long double x) {
    return lrint(x);
}

long long llrintl(long double x) {
    return llrint(x);
}

long double asinhl(long double x) {
    return asinh(x);
}

long double acoshl(long double x) {
    return acosh(x);
}

long double atanhl(long double x) {
    return atanh(x);
}

long double remquol(long double x, long double y, int *quo) {
    return remquo(x, y, quo);
}

long double nanl(const char *tag) {
    return nan(tag);
}
