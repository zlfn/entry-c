#include <stdio.h>
int twice(int x) {
    return 2 * x;
}

int main(void) {
    int (*f)(int) = twice;
    putchar('0' + f(3));
    putchar(10);
    f = 0;
    return f(1);
}
