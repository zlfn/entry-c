#include <stdio.h>
#include <stddef.h>
#include <limits.h>
#include <stdint.h>
#include <stdbool.h>
#include <iso646.h>
#include <stdalign.h>
#include <stdnoreturn.h>
#include <stdio.h>

#define LEVEL 3
#define STR(x) #x
#define XSTR(x) STR(x)
#define CAT(a, b) a ## b
#define SQUARE(x) ((x) * (x))
#define MAX(a, b) ((a) > (b) ? (a) : (b))

#if LEVEL > 2 && defined(MAX)
#define MODE "high"
#elif LEVEL > 1
#define MODE "mid"
#else
#define MODE "low"
#endif

#ifdef NOT_DEFINED
#error this must be skipped
#if 1
#endif
#else
#define SEEN 1
#endif

#ifndef SEEN
#define SEEN 0
#endif

#if !defined SEEN || (LEVEL * 2 != 6) || 1 / 1 != 1
#define CHECK 0
#else
#define CHECK 1
#endif

#undef LEVEL
#if defined(LEVEL)
#define LEFT 1
#else
#define LEFT 0
#endif

#pragma once

struct pair {
    char tag;
    int values[3];
    struct { int a, b; } inner;
};

_Static_assert(sizeof(int) == sizeof(unsigned), "int and unsigned differ");
_Static_assert(INT_MAX > 0 && UINT_MAX > INT_MAX, "limits");

noreturn void never(void);

int counter(void) {
    static bool flag = false;
    flag = !flag;
    return flag;
}

int main(void) {
    int CAT(var, 1) = 10;
    bool b = 5;
    bool c = 0;
    uint32_t u = UINT32_C(4000000000);
    int32_t i = INT32_MIN;
    size_t n = offsetof(struct pair, inner.b) - offsetof(struct pair, values);
    int arr[MAX(2, 3) == 3 ? 4 : 1];
    alignas(int) int aligned = (int)alignof(int);
    printf("%s %d %d %d\n", MODE, SEEN, CHECK, LEFT);
    printf("%s %s %s\n", STR(a + b), XSTR(LEFT), STR("q\\"));
    printf("%d %d %d\n", var1, SQUARE(var1 - 7), MAX(MAX(1, 9), 4));
    printf("%d %d %d\n", b, c, b + b);
    printf("%u %d %d\n", u, i == INT_MIN, INT_MAX);
    printf("%u %u\n", UINT_MAX, (unsigned)(n / sizeof(int)));
    printf("%d %d\n", (int)(sizeof(arr) / sizeof(arr[0])), aligned > 0);
    printf("%d %d %d\n", 1 and 0, 1 or 0, not 0);
    printf("%d ", counter());
    printf("%d\n", counter());
    printf("%d %d\n", __LINE__, true + 1);
    puts(__FILE__ ? "file" : "none");
    return 0;
}
