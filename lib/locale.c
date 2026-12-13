#include <locale.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>

/* The only locale is "C". */
char *setlocale(int category, const char *locale) {
    if (category < LC_ALL || category > LC_TIME)
        return NULL;
    if (!locale || !*locale || strcmp(locale, "C") == 0)
        return "C";
    return NULL;
}

/* The "C" locale's values: "." and empty strings, CHAR_MAX for the rest; allocated on first use */
struct lconv *__lconv;

struct lconv *localeconv(void) {
    char *e = "", **p;
    char *c;
    if (!__lconv) {
        __lconv = malloc(sizeof *__lconv);
        p = &__lconv->decimal_point;
        while (p <= &__lconv->currency_symbol)
            *p++ = e;
        __lconv->decimal_point = ".";
        __lconv->int_curr_symbol = e;
        for (c = &__lconv->frac_digits; c <= &__lconv->n_sign_posn; c++)
            *c = CHAR_MAX;
        for (c = &__lconv->int_frac_digits; c <= &__lconv->int_n_sign_posn; c++)
            *c = CHAR_MAX;
    }
    return __lconv;
}
