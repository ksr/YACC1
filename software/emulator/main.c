/*
 * Author: Ken Rother (original)
 * Changes: Claude (Anthropic), 2026 - see tools/patched_files.txt
 */

/*
 * To change this license header, choose License Headers in Project Properties.
 * To change this template file, choose Tools | Templates
 * and open the template in the editor.
 */

/* 
 * File:   main.c
 * Author: Ken Rother
 *
 * Created on October 23, 2020, 1:04 PM
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>
#include <ctype.h>
#include <poll.h>             /* YACC1-D 2026-09-26: the UART model's non-blocking data-ready poll */
#include "../opcodes.h"
#include <stdint.h>
#include "../opclocks.h"       /* YACC1-D 2026-11-05: clocks per opcode, from the microcode, for -P */
#include "../cfmodel.h"        /* YACC1-D 2026-09-22: the CompactFlash card on ports P8 (select) / P9 (data), -c image */
#include "../rtcmodel.h"       /* YACC1-D 2026-11-20: the I/O card V1.2's clock, a DS12885 on P6 / P7: Y1IO_CARD=v1.2 */
#include "../videomodel.h"     /* YACC1-D 2026-09-25: the video card in $D000-$DFFF (-V screen dump, -W CRTC log, -N absent) */

#define DEBUG 0

#if DEBUG
#define DEBUG_PRINTF(...)  printf(__VA_ARGS__)
#else
#define DEBUG_PRINTF(...)
#endif

#define MEMORY_SIZE 0x10000
#define REGISTERS 9
#define PC 0
#define SP 1
#define PORTS 16

#define IR 8 //HACK
#define ZP 6 /* YACC1-D 2026-09-24: the page register of LDZ/STZ (its high byte) */

#define REG0 0
#define REG1 1
#define REG2 2
#define REG3 3
#define REG4 4
#define REG5 5
#define REG6 6
#define REG7 7

#define PORT0 0
#define PORT1 1
#define PORT2 2
#define PORT3 3
#define PORT4 4
#define PORT5 5
#define PORT6 6
#define PORT7 7
#define PORT8 8
#define PORT9 9
#define PORT10 10
#define PORT11 11
#define PORT12 12
#define PORT13 13
#define PORT14 14
#define PORT15 15

union Register {
    unsigned char byte[2];
    unsigned short word;
} registers[REGISTERS];

unsigned char port[PORTS];

unsigned char memory[MEMORY_SIZE];

unsigned char acc;
unsigned char treg;
int out;
int in;
int jsrdepth;
int pushpopdepth;
int pushpoprdepth;
bool carry;
int firstSwitchRead = 1; // What is this
/* -S (YACC1-D 2026-09-25): the program watch. Every JSRUR to $5000 is Y1/OS starting a program (run_prog; a program
   that EXECs another ends and the next starts the same way) and begins a segment; at the next one and at exit a line
   on stderr reports it: "program N: I instructions" from its first to its last instruction in the program area
   $5000-$CFFF (the syscalls between included), and, for a program on its own stack (y1cc --stack: MVIW R1 into the
   area), ", stack $top down to $low, B bytes", the deepest point it reached (tests/native: the compiler passes
   against their data) */
int stackwatch = 0, sseg = 0;
unsigned sstart = 0, smin = 0x10000;
unsigned long icount = 0;       /* instructions executed (reported at a -x HALT) */
unsigned long sicount = 0, slast = 0;  /* -S: icount when the program started, when it last ran an instruction */
void stack_report(void) {
    if (!stackwatch || !sseg) return;
    fprintf(stderr, "program %d: %lu instructions", sseg, slast - sicount + 1);
    if (sstart && smin < 0x10000) fprintf(stderr, ", stack $%04X down to $%04X, %u bytes", sstart, smin, sstart - smin);
    fprintf(stderr, "\n");
}
/* -P FILE (YACC1-D 2026-09-25): the PC histogram, for profiling. Every instruction counts at its address; at every
   program start (a JSRUR to $5000, as -S sees it) and at exit the counts so far go to FILE as a block
   "program N" (0 = before the first program: the monitor, the OS booting) and one line "AAAA count" per address that
   ran, then start again from zero; tests/native/profile.py turns the blocks into instructions per function from the
   programs' and the OS's assembly */
FILE *pcfile = NULL;
unsigned long pchist[65536], pcclk[65536], ophist[256], cfr0, cfw0;
int pcseg = 0;
void pc_dump(void) {
    if (!pcfile) return;
    fprintf(pcfile, "program %d\n", pcseg);
    for (unsigned a = 0; a < 65536; a++) if (pchist[a]) {     /* 2026-11-05: address, instructions, clocks */
        fprintf(pcfile, "%04X %lu %lu\n", a, pchist[a], pcclk[a]); pchist[a] = pcclk[a] = 0;
    }
    for (unsigned o = 0; o < 256; o++) if (ophist[o]) { fprintf(pcfile, "op %02X %lu\n", o, ophist[o]); ophist[o] = 0; }
    fprintf(pcfile, "cf %lu %lu\n", cf_reads - cfr0, cf_writes - cfw0);
    cfr0 = cf_reads; cfw0 = cf_writes;
    fflush(pcfile);
}
void pc_exit(void) { pc_dump(); if (pcfile) fclose(pcfile); pcfile = NULL; }
int exit_on_halt = 0;           /* YACC1-D 2026-09-22: -x, for scripted runs (compiler tests): quiet load, exit at HALT */
unsigned long ilimit = 0;       /* -l N: stop after N instructions (scripted runs of code that never HALTs) */

/* Intel HEX read/write functions, Paul Stoffregen, paul@ece.orst.edu */
/* This code is in the public domain.  Please retain my name and */
/* email address in distributed copies, and let me know about any bugs */

/* I, Paul Stoffregen, give no warranty, expressed or implied for */
/* this software and/or documentation provided, including, without */
/* limitation, warranty of merchantability and fitness for a */
/* particular purpose. */

/* some ansi prototypes.. maybe ought to make a .h file */

/* this loads an intel hex file into the memory[] array */
void load_file(char *filename);

/* this is used by load_file to get each line of intex hex */
int parse_hex_line(char *theline, int bytes[], int *addr, int *num, int *code);

/* prints usage information for the emulator */
void print_usage(const char *progname);

/* parses a line of intel hex code, stores the data in bytes[] */
/* and the beginning address in addr, and returns a 1 if the */
/* line was valid, or a 0 if an error occured.  The variable */

/* num gets the number of bytes that were stored into bytes[] */

