; Recursive fib(15) = 610
.text
fib:    BLTI r0, 2, base    ; n < 2: return n
        ADDI r3, r0, -1     ; k=1 -> argument in r3
        CALL fib, 1
        MV   r1, r3         ; fib(n-1)
        ADDI r4, r0, -2     ; k=2 -> argument in r4 (keeps r1)
        CALL fib, 2
        ADD  r0, r1, r4
base:   RET  r0
main:   LI   r2, 15
        CALL fib, 0
        SYS  PUTI, 0        ; the result is already in r2, the argument slot
        LI   r2, 10
        SYS  PUTC, 0
        LI   r0, 0
        RET  r0
