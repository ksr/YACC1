/*
 * Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026
 */

/* date.c - the date and the time from the I/O card V1.2's clock (2026-12-10; docs/cards/rtc.md section 6)
     date                               print it: 2026-12-10 09:30:00
     date -s YYYY-MM-DD HH:MM[:SS]      set it (and start the clock's oscillator), then print it
   Without the clock (the I/O card V1.1, nothing on ports 6 and 7): "date: no clock". A chip whose oscillator is
   stopped (new, or its cell replaced) says "date: the clock is not set". Years 2000-2099 (the chip keeps two
   digits). lib_rtc.c does the chip's work. */
#include "../lib_rtc.c"
#include "../lib_err.c"
#include "y1lib.c"
int t[6];

void put2(int n) { putchar('0' + n / 10); putchar('0' + n % 10); }

void show() {
    rtc_get(t);
    put2(t[0] / 100); put2(t[0] % 100); putchar('-'); put2(t[1]); putchar('-'); put2(t[2]);
    putchar(' '); put2(t[3]); putchar(':'); put2(t[4]); putchar(':'); put2(t[5]); putchar(10);
}

char *num(char *a, int *v, int digits) {        /* exactly `digits` decimal digits at a, else 0 */
    int n;
    *v = 0;
    for (n = 0; n < digits; n++) {
        if (*a < '0' || *a > '9') return 0;
        *v = *v * 10 + *a - '0'; a++;
    }
    return a;
}

int parse(char *a) {                            /* YYYY-MM-DD HH:MM[:SS] -> t[]; 1 = good */
    while (*a == ' ') a++;
    a = num(a, &t[0], 4); if (!a || *a != '-') return 0;
    a = num(a + 1, &t[1], 2); if (!a || *a != '-') return 0;
    a = num(a + 1, &t[2], 2); if (!a || *a != ' ') return 0;
    while (*a == ' ') a++;
    a = num(a, &t[3], 2); if (!a || *a != ':') return 0;
    a = num(a + 1, &t[4], 2); if (!a) return 0;
    t[5] = 0;
    if (*a == ':') { a = num(a + 1, &t[5], 2); if (!a) return 0; }
    while (*a == ' ') a++;
    if (*a) return 0;
    if (t[0] < 2000 || t[0] > 2099) return 0;   /* separate tests: one long expression is too big for cc on Y1/OS */
    if (t[1] < 1 || t[1] > 12) return 0;
    if (t[2] < 1 || t[2] > rtc_mdays(t[0], t[1])) return 0;
    if (t[3] > 23 || t[4] > 59 || t[5] > 59) return 0;
    return 1;
}

void main() {
    char *a;
    a = argstr();
    while (*a == ' ') a++;
    if (a[0] == '-' && (a[1] == 'h' || a[1] == 'H')) {
        puts("usage: date                          print the date and time");
        puts("       date -s YYYY-MM-DD HH:MM[:SS]  set the clock"); return;
    }
    if (!rtc_present()) { eputs("date: no clock (the I/O card V1.2 has it, on ports 6 and 7)"); return; }
    if (a[0] == '-' && (a[1] == 's' || a[1] == 'S')) {
        if (!parse(a + 2)) { eputs("date: give the time as -s YYYY-MM-DD HH:MM[:SS] (years 2000-2099)"); return; }
        rtc_put(t);
        show();
        return;
    }
    if (*a) { eputs("usage: date [-s YYYY-MM-DD HH:MM[:SS]]"); return; }
    if (!rtc_running()) { eputs("date: the clock is not set: date -s YYYY-MM-DD HH:MM[:SS]"); return; }
    show();
}
