#define HUGE_VAL (1e308 * 10)
#define HUGE_VALF ((float)HUGE_VAL)
#define HUGE_VALL ((long double)HUGE_VAL)
#define INFINITY HUGE_VALF
#define MATH_ERRNO 1
#define MATH_ERREXCEPT 2
#define math_errhandling MATH_ERRNO
#define FP_INFINITE 1
#define FP_NAN 0
#define FP_NORMAL 4
#define FP_SUBNORMAL 3
#define FP_ZERO 2
#define M_E 2.7182818284590452354
#define M_LOG2E 1.4426950408889634074
#define M_LOG10E 0.43429448190325182765
#define M_LN2 0.69314718055994530942
#define M_LN10 2.30258509299404568402
#define M_PI 3.14159265358979323846
#define M_PI_2 1.57079632679489661923
#define M_PI_4 0.78539816339744830962
#define M_1_PI 0.31830988618379067154
#define M_2_PI 0.63661977236758134308
#define M_SQRT2 1.41421356237309504880
#define M_SQRT1_2 0.70710678118654752440
typedef float float_t;
typedef double double_t;
#define isinf(x) ((x) > 1.7976931348623157e308 || (x) < -1.7976931348623157e308)
#define isnan(x) 0
#define isfinite(x) (!isinf(x))
#define isnormal(x) ((x) != 0 && isfinite(x))
#define signbit(x) ((x) < 0)
#define fpclassify(x) ((x) == 0 ? FP_ZERO : isinf(x) ? FP_INFINITE : FP_NORMAL)
#define isgreater(x, y) ((x) > (y))
#define isgreaterequal(x, y) ((x) >= (y))
#define isless(x, y) ((x) < (y))
#define islessequal(x, y) ((x) <= (y))
#define islessgreater(x, y) ((x) != (y))
#define isunordered(x, y) ((void)(x), (void)(y), 0)
#define FP_ILOGB0 (-2147483647 - 1)
#define FP_ILOGBNAN (-2147483647 - 1)
double fabs(double x);
double floor(double x);
double ceil(double x);
double trunc(double x);
double round(double x);
double rint(double x);
double nearbyint(double x);
long lround(double x);
long long llround(double x);
double fmod(double x, double y);
double remainder(double x, double y);
double fmin(double x, double y);
double fmax(double x, double y);
double fdim(double x, double y);
double copysign(double x, double y);
double frexp(double x, int *e);
double ldexp(double x, int e);
double modf(double x, double *ip);
double sqrt(double x);
double cbrt(double x);
double hypot(double x, double y);
double exp(double x);
double exp2(double x);
double expm1(double x);
double log(double x);
double log10(double x);
double log2(double x);
double log1p(double x);
double pow(double x, double y);
double sin(double x);
double cos(double x);
double tan(double x);
double asin(double x);
double acos(double x);
double atan(double x);
double atan2(double y, double x);
double sinh(double x);
double cosh(double x);
double tanh(double x);
float fabsf(float x);
long double fabsl(long double x);
float floorf(float x);
long double floorl(long double x);
float ceilf(float x);
long double ceill(long double x);
float truncf(float x);
long double truncl(long double x);
float roundf(float x);
long double roundl(long double x);
float rintf(float x);
long double rintl(long double x);
float nearbyintf(float x);
long double nearbyintl(long double x);
float fmodf(float x, float y);
long double fmodl(long double x, long double y);
float remainderf(float x, float y);
long double remainderl(long double x, long double y);
float fminf(float x, float y);
long double fminl(long double x, long double y);
float fmaxf(float x, float y);
long double fmaxl(long double x, long double y);
float fdimf(float x, float y);
long double fdiml(long double x, long double y);
float copysignf(float x, float y);
long double copysignl(long double x, long double y);
float frexpf(float x, int *e);
long double frexpl(long double x, int *e);
float ldexpf(float x, int e);
long double ldexpl(long double x, int e);
float modff(float x, float *ip);
long double modfl(long double x, long double *ip);
float sqrtf(float x);
long double sqrtl(long double x);
float cbrtf(float x);
long double cbrtl(long double x);
float hypotf(float x, float y);
long double hypotl(long double x, long double y);
float expf(float x);
long double expl(long double x);
float exp2f(float x);
long double exp2l(long double x);
float expm1f(float x);
long double expm1l(long double x);
float logf(float x);
long double logl(long double x);
float log10f(float x);
long double log10l(long double x);
float log2f(float x);
long double log2l(long double x);
float log1pf(float x);
long double log1pl(long double x);
float powf(float x, float y);
long double powl(long double x, long double y);
float sinf(float x);
long double sinl(long double x);
float cosf(float x);
long double cosl(long double x);
float tanf(float x);
long double tanl(long double x);
float asinf(float x);
long double asinl(long double x);
float acosf(float x);
long double acosl(long double x);
float atanf(float x);
long double atanl(long double x);
float atan2f(float y, float x);
long double atan2l(long double y, long double x);
float sinhf(float x);
long double sinhl(long double x);
float coshf(float x);
long double coshl(long double x);
float tanhf(float x);
long double tanhl(long double x);
long lroundf(float x);
long long llroundf(float x);
double scalbn(double x, int n);
double scalbln(double x, long n);
int ilogb(double x);
double logb(double x);
long lrint(double x);
long long llrint(double x);
double asinh(double x);
double acosh(double x);
double atanh(double x);
double remquo(double x, double y, int *quo);
double nan(const char *tag);
float scalbnf(float x, int n);
float scalblnf(float x, long n);
int ilogbf(float x);
float logbf(float x);
long lrintf(float x);
long long llrintf(float x);
float asinhf(float x);
float acoshf(float x);
float atanhf(float x);
float remquof(float x, float y, int *quo);
float nanf(const char *tag);
long double scalbnl(long double x, int n);
long double scalblnl(long double x, long n);
int ilogbl(long double x);
long double logbl(long double x);
long lrintl(long double x);
long long llrintl(long double x);
long double asinhl(long double x);
long double acoshl(long double x);
long double atanhl(long double x);
long double remquol(long double x, long double y, int *quo);
long double nanl(const char *tag);
