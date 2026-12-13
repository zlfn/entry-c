#include <stdio.h>
#include <stdarg.h>
#include <stddef.h>
struct flags {
    unsigned a : 3;
    int b : 5;
    unsigned : 2;
    _Bool c : 1;
    unsigned : 0;
    unsigned d : 32;
    int e : 4;
};
struct shape {
    int kind;
    union {
        struct { int w, h; };
        int r;
    };
    int tail;
};
struct buf {
    int n;
    int data[];
};
struct pt { int x, y; };
static _Thread_local int counter = 3;
struct flags gf = {5, -3, 1, 123456, -8};
struct shape gs = {2, .r = 7, .tail = 1};
int old_style(a, b, s)
    int a, b;
    char *s;
{
    return a * 10 + b + s[0];
}
int fill(int v[static 3], int n) { int i; for (i = 0; i < n; i++) v[i] = i * n; return v[2]; }
long long vsum(int n, ...) {
    va_list ap;
    long long s = 0;
    va_start(ap, n);
    while (n--)
        s += va_arg(ap, long long);
    va_end(ap);
    return s;
}
struct pt vmax(int n, ...) {
    va_list ap;
    struct pt best = {-1, -1}, p;
    va_start(ap, n);
    while (n--) {
        p = va_arg(ap, struct pt);
        if (p.x > best.x)
            best = p;
    }
    va_end(ap);
    return best;
}
long long wide_first(long long a, ...) { return a; }
int main(void) {
    struct flags f = {.b = -1, .a = 9};
    struct shape s = {1, {{3, 4}}, 9};
    struct pt p = {1, 2}, q = {3, 4}, r;
    int arr[3], i;
    static struct { int n; int d[]; } *fb;
    printf("%d %d %d %d %d %u\n", f.a, f.b, f.c, f.e, (int)(sizeof(struct flags) / sizeof(int)), f.d);
    f.a = 13;
    f.b = 17;
    f.c = 5;
    f.e = 7;
    f.d = 4000000000u;
    printf("%d %d %d %d %u\n", f.a, f.b, f.c, f.e, f.d);
    f.a++;
    f.b += 20;
    --f.e;
    printf("%d %d %d %d\n", f.a, f.b, f.e, f.a - 10);
    printf("%d %d %d %d %u\n", gf.a, gf.b, gf.c, gf.e, gf.d);
    printf("%d %d %d %d | %d %d %d\n", s.kind, s.w, s.h, s.tail, gs.kind, gs.r, gs.tail);
    s.r = 11;
    printf("%d %d %d\n", s.w, (int)(offsetof(struct shape, h) / sizeof(int)), (int)(offsetof(struct shape, tail) / sizeof(int)));
    printf("%d %d\n", (int)(sizeof(struct buf) / sizeof(int)), (int)(offsetof(struct buf, data) / sizeof(int)));
    printf("%d ", counter++);
    printf("%d\n", counter);
    printf("%d %d\n", old_style(1, 2, "A"), fill(arr, 3));
    printf("%lld %lld\n", vsum(3, 1LL << 40, 2LL, -3LL), wide_first(5LL, 1, 2));
    r = vmax(3, p, q, (struct pt){2, 9});
    printf("%d %d\n", r.x, r.y);
    i = 0;
    r = i ? p : q;
    printf("%d %d ", r.x, r.y);
    r = !i ? p : (struct pt){0, 0};
    printf("%d %d %d\n", r.x, r.y, (i ? p : q).y);
    return 0;
}