int parse_hex_line(char *theline, int bytes[], int *addr, int *num, int *code)
{
    int sum, len, cksum;
    char *ptr;

    *num = 0;
    if (theline[0] != ':') return 0;
    if (strlen(theline) < 11) return 0;
    ptr = theline + 1;
    if (!sscanf(ptr, "%02x", &len)) return 0;
    ptr += 2;
    if (strlen(theline) < (11 + (len * 2))) return 0;
    if (!sscanf(ptr, "%04x", addr)) return 0;
    ptr += 4;
    /* printf("Line: length=%d Addr=%d\n", len, *addr); */
    if (!sscanf(ptr, "%02x", code)) return 0;
    ptr += 2;
    sum = (len & 255) + ((*addr >> 8) & 255) + (*addr & 255) + (*code & 255);
    while (*num != len) {
        if (!sscanf(ptr, "%02x", &bytes[*num])) return 0;
        ptr += 2;
        sum += bytes[*num] & 255;
        (*num)++;
        if (*num >= 256) return 0;
    }
    if (!sscanf(ptr, "%02x", &cksum)) return 0;
    if (((sum & 255) + (cksum & 255)) & 255) return 0; /* checksum error */
    return 1;
}

/* loads an intel hex file into the global memory[] array */

/* filename is a string of the file to be opened */

void load_file(char *filename)
{
    char lp[1000],*line;

    FILE *fin;
    int addr, n, status, bytes[256];
    int i, total = 0, lineno = 1;
    int minaddr = 65536, maxaddr = 0;

    line=lp;

    if (strlen(filename) == 0) {
        printf("   Can't load a file without the filename.");
        printf("  '?' for help\n");
        return;
    }
    fin = fopen(filename, "r");
    if (fin == NULL) {
        printf("   Can't open file '%s' for reading.\n", filename);
        return;
    }
    while (!feof(fin) && !ferror(fin)) {
        line[0] = '\0';
        fgets(line, 1000, fin);
        if (line[strlen(line) - 1] == '\n') line[strlen(line) - 1] = '\0';
        if (line[strlen(line) - 1] == '\r') line[strlen(line) - 1] = '\0';
        if (parse_hex_line(line, bytes, &addr, &n, &status)) {
            if (status == 0) { /* data */
                for (i = 0; i <= (n - 1); i++) {
                    memory[addr] = bytes[i] & 255;
                    total++;
                    if (addr < minaddr) minaddr = addr;
                    if (addr > maxaddr) maxaddr = addr;
                    addr++;
                }
            }
            if (status == 1) { /* end of file */
                fclose(fin);
                if (!exit_on_halt) {
                    printf("   Loaded %d bytes between:", total);
                    printf(" %04X to %04X\n", minaddr, maxaddr);
                }
                return;
            }
            if (status == 2)
                ; /* begin of file */
        } else {
            printf("   Error: '%s', line: %d\n", filename, lineno);
        }
        lineno++;
    }
}

void regdump() {
    int i;

    printf("reg dump - ");
    for (i = 0; i < REGISTERS; i++)
        printf("%d=[%04x]", i, registers[i].word);
    printf("\n");
}

void dump(int start, int end) {
    int i;

    printf("dump %04x %04x\n", start, end);
    for (i = start; i < end; i++) {
        if ((i & 0x0f) == 0)
            printf("\n %04x ", i);
        printf("%02x ", memory[i]);
    }
    printf("\n");
}

/* YACC1-D 2026-09-25: the video card's block goes through software/videomodel.h (display RAM = memory[], the
   CRTC/latch half modelled, -N absent: reads $FF, writes ignored); mem_rd/mem_wr are also LDAVR/STAVR/LDIVR's path */
static unsigned char mem_rd(int address) {
    if (vid_in(address)) { int v = vid_read(address, memory); return v < 0 ? 0xFF : v; }
    return memory[address];
}
static void mem_wr(int address, unsigned char value) {
    if (vid_in(address)) vid_write(address, value, memory); else memory[address] = value;
}
static void vid_exit(void) { fflush(stdout); vid_dump(memory); }

unsigned char memory_read(int address) {
    return (mem_rd(address));
}

void memory_write(int address, unsigned char value) {
    if (address > 0xdfff) {
        printf("Rom Write\n");
        regdump();
        exit(0);
    }
    /*   if ((address == 0x0204) && (value == 0)) {
           printf("argh\n");
           regdump();
       }
     */
    mem_wr(address, value);
}

unsigned char register_read_lo(int registernum) {
    if (registernum > REGISTERS) { //HACK FIX HARD CODE 8
        printf("reg error\n");
        exit(0);
    }
    return (registers[registernum].byte[0]);
}

unsigned char register_read_hi(int registernum) {
    if (registernum > REGISTERS) {
        printf("reg error\n");
        exit(0);
    }
    return (registers[registernum].byte[1]);
}

unsigned short register_read_word(int registernum) {
    if (registernum > REGISTERS) {
        printf("reg error\n");
        exit(0);
    }
    return (registers[registernum].word);
}

void register_write_lo(int registernum, unsigned char val) {
    if (registernum > REGISTERS) {
        printf("reg error\n");
        exit(0);
    }
    registers[registernum].byte[0] = val;
}

void register_write_hi(int registernum, unsigned char val) {
    if (registernum > REGISTERS) {
        printf("reg error\n");
        exit(0);
    }
    registers[registernum].byte[1] = val;
}

void register_write_word(int registernum, unsigned short val) {
    if (registernum > REGISTERS) {
        printf("reg error\n");
        exit(0);
    }
    registers[registernum].word = val;
}

void register_inc(int registernum) {
    registers[registernum].word++;
}

void register_dec(int registernum) {
    registers[registernum].word--;
}

unsigned char acc_read() {
    return acc;
}

void acc_write(unsigned char val) {
    acc = val;
}

unsigned char tmp_read() {
    return treg;
}

void tmp_write(unsigned char val) {
    treg = val;
}

void out_on() {
    out = 1;
    //printf("out on\n");
}

void out_off() {
    out = 0;
    //printf("out off\n");
}

void badOpcode(int ins) {
    printf("bad opcode [%02x] pc[%04x]\n", ins, register_read_word(PC));
    exit(0);
}
#define RUN 0
#define DEBUG_HALT 1
#define SINGLESTEP 2
#define JUMPOVER 3
int stepmode = 0;
int jsrdepth = 0;
int jsrover = 0;

char mygetchar();

