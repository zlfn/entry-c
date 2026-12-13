; Calling convention: varargs, address of locals, globals, function pointers, sbrk, recursion
.data
counter: .word 0
fptrs:   .word square, cube
.text
; int sum(int n, ...)  -- r0 = n, r1 = address of the vararg array (hidden argument)
sum:    LI   r2, 0          ; acc
        LI   r3, 0          ; i
s_loop: BGE  r3, r0, s_end
        LW   r4, r1, 0      ; va_arg
        ADD  r2, r2, r4
        ADDI r1, r1, 1
        ADDI r3, r3, 1
        J    s_loop
s_end:  RET  r2
; void swap(int *a, int *b)
swap:   LW   r2, r0, 0
        LW   r3, r1, 0
        SW   r3, r0, 0
        SW   r2, r1, 0
        RET  r0
; int bump(void) -- increment the global counter and return it
bump:   LWG  r0, counter
        ADDI r0, r0, 1
        SWG  r0, counter
        RET  r0
square: MUL  r0, r0, r0
        RET  r0
cube:   MUL  r1, r0, r0
        MUL  r0, r1, r0
        RET  r0
; int fact(int n)
fact:   BGTI r0, 1, f_rec
        LI   r0, 1
        RET  r0
f_rec:  ADDI r3, r0, -1
        CALL fact, 1
        MUL  r0, r0, r3
        RET  r0
; print(x): integer followed by a space
print:  MV   r3, r0
        CALL print_int, 1
        LI   r2, 32
        SYS  PUTC, 0
        RET  r0
main:   ; sum(4, 10, 20, 30, 40) -> 100
        LI   r0, 10         ; vararg array (caller frame r0..r3)
        LI   r1, 20
        LI   r2, 30
        LI   r3, 40
        LI   r6, 4          ; k=4 -> fixed argument in r6
        LEA  r7, 0          ;        hidden argument r7 = &r0
        CALL sum, 4
        CALL print, 4       ; sum's result is in r6 = print's argument
        ; x=1, y=2; swap(&x, &y) -> 2 1
        LI   r0, 1
        LI   r1, 2
        LEA  r4, 0
        LEA  r5, 1
        CALL swap, 2
        MV   r4, r0
        CALL print, 2
        MV   r4, r1
        CALL print, 2
        ; bump() three times -> 3
        CALL bump, 2
        CALL bump, 2
        CALL bump, 2
        CALL print, 2       ; the last result is in r4
        ; function pointers: fptrs[0](7), fptrs[1](3) -> 49 27
        LI   r10, fptrs
        LW   r11, r10, 0
        LI   r14, 7
        CALLR r11, 12
        MV   r4, r14
        CALL print, 2
        LI   r10, fptrs     ; print's frame starts at r4 and may have used r10
        LW   r11, r10, 1
        LI   r14, 3
        CALLR r11, 12
        MV   r4, r14
        CALL print, 2
        ; fact(10) -> 3628800
        LI   r4, 10
        CALL fact, 2
        CALL print, 2
        ; p = sbrk(3); p[0..2] = 5, 6, 7; sum -> 18
        LI   r4, 3
        SYS  SBRK, 2
        MV   r6, r4
        LI   r7, 5
        SW   r7, r6, 0
        LI   r7, 6
        SW   r7, r6, 1
        LI   r7, 7
        SW   r7, r6, 2
        LW   r8, r6, 0
        LW   r9, r6, 1
        ADD  r8, r8, r9
        LW   r9, r6, 2
        ADD  r4, r8, r9
        CALL print, 2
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
