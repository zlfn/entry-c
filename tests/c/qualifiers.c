/* qualifiers, pointer conversions, UCN identifiers, #include with a macro, tentative arrays */
#define HEADER <stdio.h>
#include HEADER
#include <stdlib.h>
#define T(x) _Generic((x), int *: "int*", const int *: "cint*", volatile int *: "vint*", int: "int", default: "other")

int tentative[];
int caf\u00e9 = 3;

struct S { const char *name; int v; };
const struct S table[] = {{"one", 1}, {"two", 2}};

int cmp(const void *a, const void *b) { return *(const int *)a - *(const int *)b; }
int twice(const int x) { return 2 * x; }
int twice(int x);

int main(void) {
    const int c = 4; int v = 5; volatile int w = 6;
    const int *p = &v; int *const q = &v; const volatile int *r = p;
    void *any = q; int *back = any;
    int xs[4] = {4, 1, 3, 2};
    qsort(xs, 4, sizeof xs[0], cmp);
    *q = 7;
    tentative[0] = 8;
    const struct S *s = &table[1];
    printf("%s %s %s %s %s\n", T(p), T(&v), T(&w), T(c), T(&table[0].v));
    printf("%d %d %d %d %d %d\n", *p, *r, *back, xs[0], xs[3], tentative[0]);
    printf("%s %d %d %d\n", s->name, twice(s->v), caf\u00E9, p == back && (void *)p == any);
    return 0;
}
