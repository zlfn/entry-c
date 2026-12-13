#define HUGE_VAL (1e308 * 10)
#define HUGE_VALF HUGE_VAL
#define HUGE_VALL HUGE_VAL
#define INFINITY HUGE_VAL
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
typedef double float_t;
typedef double double_t;
#define isinf(x) ((x) > 1.7976931348623157e308 || (x) < -1.7976931348623157e308)
#define isnan(x) 0
#define isfinite(x) (!isinf(x))
#define isnormal(x) ((x) != 0 && isfinite(x))
#define signbit(x) ((x) < 0)
#define fpclassify(x) ((x) == 0 ? FP_ZERO : isinf(x) ? FP_INFINITE : FP_NORMAL)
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
#define fabsf fabs
#define fabsl fabs
#define floorf floor
#define floorl floor
#define ceilf ceil
#define ceill ceil
#define truncf trunc
#define truncl trunc
#define roundf round
#define roundl round
#define rintf rint
#define rintl rint
#define nearbyintf nearbyint
#define nearbyintl nearbyint
#define fmodf fmod
#define fmodl fmod
#define remainderf remainder
#define remainderl remainder
#define fminf fmin
#define fminl fmin
#define fmaxf fmax
#define fmaxl fmax
#define fdimf fdim
#define fdiml fdim
#define copysignf copysign
#define copysignl copysign
#define frexpf frexp
#define frexpl frexp
#define ldexpf ldexp
#define ldexpl ldexp
#define modff modf
#define modfl modf
#define sqrtf sqrt
#define sqrtl sqrt
#define cbrtf cbrt
#define cbrtl cbrt
#define hypotf hypot
#define hypotl hypot
#define expf exp
#define expl exp
#define exp2f exp2
#define exp2l exp2
#define expm1f expm1
#define expm1l expm1
#define logf log
#define logl log
#define log10f log10
#define log10l log10
#define log2f log2
#define log2l log2
#define log1pf log1p
#define log1pl log1p
#define powf pow
#define powl pow
#define sinf sin
#define sinl sin
#define cosf cos
#define cosl cos
#define tanf tan
#define tanl tan
#define asinf asin
#define asinl asin
#define acosf acos
#define acosl acos
#define atanf atan
#define atanl atan
#define atan2f atan2
#define atan2l atan2
#define sinhf sinh
#define sinhl sinh
#define coshf cosh
#define coshl cosh
#define tanhf tanh
#define tanhl tanh
#define lroundf lround
#define llroundf llround
