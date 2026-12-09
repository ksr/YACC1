; Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

;
; hello.asm - a short program for the monitor's : loader (2026-11-23): tests/io/gate/code.py sends it down the serial
; line of the I/O card's circuit and starts it with G3000.
;
stringout:  EQU 0ffc0h
        ORG 3000h
        MVIW R7,s
        JSR stringout
        RET
s:      DB 13,10,"PROGRAM ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789 ~!@#$%^&*()",13,10,"DONE",13,10,0
