/* arrays: local and global, multidimensional, initializers, sizeof */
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

int primes[] = {2, 3, 5, 7, 11, 13};
int grid[3][4];
int partial[5] = {1, 2};

int total(int m[][4], int rows) {
    int i, j, s = 0;
    for (i = 0; i < rows; i++)
        for (j = 0; j < 4; j++)
            s += m[i][j];
    return s;
}

void bubble(int *v, int n) {
    int i, j;
    for (i = 0; i < n - 1; i++)
        for (j = 0; j < n - 1 - i; j++)
            if (v[j] > v[j + 1]) {
                int t = v[j];
                v[j] = v[j + 1];
                v[j + 1] = t;
            }
}

int main(void) {
    int i, j;
    int local[4][3] = {{1, 2, 3}, {4, 5, 6}, {7}};
    int v[] = {5, 3, 9, 1, 7, 2};
    int n = sizeof v / sizeof v[0];

    show(sizeof primes);         /* 6 */
    show(sizeof grid);           /* 12 */
    show(sizeof grid[0]);        /* 4 */
    show(sizeof(int[2][5]));     /* 10 */
    show(sizeof(int *));         /* 1 */
    show(n);                     /* 6 */
    show(partial[1] + partial[4]); /* 2 */
    putchar('\n');

    for (i = 0; i < 3; i++)
        for (j = 0; j < 4; j++)
            grid[i][j] = i * 10 + j;
    show(grid[2][3]);            /* 23 */
    show(total(grid, 3));        /* (0+1+2+3) + (10..13) + (20..23) = 6 + 46 + 86 = 138 */
    show(local[1][2]);           /* 6 */
    show(local[2][0] + local[2][1] + local[3][2]); /* 7 */
    show(*(*(local + 1) + 1));   /* 5 */
    putchar('\n');

    bubble(v, n);
    for (i = 0; i < n; i++)
        show(v[i]);              /* 1 2 3 5 7 9 */
    for (i = 0; i < 6; i++)
        show(primes[i] * primes[5 - i]); /* 26 33 35 35 33 26 */
    putchar('\n');
    return 0;
}
