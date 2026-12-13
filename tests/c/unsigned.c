#include <stdio.h>

unsigned int g = 4000000000u;
unsigned int table[3] = {-1, 0x80000000, 7};
int back = 0xFFFFFFFF;

unsigned int twice(unsigned int x) { return x * 2; }
int as_int(int x) { return x; }

unsigned int hash(const char *s) {
    unsigned int h = 2166136261u;
    while (*s) {
        h ^= *s++;
        h *= 16777619;
    }
    return h;
}

int main(void) {
    unsigned int a = 3000000000u, b = 2000000000;
    unsigned u = -1;
    unsigned char uc = 200;
    int i = -1, n;
    unsigned int x;
    printf("%u %u %u\n", a + b, a - b - a, a * 3);
    printf("%u %u %u\n", a / 7, a % 7, u >> 28);
    printf("%u %u %u %u\n", u & 0xF0F0, a | 1, a ^ b, 1u << 31);
    printf("%d %d %d\n", i < 1u, -1 < 1, u == i);
    printf("%u %u %d\n", -u, ~a, -(int)u);
    printf("%u %u %u\n", g, table[0], table[1] + table[2]);
    printf("%d %d %u\n", back, (int)g, (unsigned)-5);
    printf("%u %u\n", twice(3000000000u), twice(-1));
    printf("%d %d\n", as_int(4294967295u), as_int(a));
    x = 4294967295u;
    x++;
    printf("%u ", x);
    x--;
    printf("%u ", x);
    x += 10;
    printf("%u ", x);
    x -= 20;
    printf("%u\n", x);
    n = sizeof(char) - 2;
    printf("%d %u %d\n", n, uc, i > sizeof(int) ? 1 : 0);
    printf("%u %u\n", hash("entry"), hash("c"));
    printf("%u %u\n", i ? a : 5, 0x7FFFFFFF + 1u);
    switch (u) {
    case 4294967295u:
        printf("max\n");
        break;
    default:
        printf("other\n");
    }
    for (x = 3; x != -1u; x--)
        printf("%u", x);
    printf("\n");
    return 0;
}
