/* integer arithmetic, locals, globals and control flow */
#include <stdio.h>
int counter = 3;
int limit;

void print_int(int n) {
    if (n < 0) {
        putchar('-');
        n = -n;
    }
    if (n >= 10)
        print_int(n / 10);
    putchar('0' + n % 10);
}

void show(int n) {
    print_int(n);
    putchar(' ');
}

int fib(int n) {
    return n < 2 ? n : fib(n - 1) + fib(n - 2);
}

int gcd(int a, int b) {
    while (b != 0) {
        int t = a % b;
        a = b;
        b = t;
    }
    return a;
}

int main(void) {
    int i, sum = 0;
    show(7 + 3 * 4 - 10 / 3);       /* 16 */
    show(-7 / 2);                    /* -3 */
    show(-7 % 2);                    /* -1 */
    show(0x1F + 010 + 'A');          /* 31 + 8 + 65 = 104 */
    show(fib(15));                   /* 610 */
    show(gcd(1071, 462));            /* 21 */
    putchar('\n');

    for (i = 1; i <= 10; i++) {
        if (i % 3 == 0)
            continue;
        if (i > 8)
            break;
        sum += i;
    }
    show(sum);                       /* 1+2+4+5+7+8 = 27 */
    i = 0;
    do {
        i += 2;
    } while (i < 7);
    show(i);                         /* 8 */
    limit = 5;
    while (counter < limit)
        counter++;
    show(counter);                   /* 5 */
    show(counter++);                 /* 5 */
    show(++counter);                 /* 7 */
    putchar('\n');

    show(1 && 0);                    /* 0 */
    show(0 || 2);                    /* 1 */
    show(!5);                        /* 0 */
    show(~5);                        /* -6 */
    show(6 & 3);                     /* 2 */
    show(6 | 3);                     /* 7 */
    show(6 ^ 3);                     /* 5 */
    show(1 << 10);                   /* 1024 */
    show(-16 >> 2);                  /* -4 */
    show(3 < 5 == 1);                /* 1 */
    putchar('\n');

    {
        int x = 10;
        x *= 3;
        x -= 4;
        x /= 2;
        x %= 7;
        x <<= 3;
        x |= 1;
        show(x);                     /* ((10*3-4)/2)%7 = 6 -> 48 | 1 = 49 */
    }
    for (int k = 0, j = 10; k < j; k += 3, j--)
        sum = k * 100 + j;
    show(sum);                       /* k=6, j=8 -> 608 */
    putchar('\n');
    return 0;
}
