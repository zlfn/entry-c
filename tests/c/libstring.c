#include <stdio.h>
#include <string.h>
#include <ctype.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>

struct item { int key; const char *name; };

int by_key(const void *a, const void *b) {
    const struct item *x = a, *y = b;
    return x->key - y->key;
}

int cmp_int(const void *a, const void *b) {
    int x = *(const int *)a, y = *(const int *)b;
    return (x > y) - (x < y);
}

int main(void) {
    char buf[64], *p, *tok;
    int nums[10] = {5, -3, 9, 0, 12, 7, -8, 1, 4, 2};
    struct item items[4] = {{30, "c"}, {10, "a"}, {40, "d"}, {20, "b"}};
    int i, key, *found;
    char *end;
    int *heap[20];
    long total = 0;

    strcpy(buf, "Hello");
    strcat(buf, ", World");
    printf("%s %d %d\n", buf, (int)strlen(buf), (int)strlen(""));
    printf("%d %d %d %d\n", strcmp("abc", "abd") < 0, strcmp("b", "a") > 0, strcmp("x", "x"), strncmp("abcd", "abzz", 2));
    printf("%s|%s|%s\n", strchr(buf, 'o'), strrchr(buf, 'o'), strstr(buf, "Wor"));
    printf("%d %d %s\n", (int)strspn("aabbcx", "ab"), (int)strcspn("hello", "lo"), strpbrk("hello", "ol"));
    printf("%d %d\n", strchr(buf, 'z') == NULL, strstr(buf, "") == buf);
    memset(buf, 'x', 5);
    buf[5] = 0;
    printf("%s ", buf);
    memcpy(buf, "abcdef", 7);
    memmove(buf + 2, buf, 4);
    printf("%s %d %d\n", buf, memcmp("ab", "ac", 2) < 0, *(char *)memchr("hello", 'l', 5));
    strncpy(buf, "hi", 5);
    printf("%s %d ", buf, buf[4]);
    strcpy(buf, "ab");
    strncat(buf, "cdef", 2);
    printf("%s\n", buf);
    strcpy(buf, "  one, two;;three  ");
    for (tok = strtok(buf, " ,;"); tok; tok = strtok(NULL, " ,;"))
        printf("[%s]", tok);
    printf("\n");

    for (i = 0; i < 128; i++) {
        key = !!isalpha(i) + 2 * !!isdigit(i) + 4 * !!isspace(i) + 8 * !!ispunct(i) + 16 * !!isupper(i)
              + 32 * !!isxdigit(i) + 64 * !!iscntrl(i) + 128 * !!isprint(i);
        total = total * 3 + key;
        total %= 1000003;
    }
    printf("%ld %c %c %c\n", total, toupper('q'), tolower('Q'), toupper('1'));

    printf("%d %d %d\n", atoi("  42abc"), atoi("-17"), atoi("x"));
    printf("%ld ", strtol("0x1fZ", &end, 16));
    printf("%s ", end);
    printf("%ld %ld %ld\n", strtol("0777", NULL, 0), strtol("0x10", NULL, 0), strtol("z", NULL, 36));
    errno = 0;
    printf("%d ", strtol("99999999999999999999", NULL, 10) == LONG_MAX);
    printf("%d ", errno == ERANGE);
    printf("%lu %lld %llu\n", strtoul("4294967295", NULL, 10), strtoll("-9223372036854775808", NULL, 10),
           strtoull("18446744073709551615", NULL, 10));
    printf("%g %g %g %g\n", strtod("3.25", NULL), atof("-1e3"), strtod("0x1.8p1", NULL), strtod(".5e-2", &end));
    printf("%g %g %d\n", strtod("123456789012345678", NULL), strtod("1e-300", NULL), strtod("0.1", NULL) == 0.1);
    printf("%d %d %ld %lld\n", abs(-5), div(17, 5).quot, ldiv(-17, 5).rem, llabs(-123456789012LL));

    qsort(nums, 10, sizeof nums[0], cmp_int);
    for (i = 0; i < 10; i++)
        printf("%d ", nums[i]);
    key = 7;
    found = bsearch(&key, nums, 10, sizeof nums[0], cmp_int);
    printf("| %d %d\n", found ? (int)(found - nums) : -1, bsearch(&key, nums, 0, sizeof nums[0], cmp_int) == NULL);
    qsort(items, 4, sizeof items[0], by_key);
    for (i = 0; i < 4; i++)
        printf("%s", items[i].name);
    printf("\n");

    srand(1);
    for (i = 0; i < 3; i++)
        printf("%d ", rand());
    srand(42);
    for (i = 0; i < 3; i++)
        printf("%d ", rand() % 100);
    srand(4000000000u);
    printf("%d\n", rand());

    for (i = 0; i < 20; i++) {
        heap[i] = malloc((i % 5 + 1) * sizeof(int));
        heap[i][0] = i;
    }
    for (i = 0; i < 20; i += 2)
        free(heap[i]);
    for (i = 0; i < 20; i += 2) {
        heap[i] = calloc(3, sizeof(int));
        heap[i][0] = i * 100 + heap[i][2];
    }
    key = 0;
    for (i = 0; i < 20; i++)
        key += heap[i][0];
    heap[0] = realloc(heap[0], 50 * sizeof(int));
    heap[0][49] = 1;
    printf("%d %d %d\n", key, heap[0][0], heap[0][49]);
    for (i = 0; i < 20; i++)
        free(heap[i]);
    p = malloc(100);
    printf("%d\n", p != NULL);
    return 0;
}
