# C ABI

엔트리 C 컴파일러가 C 타입과 함수 호출을 [Entry ISA](isa.md)에 대응시키는 방법을 정리합니다.

## 타입

`long long`을 뺀 모든 값은 **그 타입에서의 수학적 값** 그대로 메모리 한 칸에 저장합니다.

| C 타입 | 값의 범위 | 비고 |
|---|---|---|
| `int`, `long`, `short`, `char`, `signed char` | `[-2^31, 2^31)` | 모두 32비트, `CHAR_BIT == 32` |
| `unsigned …` | `[0, 2^32)` | |
| `_Bool` | 0, 1 | |
| `long long`, `unsigned long long` | `[-2^63, 2^63)`, `[0, 2^64)` | 두 워드 |
| `float`, `double`, `long double` | 부동소수점 값 | 모두 같은 표현, 정밀도 53비트 |
| 포인터 | 데이터 주소 `1..N`, 또는 0 (NULL) | |
| 함수 포인터 | 코드 주소 | |

`long long` 값은 64비트 2의 보수 표현을 32비트씩 나눈 **두 워드(word pair)** 로, 연속한 두 칸에 하위 워드 `lo`, 상위 워드 `hi` 순서로 저장합니다. 두 워드는 모두 `[0, 2^32)`의 값이고, 값은 `lo + hi × 2^32`를 2^64로 나눈 나머지입니다(`long long`이면 2^63 이상을 음수로 읽음). 엔트리의 수는 2^53 미만의 정수까지만 정확하므로 64비트 값을 한 칸에 담지 않습니다. 두 워드가 모두 부호 없는 값이라서 `long long`과 `unsigned long long`의 표현이 같고, 둘 사이의 변환에는 명령이 필요 없습니다.

`sizeof`와 `_Alignof`는 `long long`을 뺀 모든 스칼라 타입(부동소수점 포함)에서 1이고, `sizeof(long long)`은 2입니다. `sizeof`의 결과 타입 `size_t`는 `unsigned int`입니다. `ptrdiff_t`, `intptr_t`는 `int`, `uintptr_t`는 `unsigned int`, `intmax_t`, `int64_t`는 `long long`, `uintmax_t`, `uint64_t`는 `unsigned long long`입니다. `int_least8_t`, `int_least16_t`처럼 폭이 32보다 작은 `least`, `fast` 타입은 gcc `-m32`와 같은 `signed char`, `short`, `unsigned char`, `unsigned short` 등이며, 정확한 폭의 `int8_t`, `int16_t`는 없습니다.

`unsigned char`와 `unsigned short`는 32비트라서 `int`로 모든 값을 나타낼 수 없으므로, 정수 승격에서 `unsigned int`가 됩니다.

`wchar_t`는 `long`, `char16_t`는 `unsigned short`, `char32_t`는 `unsigned int`입니다. 문자열 리터럴의 한 요소에는 다음 값이 들어갑니다.

| 리터럴 | 요소 타입 | 요소 값 |
|---|---|---|
| `"…"` | `char` | 글자의 코드(유니버설 문자 이름은 그 코드 포인트) |
| `u8"…"` | `char` | UTF-8 바이트 |
| `L"…"`, `U"…"` | `wchar_t`, `char32_t` | 코드 포인트 |
| `u"…"` | `char16_t` | UTF-16 코드 단위 |

배열과 구조체는 요소와 멤버를 빈칸 없이 연속한 칸에 차례로 둡니다. 공용체(`union`)는 모든 멤버가 첫 칸에서 시작하고, 크기는 가장 큰 멤버의 크기입니다. 이어지는 비트필드는 한 칸(32비트)을 낮은 비트부터 나눠 쓰고, 다음 비트필드가 남은 비트에 들어가지 않거나 폭 0인 비트필드가 오면 다음 칸으로 넘어갑니다. 칸의 값은 `[0, 2^32)`이고, `int` 비트필드는 부호 있는 값입니다. 유연 배열 멤버는 구조체 크기에 들어가지 않습니다. 공용체의 한 멤버로 저장한 값을 다른 타입의 멤버로 읽으면 저장된 수학적 값을 그대로 읽습니다.

## 연산

타입은 명령을 고르는 것으로 표현합니다.

| 연산 | 부호 있는 타입 | `unsigned` |
|---|---|---|
| `+ - *` | `ADD SUB MUL` | `ADDU SUBU MULU` |
| `& \| ^ <<` | `AND OR XOR SLL` | `ANDU ORU XORU SLLU` |
| `/ % >>` | `DIV REM SR` | `DIV REM SR` |
| 비교 | `Scc`, `Bcc` | `Scc`, `Bcc` |

한쪽이 부동소수점 타입이면 다른 쪽도 부동소수점으로 보고 `FADD`, `FSUB`, `FMUL`, `FDIV`를 쓰며, 비교는 정수와 같은 `Scc`, `Bcc`입니다. 정수 값은 그대로 부동소수점 값이 되므로 정수에서 부동소수점으로 바꾸는 명령은 없습니다.

각 명령에는 즉시값 형태(`ADDI`, `ADDUI` 등)도 있습니다. 부호가 섞인 비교는 C 규칙에 따라 컴파일러가 먼저 한쪽을 변환합니다.

