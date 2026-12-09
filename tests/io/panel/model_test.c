/*
 * Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026
 */

/* model_test.c - software/panelmodel.h on its own (2026-12-06): the I/O card's LEDs, TIL311s and switches, and the
   HD44780 LCD's instructions as a write-only interface can use them. Built and run by tests/io/panel/run.py. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "../../../software/panelmodel.h"

static int fails;
#define CHECK(c, ...) do { if (!(c)) { fails++; printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static unsigned long long clk;
static void cmd(uint8_t v) { panel_clk = clk; panel_write(0x02, v); clk += 2000; }       /* RS = 0, then 2 ms */
static void dat(uint8_t v) { panel_clk = clk; panel_write(0x06, v); clk += 50; }         /* RS = 1, then 50 us */
static void text(const char *s) { while (*s) dat((uint8_t)*s++); }
static int line_is(int n, const char *want) {
    uint8_t got[16]; char s[17], w[17];
    panel_lcd_line(n, got);
    for (int i = 0; i < 16; i++) s[i] = (char)got[i];
    s[16] = 0; snprintf(w, sizeof w, "%-16s", want);
    if (strcmp(s, w)) { printf("  line %d is \"%s\", want \"%s\"\n", n, s, w); return 0; }
    return 1;
}

int main(void) {
    panel_init(); panel_hz = 1e6;
    /* power on: 8 bits, 1 line, display off, increment, blank */
    CHECK(panel.lcd.eight && !panel.lcd.lines2 && !panel.lcd.display && panel.lcd.inc && line_is(0, ""), "power-on state");
    /* the latches: each bit its device; -RESET clears the LEDs and the TIL311s, not the LCD */
    panel_write(0x01, 0xA5); panel_write(0x80, 0x3C);
    CHECK(panel.leds == 0xA5 && panel.til == 0x3C && panel.lcd.writes == 0, "LEDs %02X TIL %02X", panel.leds, panel.til);
    panel_write(0x81, 0x77);
    CHECK(panel.leds == 0x77 && panel.til == 0x77, "both latches on one write");
    panel_write(0x40, 0x11);
    CHECK(panel.leds == 0x77 && panel.til == 0x77 && panel.lcd.writes == 0, "a UART write reaches no panel latch");
    /* 8 bits, 2 lines, display on with the cursor, increment; clear */
    cmd(0x38); cmd(0x0E); cmd(0x06); cmd(0x01);
    CHECK(panel.lcd.lines2 && panel.lcd.display && panel.lcd.cursor && !panel.lcd.blink && panel.lcd.ac == 0, "set up");
    text("YACC1 PANEL");
    CHECK(line_is(0, "YACC1 PANEL") && line_is(1, "") && panel.lcd.ac == 11, "line 1, ac %d", panel.lcd.ac);
    cmd(0xC0); text("LINE 2");
    CHECK(line_is(1, "LINE 2") && panel.lcd.ac == 0x46, "line 2 at $40, ac %02X", panel.lcd.ac);
    /* the address counter runs from $27 to $40 and from $67 to $00 */
    cmd(0x80 | 0x27); dat('a'); CHECK(panel.lcd.ac == 0x40, "$27 -> $40, ac %02X", panel.lcd.ac);
    cmd(0x80 | 0x67); dat('b'); CHECK(panel.lcd.ac == 0x00, "$67 -> $00, ac %02X", panel.lcd.ac);
    /* the display shift: one left shows from DDRAM $01 */
    cmd(0x18); CHECK(line_is(0, "ACC1 PANEL") && line_is(1, "INE 2"), "display shifted left");
    cmd(0x1C); CHECK(line_is(0, "YACC1 PANEL"), "and back");
    /* home: address 0 and no shift; the text stays */
    cmd(0x18); cmd(0x02); CHECK(panel.lcd.ac == 0 && panel.lcd.shift == 0 && line_is(0, "YACC1 PANEL"), "home");
    /* the cursor shift moves the address counter only */
    cmd(0x14); cmd(0x14); CHECK(panel.lcd.ac == 2 && line_is(0, "YACC1 PANEL"), "cursor right twice, ac %d", panel.lcd.ac);
    cmd(0x10); CHECK(panel.lcd.ac == 1, "cursor left, ac %d", panel.lcd.ac);
    /* decrement mode writes right to left */
    cmd(0x80 | 0x0F); cmd(0x04); text("ZY"); CHECK(line_is(0, "YACC1 PANEL   YZ") && panel.lcd.ac == 0x0D, "decrement");
    cmd(0x06);
    /* display off keeps DDRAM; blink */
    cmd(0x08); CHECK(!panel.lcd.display && line_is(0, "YACC1 PANEL   YZ"), "display off");
    cmd(0x0F); CHECK(panel.lcd.display && panel.lcd.cursor && panel.lcd.blink, "on, cursor, blink");
    /* CGRAM: address 8 = character 1's first row; then DDRAM again */
    cmd(0x48); dat(0x1F); dat(0x11);
    CHECK(panel.lcd.cgram[8] == 0x1F && panel.lcd.cgram[9] == 0x11 && line_is(0, "YACC1 PANEL   YZ"), "CGRAM");
    cmd(0x80); dat(0x01); CHECK(panel.lcd.ddram[0] == 0x01, "CGRAM character 1 placed");
    /* clear */
    cmd(0x01); CHECK(line_is(0, "") && line_is(1, "") && panel.lcd.ac == 0, "clear");
    /* too fast: a byte 10 us after a 37 us instruction, a command 100 us after clear */
    unsigned long e0 = panel.lcd.early;
    panel_clk = clk; panel_write(0x06, 'A'); clk += 10;
    panel_clk = clk; panel_write(0x06, 'B'); clk += 2000;
    CHECK(panel.lcd.early == e0 + 1, "early %lu", panel.lcd.early - e0);
    panel_clk = clk; panel_write(0x02, 0x01); clk += 100;
    panel_clk = clk; panel_write(0x06, 'C'); clk += 2000;
    CHECK(panel.lcd.early == e0 + 2 && line_is(0, "C"), "early after clear %lu", panel.lcd.early - e0);
    /* 4-bit mode: function set 28 as one 8-bit write (DB7..4 = 2), then nibbles, high first */
    cmd(0x28);
    CHECK(!panel.lcd.eight && panel.lcd.lines2, "4-bit mode");
    cmd(0x00); cmd(0x10);                                  /* 01: clear */
    panel_clk = clk; panel_write(0x06, 0x40); panel_write(0x06, 0x80); clk += 2000;   /* 48 'H' */
    panel_clk = clk; panel_write(0x06, 0x60); panel_write(0x06, 0x90); clk += 2000;   /* 69 'i' */
    CHECK(line_is(0, "Hi") && panel.lcd.ac == 2, "4-bit text, ac %d", panel.lcd.ac);
    /* 1 line: 80 characters on one line, the second shows nothing */
    panel_lcd_power_on(); panel_clk = clk = 0;
    cmd(0x30); cmd(0x0C); cmd(0x06); cmd(0x01);
    for (int i = 0; i < 20; i++) dat((uint8_t)('a' + i));
    CHECK(line_is(0, "abcdefghijklmnop") && line_is(1, "") && panel.lcd.ac == 20, "1-line mode");
    /* -RESET */
    panel_write(0x81, 0x5A); panel_reset();
    CHECK(panel.leds == 0 && panel.til == 0 && line_is(0, "abcdefghijklmnop"), "reset");
    printf("panel model: %d failed\n", fails);
    return fails != 0;
}