void debug_mode(int mode) {
    char c;
    while (1) {
        c = mygetchar();
        c = toupper(c);
        if (c == 'C') {
            return;
        } else if (c == 'S') {
            stepmode = SINGLESTEP;
            jsrover = 0;
            return;
        } else if (c == 'R') {
            stepmode = RUN;
            return;
        } else if (c == 'J') {
            stepmode = JUMPOVER;
            jsrover = jsrdepth;
            return;
        } else if (c == 'D') {
            dump(0x0200, 0x021f);
            dump(0x0f80, 0x0f8f);
            dump(0x0400, 0x040F);
            dump(0x1000, 0x10FF);
            regdump();
        } else {
            return;
        }
    }
}


struct termios orig_termios;

void enableRawMode() {
    tcgetattr(STDIN_FILENO, &orig_termios);
    //atexit(disableRawMode);
    struct termios raw = orig_termios;
    raw.c_iflag &= ~(ICRNL | IXON);
    //raw.c_oflag &= ~(OPOST);
    //raw.c_lflag &= ~(ECHO | ICANON | IEXTEN | ISIG);
    raw.c_lflag &= ~(ICANON | IEXTEN | ISIG);
    tcsetattr(STDIN_FILENO, TCSAFLUSH, &raw);
}

/* YACC1-D 2026-09-26: the I/O card's UART (P0 = UARTCS | register << 3, P1 = its data), as software/ucemu models it:
   RBR reads the next console byte (waits for it), LSR is $60 (THRE + TEMT) | data ready, and data ready is a
   NON-blocking poll of stdin, so a program that polls the UART itself (/BIN/KERMIT) can time out. After 20000 empty
   polls in a row with no input or output meanwhile, each poll waits up to 1 ms (a program idling on the line does not
   spin the host CPU; ucemu does the same). THR writes (OUTA P1 as well as OUTI P1 while P0 = $40) print. A byte the
   poll has buffered is the next one port 2 (mygetchar) gives, so the ROM's console and the UART share one stream.
   CR becomes LF on this path too (as mygetchar and ucemu do); 'q' is an ordinary byte, on port 2 too since 2026-11-03. */
static int uart_buf = -1, uart_eof = 0;
static long uart_idle = 0;
static int uart_fill(int wait_ms) {             /* try to buffer one byte; 1 = something buffered or end of input */
    struct pollfd pf = { STDIN_FILENO, POLLIN, 0 };
    if (poll(&pf, 1, wait_ms) <= 0) return 0;
    unsigned char c;
    if (read(STDIN_FILENO, &c, 1) == 1) { uart_buf = (c == 0x0d) ? 0x0a : c; uart_idle = 0; return 1; }
    uart_eof = 1; return 1;
}
static int uart_ready(void) {
    if (uart_buf >= 0 || uart_eof) return 1;     /* end of input reads as "ready" with 0, as on ucemu */
    return uart_fill(++uart_idle > 20000 ? 1 : 0);
}
static int uart_byte(void) {
    if (uart_buf < 0 && !uart_eof) uart_fill(-1);
    if (uart_buf >= 0) { int c = uart_buf; uart_buf = -1; return c; }
    return 0;
}
static uint8_t uart_read(uint8_t sel) {          /* INP P1 while P0 selects the UART */
    switch ((sel >> 3) & 7) {
        case 0: return vkb.kbd_stdin ? 0 : (uint8_t)uart_byte();     /* RBR (2026-11-30: Y1VID_KBD=stdin on the video */
        case 2: return 0x01;                     /* IIR: no interrupt pending */     /* card V1.4: the keyboard has */
        case 5: return 0x60 | (!vkb.kbd_stdin && uart_ready() ? 1 : 0);   /* LSR */  /* the input) */
        default: return 0x00;
    }
}

char mygetchar() {
    enableRawMode();
    char c;

    if (uart_buf >= 0) {                        /* a byte the UART poll took first */
        c = (char)uart_buf; uart_buf = -1;
        return c;                               /* (2026-11-03: 'q' is an ordinary byte; it was 0, the old quit key) */
    }
    if (uart_eof) return 0;
    while (read(STDIN_FILENO, &c, 1) == 1) {   /* (2026-11-03: no longer stops at 'q': Y1/OS names are lower case) */
        /*    if (iscntrl(c)) {
              printf("%d\n", c);
            } else {
              printf("%d ('%c')\n", c, c);
            }
         * */
        //printf("%02x\n",c);
        if (c == 0x0d) {
            //printf("conv %02x\n", c);
            c = 0x0a;
            //printf("conv %02x\n", c);
        }
        return (c);
    }
    return 0;
}

void myputchar(char c) {
    uart_idle = 0;                              /* output ends an idle run (the UART poll's back-off) */
    write(STDOUT_FILENO, &c, 1);
    //printf("me\n");
}

/* YACC1-D 2026-09-20: the default images live in the tree relative to this program, not to the current directory
   (a Finder double-click starts us in $HOME). Resolve "rel" against the folder the executable is in. */
#include <libgen.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
static void exe_relative(char *out, size_t outlen, const char *rel, const char *argv0) {
    char exe[4096], dir[4096];
#ifdef __APPLE__
    uint32_t n = sizeof(exe);
    if (_NSGetExecutablePath(exe, &n) != 0) strncpy(exe, argv0, sizeof(exe) - 1);
#else
    strncpy(exe, argv0, sizeof(exe) - 1);
#endif
    exe[sizeof(exe) - 1] = 0;
    if (realpath(exe, dir) == NULL) strncpy(dir, exe, sizeof(dir) - 1);
    snprintf(out, outlen, "%s/%s", dirname(dir), rel);
}

