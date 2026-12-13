#include <string.h>

void *memcpy(void *dst, const void *src, size_t n) {
    char *d = dst;
    const char *s = src;
    while (n--)
        *d++ = *s++;
    return dst;
}

void *memmove(void *dst, const void *src, size_t n) {
    char *d = dst;
    const char *s = src;
    if (d < s) {
        while (n--)
            *d++ = *s++;
    } else {
        d += n;
        s += n;
        while (n--)
            *--d = *--s;
    }
    return dst;
}

void *memset(void *p, int c, size_t n) {
    char *d = p;
    while (n--)
        *d++ = c;
    return p;
}

int memcmp(const void *a, const void *b, size_t n) {
    const unsigned char *x = a, *y = b;
    while (n--) {
        if (*x != *y)
            return *x < *y ? -1 : 1;
        x++;
        y++;
    }
    return 0;
}

void *memchr(const void *p, int c, size_t n) {
    const unsigned char *s = p;
    while (n--) {
        if (*s == (unsigned char)c)
            return (void *)s;
        s++;
    }
    return NULL;
}

size_t strlen(const char *s) {
    const char *p = s;
    while (*p)
        p++;
    return p - s;
}

char *strcpy(char *dst, const char *src) {
    char *d = dst;
    while ((*d++ = *src++))
        ;
    return dst;
}

char *strncpy(char *dst, const char *src, size_t n) {
    char *d = dst;
    while (n && *src) {
        *d++ = *src++;
        n--;
    }
    while (n--)
        *d++ = 0;
    return dst;
}

char *strcat(char *dst, const char *src) {
    strcpy(dst + strlen(dst), src);
    return dst;
}

char *strncat(char *dst, const char *src, size_t n) {
    char *d = dst + strlen(dst);
    while (n-- && *src)
        *d++ = *src++;
    *d = 0;
    return dst;
}

int strcmp(const char *a, const char *b) {
    while (*a && *a == *b) {
        a++;
        b++;
    }
    if (*a == *b)
        return 0;
    return (unsigned char)*a < (unsigned char)*b ? -1 : 1;
}

int strncmp(const char *a, const char *b, size_t n) {
    while (n && *a && *a == *b) {
        a++;
        b++;
        n--;
    }
    if (n == 0 || *a == *b)
        return 0;
    return (unsigned char)*a < (unsigned char)*b ? -1 : 1;
}

int strcoll(const char *a, const char *b) {
    return strcmp(a, b);
}

size_t strxfrm(char *dst, const char *src, size_t n) {
    size_t len = strlen(src);
    if (len < n)
        strcpy(dst, src);
    return len;
}

char *strchr(const char *s, int c) {
    while (*s != (char)c) {
        if (!*s)
            return NULL;
        s++;
    }
    return (char *)s;
}

char *strrchr(const char *s, int c) {
    const char *r = NULL;
    do {
        if (*s == (char)c)
            r = s;
    } while (*s++);
    return (char *)r;
}

char *strstr(const char *s, const char *t) {
    size_t n = strlen(t);
    if (n == 0)
        return (char *)s;
    while (*s) {
        if (*s == *t && strncmp(s, t, n) == 0)
            return (char *)s;
        s++;
    }
    return NULL;
}

size_t strspn(const char *s, const char *set) {
    size_t n = 0;
    while (s[n] && strchr(set, s[n]))
        n++;
    return n;
}

size_t strcspn(const char *s, const char *set) {
    size_t n = 0;
    while (s[n] && !strchr(set, s[n]))
        n++;
    return n;
}

char *strpbrk(const char *s, const char *set) {
    s += strcspn(s, set);
    return *s ? (char *)s : NULL;
}

char *__strtok_next;

char *strtok(char *s, const char *delim) {
    char *end;
    if (!s)
        s = __strtok_next;
    if (!s)
        return NULL;
    s += strspn(s, delim);
    if (!*s) {
        __strtok_next = NULL;
        return NULL;
    }
    end = s + strcspn(s, delim);
    if (*end) {
        *end = 0;
        __strtok_next = end + 1;
    } else {
        __strtok_next = NULL;
    }
    return s;
}

char *strerror(int e) {
    if (e == 0)
        return "Success";
    if (e == 33)
        return "Numerical argument out of domain";
    if (e == 34)
        return "Numerical result out of range";
    if (e == 84)
        return "Invalid or incomplete multibyte or wide character";
    return "Unknown error";
}
