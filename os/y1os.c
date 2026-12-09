/*
 * Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026
 */

/* y1os.c - Y1/OS v0.1 (2026-09-23; v0 2026-09-22): a RAM-resident shell and file layer over a P8XFS v2 volume, for
   the YACC1. Loaded from the CompactFlash card (LBA 1.., OSCNT sectors) to $1000 by the monitor's O command, which
   JSRURs it; `exit` returns to the monitor. Written in C for y1cc (static frames: nothing here recurses; paths are
   walked iteratively). Console and sectors come from the ROM's BIOS vectors (lib_abi.c); the filesystem lives here.

   Shell:  dir [path]  cd path  pwd  cat path  load path  run path [args]  save path addr len  del path
           mkdir path  rmdir path  ren path newname  help  exit
           cmd [< in] [> out | >> out] [| cmd ...]   (2026-09-23: redirection and pipes, up to NSEG commands)
           a /bin/<name> program comes FIRST, even over a built-in of that name (since 2026-09-23: the ported /bin dir,
           cat, pwd, del, help replace the built-ins, which stay for a card without /bin); an unknown word runs <name>
           in the current directory; the rest of the line is the program's argument tail.
   Paths: absolute /a/b or relative, '.' and '..' are the directory's own entries. Names are case-sensitive, as the
   host tool writes them (tools/p8xfs.py), 1..12 characters, stored space-padded. Programs are compiled with
   `y1cc --org 0x5000` and put with `--load 0x5000 --exec 0x5000`; they return with RET (main returns) and find
   their arguments with argstr().

   The file API (2026-09-23): the fs_* functions below are the OS's own file layer; the shell's commands use them
   and nothing else. Programs reach the same functions through the syscall table: at boot main() writes the address
   of each h_* handler into SYSTAB ($0F14 + 2n, lib_abi.c SYS_n) with funcaddr(); y1cc's sys(n, a, b, c) puts the
   arguments in SYSARG0..2 ($0F06..), JSRURs the entry, and returns SYSRES ($0F0C): always a full 16-bit word,
   1/0 for yes/no, a handle or 0, a count, a byte or 65535 for none / end of file; os/lib_fs.c wraps that as
   fopen()/fgetc()/... Handles are 1..NH, each with its own 512-byte buffer and position: a read handle streams a
   file byte-wise (GETC) or sector-wise (READ, straight into the caller's buffer); a directory handle hands out the
   live 32-byte entries (READDIR); ONE write handle at a time appends at the volume's free pointer (boot block byte
   4, LE16) and CLOSE registers the file (name, start, length, load, exec) in the first free directory slot and
   moves the free pointer - as tools/p8xfs.py does, so the host tool reads what the OS wrote and vice versa.
   Directory entries are the 32-byte P8XFS v2 records, little-endian on disk (le16()/put16() assemble them
   byte-wise; the YACC1's own words are big-endian, which never matters here). Positions and lengths are 24 bits
   (since 2026-09-25; 16 before, and a file over 64K could not be opened): a file is up to 16M - 1 bytes, its entry's
   byte 18 holding bits 16-23 as P8XFS's "64K multiples". A file a program leaves open is closed by the shell when the program returns. The console
   syscalls CONIN (no echo, through the ROM's UARTINNE vector added the same day) and CONST let a program read
   its input the way the P8X filters do.

   Redirection and pipes (2026-09-23): this file and every /bin command are compiled with `y1cc --os`, so putchar/
   puts are the syscall CONOUT and getchar is CONIN. CONOUT writes to the file the shell opened for `>`/`>>`/a pipe
   (so_h), else to the raw console (bios CHAROUT); CONIN/CONST read the `<` file or the pipe (si_h), else the
   console; KEYIN is always the keyboard (the pager's and vi's keys). A pipe `a | b` runs a with its output to
   /pipe0.tmp, then b with its input from it (the next stage writes /pipe1.tmp, then /pipe0.tmp again...), and
   the temp files are deleted after the last stage: the commands run one after the other, there is no
   multitasking. Diagnostics of the shell (and eputs() in the commands, lib_err.c) go to the raw console. */
#include "lib_abi.c"
#include "y1lib.c"

#define SEC 512
#define ENT 32
#define ROOT_LBA 33
#define ROOT_SECS 4
#define DIR_SECS 16             /* a new directory's extent, as p8xfs.py mkdir makes it: 254 entries (2026-11-05; 4 and
                                   62 before, and directories cannot grow: their extent has files right behind it) */
#define F_END 0
#define F_FILE 1
#define F_DIR 2
#define F_DEL 255
#define NH 4                    /* handles 1..NH */
#define M_FREE 0
#define M_READ 1
#define M_WRITE 2
#define M_DIR 3
#define NOSEC 65535             /* h_cur: nothing loaded */

/* 2026-11-03: the sector buffer and the line and path buffers live in low RAM while the OS runs, out of its 16K
   (as the handles' buffers at HBUFS): page zero (nothing else uses it) and BASIC's variables, state and input line,
   idle while the OS runs, whose image has overwritten BASIC's program at $1000 anyway. $0200-$020F stays unused:
   it is where a bad handle 0's buffer would fall (hb(0)), and tests/os/badhandle watches it. main() points them. */
#define LOW_SBUF 0x0000         /* 512: $0000-$01FF */
#define LOW_PBUF 0x0210         /* 64 */
#define LOW_CWD 0x0250          /* 64 */
#define LOW_LINE 0x0290         /* 130 */
#define LOW_XPATH 0x0320        /* 64, to $035F */
char *sbuf;                     /* the OS's own sector buffer (512): directory scans, the boot block */
/* the handles' sector buffers, 512 each: hb(h) = HBUFS + 512 * (h - 1), $0400..$0BFF. In the system page since
   2026-09-23 (they left the OS's 16K to make room for redirection): BASIC's token-line scratch $0400-$04FF (BASIC
   is not running while the OS is) and the free $0500-$0BFF, below the stack's floor $0C00 (firmware/abi/README.md) */
#define HBUFS 0x0400
char *line;                     /* the command line (130: up to 128 characters; the tail goes to ARGBUF, ARGMAX) */
char *cwdpath;                  /* the current path (64), for the prompt and GETCWD */
char *pbuf;                     /* a working copy of a path (64; parent_of, fs_chdir) */
int cwd_lba, cwd_secs;          /* the current directory's extent */
int rlba, rsecs;                /* the directory resolve() is scanning */
int p_lba, p_secs;              /* parent_of(): the directory that holds the leaf */
char *leaf;                     /* parent_of(): the last path component, NUL-terminated (inside pbuf) */
int free_lba;                   /* the volume's free-sector pointer (boot block bytes 4-5), kept in step on disk */
/* the entry the last lookup found */
int e_lba, e_secs, e_len, e_lenhi, e_load, e_exec;
char e_flags;
int e_slba, e_off;              /* where it sits on disk: sector LBA and byte offset (0/0 = no slot: the root itself) */
char e_raw[32];                 /* the record as read (its name space-padded at 0..11; ENTRY/RESOLVE copy it out)   */
/* the handle table */
char h_mode[5];
int h_lba[5], h_len[5], h_pos[5], h_cur[5];   /* start LBA; length (dir: extent bytes); position; sector in hb(h) */
char h_lenx[5], h_posx[5];      /* bits 16-23 of the length and the position (24-bit files, 2026-09-25) */
int wh;                         /* the write handle in use, 0 none: CREATE/MKDIR allocate at free_lba, so one at a time */
int w_dlba, w_dsecs, w_load, w_exec;          /* the write handle's directory and header */
char w_name[13];
int w_oslba, w_ooff;            /* the live same-named file a CREATE replaces: its entry's sector/offset (0 = none) */
/* running programs (2026-09-25): EXIT and EXEC end a program from anywhere inside it, so the shell's SP is kept
   while one runs and put back by a small machine-code stub (y1cc cannot set R1): stub+0 = MOVRR R1,R5 / STR R5,os_sp /
   LDR R7,ex_addr / JSRUR R7 / RET calls the program; stub+11 = LDR R1,os_sp / RET returns from that call as if the
   program had returned, whatever its own stack (y1cc --stack). install() puts the two addresses in. */
