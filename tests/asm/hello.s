; Print a string one character at a time through a pointer
.data
msg: .str "Hello, Entry ISA!\n"
.text
main:   LI   r0, msg        ; p
loop:   LW   r1, r0, 0      ; c = *p
        BEQI r1, 0, done
        MV   r4, r1         ; putc(c): k=2 -> argument in r4
        SYS  PUTC, 2
        ADDI r0, r0, 1
        J    loop
done:   LI   r0, 0
        RET  r0
