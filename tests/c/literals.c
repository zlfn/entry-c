#include <stdio.h>
#include <stddef.h>
#include <uchar.h>
#define TYPE(x) _Generic((x), int: "int", unsigned int: "unsigned", double: "double", char *: "char *", \
                         default: "other")
#define DEF_FIRST(x) _Generic((x), default: 0, long long: 64, int: 32)
int twice(int x) { return 2 * x; }
int main(void) {
    wchar_t w[] = L"h\u00e9llo";
    char16_t s16[] = u"a\U0001F600";
    char32_t s32[] = U"\U0001F600z";
    char u8s[] = u8"\u00e9!";
    char cat[] = "ab" "cd";
    wchar_t wc = L'\u4e00';
    char16_t c16 = u'\u00ff';
    int i;
    printf("%d %d %d %d\n", (int)(sizeof w / sizeof w[0]), w[1], w[5], (int)wc);
    printf("%d %x %x %x\n", (int)(sizeof s16 / sizeof s16[0]), s16[0], s16[1], s16[2]);
    printf("%d %x %x | %u\n", (int)(sizeof s32 / sizeof s32[0]), s32[0], s32[1], c16);
    for (i = 0; u8s[i]; i++)
        printf("%x ", u8s[i] & 255);
    printf("| %s\n", cat);
    printf("%s %s %s %s %s\n", TYPE(1), TYPE(1u), TYPE(2.0), TYPE("x"), TYPE(1LL));
    printf("%d %d %d\n", DEF_FIRST(1), DEF_FIRST(1LL), DEF_FIRST(1.0));
    printf("%d\n", _Generic(twice, int (*)(int): twice, default: 0)(21));
    return 0;
}
