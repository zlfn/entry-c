/* nested loops, early return, recursion depth */
#include <stdio.h>
int count = 0;

void print_int(int n) {
    if (n < 0) {
        putchar('-');
        n = -n;
    }
    if (n >= 10)
        print_int(n / 10);
    putchar('0' + n % 10);
}

int is_prime(int n) {
    int d;
    if (n < 2)
        return 0;
    for (d = 2; d * d <= n; d++)
        if (n % d == 0)
            return 0;
    return 1;
}

int depth(int n) {
    if (n == 0)
        return 0;
    return 1 + depth(n - 1);
}

int main() {
    int i, j;
    for (i = 2; i < 60; i++)
        if (is_prime(i)) {
            print_int(i);
            putchar(' ');
            count++;
        }
    putchar('\n');
    print_int(count);
    putchar('\n');
    for (i = 1; i <= 4; i++) {
        for (j = 1; j <= i; j++)
            putchar('*');
        putchar('\n');
    }
    print_int(depth(300));
    putchar('\n');
    return count;
}
