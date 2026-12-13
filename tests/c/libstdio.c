#include <stdio.h>
#include <string.h>
#include <assert.h>

int main(void) {
    char buf[80], word[20], rest[40];
    int a, b, n, k;
    unsigned u;
    long long big;
    double d;
    char c;

    n = sprintf(buf, "%d-%s-%5.2f|%x", 42, "ab", 3.14159, 255);
    printf("%s %d\n", buf, n);
    n = snprintf(buf, 8, "%s", "truncated text");
    printf("%s %d %d\n", buf, n, snprintf(NULL, 0, "%d", 12345));
    n = sscanf("  12 abc 3.5 0x1f -7", "%d %s %lf %x %d", &a, word, &d, &u, &b);
    printf("%d %d %s %g %u %d\n", n, a, word, d, u, b);
    n = sscanf("key=value;rest", "%[^=]=%[^;];%s", word, rest, buf);
    printf("%d [%s] [%s] [%s]\n", n, word, rest, buf);
    n = sscanf("12345678901234", "%lld", &big);
    printf("%d %lld\n", n, big);
    n = sscanf("abc", "%d", &a);
    printf("%d ", n);
    n = sscanf("", "%d", &a);
    printf("%d ", n);
    n = sscanf("10,20", "%d,%d%n", &a, &b, &k);
    printf("%d %d %d %d\n", n, a, b, k);
    n = sscanf("x 5", "%c %3d", &c, &a);
    printf("%d %c %d\n", n, c, a);

    n = scanf("%d %d", &a, &b);
    printf("read %d: %d + %d = %d\n", n, a, b, a + b);
    n = scanf("%19s %lf", word, &d);
    printf("read %d: %s %.3f\n", n, word, d);
    c = getchar();
    printf("after: %d\n", c);
    fgets(buf, sizeof buf, stdin);
    printf("line: %s", buf);
    c = getchar();
    ungetc(c, stdin);
    printf("peek %c ", c);
    n = scanf("%d", &a);
    printf("got %d %d\n", n, a);
    while ((n = scanf("%d", &a)) == 1)
        printf("<%d>", a);
    printf(" end %d %d\n", n, feof(stdin) != 0);

    fputs("fputs\n", stdout);
    fprintf(stdout, "%s %d\n", "fprintf", 7);
    putc('!', stdout);
    fputc('\n', stdout);
    fwrite("fwrite\n", 1, 7, stdout);
    assert(1 + 1 == 2);
    puts("done");
    return 0;
}