int os_sp;                      /* the shell's SP inside the stub, while a program runs */
int ex_addr;                    /* the program's exec address */
int ex_code;                    /* its status: 0, or what it gave EXIT; STATUS ($0F0E) after it */
char ex_pend;                   /* EXEC: xpath runs next (1 a program; 2 a script, name.sh: 2026-11-03) */
char *xpath;                    /* EXEC's program (64), out of the program area */
char stub[] = {15, 81, 237, 0, 0, 247, 0, 0, 6, 7, 5, 241, 0, 0, 5};
/* scripts (2026-11-03): the running one's extent, length and read position (up to 64K, read from its sectors: a
   `cd` inside it, or the file replaced while it runs, changes nothing); up to 4 nest, the interrupted ones in sc_stk
   (3 words each); sc_err: the line failed (a shell diagnostic, or a program's status other than 0) */
int sc_dep, sc_lba, sc_len, sc_pos, sc_csec;
int sc_stk[9];
char sc_err;
char sc_ok;                    /* (2026-11-20) the script's line started with -: it may fail */
int si_h, so_h;                 /* the shell's redirection: 0 = the console, else the handle of the < file / pipe
                                   (SI_EMPTY: a pipe stage after one that wrote its own > file: empty input) and of
                                   the > or >> file / pipe */
#define SI_EMPTY 255            /* not a handle: fs_getc() of it is 65535 at once */
#define NSEG 4                  /* commands in a pipeline */
char *seg[NSEG];                /* the pipeline's commands (inside line[]) */
char *rin[NSEG], *rout[NSEG];   /* each command's < and > / >> file name (inside line[]), 0 = none */
char rapp[NSEG];                /* 1: that > is >> */

int cfread(int lba, char *buf) {
    poke(CFLBA0, lba); poke(CFLBA1, lba >> 8); poke(CFLBA2, 0);
    return bios(CFREAD, buf, 0);
}
int cfwrite(int lba, char *buf) {
    poke(CFLBA0, lba); poke(CFLBA1, lba >> 8); poke(CFLBA2, 0);
    return bios(CFWRITE, buf, 0);
}
char *hb(int h) { return HBUFS - 512 + (h << 9); }
int le16(char *p) { return p[0] | (p[1] << 8); }
void put16(char *p, int v) { p[0] = v; p[1] = v >> 8; }
char getch() { return bios(UARTIN, 0, 0); }
void crlf() { putchar(10); }
void raw_out(int c) {           /* the raw console (CHAROUT); an LF goes out as LF CR, the monitor's line end
                                   (2026-11-03: a bare LF staircased on a terminal). Files and pipes keep LF alone. */
    bios(CHAROUT, 0, c);
    if (c == 10) bios(CHAROUT, 0, 13);
}
void eputs(char *s) {           /* a diagnostic line on the raw console, whatever stdout is: the shell's errors
                                   never land in a > file or a pipe. It marks the line failed: a running script
                                   stops after it (2026-11-03) */
    sc_err = 1;
    if (peek(ERRTO)) { puts(s); return; }   /* (2026-11-20) ERRTO set: to stdout, so a > file catches it */
    while (*s) raw_out(*s++);
    raw_out(10);
}

/* ---- directory entries ------------------------------------------------------------------------------------ */
void take_entry(int o) {        /* the e_* globals <- the 32-byte entry at sbuf[o] */
    int i;
    for (i = 0; i < 32; i++) e_raw[i] = sbuf[o + i];
    e_lba = le16(sbuf + o + 12);
    e_len = le16(sbuf + o + 16);
    e_lenhi = sbuf[o + 18];
    e_load = le16(sbuf + o + 20);
    e_exec = le16(sbuf + o + 22);
    e_flags = sbuf[o + 24];
    e_off = o;
    e_secs = (e_len >> 9) + e_lenhi * 128;     /* ceil(length / 512); not (e_len + 511) / 512, which wraps at 16 bits */
    if (e_len & 511) e_secs++;                  /* for 65,025..65,535 bytes: 1 sector instead of 128 (fixed 2026-09-23) */
    if (e_secs == 0) e_secs = 1;
}

void put_name(int o, char *nm) {    /* the name field of the entry at sbuf[o] <- nm, space-padded to 12 */
    int i;
    for (i = 0; i < 12; i++) { sbuf[o + i] = *nm ? *nm : ' '; if (*nm) nm++; }
}

/* write an entry into sbuf[o]: name (NUL-terminated), start, length (its low 16 bits: fs_close sets byte 18), load,
   exec, flags; the rest zero */
void set_entry(int o, char *nm, int start, int len, int load, int exec, int flags) {
    int i;
    put_name(o, nm);
    for (i = 12; i < 32; i++) sbuf[o + i] = 0;
    put16(sbuf + o + 12, start); put16(sbuf + o + 16, len);
    put16(sbuf + o + 20, load); put16(sbuf + o + 22, exec);
    sbuf[o + 24] = flags;
}

int name_is(int o, char *nm, int n) {   /* does the entry at sbuf[o] carry the n-char name nm (space padded)? */
    int i;
    for (i = 0; i < 12; i++) {
        if (i < n) { if (sbuf[o + i] != nm[i]) return 0; }
        else if (sbuf[o + i] != ' ') return 0;
    }
    return 1;
}

/* find nm (n chars) in the directory extent (dlba, dsecs); fills e_* and returns 1, or 0 */
int find_in(int dlba, int dsecs, char *nm, int n) {
    int s, o;
    for (s = 0; s < dsecs; s++) {
        if (cfread(dlba + s, sbuf)) { eputs("CF read error"); return 0; }
        for (o = 0; o < 512; o += ENT) {
            if (sbuf[o + 24] == F_END) return 0;
            if (sbuf[o + 24] == F_DEL) continue;
            if (name_is(o, nm, n)) { e_slba = dlba + s; take_entry(o); return 1; }
        }
    }
    return 0;
}

/* the first free slot ($00 end mark or $FF tombstone) of a directory extent: e_slba/e_off, its sector in sbuf; 0 full */
int find_slot(int dlba, int dsecs) {
    int s, o;
    for (s = 0; s < dsecs; s++) {
        if (cfread(dlba + s, sbuf)) return 0;
        for (o = 0; o < 512; o += ENT)
            if (sbuf[o + 24] == F_END || sbuf[o + 24] == F_DEL) { e_slba = dlba + s; e_off = o; return 1; }
    }
    return 0;
}

/* resolve a path: the final entry in e_*, its directory in rlba/rsecs. Returns 1 found, 0 not found.
   "" and "/" are the current / root directory themselves (no slot: e_slba = 0). */
