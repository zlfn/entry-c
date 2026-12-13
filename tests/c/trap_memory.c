#include <stdio.h>

int main(void) {
    char *s = "Hello, World!";
    int sum = 0;
    puts(s);
    while (s)
        sum += *s++;
    return sum;
}