| 변환 | 명령 |
|---|---|
| 부호 있음 → `unsigned` | `ADDUI rd, rs, 0` |
| `unsigned` → 부호 있음 | `SEXT rd, rs` (구현 정의 동작) |
| 부동소수점 → 정수 | `FTOI rd, rs` (0 쪽으로 버림). 대상이 `unsigned`면 이어서 `ADDUI rd, rd, 0` |
| 스칼라 → `_Bool` | `SNEI rd, rs, 0` |
| 같은 타입 복사 | `MV rd, rs` |

ISA에는 단항 연산 명령이 없습니다. C 단항 연산은 다음과 같이 번역합니다.

| C | 명령 |
|---|---|
| `-x` | `MULI rd, x, -1` (`unsigned`면 `MULUI`, 부동소수점이면 -1을 넣은 레지스터와 `FMUL`) |
| `~x` | `XORI rd, x, -1` (`unsigned`면 `XORUI`) |
| `!x` | `SEQI rd, x, 0` |

## long long 연산

`long long` 값은 두 레지스터 `r`, `r+1`(하위, 상위 워드)에 둡니다. 더하기, 빼기, 비트 연산, 비교는 워드 단위 명령으로 번역합니다.

| C | 명령 |
|---|---|
| `a + b` | `ADDU d, a, b` / `SLT c, d, b` (올림) / `ADDU d+1, a+1, b+1` / `ADDU d+1, d+1, c` |
| `a - b` | `SLT c, a, b` (빌림) / `SUBU d, a, b` / `SUBU d+1, a+1, b+1` / `SUBU d+1, d+1, c` |
| `a & b`, `\|`, `^` | 워드마다 `ANDU`, `ORU`, `XORU` |
| `a == b`, `!=` | 워드마다 `XORU`한 두 값을 `ORU`해서 0과 비교 |
| `a < b` 등 | `(ha < hb) + (ha == hb) × (a < b)`를 `SLT`, `SEQ`, `MUL`, `ADD`로 계산. `ha`, `hb`는 상위 워드이고, `long long`이면 `SEXT`한 값 |
| `-x` | `SNEI c, x, 0` / `MULUI d, x, -1` / `MULUI d+1, x+1, -1` / `SUBU d+1, d+1, c` |
| `~x` | 워드마다 `XORUI d, x, -1` |
| `++x`, `--x` | 하위 워드를 `ADDUI`로 바꾸고, 올림·빌림을 `SEQI`로 구해 상위 워드에 더하거나 뺌 |

곱하기, 나누기, 나머지, 시프트와 부동소수점 변환은 라이브러리의 **런타임 함수(runtime function)** 를 부릅니다.

| C | 함수 |
|---|---|
| `a * b` | `__mulll` |
| `a / b`, `a % b` | `__divll`, `__modll` (`unsigned`면 `__udivll`, `__umodll`) |
| `a << n`, `a >> n` | `__shlll`, `__shrll` (`unsigned`면 `__shrull`) |
| 부동소수점 → `long long` | `__dtoll`, `__dtoull` |
| `long long` → 부동소수점 | `__lltod`, `__ulltod` |

| 변환 | 명령 |
|---|---|
| `int` → `long long` | `SRI d+1, x, 31` / `ADDUI d+1, d+1, 0` / `ADDUI d, x, 0` |
| `unsigned`, 포인터 → `long long` | `MV d, x` / `LI d+1, 0` |
| `long long` → `int` | `SEXT d, x` (하위 워드) |
| `long long` → `unsigned`, 포인터 | `MV d, x` (하위 워드) |
| `long long` → `_Bool` | `ORU d, x, x+1` / `SNEI d, d, 0` |
| `long long` ↔ `unsigned long long` | 없음 |

## 함수 호출

함수 호출은 ISA의 [호출과 프레임](isa.md#호출과-프레임)을 그대로 씁니다. 인자 `n`개는 피호출자의 `r0…r(n-1)`을 차지하고, 지역 변수와 임시 값은 그 위 레지스터에 둡니다. 반환값은 `RET`으로 돌려주어 호출자의 `r(k+2)`에 남깁니다.

호출자는 호출 뒤에도 필요한 값이 모두 `r(k-1)` 아래에 있도록 `k`를 고릅니다.

- **가변 인자(variadic arguments)**: 고정 인자가 `n`개인 가변 인자 함수에는 고정 인자 뒤에 **숨은 인자** 하나(`r(n)`)를 더 넘깁니다. 이 값은 가변 인자들이 연속해서 놓인 배열의 주소로, 호출자가 자기 프레임(`r(k-1)` 아래)에 배열을 만들고 `LEA`로 주소를 넘깁니다. `va_list`는 이 포인터이고, `va_arg`는 인자를 읽은 뒤 포인터를 그 타입의 크기만큼 증가시키는 것입니다. 피호출자의 프레임 크기는 언제나 고정입니다.
- **구조체**: 크기만큼 연속한 레지스터에 복사해서 넘깁니다. 구조체를 반환할 때는 호출자가 잡은 공간의 주소를 숨은 인자 0번으로 넘깁니다.
- **`long long`**: 인자는 연속한 레지스터 두 개를 차지합니다. 반환은 구조체와 같이 숨은 인자 0번의 주소에 두 워드를 씁니다.
