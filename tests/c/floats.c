#include <stdio.h>
#include <float.h>

double half = 0.5, third = 1.0 / 3;
int truncated = 7.9;
_Bool truthy = 0.25;
float scale = 2;

double area(double r) {
    return 3.14159 * r * r;
}

double average(const int *a, int n) {
    double s = 0;
    int i;
    for (i = 0; i < n; i++)
        s += a[i];
    return s / n;
}

double power(double x, unsigned n) {
    double r = 1;
    while (n--)
        r *= x;
    return r;
}

int main(void) {
    double v[] = {0, 0.5, 2.5, 3.14159265358979, 1234567.891, 1e-5, -42.125, 9.9999999};
    int scores[] = {90, 85, 77, 64};
    double x = 2.5, y = -x;
    int i = 7;
    x++;
    y = i / 2 + i / 2.0 + (double)i / 2;
    printf("%g %g %d %d %d\n", x, y, (int)(third * 3 + 0.5), truncated, truthy);
    printf("%.4f %.2f %g %g\n", area(1.5), average(scores, 4), power(1.5, 10u), power(10, 20));
    printf("%d %d %d %d\n", x > 3.4, x < 3.6, 1e3 == 1000, .5 == half);
    printf("%d %d %d\n", (int)-2.9, (int)(scale * 1.25), (unsigned)3.99);
    for (i = 0; i < 8; i++)
        printf("[%f] [%.2f] [%e] [%.3E] [%g] [%.0f] [%#.0f] [%10.3f] [%-9.1f|] [%+g] [%012.4f]\n",
               v[i], v[i], v[i], v[i], v[i], v[i], v[i], v[i], v[i], v[i], v[i]);
    printf("%g %g %g %g %.10g\n", 100000.0, 1000000.0, 0.0001, 0.00001, 1.0 / 3);
    printf("%d %d %g %g\n", DBL_DIG, FLT_RADIX, DBL_EPSILON, DBL_MAX);
    printf("%f %g\n", 1e300 * 1e10, 22.0 / 7);
    return 0;
}
