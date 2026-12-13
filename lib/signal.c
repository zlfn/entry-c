#include <signal.h>
#include <stdlib.h>

/* Handlers for signals 1..15, allocated by the first signal(); all SIG_DFL until then. Signals only come
   from raise. */
__sighandler_t *__sig;

__sighandler_t signal(int sig, __sighandler_t func) {
    __sighandler_t old;
    int i;
    if (sig < 1 || sig > 15)
        return SIG_ERR;
    if (!__sig) {
        __sig = malloc(16 * sizeof *__sig);
        if (!__sig)
            return SIG_ERR;
        for (i = 0; i < 16; i++)
            __sig[i] = SIG_DFL;
    }
    old = __sig[sig];
    __sig[sig] = func;
    return old;
}

/* The default action ends the program with exit code 128 + sig. */
int raise(int sig) {
    __sighandler_t h = SIG_DFL;
    if (sig < 1 || sig > 15)
        return -1;
    if (__sig) {
        h = __sig[sig];
        __sig[sig] = SIG_DFL;
    }
    if (h == SIG_IGN)
        return 0;
    if (h == SIG_DFL)
        _Exit(128 + sig);
    h(sig);
    return 0;
}