int resolve(char *path) {
    int i, n; char *p;
    p = path;
    if (*p == '/') { rlba = ROOT_LBA; rsecs = ROOT_SECS; p++; }
    else { rlba = cwd_lba; rsecs = cwd_secs; }
    if (*p == 0) {
        e_lba = rlba; e_secs = rsecs; e_flags = F_DIR; e_len = rsecs * 512; e_lenhi = 0; e_load = e_exec = 0;
        e_slba = e_off = 0;
        for (i = 0; i < 32; i++) e_raw[i] = i < 12 ? ' ' : 0;
        e_raw[0] = '.'; put16(e_raw + 12, e_lba); put16(e_raw + 16, e_len); e_raw[24] = F_DIR;
        return 1;
    }
    while (*p) {
        n = 0;
        while (p[n] && p[n] != '/') n++;
        if (n > 12) return 0;
        if (!find_in(rlba, rsecs, p, n)) return 0;
        p += n;
        if (*p == '/') {
            p++;
            if (*p == 0) break;             /* trailing slash */
            if (e_flags != F_DIR) return 0;
            rlba = e_lba; rsecs = e_secs;
        }
    }
    return 1;
}

/* the directory that holds a path's last component -> p_lba/p_secs, the component -> leaf (1..12 chars, not . or ..) */
int parent_of(char *path) {
    int i, n, last;
    n = strlen(path);
    if (n == 0 || n > 62) return 0;
    strcpy(pbuf, path);
    last = 65535;
    for (i = 0; i < n; i++) if (pbuf[i] == '/') last = i;
    if (last == 65535) { leaf = pbuf; p_lba = cwd_lba; p_secs = cwd_secs; }
    else {
        leaf = pbuf + last + 1;
        if (last == 0) { p_lba = ROOT_LBA; p_secs = ROOT_SECS; }
        else {
            pbuf[last] = 0;
            if (!resolve(pbuf) || e_flags != F_DIR) return 0;
            p_lba = e_lba; p_secs = e_secs;
        }
    }
    n = strlen(leaf);
    if (n == 0 || n > 12) return 0;
    if (leaf[0] == '.' && (n == 1 || (n == 2 && leaf[1] == '.'))) return 0;
    return 1;
}

void tombstone() {              /* flag the entry at e_slba/e_off deleted */
    if (cfread(e_slba, sbuf)) return;
    sbuf[e_off + 24] = F_DEL;
    cfwrite(e_slba, sbuf);
}

int read_free() {               /* free_lba <- the boot block's free pointer; 1 = read error. At boot and after every
                                   program (run_prog): a program may move it behind the OS's back (/bin/pack) */
    if (cfread(0, sbuf)) return 1;
    free_lba = le16(sbuf + 4);
    return 0;
}

void write_free() {             /* the boot block's free pointer <- free_lba */
    if (cfread(0, sbuf)) return;
    put16(sbuf + 4, free_lba);
    cfwrite(0, sbuf);
}

/* ---- the file layer: what the shell and the syscalls share ------------------------------------------------- */
int new_handle() {
    int h;
    for (h = 1; h <= NH; h++) if (h_mode[h] == M_FREE) return h;
    return 0;
}

int open_ent(int mode) {        /* a handle on the entry in e_* (a file for M_READ, a directory extent for M_DIR) */
    int h;
    h = new_handle();
    if (!h) return 0;
    h_mode[h] = mode; h_lba[h] = e_lba; h_pos[h] = 0; h_cur[h] = NOSEC; h_posx[h] = 0;
    h_len[h] = mode == M_DIR ? e_secs << 9 : e_len;
    h_lenx[h] = mode == M_DIR ? 0 : e_lenhi;
    return h;
}

int fs_open(char *path) {
    if (!resolve(path) || e_flags != F_FILE || e_raw[19]) return 0;     /* 16M and more: not (24-bit positions) */
    return open_ent(M_READ);
}

int fs_opendir(char *path) {
    if (!resolve(path) || e_flags != F_DIR) return 0;
    return open_ent(M_DIR);
}

/* (the handle fields are copied into locals below: an indexed h_pos[h] costs y1cc ~25 bytes per access, a local 3) */
int mode_of(int h) { return h < 1 || h > NH ? M_FREE : h_mode[h]; }

/* positions and lengths are 24 bits (2026-09-25): h_posx/h_lenx hold bits 16-23, a sector number is 16 bits */
int at_end(int h) {             /* position >= length */
    int px, lx;
    px = h_posx[h]; lx = h_lenx[h];
    if (px != lx) return px > lx;
    return h_pos[h] >= h_len[h];
}
int sec_of(int x, int p) { return (x << 7) | (p >> 9); }   /* the sector number of the position x:p */

/* the sector holding the position -> buf (512 bytes); returns the bytes of the file in it, 0 at the end.
   The position moves to the end of that sector: sector-wise and byte-wise reads mix only at sector boundaries. */
int fs_read(int h, char *buf) {
    int s, m;
    m = mode_of(h);
    if (m == M_FREE || m == M_WRITE || at_end(h)) return 0;
    s = sec_of(h_posx[h], h_pos[h]);
    if (cfread(h_lba[h] + s, buf)) return 0;
    if (s == sec_of(h_lenx[h], h_len[h])) {    /* the last, partial sector: the position is the length */
        h_pos[h] = h_len[h];
        return h_len[h] & 511;
    }
    s++;
    h_posx[h] = s >> 7; h_pos[h] = s << 9;
    return 512;
}

int fs_seek(int h, int hi, int lo) {    /* SEEK (2026-09-25): a read handle's position <- hi:lo, not past the length;
                                   inside a sector that sector is loaded into the handle's buffer; 1 done */
    int s;
    if (mode_of(h) != M_READ || hi > h_lenx[h] || (hi == h_lenx[h] && lo > h_len[h])) return 0;
    if (lo & 511) {
        s = sec_of(hi, lo);
        if (cfread(h_lba[h] + s, hb(h))) return 0;
        h_cur[h] = s;
    }
    h_pos[h] = lo; h_posx[h] = hi;
    return 1;
}

int fs_getc(int h) {            /* the next byte through the handle's own buffer; 65535 at the end. (y1os.asm
                                   compares s with h_cur only on a sector boundary and trusts the buffer inside a
                                   sector - OPEN, READ, SEEK and a sector's last byte leave the position on a
                                   boundary or load the sector: the same bytes. Its compare read h_lba instead of
                                   h_cur 2026-09-25..27, stale bytes where s == h_lba: tests/os/rdnlow.session) */
    int s, pos; char *b;
    if (mode_of(h) != M_READ || at_end(h)) return 65535;
    pos = h_pos[h];
    s = sec_of(h_posx[h], pos); b = hb(h);
    if (s != h_cur[h]) { if (cfread(h_lba[h] + s, b)) return 65535; h_cur[h] = s; }
    h_pos[h] = pos + 1;
    if (pos == 65535) h_posx[h]++;
    return b[pos & 511];
}

int fs_readn(int h, char *buf, int n) {     /* READN (2026-09-25): up to n bytes into buf, the bytes n GETCs would give,
                                   but never past the end of the position's sector; the count, 0 at the end (and for
                                   anything but a read handle). A program's own buffer then costs a syscall per block
                                   instead of one per byte. (y1os.asm fs_readn: the first byte through fs_getc, the
                                   rest of its sector copied from the buffer: the same bytes and position) */
    int i, c;
    for (i = 0; i < n; i++) {
        c = fs_getc(h);
        if (c == 65535) return i;
        buf[i] = c;
        if (!(h_pos[h] & 511)) return i + 1;    /* that byte ended its sector */
    }
    return n;
}