void print_usage(const char *progname) {
    printf("Usage: %s [-h] [-m] [-f filename]\n", progname);
    printf("  -h           Show this help message\n");
    printf("  -m           Load firmware/basic/basic.img and firmware/monitor/monitor.img from the tree (found relative to this program; default)\n");
    printf("  -f filename  Load the specified file using load_file\n");
    printf("  -x           Scripted run: no load/dump chatter, HALT exits (instruction count on stderr)\n");
    printf("  -c image     Attach a CompactFlash image on ports P8/P9 (created zero-filled if missing)\n");
    printf("  -C image     The same as drive 1, the IDE slave (/bin/mkdisk writes it)\n");
    printf("  (environment) Y1IO_CARD=v1.2: the I/O card V1.2's clock, a DS12885, on ports P6/P7; Y1RTC_TIME=\"2026-11-20 12:34:56\"\n"
           "               starts it at that time, on the machine's clocks (software/rtcmodel.h)\n");
    printf("  -l N         Stop after N instructions (with -x: status on stderr)\n");
    printf("  -P file      PC histogram: instructions and clocks per address, opcodes and CF sectors, a block per program Y1/OS starts, into file\n");
    printf("  -S           Program watch: per program Y1/OS starts (JSRUR $5000) its instructions and own stack, on stderr\n");
    printf("  -V           Video card: print the screen (and the CRTC registers) on stderr at exit\n");
    printf("  -W           Video card: log CRTC register writes on stderr\n");
    printf("  -N           No video card: $D000-$DFFF reads $FF, writes ignored\n");
    printf("  (environment) Y1VID_CARD=v1.3 / v1.4: the video card V1.3, or the V1.4 with its PS/2 keyboard on PD / PE; Y1VID_KEYS,\n"
           "               Y1VID_KBD=stdin (the ROM's machine path; on the V1.4 the console is its keyboard), Y1_CLOCK\n");
}

