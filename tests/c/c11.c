#include <stdio.h>
#define LOG(fmt, ...) printf("[%s] " fmt "\n", __func__, __VA_ARGS__)
#define COUNT(...) count_args(__VA_ARGS__, 0)
#define SHOW(...) puts(#__VA_ARGS__)
#define EMPTY(x, ...) x
%:define DIG(a, b) a %:%: b
int count_args(int a, ...) { return a; }
int long_sum(int a, \
             int b) {
    return a + \
b;
}
_Pragma("STDC FP_CONTRACT OFF")
int main(void) <%
    int ab<:2:> = <%3, 4%>;
    double h = 0x1.8p3, g = 0xAp-2, k = 0x.8P0, z = 0x0p0;
    LOG("%d %d", 1, 2);
    LOG("%s", "one");
    printf("%d %d\n", COUNT(5, 6, 7), EMPTY(9));
    SHOW(a, b,  c);
    printf("%d %d %d\n", DIG(a, b)[1], long_sum(1, 2), ab[0]);
    printf("%g %g %g %g\n", h, g, k, z);
    printf("%d\n", '\u0041');
    printf("%s ??= ??( ??/??/ x\n", "tri??!");
    printf("%d %d %d\n", (int)sizeof(__DATE__), (int)sizeof(__TIME__), __STDC_UTF_32__);
    return 0;
%>