int fs_readdir(int h, char *buf) {  /* the next live entry (32 bytes) -> buf; 0 at the end */
    int s, o, i, pos, len; char *b;
    if (mode_of(h) != M_DIR) return 0;
    b = hb(h); pos = h_pos[h]; len = h_len[h];
    while (pos < len) {
        s = pos >> 9;
        if (s != h_cur[h]) { if (cfread(h_lba[h] + s, b)) return 0; h_cur[h] = s; }
        o = pos & 511;
        if (b[o + 24] == F_END) { h_pos[h] = len; return 0; }
        pos += ENT;
        if (b[o + 24] == F_DEL) continue;
        h_pos[h] = pos;
        for (i = 0; i < 32; i++) buf[i] = b[o + i];
        return 1;
    }
    h_pos[h] = pos;
    return 0;
}

/* a new file at the free pointer; the entry is written at close. A same-named FILE is replaced AT CLOSE (since
   2026-09-23; before, it was tombstoned here): the new entry is written over the old one's slot, one sector write,
   so until then the old file is whole and readable (`sort F > F` reads the old F), and a write that never
   completes leaves it as it was. */
int fs_create(char *path, int load, int exec) {
    int h;
    if (wh || !parent_of(path)) return 0;
    w_oslba = 0;
    if (find_in(p_lba, p_secs, leaf, strlen(leaf))) {
        if (e_flags != F_FILE) return 0;
        w_oslba = e_slba; w_ooff = e_off;
    }
    h = new_handle();
    if (!h) return 0;
    h_mode[h] = M_WRITE; h_lba[h] = free_lba; h_len[h] = 0; h_pos[h] = 0; h_cur[h] = 0; h_posx[h] = 0;
    memset(hb(h), 0, 512);
    strcpy(w_name, leaf);
    w_dlba = p_lba; w_dsecs = p_secs; w_load = load; w_exec = exec;
    wh = h;
    return h;
}

int fs_putc(int h, int c) {     /* append a byte; a full buffer goes to the card when the next byte arrives */
    int o, pos, x; char *b;
    if (!wh || h != wh) return 0;   /* only the open write handle: with none open, h = 0 used to pass (0 == 0) and
                                       wrote hb(0) = $0200, then that buffer to LBA 0, the boot block (fixed 2026-09-23) */
    pos = h_pos[h]; x = h_posx[h];
    if (pos == 65535 && x == 255) return 0;     /* 16M - 1 bytes (24-bit positions; 64K until 2026-09-25) */
    b = hb(h);
    o = pos & 511;
    if (o == 0 && (pos || x)) {
        if (cfwrite(h_lba[h] + h_cur[h], b)) return 0;
        h_cur[h] = h_cur[h] + 1;
        memset(b, 0, 512);
    }
    b[o] = c;
    h_pos[h] = pos + 1;
    if (pos == 65535) h_posx[h] = x + 1;
    return 1;
}

/* >> (the shell's; not a syscall): a write handle positioned at the end of path, a new file if there is none.
   Files are contiguous and only the free pointer allocates, so the new bytes must follow the old ones in one
   extent: when the file's extent ends at the free pointer (the last thing written: `echo a >> LOG` twice) the
   handle continues IN PLACE; otherwise the old sectors are copied to the free pointer first (copy-then-extend,
   as P8X does). Either way no byte of the old file changes (in place, only bytes past its length are written),
   and CLOSE writes the new entry over the old one (fs_create's replace-at-close), so an append that fails or
   never closes leaves the old file intact. Files of 16M and more cannot be appended to (24-bit positions). */
int fs_append(char *path) {
    int h, olba, len, lenx, n, s, base; char *b;
    if (!resolve(path) || e_flags != F_FILE) return fs_create(path, 0, 0);   /* (a directory: fs_create refuses) */
    if (e_raw[19]) return 0;
    olba = e_lba; len = e_len; lenx = e_lenhi;
    n = e_secs; if (!len && !lenx) n = 0;       /* ceil(length / 512): e_secs, but 0 for an empty file */
    base = n && olba + e_secs == free_lba ? olba : free_lba;
    h = fs_create(path, e_load, e_exec);
    if (!h) return 0;
    b = hb(h);
    h_lba[h] = base;
    for (s = 0; s < n; s++) {
        if (cfread(olba + s, b) || (s + 1 < n && base != olba && cfwrite(base + s, b))) {
            h_mode[h] = M_FREE; wh = 0; return 0;           /* abandoned: nothing registered, the old file stands */
        }
    }
    if (n) h_cur[h] = n - 1;                                /* the buffer holds the last (partial or full) sector */
    h_pos[h] = len; h_posx[h] = lenx;
    return h;
}

int fs_write(int h, char *buf, int n) {     /* the bytes as fs_putc takes them, stopping at the first refused
                                   (y1os.asm fs_write since 2026-09-25: after each fs_putc what fits in the rest of its
                                   sector is copied straight into the buffer - the same bytes, positions, card writes) */
    int i;
    for (i = 0; i < n; i++) if (!fs_putc(h, buf[i])) return i;
    return n;
}

int new_slot() {                /* where CLOSE registers the file: the replaced file's own slot, if it still holds
                                   that file (a del or ren of it while the write was open: not), else the first free */
    if (w_oslba) {
        if (cfread(w_oslba, sbuf)) return 0;
        if (sbuf[w_ooff + 24] == F_FILE && name_is(w_ooff, w_name, strlen(w_name))) {
            e_slba = w_oslba; e_off = w_ooff; return 1;
        }
    }
    return find_slot(w_dlba, w_dsecs);
}

int fs_close(int h) {           /* a write: flush the last sector, register the file, move the free pointer */
    int ok, lba, cur;
    ok = mode_of(h);
    if (ok == M_FREE) return 0;
    if (ok == M_WRITE) {        /* the buffer always holds the last (maybe partial, maybe empty) sector */
        ok = 0; lba = h_lba[h]; cur = h_cur[h];
        if (!cfwrite(lba + cur, hb(h)) && new_slot()) {
            set_entry(e_off, w_name, lba, h_pos[h], w_load, w_exec, F_FILE);
            sbuf[e_off + 18] = h_posx[h];       /* the length's bits 16-23 (P8XFS: 64K multiples) */
            if (!cfwrite(e_slba, sbuf)) { free_lba = lba + cur + 1; write_free(); ok = 1; }
        }
        wh = 0;
    }
    h_mode[h] = M_FREE;
    return ok;
}

void close_all() {              /* what a program left open; not the shell's redirect files (io_reset closes those) */
    int h;
    for (h = 1; h <= NH; h++) if (h_mode[h] && h != si_h && h != so_h) fs_close(h);
}

int fs_delete(char *path) {
    if (!resolve(path) || e_flags != F_FILE || e_slba == 0) return 0;
    tombstone();
    return 1;
}

