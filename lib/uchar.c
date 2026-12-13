#include <uchar.h>
#include <errno.h>

/* The only locale is "C": a multibyte character is one char, whose value is the code point. A code point
   above 0xFFFF becomes a surrogate pair; the state keeps the half still to be returned or combined. */
mbstate_t __mbstate, __c16state;

size_t mbrtoc16(char16_t *pc16, const char *s, size_t n, mbstate_t *ps) {
    unsigned c;
    if (!ps)
        ps = &__mbstate;
    if (ps->__pending) {
        if (pc16)
            *pc16 = ps->__pending;
        ps->__pending = 0;
        return (size_t)-3;
    }
    if (!s)
        return 0;
    if (n == 0)
        return (size_t)-2;
    c = *s;
    if (c > 0xFFFF) {
        c -= 0x10000;
        ps->__pending = 0xDC00 + c % 1024;
        c = 0xD800 + c / 1024;
    }
    if (pc16)
        *pc16 = c;
    return c != 0;
}

size_t c16rtomb(char *s, char16_t c16, mbstate_t *ps) {
    if (!ps)
        ps = &__c16state;
    if (!s) {
        ps->__pending = 0;
        return 1;
    }
    if (c16 >= 0xD800 && c16 < 0xDC00) {
        ps->__pending = c16;
        return 0;
    }
    if (c16 >= 0xDC00 && c16 < 0xE000) {
        if (!ps->__pending) {
            errno = EILSEQ;
            return (size_t)-1;
        }
        *s = 0x10000 + (ps->__pending - 0xD800) * 1024 + (c16 - 0xDC00);
        ps->__pending = 0;
        return 1;
    }
    *s = c16;
    return 1;
}

size_t mbrtoc32(char32_t *pc32, const char *s, size_t n, mbstate_t *ps) {
    if (!s)
        return 0;
    if (n == 0)
        return (size_t)-2;
    if (pc32)
        *pc32 = *s;
    return *s != 0;
}

size_t c32rtomb(char *s, char32_t c32, mbstate_t *ps) {
    if (s)
        *s = c32;
    return 1;
}
