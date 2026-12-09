; Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

;
; panel.asm - the I/O card's panel and ports from a YACC1 program (2026-11-23): tests/io/gate/code.py runs it on the
; microcode emulator with the card's circuit behind the ports, and with the emulator's own model of the card.
;   SW      the switches, read three times
;   LED     a bit walked over the LEDs both ways, the switches copied to them; each TIL311 digit
;   UART    the scratch register with eight patterns; the registers LCR, LSR
;   EMPTY   P0, P6 and P1 with nothing selected read FF
;   LCD     the two LCD lines' bytes (nothing is printed: code.py looks at what the display took)
; Load: the monitor's : loader or -f, then G3000. No R2.
;
stringout:  EQU 0ffc0h
charout:    EQU 0ffc4h
showbytea:  EQU 0ffe0h

        ORG 3000h
start:  MVIW R7,s_sw
        JSR stringout
        JSR swshow
        JSR swshow
        JSR swshow
        JSR crlf
; ---- LED, TIL311
        LDAI 1
        JSR walk
        LDAI 4
        JSR walk
        LDAI 80h
        JSR walk
        LDAI 0ffh
        JSR walk
        LDAI 0
        JSR walk
        OUTI P0,1
        INP P1
        STA b
        OUTI P0,1
        LDA b
        OUTA P1
        OUTI P0,80h
        OUTI P1,012h
        OUTI P1,034h
        OUTI P1,0a5h
        OUTI P1,0f8h
        LDA b
        OUTA P1
; ---- UART
        MVIW R7,s_uart
        JSR stringout
        LDAI 0
        JSR scr
        LDAI 0ffh
        JSR scr
        LDAI 0a5h
        JSR scr
        LDAI 05ah
        JSR scr
        LDAI 001h
        JSR scr
        LDAI 080h
        JSR scr
        LDAI 033h
        JSR scr
        LDAI 0cch
        JSR scr
        OUTI P0,058h
        INP P1
        JSR showbytea
        JSR space
        JSR crlf
; ---- EMPTY
        MVIW R7,s_empty
        JSR stringout
        OUTI P0,0
        INP P0
        JSR showbytea
        JSR space
        INP P6
        JSR showbytea
        JSR space
        OUTI P0,0
        INP P1
        JSR showbytea
        JSR crlf
; ---- LCD
        OUTI P0,2
        OUTI P1,03ch
        OUTI P1,1
        OUTI P1,0fh
        OUTI P0,6
        OUTI P1,41h
        OUTI P1,42h
        LDAI 0a5h
        OUTA P1
        OUTI P0,0
        OUTI P1,77h
        MVIW R7,s_done
        JSR stringout
        RET

; walk: ACC to the LEDs and to the TIL311s
walk:   STA b
        OUTI P0,1
        OUTA P1
        OUTI P0,80h
        LDA b
        OUTA P1
        RET

; swshow: the switches in hex
swshow: OUTI P0,1
        INP P1
        JSR showbytea
        JSR space
        RET

; scr: ACC through the UART's scratch register, shown as it comes back
scr:    OUTI P0,078h
        OUTA P1
        OUTI P0,078h
        INP P1
        JSR showbytea
        JSR space
        RET

space:  LDAI 32
        JSR charout
        RET
crlf:   LDAI 13
        JSR charout
        LDAI 10
        JSR charout
        RET

b:      DB 0
s_sw:   DB 13,10,"SW ",0
s_uart: DB "UART ",0
s_empty: DB "EMPTY ",0
s_done: DB "DONE",13,10,0