int fs_mkdir(char *path) {      /* a DIR_SECS extent at the free pointer with '.' and '..', as p8xfs.py writes them */
    int i, nl;
    if (wh || !parent_of(path)) return 0;
    if (find_in(p_lba, p_secs, leaf, strlen(leaf))) return 0;
    if (!find_slot(p_lba, p_secs)) return 0;
    nl = free_lba;
    set_entry(e_off, leaf, nl, DIR_SECS * 512, 0, 0, F_DIR);
    if (cfwrite(e_slba, sbuf)) return 0;
    memset(sbuf, 0, 512);
    set_entry(0, ".", nl, DIR_SECS * 512, 0, 0, F_DIR);
    set_entry(ENT, "..", p_lba, p_secs * 512, 0, 0, F_DIR);
    if (cfwrite(nl, sbuf)) return 0;
    memset(sbuf, 0, 64);
    for (i = 1; i < DIR_SECS; i++) if (cfwrite(nl + i, sbuf)) return 0;
    free_lba = nl + DIR_SECS; write_free();
    return 1;
}

int fs_rmdir(char *path) {      /* an empty directory (only '.' and '..' live): tombstone its entry */
    int s, o, dlba, dsecs, slba, off;
    if (!resolve(path) || e_flags != F_DIR || e_slba == 0 || e_raw[0] == '.') return 0;
    dlba = e_lba; dsecs = e_secs; slba = e_slba; off = e_off;
    for (s = 0; s < dsecs; s++) {
        if (cfread(dlba + s, sbuf)) return 0;
        for (o = 0; o < 512; o += ENT) {
            if (sbuf[o + 24] == F_END) { s = dsecs; break; }
            if (sbuf[o + 24] == F_DEL) continue;
            if (!name_is(o, ".", 1) && !name_is(o, "..", 2)) return 0;
        }
    }
    e_slba = slba; e_off = off;
    tombstone();
    return 1;
}

int fs_resolve(char *path, char *buf) {     /* 1 found, with the 32-byte entry copied to buf (if not 0) */
    int i;
    if (!resolve(path)) return 0;
    if (buf) for (i = 0; i < 32; i++) buf[i] = e_raw[i];
    return 1;
}

int fs_getcwd(char *buf) { strcpy(buf, cwdpath); return strlen(buf); }

int fs_rename(char *path, char *newname) {  /* the entry keeps its slot and directory, only its name changes */
    int slba, off, dlba, dsecs, n, i;
    if (!resolve(path) || e_slba == 0 || e_raw[0] == '.') return 0;
    slba = e_slba; off = e_off; dlba = rlba; dsecs = rsecs;
    n = strlen(newname);
    if (n == 0 || n > 12 || newname[0] == '.') return 0;
    for (i = 0; i < n; i++) if (newname[i] == '/') return 0;
    if (find_in(dlba, dsecs, newname, n)) return 0;   /* the new name is taken */
    if (cfread(slba, sbuf)) return 0;
    put_name(off, newname);
    return cfwrite(slba, sbuf) == 0;
}

int fs_entry(char *buf) {       /* the entry the last lookup found (OPEN, OPENDIR, RESOLVE, CREATE's directory walk...) */
    int i;
    for (i = 0; i < 32; i++) buf[i] = e_raw[i];
    return 1;
}

/* ---- the console syscalls: CONOUT/CONIN/CONST follow the shell's redirection, KEYIN is always the keyboard -----
   STATIC-FRAME RULE: y1cc gives every function ONE fixed frame, and with --os this file's own putchar/puts ARE the
   CONOUT syscall (and getchar CONIN). So the handlers below and everything they call - con_out, con_in, key_in,
   con_st, fs_putc, fs_getc, mode_of, hb, cfread, cfwrite - must never call putchar/puts/putstr/putnum/crlf or
   anything that does: a handler would re-enter itself, or a function on its path, on the frame in use. Their
   errors are return codes only (a byte lost at a full disk or at 16M is silently dropped). Messages go through
   eputs(), which is the raw console too. */
void con_out(int c) {           /* CONOUT: the > / >> / pipe file, else the raw console (never putchar: see above) */
    if (so_h) fs_putc(so_h, c);
    else raw_out(c);
}
int key_in() {                  /* KEYIN: a console byte without echo; 65535 on Ctrl-D and on NUL (the emulator's end of input) */
    int c;
    c = bios(UARTINNE, 0, 0);
    if (c == 4 || c == 0) return 65535;
    return c;
}
int con_in() {                  /* CONIN: the next byte of the < file / pipe (65535 at its end), else KEYIN */
    if (si_h) return fs_getc(si_h);
    return key_in();
}
int con_st() {                  /* CONST: a < file / pipe never blocks: 1 (CONIN then gives a byte or 65535 at its end);
                                   else the ROM's CONST */
    if (si_h) return 1;
    return bios(CONST, 0, 0);
}

void path_pop() {                       /* cwdpath: drop the last component */
    int n;
    n = strlen(cwdpath);
    while (n > 1 && cwdpath[n - 1] != '/') n--;
    if (n > 1) n--;                     /* keep "/" alone */
    cwdpath[n] = 0;
}

void path_push(char *nm, int n) {       /* cwdpath += "/" + nm */
    int l, i;
    l = strlen(cwdpath);
    if (l + n + 2 > 62) return;
    if (l > 1) cwdpath[l++] = '/';
    for (i = 0; i < n; i++) cwdpath[l++] = nm[i];
    cwdpath[l] = 0;
}

int fs_chdir(char *path) {              /* 1 ok, 0 not found, 2 not a directory; cwdpath follows the components */
    int n, dlba, dsecs, r; char *p;
    strcpy(pbuf, cwdpath);              /* to restore on failure */
    p = path; r = 1;
    if (*p == '/') { dlba = ROOT_LBA; dsecs = ROOT_SECS; strcpy(cwdpath, "/"); p++; }
    else { dlba = cwd_lba; dsecs = cwd_secs; }
    while (*p) {
        n = 0;
        while (p[n] && p[n] != '/') n++;
        if (n == 0) { p++; continue; }
        if (!find_in(dlba, dsecs, p, n)) { r = 0; break; }
        if (e_flags != F_DIR) { r = 2; break; }
        if (n == 2 && p[0] == '.' && p[1] == '.') path_pop();
        else if (!(n == 1 && p[0] == '.')) path_push(p, n);
        dlba = e_lba; dsecs = e_secs;
        p += n;
    }
    if (r != 1) { strcpy(cwdpath, pbuf); return r; }
    cwd_lba = dlba; cwd_secs = dsecs;
    return 1;
}

