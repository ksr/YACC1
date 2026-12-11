/*
 * Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026
 */

/* lib_rtc.c - the I/O card V1.2's clock, a DS12885 on ports 6 (register number) and 7 (data), for Y1/OS programs
   (2026-12-10; docs/cards/rtc.md section 6, software/rtcmodel.h for the emulators).
     rtc_present()   1 when the chip answers: two RAM bytes ($7E, $7F) written and read back, then put back as they
                     were. An absent chip reads as whatever is left on the bus ($FF on the microcode emulator, ACC
                     as it was on the instruction-level one, a floating bus on the V1.1 card in the machine)
     rtc_rd(r) / rtc_wr(r, v)   a register
     rtc_running()   1 when the oscillator counts (register A's DV bits = 010) and SET is off: the time is good
     rtc_get(t)      t[0..5] = year (2000-2099), month, day, hours (0-23), minutes, seconds; read outside the update
                     cycle (wait while UIP is set) and again until two reads agree; BCD and 12-hour registers are
                     converted, so a chip some other program set reads right too
     rtc_put(t)      set t[0..5]: SET held, binary and 24-hour mode, the day of the week worked out, the oscillator
                     started (A = $26); the first update follows 500 ms after
     rtc_wday(t)     the day of the week of t, 1 = Sunday .. 7 = Saturday (the chip's numbering)
     rtc_mdays(y, m) days in month m of year y
   The chip has no century register: the year register is 00-99 and is read as 2000-2099. */
int rtc_t2[6];

int rtc_rd(int r) { outp(6, r); return inp(7); }
void rtc_wr(int r, int v) { outp(6, r); outp(7, v); }

int rtc_present() {
    int a, b;
    a = rtc_rd(0x7E); b = rtc_rd(0x7F);          /* garbage when absent: written back only if the chip answers */
    rtc_wr(0x7E, 0xA5); rtc_wr(0x7F, 0x5A);
    if (rtc_rd(0x7E) != 0xA5) return 0;
    if (rtc_rd(0x7F) != 0x5A) return 0;
    rtc_wr(0x7E, a); rtc_wr(0x7F, b);
    return 1;
}

int rtc_running() { return ((rtc_rd(10) >> 4) & 7) == 2 && !(rtc_rd(11) & 0x80); }

int rtc_bin(int v, int b) { if (b & 4) return v; return (v >> 4) * 10 + (v & 15); }   /* B bit 2 (DM): 1 = binary */

void rtc_raw(int *t) {                          /* one read of the six registers, after UIP has dropped */
    int n, b, h, pm;
    n = 0;
    while ((rtc_rd(10) & 0x80) && n < 20000) n++;   /* the update cycle: at most 2 ms; bounded for a broken chip */
    b = rtc_rd(11);
    t[0] = 2000 + rtc_bin(rtc_rd(9), b);
    t[1] = rtc_bin(rtc_rd(8), b);
    t[2] = rtc_bin(rtc_rd(7), b);
    h = rtc_rd(4); pm = 0;
    if (!(b & 2)) { pm = h & 0x80; h = h & 0x7F; }  /* B bit 1: 0 = 12-hour, bit 7 of the hours byte = PM */
    h = rtc_bin(h, b);
    if (!(b & 2)) { if (h == 12) h = 0; if (pm) h = h + 12; }
    t[3] = h;
    t[4] = rtc_bin(rtc_rd(2), b);
    t[5] = rtc_bin(rtc_rd(0), b);
}

void rtc_get(int *t) {
    int i, k, same;
    rtc_raw(t);
    for (k = 0; k < 4; k++) {                   /* again until two reads agree: an update between two registers */
        rtc_raw(rtc_t2);
        same = 1;
        for (i = 0; i < 6; i++) if (t[i] != rtc_t2[i]) same = 0;
        if (same) return;
        for (i = 0; i < 6; i++) t[i] = rtc_t2[i];
    }
}

int rtc_mdays(int y, int m) {
    if (m == 2) { if (!(y & 3)) return 29; return 28; }   /* 2000-2099: every fourth year */
    if (m == 4 || m == 6 || m == 9 || m == 11) return 30;
    return 31;
}

int rtc_wday(int *t) {                          /* Sakamoto's method, 0 = Sunday, +1 for the chip */
    int y, m, k;
    y = t[0]; m = t[1];
    if (m < 3) y--;
    k = 0;
    if (m == 2 || m == 3 || m == 11) k = 3;
    else if (m == 4 || m == 7) k = 6;
    else if (m == 5) k = 1;
    else if (m == 6) k = 4;
    else if (m == 8) k = 2;
    else if (m == 9 || m == 12) k = 5;
    return (y + y / 4 - y / 100 + y / 400 + k + t[2]) % 7 + 1;
}

void rtc_put(int *t) {
    rtc_wr(11, 0x86);                           /* SET, binary, 24-hour: no update while the time is written */
    rtc_wr(9, t[0] - 2000);
    rtc_wr(8, t[1]);
    rtc_wr(7, t[2]);
    rtc_wr(6, rtc_wday(t));
    rtc_wr(4, t[3]);
    rtc_wr(2, t[4]);
    rtc_wr(0, t[5]);
    rtc_wr(10, 0x26);                           /* the oscillator on (DV = 010), periodic rate 1024 Hz (no interrupt) */
    rtc_wr(11, 0x06);                           /* SET off: binary, 24-hour */
}
