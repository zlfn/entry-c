#include <stdio.h>
#include <stdarg.h>
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define SQUARE(x) ((x) * (x))
#define N 5

int sum(int n, ...) {
    va_list ap;
    int i, t = 0;
    va_start(ap, n);
    for (i = 0; i < n; i++)
        t += va_arg(ap, int);
    va_end(ap);
    return t;
}

int main(void) {
    int n;
    printf("Hello, %s!\n", "World");
    printf("[%d] [%5d] [%-5d] [%05d] [%+d] [% d]\n", 42, 42, 42, 42, 42, 42);
    printf("[%x] [%X] [%#x] [%o] [%#o] [%u]\n", 255, 255, 255, 8, 8, -1);
    printf("[%x] [%d] [%.3d] [%.0d] [%c] [%%]\n", -1, -2147483647 - 1, 7, 0, 'A');
    printf("[%10s] [%-10s] [%.2s] [%*d]\n", "abc", "abc", "abc", 6, 9);
    n = printf("%d %d %d\n", MAX(3, 7), SQUARE(N), MAX(MAX(1, 9), 4));
    printf("printed %d, sum %d\n", n, sum(4, 1, 2, 3, 4));
    puts("done");
    return EOF + 1;
}