/* ---- the syscall handlers: SYSARGn in, SYSRES out (installed in SYSTAB by main) -------------------------- */
void h_open()    { pokew(SYSRES, fs_open(peekw(SYSARG0))); }
void h_read()    { pokew(SYSRES, fs_read(peekw(SYSARG0), peekw(SYSARG1))); }
void h_getc()    { pokew(SYSRES, fs_getc(peekw(SYSARG0))); }
void h_close()   { pokew(SYSRES, fs_close(peekw(SYSARG0))); }
void h_create()  { pokew(SYSRES, fs_create(peekw(SYSARG0), peekw(SYSARG1), peekw(SYSARG2))); }
void h_write()   { pokew(SYSRES, fs_write(peekw(SYSARG0), peekw(SYSARG1), peekw(SYSARG2))); }
void h_putc()    { pokew(SYSRES, fs_putc(peekw(SYSARG0), peekw(SYSARG1))); }
void h_delete()  { pokew(SYSRES, fs_delete(peekw(SYSARG0))); }
void h_mkdir()   { pokew(SYSRES, fs_mkdir(peekw(SYSARG0))); }
void h_rmdir()   { pokew(SYSRES, fs_rmdir(peekw(SYSARG0))); }
void h_opendir() { pokew(SYSRES, fs_opendir(peekw(SYSARG0))); }
void h_readdir() { pokew(SYSRES, fs_readdir(peekw(SYSARG0), peekw(SYSARG1))); }
void h_resolve() { pokew(SYSRES, fs_resolve(peekw(SYSARG0), peekw(SYSARG1))); }
void h_getcwd()  { pokew(SYSRES, fs_getcwd(peekw(SYSARG0))); }
void h_chdir()   { pokew(SYSRES, fs_chdir(peekw(SYSARG0))); }
void h_rename()  { pokew(SYSRES, fs_rename(peekw(SYSARG0), peekw(SYSARG1))); }
void h_entry()   { pokew(SYSRES, fs_entry(peekw(SYSARG0))); }
void h_conin()   { pokew(SYSRES, con_in()); }
void h_const()   { pokew(SYSRES, con_st()); }
void h_conout()  { con_out(peekw(SYSARG0)); }                     /* SYSRES untouched: it returns nothing */
void h_keyin()   { pokew(SYSRES, key_in()); }
void h_seek()    { pokew(SYSRES, fs_seek(peekw(SYSARG0), peekw(SYSARG1), peekw(SYSARG2))); }
void h_readn()   { pokew(SYSRES, fs_readn(peekw(SYSARG0), peekw(SYSARG1), peekw(SYSARG2))); }
void h_exit() {                 /* EXIT(status): back to run_prog, as if the program had returned */
    ex_code = peekw(SYSARG0);
    call(stub + 11);
}
int loadable();
int is_sh();
void h_exec() {                 /* EXEC(path, args): 0 when path cannot run; else the caller ends and path runs */
    char *p, *a, *b; int i;
    p = peekw(SYSARG0); a = peekw(SYSARG1);
    if (strlen(p) > 63 || !resolve(p) || e_flags != F_FILE) { pokew(SYSRES, 0); return; }
    strcpy(xpath, p);
    if (is_sh(p)) {             /* name.sh (2026-11-03): a script, which the shell runs after this command */
        ex_pend = 2; ex_code = 0;
        call(stub + 11);
    }
    if (!loadable()) { pokew(SYSRES, 0); return; }
    b = ARGBUF; i = 0;
    if (a) for (; i < ARGMAX && a[i]; i++) b[i] = a[i];    /* forward: an a inside ARGBUF is fine */
    b[i] = 0;
    ex_pend = 1; ex_code = 0;
    call(stub + 11);
}
void h_stdio() {
    int r;
    r = 0; if (si_h) r = 1; if (so_h) r += 2;
    pokew(SYSRES, r);
}

int it;                         /* install(): the next SYSTAB2 slot */
void inst(int f) { pokew(it, f); it += 2; }

void install() {                /* SYSTAB2 <- the handlers, then its first 22 words to SYSTAB (2026-09-25): programs reach
                                   them with sys(SYS_x, ...), y1cc through SYSTAB for 0..21 (as every program compiled
                                   before SYSTAB2 does) and through SYSTAB2 for 22..31 */
    int i;
    for (i = 0; i < 64; i++) poke(SYSTAB2 + i, 0);     /* the slots not in use are 0 */
    it = SYSTAB2;                       /* SYS_OPEN .. SYS_READN, in order */
    inst(funcaddr(h_open));
    inst(funcaddr(h_read));
    inst(funcaddr(h_getc));
    inst(funcaddr(h_close));
    inst(funcaddr(h_create));
    inst(funcaddr(h_write));
    inst(funcaddr(h_putc));
    inst(funcaddr(h_delete));
    inst(funcaddr(h_mkdir));
    inst(funcaddr(h_rmdir));
    inst(funcaddr(h_opendir));
    inst(funcaddr(h_readdir));
    inst(funcaddr(h_resolve));
    inst(funcaddr(h_getcwd));
    inst(funcaddr(h_chdir));
    inst(funcaddr(h_rename));
    inst(funcaddr(h_entry));
    inst(funcaddr(h_conin));
    inst(funcaddr(h_const));
    inst(funcaddr(h_conout));
    inst(funcaddr(h_keyin));
    inst(funcaddr(h_stdio));
    inst(funcaddr(h_exit));
    inst(funcaddr(h_exec));
    inst(funcaddr(h_seek));
    inst(funcaddr(h_readn));
    i = &os_sp; stub[3] = i >> 8; stub[4] = i; stub[12] = i >> 8; stub[13] = i;
    i = &ex_addr; stub[6] = i >> 8; stub[7] = i;
    for (i = 0; i < 2 * (SYS_OLD + 1); i++) poke(SYSTAB + i, peek(SYSTAB2 + i));
}

/* ---- commands ------------------------------------------------------------------------------------------- */
int dir_of(char *path) {                /* a directory handle for the shell, with the messages; 0 = said why */
    if (!resolve(path)) { eputs("not found"); return 0; }
    if (e_flags != F_DIR) { eputs("not a directory"); return 0; }
    return open_ent(M_DIR);
}

int is_file(char *path) {               /* a file, with the messages (2026-11-03: shared with sh); 0 = said why */
    if (!resolve(path)) { eputs("not found"); return 0; }
    if (e_flags != F_FILE) { eputs("is a directory"); return 0; }
    return 1;
}
int file_of(char *path) {               /* a read handle for the shell */
    if (!is_file(path)) return 0;
    return open_ent(M_READ);
}

void cmd_dir(char *path) {
    int h, i, files; char *ent;
    ent = xpath;                        /* (2026-11-20) its 32 bytes in xpath's, idle while the shell runs dir */
    h = dir_of(path);
    if (!h) return;
    files = 0;
    while (fs_readdir(h, ent)) {
        for (i = 0; i < 12; i++) putchar(ent[i]);
        putchar(' ');
        if (ent[24] == F_DIR) putstr("<DIR>");
        else { if (ent[18]) { putnum(ent[18]); putstr("x64K+"); } putnum(le16(ent + 16)); }
        if (ent[24] == F_FILE && le16(ent + 20)) { putstr("  @"); puthex(le16(ent + 20)); }
        crlf(); files++;
    }
    fs_close(h);
    putnum(files); puts(" entries");
}

void cmd_cd(char *path) {
    int r;
    r = fs_chdir(path);
    if (r == 0) eputs("not found");
    else if (r == 2) eputs("not a directory");
}

void cmd_cat(char *path) {
    int h, n, o;
    h = file_of(path);
    if (!h) return;
    while ((n = fs_read(h, sbuf))) for (o = 0; o < n; o++) putchar(sbuf[o]);
    fs_close(h);
}

int loadable() {                /* the file in e_* fits the program area: whole sectors land below TPATOP (not
                                   e_load + e_secs * 512: that wraps to e_load at 128 sectors, fixed 2026-09-23); an
                                   empty file is refused (it loaded a sector and `run` jumped into it) */
    return !(e_load < TPA || e_load >= TPATOP || e_secs > (TPATOP - e_load) >> 9 || !e_len);
}

int load_file(char *path) {             /* file -> its load address; 1 ok */
    int h; char *dst;
    h = file_of(path);
    if (!h) return 0;
    if (!loadable()) { fs_close(h); eputs("bad load address or size"); return 0; }
    dst = e_load;
    while (fs_read(h, dst)) dst += 512;
    fs_close(h);
    return 1;
}

