#include <stdio.h>

typedef int number;
typedef char *string;
typedef number pair[2];
typedef int (*binop)(int, int);

enum color { RED, GREEN = 5, BLUE, LAST = BLUE * 2 };
enum { ONE = 1, TWO };

extern int counter;
int counter;
int total = 10;
extern int total;
static int hidden = 3;

int add(int a, int b) { return a + b; }
static int mul(int a, int b) { return a * b; }

int next_id(void) {
    static int id = 100;
    return id++;
}

const char *name_of(enum color c) {
    switch (c) {
    case RED:
        return "red";
    case GREEN:
        return "green";
    case BLUE:
        return "blue";
    default:
        return "other";
    }
}

int classify(int n) {
    int score = 0;
    switch (n % 4) {
    case 0:
        score += 1;
    case 1:
        score += 10;
        break;
    case 2: {
        int k;
        for (k = 0; k < 3; k++) {
            if (k == 1)
                continue;
            score += 100;
        }
        break;
    }
    default:
        score = -1;
    }
    return score;
}

int find(int *a, int n, int key) {
    int i, j;
    for (i = 0; i < n; i++)
        for (j = 0; j < n; j++)
            if (a[i] + a[j] == key)
                goto found;
    return -1;
found:
    return i * 10 + j;
}

int main(void) {
    number x = 7;
    string s = "typedef";
    pair p = {3, 4};
    binop ops[2];
    int arr[5] = {1, 3, 5, 7, 9};
    int i;
    enum color c = BLUE;
    ops[0] = add;
    ops[1] = mul;
    printf("%d %s %d %d\n", x, s, p[0] + p[1], (int)(sizeof(pair) / sizeof(int)));
    printf("%d %d %d %d %d %d\n", RED, GREEN, BLUE, LAST, ONE, TWO);
    printf("%d %d\n", ops[0](6, 7), ops[1](6, 7));
    printf("%s %s %s\n", name_of(c), name_of(RED), name_of(LAST));
    for (i = 0; i < 6; i++)
        printf("%d ", classify(i));
    printf("\n");
    i = next_id();
    printf("%d ", i);
    i = next_id();
    printf("%d ", i);
    printf("%d\n", next_id());
    counter += 5;
    printf("%d %d %d\n", counter, total, hidden);
    printf("%d %d\n", find(arr, 5, 12), find(arr, 5, 100));
    {
        typedef int inner;
        enum { LOCAL = 42 };
        inner v = LOCAL;
        extern int total;
        int number = 9;
        printf("%d %d %d\n", v, total, number);
    }
    i = 0;
again:
    i++;
    if (i < 3)
        goto again;
    switch (i) {
    case 3:
        printf("three\n");
    }
    {
        int *self = (int *)&self;
        int size = sizeof size + sizeof *self;
        printf("%d %d\n", self == (int *)&self, size == 2 * (int)sizeof(int));
    }
    return 0;
}
