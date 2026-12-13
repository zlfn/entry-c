# entry-c

[엔트리에서 실행](https://playentry.org/project/6b1cdd0f132137881af333a3)

엔트리 블록으로 C 컴파일러를 만드는 프로젝트입니다. 엔트리 작품 안에서 C 소스를 입력하면, 엔트리 블록으로 된 컴파일러가 소스를 Entry ISA 코드로 바꾸고 엔트리 VM이 그 코드를 실행합니다. 
컴파일러는 ISO C11의 독립 실행 구현(freestanding implementation)과 표준 라이브러리 일부를 갖추고 있으며, 표준과 다른 점은 [compiler.md](compiler.md#지원하는-c)에 기술되어 있습니다.

- **Entry ISA** ([isa.md](isa.md)): 엔트리에 맞게 설계된 RISC 형식 32비트 ISA입니다.
- **Entry VM** ([vm.md](vm.md)): Entry ISA를 엔트리 블록으로 실행하는 VM입니다.
- **컴파일러** ([compiler.md](compiler.md)): DSL로 작성한 단일 패스 C 컴파일러입니다.
- **IDE** ([ide.md](ide.md)): 무대에 그리는 편집 창, 출력 창, 실행 버튼입니다.

## 구성

| 경로 | 내용 |
|---|---|
| `build.py` | 엔트리 작품 생성기 |
| `compiler/cc.py`, `compiler/ccref.py` | DSL로 쓴 C 컴파일러와, 파이썬으로 실행하는 레퍼런스 컴파일러 |
| `lib/` | 표준 헤더(`lib/include`)와 C 라이브러리 소스 |
| `ide/editor.py` | DSL로 쓴 IDE 편집기 |
| `vm/isa.py`, `vm/asm.py`, `vm/vmref.py` | 명령 표, 어셈블러, 레퍼런스 VM |
| `vm/blocks.py` | Entry VM 블록 생성기 |
| `entry/` | DSL 변환기(`dsl.py`), 엔트리 작품 JSON 생성(`entgen.py`), 엔트리 부동소수점 계산(`entryfloat.py`) |
| `tests/` | C 테스트(`tests/c`), 어셈블리 테스트(`tests/asm`), 전체 테스트(`tests/test_all.sh`) |

## 사용법

entry-c 작품은 다음과 같이 빌드합니다.

```bash
python3 build.py -o build/entry-c.ent
```

## 테스트

테스트에는 엔트리 엔진 소스로 직접 빌드한 **entryjs**와 headless Chrome이 필요합니다.

1. entryjs를 받아 빌드합니다. Node 22.13 이상, pnpm 11 이상이 필요합니다.
   ```bash
   git clone --depth 1 https://github.com/entrylabs/entryjs.git ~/src/entryjs
   ```
   ```bash
   cd ~/src/entryjs && pnpm install --frozen-lockfile && pnpm prod
   ```
2. 브라우저는 Playwright가 받아 둔 Chromium(`~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome`)을 기본으로 씁니다. 다른 브라우저를 쓰려면 `CHROME_PATH`로 지정합니다.
3. 전체 테스트를 실행합니다. 레퍼런스 VM과 레퍼런스 컴파일러를 검사한 뒤, 어셈블리 테스트와 C 테스트를 엔트리 블록에서 실행합니다.
   ```bash
   ENTRYJS=~/src/entryjs tests/test_all.sh
   ```