void cmd_load(char *path) {
    if (!load_file(path)) return;
    putstr("loaded "); putnum(e_len); putstr(" bytes at $"); puthex(e_load); crlf();
}

void run_prog(char *args) {             /* e_* = the program (already loaded): args -> ARGBUF, call it; then the
                                           program it EXECs, if any (2026-09-25) */
    char *a; int i;
    a = ARGBUF;
    for (i = 0; i < ARGMAX && args[i]; i++) a[i] = args[i];
    a[i] = 0;
    while (1) {
        ex_pend = 0; ex_code = 0; ex_addr = e_exec;
        call(stub);                     /* back here when main returns, and from EXIT and EXEC */
        pokew(STATUS, ex_code);
        if (ex_code) sc_err = 1;        /* a program that failed stops a running script */
        close_all();                    /* what the program left open (a pending write is registered) */
        read_free();                    /* the free pointer as the program left it: pack lowers it (2026-09-23) */
        if (ex_pend == 2) {             /* it EXECed a script: the shell runs it after this command */
            if (resolve(xpath)) {       /* from a script's last line it takes that script's place (2026-11-20) */
                if (sc_dep && sc_pos >= sc_len) sc_pop();
                sc_push();
            }
            return;
        }
        if (!ex_pend || !load_file(xpath)) return;
    }
}

char *word(char *s) {                   /* NUL-terminate the word at s, return what follows it */
    while (*s && *s != ' ') s++;
    if (*s) { *s = 0; s++; }
    while (*s == ' ') s++;
    return s;
}

void cmd_run(char *rest) {              /* run path [args] */
    char *args;
    args = word(rest);
    if (!load_file(rest)) return;
    run_prog(args);
}

int hexnum(char *s) {                   /* hex digits -> int (stops at the first other character) */
    int v; char c;
    v = 0;
    while (1) {
        c = *s++;
        if (c >= '0' && c <= '9') c -= '0';
        else if (c >= 'A' && c <= 'F') c -= 55;
        else if (c >= 'a' && c <= 'f') c -= 87;
        else return v;
        v = (v << 4) | c;
    }
}

void cmd_save(char *rest) {             /* save path addr len: memory -> a file with that load/exec address */
    char *a, *l; int h, addr, len, n;
    a = word(rest); l = word(a);
    if (!*a || !*l) { eputs("usage: save path addr len (hex)"); return; }
    addr = hexnum(a); len = hexnum(l);
    h = fs_create(rest, addr, addr);
    if (!h) { eputs("cannot create"); return; }
    a = addr;
    n = fs_write(h, a, len);            /* closed even after a short write (2026-09-23): a handle left open here kept
                                           wh set with no program running, which /bin/pack could not see */
    if (!fs_close(h) || n != len) { eputs("write error"); return; }
    putstr("saved "); putnum(len); puts(" bytes");
}

void cmd_del(char *path) { if (!fs_delete(path)) eputs("not a file"); }
void cmd_ren(char *rest) {              /* ren path newname */
    char *nm;
    nm = word(rest);
    if (!*nm) { eputs("usage: ren path newname"); return; }
    if (!fs_rename(rest, nm)) eputs("cannot rename");
}
void cmd_mkdir(char *path) { if (!fs_mkdir(path)) eputs("cannot mkdir"); }
void cmd_rmdir(char *path) { if (!fs_rmdir(path)) eputs("not an empty directory"); }

int try_prog(char *name, char *args, int bin) {  /* /bin/name (bin = 1) or name here: the word as run_cmd lower-cased it
                                                    (2026-11-03: names on the disk are lower case; before, /BIN/NAME) */
    char *p;
    p = xpath;                          /* (2026-11-20) the path in xpath's 64 bytes: EXEC writes it only later */
    if (strlen(name) > 12) return 0;
    if (bin) { strcpy(p, "/bin/"); strcpy(p + 5, name); } else strcpy(p, name);
    if (!resolve(p) || e_flags != F_FILE) return 0;
    if (is_sh(p)) sc_push();            /* name.sh (2026-11-03): a script, run after this command */
    else if (load_file(p)) run_prog(args);
    return 1;
}

void cmd_help() {
    puts("Y1/OS: dir [path]  cd path  pwd  cat path  load path  run path [args]  help  exit");
    puts("       save path addr len (hex)  del path  ren path newname  mkdir path  rmdir path");
    puts("       or the name of a program in /bin (or here), followed by its arguments");
    puts("       cmd [< in] [> out | >> out] [| cmd ...]  redirection, pipes (4 commands)");
    puts("       sh file  run its lines (name.sh: the same)");
}

/* ---- scripts (2026-11-03) ----------------------------------------------------------------------------------
   A script is a text file of shell lines, started by `sh path`, by naming a name.sh file as a command, or by a
   program's EXEC of one (how /bin/make runs its recipes). Its lines run as if typed, echoed after the prompt;
   blank lines and lines starting with # are skipped; a line that fails stops every script. */
int is_sh(char *p) {                    /* the path ends in ".sh" (lower case, as the shell lower-cases a command's
                                           name, and make writes make.sh) */
    int n;
    n = strlen(p);
    return n > 3 && strcmp(p + n - 3, ".sh") == 0;
}

void sc_push() {                        /* e_* = a script's entry: it runs next, the running one is saved */
    int *t;
    if (sc_dep == 4) { eputs("sh: too deep"); return; }
    if (e_lenhi) { eputs("sh: over 64K"); return; }
    if (sc_dep) { t = sc_stk + 3 * (sc_dep - 1); t[0] = sc_lba; t[1] = sc_len; t[2] = sc_pos; }
    sc_lba = e_lba; sc_len = e_len; sc_pos = 0;
    sc_dep++;
}

void sc_pop() {                         /* the running script ended: the one it interrupted goes on */
    int *t;
    sc_dep--;
    if (sc_dep) { t = sc_stk + 3 * (sc_dep - 1); sc_lba = t[0]; sc_len = t[1]; sc_pos = t[2]; }
}

int sc_line() {                         /* its next line -> line[] (up to 128 characters, LF or CR ends it); 0 = it
                                           ended (popped). Its sectors come through sbuf, free between commands */
    int n, s; char c;
    sc_csec = NOSEC;
    while (1) {
        n = 0;
        while (1) {
            s = sc_lba + (sc_pos >> 9);
            if (s != sc_csec) {
                sc_csec = s;
                if (cfread(s, sbuf)) sc_pos = sc_len;   /* a card error ends it */
            }
            if (sc_pos >= sc_len) { if (n) break; sc_pop(); return 0; }
            c = sbuf[sc_pos & 511];
            sc_pos++;
            if (c == 10 || c == 13) { if (n) break; continue; }   /* a blank line: on to the next */
            if (n < 128) line[n++] = c;
        }
        line[n] = 0;
        if (line[0] != '#') {
            if (line[0] == '-') { line[0] = ' '; sc_ok = 1; }   /* (2026-11-20) it may fail: main forgets sc_err */
            return 1;
        }  /* a comment: on to the next */
    }
}

void cmd_sh(char *path) { if (is_file(path)) sc_push(); }    /* sh path */

