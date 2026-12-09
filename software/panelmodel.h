/*
 * Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026
 */

/* panelmodel.h - the I/O card's front panel as the emulator sees it (2026-12-06): the eight LEDs (IC4), the two
   TIL311 hex displays (IC9), the eight switches (IC3) and the HD44780 16 x 2 character LCD (X2). The V1.1 in the
   machine and the V1.2 (ordered 2026-12-02) have the same panel on the same bits (docs/cards/io.md sections 3.5-3.7).

   The control latch (IC10) on P0 says which device a P1 access reaches; its bits are independent flags:
     $01 SWITCHLED    a P1 read gives the switches, a P1 write latches the LEDs (LED n = bit n)
     $02 LCDENABLE    a P1 write pulses the LCD's E: it takes DATA0..7 at the end of the strobe (R/W is on GND)
     $04 LCDREGISTER  the LCD's RS: 0 a command, 1 data
     $80 TIL311       a P1 write latches both displays: HI = bits 7..4, LO = bits 3..0
   -RESET clears IC4, IC9 and IC10 (-B-RESET on their CLR): the LEDs and the displays read 0. The LCD has only its own
   power-on reset, so the machine's reset leaves it as it is.

   The LCD model is the HD44780's instruction set as far as a write-only interface can use it: clear, home, entry mode
   (increment / decrement, display shift), display on / off with the cursor and its blink, cursor or display shift,
   function set (8 / 4 bits, 1 / 2 lines, 5x8 / 5x10), the CGRAM and DDRAM addresses and data writes to either RAM.
   DDRAM is 80 bytes: line 1 at $00-$27, line 2 at $40-$67 in 2-line mode ($00-$4F in 1-line mode); the 16 columns
   shown start at the display shift. 4-bit mode takes two writes a byte (high nibble first) once function set has
   chosen it. The busy flag can never be read on this card, so software must wait: a write that comes before the last
   instruction has finished (37 us, 1.52 ms for clear and home, at the module's 270 kHz) is counted in `early` (the
   module would drop it; here it is still done). Not modelled: the drawn glyphs (the browser draws the character set
   itself) and the busy flag. Include after <stdint.h>/<string.h>; the emulator keeps panel_clk = its clock count and
   panel_hz = the CPU clock. */
#ifndef PANELMODEL_H
#define PANELMODEL_H

static struct {
    uint8_t leds, til, switches;
    struct {
        uint8_t ddram[80], cgram[64];
        int ac, cg;                     /* the address counter; cg = it addresses CGRAM */
        int inc, shift_on_write;        /* entry mode: I/D, S */
        int display, cursor, blink;     /* display control */
        int shift;                      /* the display's shift, in DDRAM addresses */
        int eight, lines2, font10;      /* function set: DL, N, F */
        int half, hold;                 /* 4-bit mode: a high nibble waiting */
        int funcset;                    /* function set seen at least once (until then the module's own reset state) */
        unsigned long writes, early;
        unsigned long long busy_until;  /* in CPU clocks */
    } lcd;
} panel;
static unsigned long long panel_clk;    /* the machine's clocks so far: kept by the emulator */
static double panel_hz = 1e6;           /* the CPU clock (Y1_CLOCK) */

static void panel_lcd_power_on(void) {  /* the HD44780's internal reset: 8 bits, 1 line, display off, increment */
    memset(&panel.lcd, 0, sizeof panel.lcd);
    memset(panel.lcd.ddram, ' ', sizeof panel.lcd.ddram);
    panel.lcd.eight = 1; panel.lcd.inc = 1;
}

static void panel_init(void) {
    memset(&panel, 0, sizeof panel);
    panel_lcd_power_on();
    const char *e = getenv("Y1_CLOCK");
    if (e && atof(e) > 0) panel_hz = atof(e);
}

static void panel_reset(void) { panel.leds = 0; panel.til = 0; }   /* -RESET: IC4 and IC9 cleared; the LCD is not */

static int panel_ddram_index(int a) {   /* a DDRAM address -> the index into ddram[] (0-79), -1 none */
    if (panel.lcd.lines2) {
        if (a >= 0x00 && a <= 0x27) return a;
        if (a >= 0x40 && a <= 0x67) return a - 0x40 + 40;
        return -1;
    }
    return a <= 0x4F ? a : -1;
}

