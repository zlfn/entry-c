/* string literals, char arrays and string functions written in C */
#include <stdio.h>
char greeting[] = "Hello";
char *names[] = {"alpha", "beta", "gamma"};

int my_strlen(char *s) {
    int n = 0;
    while (*s++)
        n++;
    return n;
}

void my_puts(char *s) {
    while (*s)
        putchar(*s++);
    putchar('\n');
}

void my_strcpy(char *d, char *s) {
    while ((*d++ = *s++) != 0)
        ;
}

int my_strcmp(char *a, char *b) {
    while (*a && *a == *b) {
        a++;
        b++;
    }
    return *a - *b;
}

void print_int(int n) {
    if (n >= 10)
        print_int(n / 10);
    putchar('0' + n % 10);
}

int main(void) {
    char buf[32];
    char word[] = "entry";
    int i;

    my_puts(greeting);
    my_puts("tab:\there, quote:\" backslash:\\ hex:\x41 oct:\102");
    my_puts("adjacent " "literals " "join");
    print_int(my_strlen("twelve chars"));
    putchar(' ');
    print_int(sizeof greeting);
    putchar(' ');
    print_int(sizeof "abc");
    putchar('\n');

    my_strcpy(buf, greeting);
    buf[5] = ',';
    buf[6] = ' ';
    my_strcpy(buf + 7, word);
    my_puts(buf);
    for (i = 0; i < 3; i++)
        my_puts(names[i]);
    print_int(my_strcmp(names[0], names[1]) < 0);
    print_int(my_strcmp("same", "same") == 0);
    print_int(names[2][1] == 'a');
    putchar('\n');
    word[0] = 'E';
    my_puts(word);
    return 0;
}
