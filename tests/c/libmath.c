#include <stdio.h>
#include <math.h>

int main(void) {
    double xs[6] = {0.5, 1, 2.5, 10, 100, 1e-3};
    int i, e;
    double ip, fr;
    for (i = 0; i < 6; i++) {
        double x = xs[i];
        printf("%.10g %.10g %.10g %.10g %.10g\n", sqrt(x), exp(x / 10), log(x), log10(x), cbrt(x));
    }
    for (i = -4; i <= 4; i++) {
        double a = i * 0.7;
        printf("%.10f %.10f %.10f %.10f\n", sin(a), cos(a), atan(a), tanh(a));
    }
    printf("%.10f %.10f %.10f %.10f\n", asin(0.5), acos(-0.25), atan2(-1, -1), atan2(2, 0));
    printf("%.10f %.10f %.10f\n", tan(1), sinh(1.5), cosh(-2));
    printf("%g %g %g %g %g %g\n", pow(2, 10), pow(2, -3), pow(1.5, 2.5), pow(-2, 3), pow(10, 15), pow(0, 0));
    printf("%g %g %g %g %g %g\n", floor(-2.5), ceil(-2.5), round(2.5), round(-2.5), trunc(-2.7), rint(2.5));
    printf("%g %g %g %g\n", fmod(10.5, 3), fmod(-7, 2), fabs(-3.5), hypot(3, 4));
    printf("%g %g %g %g\n", fmin(1, 2), fmax(1, 2), copysign(3, -1), fdim(5, 2));
    fr = frexp(48, &e);
    printf("%g %d %g ", fr, e, ldexp(0.75, 6));
    fr = modf(-3.25, &ip);
    printf("%g %g\n", fr, ip);
    printf("%.10f %.10f %.10f\n", M_PI, exp(1), log2(1024));
    printf("%d %d %d\n", isinf(HUGE_VAL), isinf(1.0), (int)lround(-2.5));
    return 0;
}
