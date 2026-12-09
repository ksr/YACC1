; Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

;
; panel.asm - the I/O card's front panel from a YACC1 program on y1ucemu (2026-12-06; software/panelmodel.h,
; docs/cards/io.md sections 3.5-3.7). The control latch on P0 picks the device a P1 access reaches: $01 the switches
; (read) and the LEDs (write), $02 the LCD's E, $04 its RS (0 a command, 1 data), $80 the two TIL311s.
;   the LEDs show A5, the TIL311s 3C
;   the LCD: function set 38 (8 bits, 2 lines), display on with the cursor 0E, entry mode 06 (increment), clear 01;
;            "YACC1 PANEL" on line 1, then DDRAM $40 (C0) and "LCD LINE 2" on line 2; each byte after a wait longer
;            than the instruction takes (the busy flag cannot be read on this card), clear and home after 2 ms
;   then the switches are read and shown on the TIL311s, and the program returns to the monitor (G3000).
; No R2.
;
        ORG 3000h
start:  OUTI P0,01h             ; the LEDs
        LDAI 0a5h
        OUTA P1
        OUTI P0,80h             ; the TIL311s
        LDAI 3ch
        OUTA P1
        OUTI P0,02h             ; the LCD, RS = 0: commands
        LDAI 38h
        JSR lcdw
        LDAI 0eh
        JSR lcdw
        LDAI 06h
        JSR lcdw
        LDAI 01h
        OUTA P1
        JSR wlong
        OUTI P0,06h             ; RS = 1: data
        MVIW R6,line1
        JSR lcds
        OUTI P0,02h
        LDAI 0c0h               ; DDRAM $40: line 2
        JSR lcdw
        OUTI P0,06h
        MVIW R6,line2
        JSR lcds
        OUTI P0,01h             ; the switches ...
        LDAI 0
        INP P1
        MVAT
        OUTI P0,80h             ; ... onto the TIL311s
        MVTA
        OUTA P1
        OUTI P0,00h
        RET

; lcdw: ACC to the LCD (the device and RS already in P0), then wait out the instruction (37 us; about 60 here)
lcdw:   OUTA P1
        MVIW R7,0102h
w1:     DECR R7
        MVRHA R7
        BRNZ w1
        RET
; wlong: about 2 ms, for clear and home (1.52 ms)
wlong:  MVIW R7,0164h
w2:     DECR R7
        MVRHA R7
        BRNZ w2
        RET
; lcds: the zero-ended string at R6 to the LCD as data
lcds:   LDAVR R6
        BRZ lcds9
        JSR lcdw
        INCR R6
        BR lcds
lcds9:  RET

line1:  DB "YACC1 PANEL",0
line2:  DB "LCD LINE 2",0
