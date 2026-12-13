/* pointers, address-of, pointer arithmetic, function pointers */
#include <stdio.h>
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

void swap(int *a, int *b) {
    int t = *a;
    *a = *b;
    *b = t;
}

int g = 5;
int *gp = &g;

int sum(int *p, int n) {
    int s = 0;
    while (n-- > 0)
        s += *p++;
    return s;
}

int twice(int x) { return 2 * x; }
int square(int x) { return x * x; }

int apply(int (*f)(int), int x) {
    return f(x);
}

int main(void) {
    int x = 1, y = 2;
    int *p = &x;
    int **pp = &p;
    int a[5] = {10, 20, 30, 40, 50};
    int *q;
    int (*fp)(int);

    swap(&x, &y);
    show(x);                     /* 2 */
    show(y);                     /* 1 */
    *p = 7;
    show(x);                     /* 7 */
    **pp = 8;
    show(x);                     /* 8 */
    *gp += 10;
    show(g);                     /* 15 */
    putchar('\n');

    q = a;
    show(*(q + 2));              /* 30 */
    q += 3;
    show(*q);                    /* 40 */
    show(q - a);                 /* 3 */
    show(q[-1]);                 /* 30 */
    show(*--q);                  /* 30 */
    show(*q++);                  /* 30 */
    show(*q);                    /* 40 */
    show(q > a);                 /* 1 */
    show(sum(a, 5));             /* 150 */
    show(sum(&a[1], 3));         /* 90 */
    putchar('\n');

    fp = twice;
    show(fp(21));                /* 42 */
    fp = &square;
    show((*fp)(9));              /* 81 */
    show(apply(twice, 50));      /* 100 */
    show(apply(square, 12));     /* 144 */
    show(p != 0);                /* 1 */
    show(!q);                    /* 0 */
    putchar('\n');
    return 0;
}
