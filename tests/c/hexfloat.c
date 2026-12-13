/* printf %a and %A, and the math.h comparison macros */
#include <stdio.h>
#include <math.h>

int main(void) {
    double v[] = {0.0, 1.0, -1.0, 3.0, 0.1, 255.75, 1e300, 1e-300, 2.2250738585072014e-308,
                  1.7976931348623157e308, 1.0 / 1024, 5e-324};
    int i;
    for (i = 0; i < 12; i++)
        printf("%a %A %.3a %.0a %#.0a %+.1a|%12.2a|%-12.1a|%014.4a\n", v[i], v[i], v[i], v[i], v[i], v[i], v[i],
               v[i], v[i]);
    printf("%.1a %.2a %.0a %.0a %a\n", 1.96875, 1.99999, 1.5, 2.5, HUGE_VAL);
    printf("%d %d %d %d %d %d\n", isgreater(2.0, 1.0), isgreaterequal(1.0, 1.0), isless(1.0, 2.0),
           islessequal(2.0, 1.0), islessgreater(1.0, 1.0), isunordered(1.0, 2.0));
    return 0;
}
