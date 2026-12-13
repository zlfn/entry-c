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
        CALL print_int, 0   ; the result is already in r2, the argument slot
        LI   r2, 10
        SYS  PUTC, 0
        LI   r0, 0
        RET  r0
; print_int(x): a word (signed or unsigned) in decimal
print_int:
        BGEI r0, 0, pi_go
        LI   r3, 45         ; '-'
        SYS  PUTC, 1
pi_go:  MV   r2, r0
        CALL pi_dig, 0
        RET  r0
; pi_dig(n): the digits of |n|; DIV and REM truncate, so no negation of n is needed
pi_dig: DIVI r1, r0, 10
        REMI r2, r0, 10
        BEQI r1, 0, pd_last
        MV   r5, r1
        CALL pi_dig, 3
pd_last: BGEI r2, 0, pd_put
        MULI r2, r2, -1
pd_put: ADDI r4, r2, 48
        SYS  PUTC, 2
        RET  r0
