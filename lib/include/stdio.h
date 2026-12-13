#define EOF (-1)
#define NULL ((void *)0)
#define BUFSIZ 256
#define FILENAME_MAX 64
#define FOPEN_MAX 3
#define L_tmpnam 16
#define TMP_MAX 25
#define SEEK_SET 0
#define SEEK_CUR 1
#define SEEK_END 2
#define _IOFBF 0
#define _IOLBF 1
#define _IONBF 2
typedef unsigned int size_t;
typedef int fpos_t;
typedef struct __file { int fd; int eof; } FILE;
extern FILE __stdin, __stdout, __stderr;
#define stdin (&__stdin)
#define stdout (&__stdout)
#define stderr (&__stderr)
int putchar(int c);
int getchar(void);
int puts(const char *s);
int printf(const char *format, ...);
int vprintf(const char *format, __builtin_va_list arg);
int fprintf(FILE *stream, const char *format, ...);
int vfprintf(FILE *stream, const char *format, __builtin_va_list arg);
int sprintf(char *s, const char *format, ...);
int vsprintf(char *s, const char *format, __builtin_va_list arg);
int snprintf(char *s, size_t n, const char *format, ...);
int vsnprintf(char *s, size_t n, const char *format, __builtin_va_list arg);
int scanf(const char *format, ...);
int vscanf(const char *format, __builtin_va_list arg);
int sscanf(const char *s, const char *format, ...);
int vsscanf(const char *s, const char *format, __builtin_va_list arg);
int fscanf(FILE *stream, const char *format, ...);
int vfscanf(FILE *stream, const char *format, __builtin_va_list arg);
int fputc(int c, FILE *stream);
int putc(int c, FILE *stream);
int fputs(const char *s, FILE *stream);
int fgetc(FILE *stream);
int getc(FILE *stream);
int ungetc(int c, FILE *stream);
char *fgets(char *s, int n, FILE *stream);
size_t fwrite(const void *ptr, size_t size, size_t n, FILE *stream);
size_t fread(void *ptr, size_t size, size_t n, FILE *stream);
int fflush(FILE *stream);
int feof(FILE *stream);
int ferror(FILE *stream);
void clearerr(FILE *stream);
void perror(const char *s);
FILE *fopen(const char *name, const char *mode);
int fclose(FILE *stream);
int remove(const char *name);
int rename(const char *from, const char *to);
FILE *tmpfile(void);
char *tmpnam(char *s);
FILE *freopen(const char *name, const char *mode, FILE *stream);
void setbuf(FILE *stream, char *buf);
int setvbuf(FILE *stream, char *buf, int mode, size_t size);
int fgetpos(FILE *stream, fpos_t *pos);
int fsetpos(FILE *stream, const fpos_t *pos);
int fseek(FILE *stream, long offset, int whence);
long ftell(FILE *stream);
void rewind(FILE *stream);