static void panel_ac_step(void) {       /* the address counter after a data write, as I/D says */
    if (panel.lcd.cg) { panel.lcd.ac = (panel.lcd.ac + (panel.lcd.inc ? 1 : -1)) & 0x3F; return; }
    int a = panel.lcd.ac + (panel.lcd.inc ? 1 : -1);
    if (panel.lcd.lines2) {
        if (a == 0x28) a = 0x40; else if (a == 0x68) a = 0x00;
        else if (a == -1) a = 0x67; else if (a == 0x3F) a = 0x27;
    } else {
        if (a == 0x50) a = 0x00; else if (a == -1) a = 0x4F;
    }
    panel.lcd.ac = a;
}

static void panel_lcd_byte(int rs, uint8_t v) {
    unsigned long long us = 37;
    if (!rs) {
        if (v & 0x80) { panel.lcd.ac = v & 0x7F; panel.lcd.cg = 0; }
        else if (v & 0x40) { panel.lcd.ac = v & 0x3F; panel.lcd.cg = 1; }
        else if (v & 0x20) {
            panel.lcd.eight = (v >> 4) & 1; panel.lcd.lines2 = (v >> 3) & 1; panel.lcd.font10 = (v >> 2) & 1;
            panel.lcd.funcset = 1;
        }
        else if (v & 0x10) {                                   /* S/C: the display (1) or the cursor (0); R/L */
            int right = (v >> 2) & 1;
            if (v & 0x08) panel.lcd.shift = (panel.lcd.shift + (right ? -1 : 1) + 40) % 40;
            else { int inc = panel.lcd.inc; panel.lcd.inc = right; panel_ac_step(); panel.lcd.inc = inc; }
        }
        else if (v & 0x08) { panel.lcd.display = (v >> 2) & 1; panel.lcd.cursor = (v >> 1) & 1; panel.lcd.blink = v & 1; }
        else if (v & 0x04) { panel.lcd.inc = (v >> 1) & 1; panel.lcd.shift_on_write = v & 1; }
        else if (v & 0x02) { panel.lcd.ac = 0; panel.lcd.cg = 0; panel.lcd.shift = 0; us = 1520; }
        else if (v & 0x01) {
            memset(panel.lcd.ddram, ' ', sizeof panel.lcd.ddram);
            panel.lcd.ac = 0; panel.lcd.cg = 0; panel.lcd.shift = 0; panel.lcd.inc = 1; us = 1520;
        }
    } else if (panel.lcd.cg) {
        panel.lcd.cgram[panel.lcd.ac & 0x3F] = v & 0x1F;
        panel_ac_step();
    } else {
        int i = panel_ddram_index(panel.lcd.ac);
        if (i >= 0) panel.lcd.ddram[i] = v;
        panel_ac_step();
        if (panel.lcd.shift_on_write) panel.lcd.shift = (panel.lcd.shift + (panel.lcd.inc ? 1 : -1) + 40) % 40;
    }
    panel.lcd.busy_until = panel_clk + (unsigned long long)(us * panel_hz / 1e6);
}

/* E's falling edge with a byte on DB0..7 (a P1 write with LCDENABLE set) */
static void panel_lcd_write(int rs, uint8_t v) {
    panel.lcd.writes++;
    if (panel_clk < panel.lcd.busy_until) panel.lcd.early++;
    if (!panel.lcd.eight && panel.lcd.funcset) {               /* 4-bit mode: DB7..4 carry a nibble, high first */
        if (!panel.lcd.half) { panel.lcd.hold = v & 0xF0; panel.lcd.half = 1; return; }
        panel.lcd.half = 0;
        v = (uint8_t)(panel.lcd.hold | (v >> 4));
    }
    panel_lcd_byte(rs, v);
}

/* a P1 write with the control latch at ctl */
static void panel_write(uint8_t ctl, uint8_t v) {
    if (ctl & 0x01) panel.leds = v;
    if (ctl & 0x80) panel.til = v;
    if (ctl & 0x02) panel_lcd_write((ctl >> 2) & 1, v);
}

/* the 16 characters a line shows (the display's shift applied), as DDRAM holds them */
static void panel_lcd_line(int line, uint8_t out[16]) {
    for (int c = 0; c < 16; c++) {
        int a, i;
        if (panel.lcd.lines2) { a = ((c + panel.lcd.shift) % 40) + (line ? 0x40 : 0); i = panel_ddram_index(a); }
        else { a = line ? -1 : (c + panel.lcd.shift) % 80; i = a < 0 ? -1 : panel_ddram_index(a); }
        out[c] = i >= 0 ? panel.lcd.ddram[i] : ' ';
    }
}

#endif
