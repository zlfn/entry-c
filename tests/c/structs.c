#include <stdio.h>
#include <stdarg.h>

struct point {
    int x, y;
};

typedef struct {
    struct point min, max;
    char name[8];
} rect;

union number {
    int i;
    unsigned u;
    char c;
};

struct node {
    int value;
    struct node *next;
};

struct point origin;
struct point corner = {3, 4};
rect boxes[2] = {{{0, 0}, {2, 3}, "first"}, {{1, 1}, {5, 5}, "second"}};

struct point make(int x, int y) {
    struct point p;
    p.x = x;
    p.y = y;
    return p;
}

struct point add(struct point a, struct point b) {
    struct point r = {a.x + b.x, a.y + b.y};
    return r;
}

int area(rect r) {
    return (r.max.x - r.min.x) * (r.max.y - r.min.y);
}

void grow(rect *r, int d) {
    r->max.x += d;
    r->max.y += d;
}

int sum_list(struct node *n) {
    int s = 0;
    for (; n; n = n->next)
        s += n->value;
    return s;
}

int sum_points(int n, ...) {
    va_list ap;
    int s = 0;
    va_start(ap, n);
    while (n-- > 0) {
        struct point p = va_arg(ap, struct point);
        s += p.x * 10 + p.y;
    }
    va_end(ap);
    return s;
}

int main(void) {
    struct point a = make(1, 2), b;
    struct node n3 = {3, 0}, n2 = {2, &n3}, n1 = {1, &n2};
    union number num;
    rect r = boxes[1];
    struct point *pp = &corner;
    int i;
    b = a;
    b.x = 10;
    printf("%d %d %d %d\n", a.x, a.y, b.x, b.y);
    a = add(a, corner);
    printf("%d %d %d %d\n", a.x, a.y, origin.x, add(make(5, 6), b).y);
    printf("%d %d %s %d\n", area(boxes[0]), area(r), boxes[1].name, (int)(sizeof(struct point) / sizeof(int)));
    grow(&r, 2);
    printf("%d %d %d\n", r.max.x, r.max.y, boxes[1].max.x);
    printf("%d %d\n", pp->x, (*pp).y);
    printf("%d\n", sum_list(&n1));
    num.u = 4294967295u;
    printf("%u %d\n", num.u, (int)(sizeof(union number) / sizeof(int)));
    num.i = 5;
    printf("%u\n", num.u);
    for (i = 0; i < 2; i++)
        boxes[i].min = make(i, i * 2);
    printf("%d %d %d\n", boxes[1].min.x, boxes[1].min.y, boxes[0].max.y);
    printf("%d\n", sum_points(2, make(1, 2), make(3, 4)));
    {
        struct local { int a[3]; struct point p; } l = {{7, 8, 9}, {1}};
        struct local m;
        m = l;
        m.a[1] = 0;
        printf("%d %d %d %d %d\n", l.a[1], m.a[0], m.a[1], m.p.x, m.p.y);
    }
    return 0;
}