int main(int argc, char** argv) {
    int ins;
    int reg;
    int portaddr;
    unsigned char hi, lo;
    int src, dest;
    bool tmpCarry;
    bool load_standard = false;
    char *load_filename = NULL;

    for (int arg = 1; arg < argc; ++arg) {
        if (strcmp(argv[arg], "-h") == 0) {
            print_usage(argv[0]);
            return EXIT_SUCCESS;
        } else if (strcmp(argv[arg], "-m") == 0) {
            load_standard = true;
        } else if (strcmp(argv[arg], "-S") == 0) {
            stackwatch = 1; atexit(stack_report);
        } else if (strcmp(argv[arg], "-P") == 0 && arg + 1 < argc) {
            if (!(pcfile = fopen(argv[++arg], "w"))) { fprintf(stderr, "cannot write %s\n", argv[arg]); return EXIT_FAILURE; }
            atexit(pc_exit);
        } else if (strcmp(argv[arg], "-V") == 0) {
            vid.dump = 1; atexit(vid_exit);
        } else if (strcmp(argv[arg], "-W") == 0) {
            vid.log = 1;
        } else if (strcmp(argv[arg], "-N") == 0) {
            vid.absent = 1;
        } else if (strcmp(argv[arg], "-x") == 0) {
            exit_on_halt = 1;
        } else if (strcmp(argv[arg], "-l") == 0 && arg + 1 < argc) {
            ilimit = strtoul(argv[++arg], NULL, 0);
        } else if (strcmp(argv[arg], "-c") == 0 && arg + 1 < argc) {
            if (!cf_attach(argv[++arg])) { fprintf(stderr, "cannot open CF image %s\n", argv[arg]); return EXIT_FAILURE; }
        } else if (strcmp(argv[arg], "-C") == 0 && arg + 1 < argc) {   /* YACC1-D 2026-11-05: drive 1 */
            if (!cf_attach2(argv[++arg])) { fprintf(stderr, "cannot open CF image %s\n", argv[arg]); return EXIT_FAILURE; }
        } else if (strcmp(argv[arg], "-f") == 0) {
            if (arg + 1 < argc) {
                load_filename = argv[++arg];
            } else {
                fprintf(stderr, "Error: -f requires a filename\n");
                print_usage(argv[0]);
                return EXIT_FAILURE;
            }
        } else {
            fprintf(stderr, "Unknown option: %s\n", argv[arg]);
            print_usage(argv[0]);
            return EXIT_FAILURE;
        }
    }

    if (argc == 1) {
        load_standard = true;
    }

    if (!exit_on_halt) enableRawMode();

    /* ech testwhile (1) {
        myputchar(mygetchar());
        printf(" cc=%d",cc++);
     }
     */

    rtc_init();                 /* YACC1-D 2026-11-20: Y1IO_CARD=v1.2, the clock on P6 / P7 (software/rtcmodel.h) */
    vid_init();                 /* YACC1-D 2026-11-30: Y1VID_CARD (v1.0 / v1.3 / v1.4) and the V1.4's keyboard */
    vid_key_ready = uart_ready; vid_key_get = uart_byte;     /* Y1VID_KBD=stdin: the console feeds the PS/2 keyboard */
    in = 0;
    registers[PC].word = 0xf000;
    pushpopdepth = 0;
    pushpoprdepth = 0;

    if (load_standard) {
        char img[4096];                                  /* YACC1-D 2026-09-20: images found relative to the executable */
        exe_relative(img, sizeof img, "../../firmware/basic/basic.img", argv[0]);   load_file(img);
        exe_relative(img, sizeof img, "../../firmware/monitor/monitor.img", argv[0]); load_file(img);
    }
    if (load_filename) {
        load_file(load_filename);
    }
    if (!exit_on_halt) dump(0xf700, 0xf7ff);
    fflush(stdout);

    while (1) {

        ins = memory_read(register_read_word(PC));
        rtc_clk += opclocks[ins & 255];     /* YACC1-D 2026-11-20: the machine's clocks, the clock chip's time with Y1RTC_TIME */
        vid_clk += opclocks[ins & 255];     /* YACC1-D 2026-11-30: and the V1.4 keyboard's delays */
        icount++;
        if (pcfile) {
            unsigned pa = register_read_word(PC);
            pchist[pa]++; pcclk[pa] += opclocks[ins & 255]; ophist[ins & 255]++;
        }
        if (stackwatch) {
            unsigned sp = register_read_word(1), pc = register_read_word(PC);
            if (pc >= 0x5000 && pc < 0xD000) slast = icount;
            if (sstart && sp >= 0x5000 && sp < 0xD000 && sp < smin) smin = sp;
        }
        if (ilimit && icount > ilimit) {
            fflush(stdout);
            fprintf(stderr, "instruction limit reached at %04x after %lu instructions, R3=%04x\n", registers[PC].word, icount - 1, register_read_word(3));
            exit(0);
        }

        // trigger condition, for instance test PC value or a reg value
        if (registers[PC].word == 0x0000) {
            debug_mode(SINGLESTEP);
        }


        if (stepmode != 0) {
            if (stepmode == SINGLESTEP) {
                for (int t = 3; t < jsrdepth; t++)
                    printf("->");
                printf("singlestep [%02x] at [%04x] acc=[%02x] tmp=[%02x] R3=[%04x] R7=[%04x]\n", ins, registers[PC].word, acc, treg, register_read_word(3), register_read_word(7));
                debug_mode(SINGLESTEP);
            }

            if ((stepmode == JUMPOVER) && (jsrover <= jsrdepth)) {
                for (int t = 3; t < jsrdepth; t++)
                    printf("->");
                printf("singlestep [%02x] at [%04x] acc=[%02x] R3=[%04x] R7=[%04x]\n", ins, registers[PC].word, acc, register_read_word(3), register_read_word(7));
                debug_mode(SINGLESTEP);
            }
        }

        if ((register_read_word(PC) >= 0xe000) && (register_read_word(PC) <= 0xEFFF)) {
            for (int t = 3; t < jsrdepth; t++)
                DEBUG_PRINTF("->");
            DEBUG_PRINTF("Process opcode [%02x] at [%04x] acc=[%02x] R3=[%04x] R7=[%04x]\n", ins, registers[PC].word, acc, register_read_word(3), register_read_word(7));
        }

        register_inc(PC);
        switch (ins) {
            case START:
                badOpcode(ins);
                break;

            case ON:
                out_on();
                break;

            case OFF:
                out_off();
                break;

            case HALT:
                if (exit_on_halt) {
                    fflush(stdout);
                    fprintf(stderr, "HALT at %04x after %lu instructions, R3=%04x\n", registers[PC].word - 1, icount, register_read_word(3));
                    exit(0);
                }
                printf("\nHalt[%02x] at [%04x] acc=[%02x] tmp=[%02x] R3=[%04x] R7=[%04x]\n", ins, registers[PC].word - 1, acc, treg, register_read_word(3), register_read_word(7));
                dump(0x0200, 0x021f);
                dump(0x0f80, 0x0f8f);
                dump(0x0400, 0x040F);
                dump(0x1000, 0x1020);
                debug_mode(DEBUG_HALT);
                break;

            case JSR:
                jsrdepth++;
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);

                DEBUG_PRINTF("JSR pc=%04x sp=%04x jsrd=%d %02x%02x\n", (register_read_word(PC) - 3), register_read_word(SP), jsrdepth, hi, lo);
                //dump(0xdump0200, 0x020f);
                memory_write(register_read_word(SP), register_read_hi(PC));
                register_dec(SP);
                memory_write(register_read_word(SP), register_read_lo(PC));
                register_dec(SP);

                register_write_hi(PC, hi);
                register_write_lo(PC, lo);

                //printf("jsr opcode pc[%04x]\n", registers[PC].word);
                break;

            case RET:
                jsrdepth--;
                DEBUG_PRINTF("RET pc=%04x sp=%04x jsrd=%d ", (register_read_word(PC) - 1), register_read_word(SP), jsrdepth);
                //dump(0x0200, 0x020f);
                register_inc(SP);
                register_write_lo(PC, memory_read(register_read_word(SP)));
                register_inc(SP);
                register_write_hi(PC, memory_read(register_read_word(SP)));


                DEBUG_PRINTF(" return to %02x%02x\n", register_read_hi(PC), register_read_lo(PC));

                break;

            case JSRUR:
                jsrdepth++;
                reg = memory_read(register_read_word(PC)) & 0x07;
                register_inc(PC);

                DEBUG_PRINTF("JSR pc=%04x sp=%04x jsrd=%d %02x%02x\n", (register_read_word(PC) - 3), register_read_word(SP), jsrdepth, hi, lo);
                //dump(0xdump0200, 0x020f);
                memory_write(register_read_word(SP), register_read_hi(PC));
                register_dec(SP);
                memory_write(register_read_word(SP), register_read_lo(PC));
                register_dec(SP);

                /* YACC1-D 2026-09-22: PC <- Rn (the bytes were swapped here; the microcode copies hi to hi) */
                register_write_hi(PC, register_read_hi(reg));
                register_write_lo(PC, register_read_lo(reg));
                if (pcfile && register_read_word(PC) == 0x5000) { pc_dump(); pcseg++; }   /* -P: a new block */
                if (stackwatch && register_read_word(PC) == 0x5000) {   /* -S: Y1/OS starts a program */
                    stack_report(); sseg++; sstart = 0; smin = 0x10000; sicount = icount; slast = icount;
                }

                //printf("jsr opcode pc[%04x]\n", registers[PC].word);
                //printf("bad opcode [%02x] pc[%04x]\n", ins, register_read_word(PC));
                break;

            case PUSHR:
                reg = memory_read(register_read_word(PC)) & 0x07;
                register_inc(PC);
                //DEBUG_PRINTF("PUSHR reg=%d pc=%04x pre-sp=%04x\n", reg, (register_read_word(PC) - 1), register_read_word(SP));
                memory_write(register_read_word(SP), register_read_hi(reg));
                register_dec(SP);
                memory_write(register_read_word(SP), register_read_lo(reg));
                register_dec(SP);
                break;

            case POPR:
                reg = (memory_read(register_read_word(PC)) >> 4) & 0x07;
                register_inc(PC);
                //DEBUG_PRINTF("POPR reg=%d pc=%04x pre-sp=%04x\n", reg, (register_read_word(PC) - 1), register_read_word(SP));
                register_inc(SP);
                register_write_lo(reg, memory_read(register_read_word(SP)));
                register_inc(SP);
                register_write_hi(reg, memory_read(register_read_word(SP)));
                break;

            case PUSH:
                pushpopdepth++;
                //DEBUG_PRINTF("PUSH pc=%04x pre-sp=%04x ppd=%d\n", (register_read_word(PC) - 1), register_read_word(SP), pushpopdepth);
                memory_write(register_read_word(SP), acc_read());
                register_dec(SP);
                break;

            case POP:
                pushpopdepth--;
                //DEBUG_PRINTF("POP pc=%04x pre-sp=%04x ppd=%d\n", (register_read_word(PC) - 1), register_read_word(SP), pushpopdepth);
                register_inc(SP);
                acc_write(memory_read(register_read_word(SP)));
                break;

            case MVAT:
                treg = acc;
                break;

            case MVTA:
                acc = treg;
                break;

            case LDTI:
                treg = memory_read(register_read_word(PC));
                register_inc(PC);
                break;

            case LDAI:
                acc = memory_read(register_read_word(PC));
                register_inc(PC);
                break;

            case MOVRR:
                reg = memory_read(register_read_word(PC));
                register_inc(PC);
                src = reg & 0x0f;
                dest = (reg >> 4) & 0x0f;
                register_write_word(dest, register_read_word(src));
                break;

            case MVIB + REG0:
            case MVIB + REG1:
            case MVIB + REG2:
            case MVIB + REG3:
            case MVIB + REG4:
            case MVIB + REG5:
            case MVIB + REG6:
            case MVIB + REG7:
                reg = ins & 0x07;
                register_write_lo(reg, memory_read(register_read_word(PC)));
                register_inc(PC);
                break;

            case MVIW + REG0:
            case MVIW + REG1:
            case MVIW + REG2:
            case MVIW + REG3:
            case MVIW + REG4:
            case MVIW + REG5:
            case MVIW + REG6:
            case MVIW + REG7:
                reg = ins & 0x07;
                register_write_hi(reg, memory_read(register_read_word(PC)));
                register_inc(PC);
                register_write_lo(reg, memory_read(register_read_word(PC)));
                register_inc(PC);
                if (stackwatch && reg == 1 && register_read_word(1) >= 0x5000 && register_read_word(1) < 0xD000)
                    sstart = register_read_word(1);     /* the program's own stack */
                break;

            case MVRLA + REG0:
            case MVRLA + REG1:
            case MVRLA + REG2:
            case MVRLA + REG3:
            case MVRLA + REG4:
            case MVRLA + REG5:
            case MVRLA + REG6:
            case MVRLA + REG7:
                reg = ins & 0x07;
                acc_write(register_read_lo(reg));
                break;

            case MVRHA + REG0:
            case MVRHA + REG1:
            case MVRHA + REG2:
            case MVRHA + REG3:
            case MVRHA + REG4:
            case MVRHA + REG5:
            case MVRHA + REG6:
            case MVRHA + REG7:
                reg = ins & 0x07;
                acc_write(register_read_hi(reg));
                break;

            case MVARL + REG0:
            case MVARL + REG1:
            case MVARL + REG2:
            case MVARL + REG3:
            case MVARL + REG4:
            case MVARL + REG5:
            case MVARL + REG6:
            case MVARL + REG7:
                reg = ins & 0x07;
                register_write_lo(reg, acc_read());
                break;

            case MVARH + REG0:
            case MVARH + REG1:
            case MVARH + REG2:
            case MVARH + REG3:
            case MVARH + REG4:
            case MVARH + REG5:
            case MVARH + REG6:
            case MVARH + REG7:
                reg = ins & 0x07;
                register_write_hi(reg, acc_read());
                break;

            case LDAVR + REG0:
            case LDAVR + REG1:
            case LDAVR + REG2:
            case LDAVR + REG3:
            case LDAVR + REG4:
            case LDAVR + REG5:
            case LDAVR + REG6:
            case LDAVR + REG7:
                reg = ins & 0x07;
                acc = mem_rd(registers[reg].word);
                break;

            case STAVR + REG0:
            case STAVR + REG1:
            case STAVR + REG2:
            case STAVR + REG3:
            case STAVR + REG4:
            case STAVR + REG5:
            case STAVR + REG6:
            case STAVR + REG7:
                reg = ins & 0x07;
                mem_wr(registers[reg].word, acc);
                break;

            case INCR + REG0:
            case INCR + REG1:
            case INCR + REG2:
            case INCR + REG3:
            case INCR + REG4:
            case INCR + REG5:
            case INCR + REG6:
            case INCR + REG7:
                reg = ins & 0x07;
                registers[reg].word++;
                break;

            case DECR + REG0:
            case DECR + REG1:
            case DECR + REG2:
            case DECR + REG3:
            case DECR + REG4:
            case DECR + REG5:
            case DECR + REG6:
            case DECR + REG7:
                reg = ins & 0x07;
                registers[reg].word--;
                break;

            case OUTA + PORT0:
            case OUTA + PORT1:
            case OUTA + PORT2:
            case OUTA + PORT3:
            case OUTA + PORT4:
            case OUTA + PORT5:
            case OUTA + PORT6:
            case OUTA + PORT7:
            case OUTA + PORT8:
            case OUTA + PORT9:
            case OUTA + PORT10:
            case OUTA + PORT11:
            case OUTA + PORT12:
            case OUTA + PORT13:
            case OUTA + PORT14:
            case OUTA + PORT15:
                portaddr = ins & 0x0f;
                port[portaddr] = acc;
                if (portaddr == 2) {
                    myputchar(port[portaddr]);
                    DEBUG_PRINTF(" ");
                }
                if (portaddr == 1 && port[0] == 0x40) myputchar(port[1]);   /* 2026-09-26: THR */
                if (rtc.present && (portaddr == RTC_PORT_REG || portaddr == RTC_PORT_DATA)) rtc_io_write(portaddr, acc);   /* 2026-11-20 */
                if (portaddr == CF_PORT_SEL || portaddr == CF_PORT_DATA) cf_io_write(portaddr, acc);
                vid_io_write(portaddr, acc);                    /* 2026-11-30: the video card V1.4's PD */
                break;

            case OUTI + PORT0:
            case OUTI + PORT1:
            case OUTI + PORT2:
            case OUTI + PORT3:
            case OUTI + PORT4:
            case OUTI + PORT5:
            case OUTI + PORT6:
            case OUTI + PORT7:
            case OUTI + PORT8:
            case OUTI + PORT9:
            case OUTI + PORT10:
            case OUTI + PORT11:
            case OUTI + PORT12:
            case OUTI + PORT13:
            case OUTI + PORT14:
            case OUTI + PORT15:
                portaddr = ins & 0x0f;
                port[portaddr] = memory_read(register_read_word(PC));
                register_inc(PC);


                if ((port[0] == 0x40) && (portaddr == 1))
                    myputchar(port[portaddr]);
                if (rtc.present && (portaddr == RTC_PORT_REG || portaddr == RTC_PORT_DATA)) rtc_io_write(portaddr, port[portaddr]);   /* 2026-11-20 */
                if (portaddr == CF_PORT_SEL || portaddr == CF_PORT_DATA) cf_io_write(portaddr, port[portaddr]);
                vid_io_write(portaddr, port[portaddr]);         /* 2026-11-30: the video card V1.4's PD */
                break;

            case LDZ + REG0:    /* YACC1-D 2026-09-24: LDZ Rn,d = Rn <- the word at (R6.hi : d), as the microcode */
            case LDZ + REG1:    /* builds it: IR.hi <- R6.hi, IR.lo <- d, then LDR's second half ($80-$87, */
            case LDZ + REG2:    /* was OUTVR, which had no microcode) */
            case LDZ + REG3:
            case LDZ + REG4:
            case LDZ + REG5:
            case LDZ + REG6:
            case LDZ + REG7:
                reg = ins & 0x07;
                register_write_hi(IR, register_read_hi(ZP));
                register_write_lo(IR, memory_read(register_read_word(PC)));
                register_inc(PC);
                register_write_hi(reg, memory_read(register_read_word(IR)));
                register_inc(IR);
                register_write_lo(reg, memory_read(register_read_word(IR)));
                register_inc(IR);
                break;

            case STZ + REG0:    /* YACC1-D 2026-09-24: STZ Rn,d = the word at (R6.hi : d) <- Rn ($88-$8F) */
            case STZ + REG1:
            case STZ + REG2:
            case STZ + REG3:
            case STZ + REG4:
            case STZ + REG5:
            case STZ + REG6:
            case STZ + REG7:
                reg = ins & 0x07;
                register_write_hi(IR, register_read_hi(ZP));
                register_write_lo(IR, memory_read(register_read_word(PC)));
                register_inc(PC);
                memory_write(register_read_word(IR), register_read_hi(reg));
                register_inc(IR);
                memory_write(register_read_word(IR), register_read_lo(reg));
                register_inc(IR);
                break;

            case INP + PORT0:
            case INP + PORT1:
            case INP + PORT2:
            case INP + PORT3:
            case INP + PORT4:
            case INP + PORT5:
            case INP + PORT6:
            case INP + PORT7:
            case INP + PORT8:
            case INP + PORT9:
            case INP + PORT10:
            case INP + PORT11:
            case INP + PORT12:
            case INP + PORT13:
            case INP + PORT14:
            case INP + PORT15:
                portaddr = ins & 0x0f;
                if ((port[0] == 1) && (firstSwitchRead == 1) && (portaddr == 1)) {
                    firstSwitchRead = 0;
                    acc = 0xff;
                }
                if (portaddr == 1 && (port[0] & 0x40)) acc = uart_read(port[0]);   /* 2026-09-26: the UART */
                if (portaddr == 2) {
                    acc = mygetchar(); // get a char
                    
                    //printf("in char %x\n", acc);
                }
                if (rtc.present && (portaddr == RTC_PORT_REG || portaddr == RTC_PORT_DATA)) acc = rtc_io_read(portaddr);   /* 2026-11-20: the I/O card V1.2's clock */
                if (portaddr == CF_PORT_DATA || portaddr == CF_PORT_SEL) acc = cf_io_read(portaddr);
                if (portaddr == 0xD || portaddr == 0xE) { int v = vid_io_read(portaddr); if (v >= 0) acc = v; }   /* 2026-11-30: the V1.4 */
                break;
                
            case OPCODE_A5:
                badOpcode(ins);
                break;
            case BRUR:      /* YACC1-D 2026-09-22: BRUR Rn = PC <- Rn (2 bytes, register in the operand byte) */
                reg = memory_read(register_read_word(PC)) & 0x07;
                register_write_word(PC, register_read_word(reg));
                break;
                
            case OPCODE_AE:    
                badOpcode(ins);
                break;
                
            case BR:
            case BRZ:
            case BRNZ:
            case BRINH:
            case BRINL:
            case BRC:
            case BRLT:
            case BREQ:
            case BRGT:
            case BRNEQ:
            case BR16Z:
            case BR16NZ:
            case BRDEV:
            
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);

                switch (ins) {
                    case BR:
                        register_write_hi(PC, hi);
                        register_write_lo(PC, lo);
                        break;

                    case BRZ:

                        if (acc == 0) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRNZ:
                        if (acc != 0) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRINH:
                        if (in == 1) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRINL:
                        if (in == 0) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case 0xa5: /* not implemented yet4*/
                        badOpcode(ins);

                        if (!carry) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRC:
                        if (carry) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRLT:
                        if (acc < treg) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BREQ:
                        if (acc == treg) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRGT:
                        if (acc > treg) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BRNEQ:
                        if (acc != treg) {
                            register_write_hi(PC, hi);
                            register_write_lo(PC, lo);
                        }
                        break;

                    case BR16Z:
                        badOpcode(ins);
                        break;

                    case BR16NZ:
                        badOpcode(ins);
                        break;



                    case 0xae:
                        badOpcode(ins);
                        break;

                    case BRDEV: // emulator does not branch, hardware does branch
                        if (vkb.machine) {      /* YACC1-D 2026-11-30: Y1VID_KBD=stdin: the ROM takes the machine's */
                            register_write_hi(PC, hi);   /* path (the UART, and the video card V1.4's keyboard) */
                            register_write_lo(PC, lo);
                        }
                        break;
                }
                break;

            case ADDI:
                if ((acc + memory_read(register_read_word(PC))) > 255) {
                    carry = true;
                } else {
                    carry = false;
                }
                acc += memory_read(register_read_word(PC));
                register_inc(PC);
                break;

            case SUBI: // borrow flag?
                //printf("s1 %d ",acc);
                acc = acc - memory_read(register_read_word(PC));
                //printf("s2 %d ",acc);
                register_inc(PC);
                break;

            case ORI:
                acc |= memory_read(register_read_word(PC));
                register_inc(PC);
                break;

            case ANDI:
                acc &= memory_read(register_read_word(PC));
                register_inc(PC);
                break;

            case XORI:
                acc ^= memory_read(register_read_word(PC));
                register_inc(PC);
                break;

            case INVA:
                acc = ~acc;
                break;

            case SHL:
                acc = acc << 1;
                break;

            case SHR:
                acc = acc >> 1;
                break;

            case ADDT:
                if ((acc + treg) > 255) {
                    carry = true;
                } else {
                    carry = false;
                }
                acc = acc + treg;
                break;

            case SUBT: //borrow flag?
                acc = acc - treg;
                break;

            case ORT:
                acc = acc | treg;
                break;

            case ANDT:
                acc = acc & treg;
                break;

            case XORT:
                acc = acc ^ treg;
                break;

            case RSHL:
                if (acc & 0x80)
                    tmpCarry = true;
                else
                    tmpCarry = false;

                acc = acc << 1;
                if (tmpCarry)
                    acc = acc | 0x01;
                break;

            case RSHR:
                if (acc & 0x01)
                    tmpCarry = true;
                else
                    tmpCarry = false;

                acc = acc >> 1;
                if (tmpCarry)
                    acc = acc | 0x80;
                break;

            case PSHR:
                if (acc & 0x80)
                    tmpCarry = true;
                else
                    tmpCarry = false;
                acc = acc >> 1;
                if (tmpCarry)
                    acc = acc | 0x80;
                break;

            case ADDIW + REG0:  /* YACC1-D 2026-09-24: ADDIW Rn,#w = Rn <- Rn + w (w big-endian, 3 bytes; $C0-$C7, */
            case ADDIW + REG1:  /* was LDTVR, which had no microcode). As the microcode: the low bytes added, */
            case ADDIW + REG2:  /* then the high bytes with that carry; ACC = the result's high byte, carry = */
            case ADDIW + REG3:  /* the carry out of bit 15 */
            case ADDIW + REG4:
            case ADDIW + REG5:
            case ADDIW + REG6:
            case ADDIW + REG7:
                reg = ins & 0x07;
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                tmpCarry = (register_read_lo(reg) + lo) > 255;
                register_write_lo(reg, (unsigned char) (register_read_lo(reg) + lo));
                carry = (register_read_hi(reg) + hi + tmpCarry) > 255;
                acc = (unsigned char) (register_read_hi(reg) + hi + tmpCarry);
                register_write_hi(reg, acc);
                break;

            case SHL16 + REG0:  /* YACC1-D 2026-09-24: SHL16 Rn = Rn <- Rn << 1 (Rn + Rn; $C8-$CF, was STTVR, which */
            case SHL16 + REG1:  /* had no microcode). ACC = the result's high byte, carry = bit 15 of the old Rn */
            case SHL16 + REG2:
            case SHL16 + REG3:
            case SHL16 + REG4:
            case SHL16 + REG5:
            case SHL16 + REG6:
            case SHL16 + REG7:
                reg = ins & 0x07;
                carry = (register_read_word(reg) & 0x8000) != 0;
                register_write_word(reg, (unsigned short) (register_read_word(reg) << 1));
                acc = register_read_hi(reg);
                break;

            case LDIVR + REG0:
            case LDIVR + REG1:
            case LDIVR + REG2:
            case LDIVR + REG3:
            case LDIVR + REG4:
            case LDIVR + REG5:
            case LDIVR + REG6:
            case LDIVR + REG7:
                reg = ins & 0x07;
                mem_wr(registers[reg].word, memory_read(register_read_word(PC)));
                register_inc(PC);
                break;

            case BRVR + REG0:
            case BRVR + REG1:
            case BRVR + REG2:
            case BRVR + REG3:
            case BRVR + REG4:
            case BRVR + REG5:
            case BRVR + REG6:
            case BRVR + REG7:
                reg = ins & 0x07;
                /* YACC1-D 2026-09-22: as the microcode does it (docs/isa/steps.txt): the word AT Rn goes into the
                   branch register, Rn += 2, then PC <- branch register = an indirect jump through a vector.
                   (This loaded Rn itself from [Rn] and never branched.) */
                hi = memory_read(register_read_word(reg));
                register_inc(reg);
                lo = memory_read(register_read_word(reg));
                register_inc(reg);
                register_write_hi(PC, hi);
                register_write_lo(PC, lo);
                break;
            case CSHL:
                if (acc & 0x80)
                    tmpCarry = true;
                else
                    tmpCarry = false;

                acc = acc << 1;
                if (carry)
                    acc = acc | 0x01;
                carry = tmpCarry;
                break;
            case CSHR:
                if (acc & 0x01)
                    tmpCarry = true;
                else
                    tmpCarry = false;

                acc = acc >> 1;
                if (carry)
                    acc = acc | 0x80;
                carry = tmpCarry;
                break;
            case ADDIC:
                if ((acc + carry + memory_read(register_read_word(PC))) > 255) {
                    tmpCarry = true;
                } else {
                    tmpCarry = false;
                }
                acc = acc + memory_read(register_read_word(PC)) + carry;
                if (tmpCarry)
                    carry = true;
                else
                    carry = false;
                register_inc(PC);
                break;
            case ADDTC:
                if ((acc + carry + treg) > 255) {
                    tmpCarry = true;
                } else {
                    tmpCarry = false;
                }
                acc = acc + treg + carry;
                if (tmpCarry)
                    carry = true;
                else
                    carry = false;
                break;
            case LDA:
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                register_write_lo(IR, lo);
                register_write_hi(IR, hi);
                acc = memory_read(register_read_word(IR));
                break;
            case STA:
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                register_write_lo(IR, lo);
                register_write_hi(IR, hi);
                memory_write(register_read_word(IR), acc);
                break;
            case LDT:
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                register_write_lo(IR, lo);
                register_write_hi(IR, hi);
                treg = memory_read(register_read_word(IR));
                break;
            case STT:
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                register_write_lo(IR, lo);
                register_write_hi(IR, hi);
                memory_write(register_read_word(IR), treg);
                break;

            case STR + REG0:
            case STR + REG1:
            case STR + REG2:
            case STR + REG3:
            case STR + REG4:
            case STR + REG5:
            case STR + REG6:
            case STR + REG7:
                reg = ins & 0x07;
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                register_write_lo(IR, lo);
                register_write_hi(IR, hi);

                memory_write(register_read_word(IR), register_read_hi(reg));
                register_inc(IR);
                memory_write(register_read_word(IR), register_read_lo(reg));
                register_inc(IR);
                /*
                register_write_hi(reg, memory_read(register_read_word(IR)));
                register_inc(IR);
                register_write_lo(reg, memory_read(register_read_word(IR)));
                register_inc(IR);*/
                break;

            case LDR + REG0:
            case LDR + REG1:
            case LDR + REG2:
            case LDR + REG3:
            case LDR + REG4:
            case LDR + REG5:
            case LDR + REG6:
            case LDR + REG7:
                reg = ins & 0x07;
                hi = memory_read(register_read_word(PC));
                register_inc(PC);
                lo = memory_read(register_read_word(PC));
                register_inc(PC);
                register_write_lo(IR, lo);
                register_write_hi(IR, hi);
                register_write_hi(reg, memory_read(register_read_word(IR)));
                register_inc(IR);
                register_write_lo(reg, memory_read(register_read_word(IR)));
                register_inc(IR);
                break;

            case OPCODE_F8:
                badOpcode(ins);
                break;

            case OPCODE_F9:
                badOpcode(ins);
                break;

            case OPCODE_FA:
                badOpcode(ins);
                break;

            case INTE:
                // do nothing
                break;

            case INTD://HACK do nothing
                // do nothing
                break;

            case IRET://hack do nothing
                badOpcode(ins);
                break;

            case IADDR: //hack load interrupt address for now just skip
                register_inc(PC);
                register_inc(PC);
                // do nothing
                break;

            case INT:
                badOpcode(ins);
                break;
        }
    }
    return (EXIT_SUCCESS);
}