/* ---- the shell --------------------------------------------------------------------------------------------- */
int readline() {
    int n; char c;
    n = 0;
    while (1) {
        c = getch();
        if (c == 10 || c == 13) { bios(CHAROUT, 0, 13); break; }   /* the ROM echoes Enter as LF alone */
        if (c == 0) break;
        if (c == 8 || c == 127) { if (n) { n--; putstr("\b \b"); } continue; }
        if (n < 128) line[n++] = c;
    }
    line[n] = 0;
    return n;
}

void lower(char *s) { while (*s) { if (*s >= 'A' && *s <= 'Z') *s += 32; s++; } }

int builtin(char *cmd) {                /* the built-in's number in this list (each word ends with a space), 15 none */
    char *w; int i, k;
    w = "dir cd pwd cat type load run save del ren mkdir rmdir help ? sh ";
    for (k = 0; *w; k++) {
        for (i = 0; cmd[i] && cmd[i] == w[i]; i++) ;
        if (!cmd[i] && w[i] == ' ') return k;
        while (*w++ != ' ') ;
    }
    return k;
}

int run_cmd(char *cmd) {                /* one command (a pipeline stage): its word, then its tail; 1 = exit */
    char *rest;
    if (*cmd == 0) return 0;            /* `> F` alone: F is made empty */
    rest = word(cmd);
    lower(cmd);
    if (strcmp(cmd, "exit") == 0) return 1;
    if (try_prog(cmd, rest, 1)) return 0;   /* a /bin program wins over a built-in of the same name (2026-09-23) */
    switch (builtin(cmd)) {             /* (2026-11-03: one scan of a word list, not a strcmp per word) */
    case 0: cmd_dir(rest); break;
    case 1: cmd_cd(rest); break;
    case 2: puts(cwdpath); break;
    case 3: case 4: cmd_cat(rest); break;
    case 5: cmd_load(rest); break;
    case 6: cmd_run(rest); break;
    case 7: cmd_save(rest); break;
    case 8: cmd_del(rest); break;
    case 9: cmd_ren(rest); break;
    case 10: cmd_mkdir(rest); break;
    case 11: cmd_rmdir(rest); break;
    case 12: case 13: cmd_help(); break;
    case 14: cmd_sh(rest); break;
    default: if (!try_prog(cmd, rest, 0)) eputs("what?");
    }
    return 0;
}

/* ---- redirection and pipes (2026-09-23) --------------------------------------------------------------------
   A line is up to NSEG commands split on '|'. Each may END with `< path`, `> path`, `>> path` (a space after the
   operator or not, any order, each at most once): the clauses come after the command's arguments, and the names
   are NUL-terminated where they stand in line[]. Stage k reads its < file, else (k > 0) the pipe file the stage
   before wrote, else the console; it writes its > / >> file, else (not the last) a pipe file, else the console.
   '|', '<' and '>' inside '...' or "..." are text (awk programs, grep patterns). */
int split() {                           /* line -> seg[], the redirect names -> rin[]/rout[]/rapp[]; the count, 0 = bad */
    char *p, *e, *b, *ri, *ro, q, c, ra; int n;     /* (char q, c: one compare each, not two) */
    n = 0; p = line;
    while (1) {                         /* one command per pass (locals: an indexed seg[n] costs ~25 bytes a use) */
        while (*p == ' ') p++;
        b = p; ri = 0; ro = 0; ra = 0; q = 0;
        while ((c = *p)) {              /* the command text: up to a | < > outside quotes */
            if (c == 39 || c == '"') { if (!q) q = c; else if (q == c) q = 0; }
            else if (!q && (c == '|' || c == '<' || c == '>')) break;
            p++;
        }
        e = p;                          /* drop its trailing spaces */
        while (e != b && e[-1] == ' ') e--;
        *e = 0;
        while (c == '<' || c == '>') {  /* the redirect clauses: each name NUL-terminated where it stands */
            *p++ = 0;
            if (c == '>' && *p == '>') { ra = 1; *p++ = 0; }
            while (*p == ' ') p++;
            e = p;
            while (*p && *p != ' ' && *p != '|' && *p != '<' && *p != '>') p++;
            if (p == e) return 0;       /* no name */
            if (c == '<') { if (ri) return 0; ri = e; }
            else { if (ro) return 0; ro = e; }
            while (*p == ' ') *p++ = 0;
            c = *p;
        }
        seg[n] = b; rin[n] = ri; rout[n] = ro; rapp[n] = ra;
        n++;
        if (!c) return n;
        if (c != '|' || n == NSEG) return 0;    /* a word after a clause, or too many commands */
        *p++ = 0;
    }
}

char *pipename(int k) { return k & 1 ? "/pipe1.tmp" : "/pipe0.tmp"; }   /* stage k writes this one */

int stage(int k, int n) {               /* open stage k's input and output (of n); 0 = cannot (said so) */
    char *nm; int h;
    nm = rin[k];
    if (nm) {
        if (!(si_h = fs_open(nm))) { eputs("cannot read the < file"); return 0; }
    } else if (k) {
        if (!(si_h = fs_open(pipename(k - 1)))) si_h = SI_EMPTY;
    }
    nm = rout[k];
    if (nm) {
        h = rapp[k] ? fs_append(nm) : fs_create(nm, 0, 0);
        if (k + 1 < n) fs_delete(pipename(k));      /* the next stage reads an empty input, not a stale file */
    } else if (k + 1 < n) h = fs_create(pipename(k), 0, 0);
    else return 1;
    if (!(so_h = h)) { eputs("cannot write the > or pipe file"); return 0; }
    return 1;
}

void io_reset() {                       /* back to the console; closing a written file registers it */
    int h;
    h = so_h; so_h = 0; if (h) fs_close(h);
    h = si_h; si_h = 0; if (h) fs_close(h);
}

void main() {
    int n, k, quit;
    sbuf = LOW_SBUF; line = LOW_LINE; cwdpath = LOW_CWD; pbuf = LOW_PBUF; xpath = LOW_XPATH;
    cwd_lba = ROOT_LBA; cwd_secs = ROOT_SECS; strcpy(cwdpath, "/");
    install();                          /* (wh, si_h, so_h = 0 and every h_mode M_FREE: main's BSS clear did it) */
    if (read_free()) { puts("CF read error"); return; }
    puts("Y1/OS v0.1 (2026-09-23)  P8XFS v2");
    quit = 0;
    while (!quit) {
        if (sc_dep && sc_err) { sc_dep = 0; eputs("sh: stopped"); }   /* a failed line stops every script */
        if (sc_dep && !sc_line()) continue;    /* the script's next line; 0: that script ended */
        putstr(cwdpath); putstr("> ");
        if (sc_dep) puts(line);         /* a script's line, echoed after the prompt as if typed */
        else { readline(); crlf(); }
        sc_err = 0;                     /* nothing has failed on this line yet */
        n = split();
        for (k = 0; k < n; k++) if (n > 1 && !*seg[k]) n = 0;
        if (!n) { eputs("syntax: cmd [< in] [> out | >> out] [| cmd ...] (4 commands at most)"); continue; }
        for (k = 0; k < n && !quit; k++) {
            if (stage(k, n)) quit = run_cmd(seg[k]);
            else k = n;
            io_reset();                 /* also after a failed stage or command: files closed, console back */
        }
        if (n > 1) { fs_delete("/pipe0.tmp"); fs_delete("/pipe1.tmp"); }
        if (sc_ok) sc_err = sc_ok = 0;  /* a script's line that started with - may fail (2026-11-20, sc_line) */
    }
    puts("bye");
}
