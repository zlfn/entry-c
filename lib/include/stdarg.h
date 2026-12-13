#define va_list __builtin_va_list
#define va_start(ap, last) ((ap) = __va_area)
#define va_arg(ap, type) (*(type *)(((ap) += sizeof(type)) - sizeof(type)))
#define va_end(ap) ((void)0)
#define va_copy(dest, src) ((dest) = (src))
