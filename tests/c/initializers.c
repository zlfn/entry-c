#include <stdio.h>
struct pt { int x, y; };
struct line { struct pt a, b; int w; };
union u { int i; double d; char c[4]; };
int later(int);
int (*ops[3])(int) = {later, 0, later};
struct pt gp = {.y = 5};
int ga[10] = {[3] = 3, 4, [8] = 8};
int gm[2][3] = {1, 2, 3, 4};
struct line gl = {1, 2, 3, 4, 5};
struct line gl2 = {.b.y = 9, 7};
union u gu = {.d = 2.5};
char gs[] = {"hey"};
int *gcl = (int[]){7, 8, 9};
struct pt *gpp = &(struct pt){.x = 11};
int later(int v) { return v * 10; }
int sum(int *p, int n) { int s = 0; while (n--) s += *p++; return s; }
struct pt mk(int x) { struct pt p = {x, x + 1}; return p; }
int main(void) {
    struct pt p = {.y = 2, .x = 1};
    int a[6] = {[4] = 4, 5, [1] = 1};
    int m[2][2] = {1, 2, 3};
    struct line l = {{1, 2}, 3, 4, .w = 9};
    struct line l2 = {p, mk(5), 6};
    int u[] = {1, [5] = 6, 7};
    char s[8] = "ab";
    struct pt arr[3] = {[2].y = 22, [0] = {1, 1}};
    union u lu = {.c = {1, 2}};
    int big[40] = {[39] = 1};
    int i, t = 0;
    int *q = (int[]){1, 2, 3};
    printf("%d %d | %d %d %d %d %d %d\n", p.x, p.y, a[0], a[1], a[4], a[5], m[0][1], m[1][0]);
    printf("%d %d %d %d %d | %d %d %d %d %d\n", l.a.x, l.a.y, l.b.x, l.b.y, l.w, l2.a.x, l2.a.y, l2.b.x, l2.b.y, l2.w);
    printf("%d %d %d %d | %d %d %d\n", (int)(sizeof u / sizeof u[0]), u[0], u[5], u[6], s[0], s[2], s[7]);
    printf("%d %d %d %d | %d %d\n", arr[0].x, arr[1].y, arr[2].x, arr[2].y, lu.c[0], lu.c[1]);
    for (i = 0; i < 40; i++) t += big[i];
    printf("%d %d %d\n", t, sum(q, 3), sum((int[]){4, 5}, 2));
    printf("%d %d\n", ((struct pt){3, 4}).y, (&(struct pt){.y = 6})->y);
    printf("%d %d %d | %d %d %d %d\n", ops[0](1), ops[1] == 0, ops[2](2), gp.x, gp.y, ga[3], ga[4]);
    printf("%d %d %d %d | %d %d %d %d %d\n", ga[8], ga[9], gm[1][0], gm[1][2], gl.a.x, gl.b.y, gl.w, gl2.b.y, gl2.w);
    printf("%g %s %d %d %d\n", gu.d, gs, gcl[1], gpp->x, gpp->y);
    return 0;
}
