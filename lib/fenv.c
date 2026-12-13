#include <fenv.h>

/* There are no floating-point exception flags and the only rounding direction is to nearest. */
const fenv_t __fe_dfl_env = 0;

int feclearexcept(int excepts) {
    return excepts != 0;
}

int fegetexceptflag(fexcept_t *flagp, int excepts) {
    *flagp = 0;
    return excepts != 0;
}

int feraiseexcept(int excepts) {
    return excepts != 0;
}

int fesetexceptflag(const fexcept_t *flagp, int excepts) {
    return excepts != 0;
}

int fetestexcept(int excepts) {
    return 0;
}

int fegetround(void) {
    return FE_TONEAREST;
}

int fesetround(int round) {
    return round != FE_TONEAREST;
}

int fegetenv(fenv_t *envp) {
    *envp = 0;
    return 0;
}

int feholdexcept(fenv_t *envp) {
    *envp = 0;
    return 0;
}

int fesetenv(const fenv_t *envp) {
    return 0;
}

int feupdateenv(const fenv_t *envp) {
    return 0;
}
