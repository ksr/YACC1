# The ROM monitor and BIOS

The program in the YACC1's 28C64: what it does at reset, every command, the BIOS vectors and their conventions, the
variables page, the CompactFlash driver and the `O` boot, the video card driver and the `V` command, BASIC's place in
the ROM, the interrupt service routine, and how the ROM image is built and verified. Written 2026-09-23 from the
YACC1-D tree; the video unit (section 11) added 2026-09-25.

Sources: `firmware/monitor/monitor.asm` (the source; addresses from `monitor.lst` as rebuilt 2026-09-23 09:36),
`firmware/abi/README.md` (the ROM's interface), `firmware/rom/README.md` and `firmware/rom/makerom` (the image),
`firmware/README.md`, `firmware/basic/README.md` and `firmware/basic/basic.asm` (the BASIC half), `tools/verify_firmware.py`,
`tools/img2bin.py`, `tools/romimage.py`, `tests/memory/rom_verify.py` and `memory_status.py` (docstrings),
`docs/system/MACHINE.md` (what the chip holds), `software/emulator/main.c` and `software/ucemu/README.md` (how the
emulators run it), `BACKLOG.md`.

## 1. Two monitors: the chip and the tree

- **On the chip** (memory card, an AT28C64B): `ROM 2026-10-21` (MD5 68b584fc04885ac6abbfc26a96548696), burned
  2026-10-21 (`docs/system/MACHINE.md`): `ROM 2026-10-07` with the CRTC table for the video card's 11.0592 MHz crystal
  (section 11), 6 bytes different, no address moved. `ROM 2026-10-07` (the 2026-09-25 monitor + BASIC's input fix) was
  on the chip from 2026-10-07; it is the 2026-09-23 build plus the video unit (section 11: the driver, the `V` command,
  mirroring in CHAROUT, the video entry at $FFBC, the variables at $0FF0), a shorter help text and the never-called
  routines removed to make room. Before those the 2026-09-23 afternoon build (banner `ROM 2026-09-23`, MD5
  d2d7b027e7c6951d7dd93412a8fd9cd8, CF driver on P8/P9), burned 2026-09-23, and before that the 2021 build (git
  ff7d85a), captured 2026-09-18 as `firmware/rom/eprom-captured-2026-09-18.bin/.hex`, byte-identical to the 2021
  sources.
- **In the tree** (`firmware/rom/shipped/rom`, since 2026-11-30): `ROM 2026-11-30`, **not burned** — `ROM 2026-10-21`
  plus `vmode`, the screen geometry read from the video card's latch at $D801 (from `ROM 2026-10-22`, never burned),
  and `kbst`, the video card V1.4's PS/2 keyboard as console input (section 11); the routines after the video driver
  moved, the vectors did not (MD5 in `firmware/rom/README.md`). Before burning it, fit a jumper on the video card's
  JP1 pins 3-4.
- **The 2026-09-23 build** (`git show 65851b0:firmware/rom/shipped/rom`): the 2026-09-22 rebuild of `monitor.asm` — the `G` command
  fixed (`JSRUR R7` instead of `BRVR R7`), the T-menu bench tests removed (1,062 bytes), the CompactFlash driver, the
  `O` boot command, four new BIOS vectors and two new variable areas — plus, on 2026-09-23, `uartinne` (console
  input without echo) and its vector at `$FFFC`, the sixteenth and last slot, the `:` Intel-hex loader and the build
  date in the banner. BASIC is unchanged. Object code 3,398 bytes, 0 errors, 218 labels, 1,535 source lines
  (`monitor.lst`). A `ROM 2026-09-23B` rebuild (CF driver and `O` on P4/P5, for an I/O card v2.0) was made on
  2026-09-23 evening and withdrawn on 2026-09-24 without being burned (`firmware/rom/README.md`).

`tests/memory/rom_verify.py` and `memory_status.py` compare the chip with the tree's image, so until `ROM 2026-11-30`
is burned they report differences (`memory_status.py` takes the burned image with `--rom`, `firmware/rom/README.md`); a chip still holding the 2021 build
differs in the monitor half.

## 2. Reset and boot sequence (`monitor.asm` `eprom:`, $F003)

1. `$F000: BR eprom` — the first fetch happens under the memory card's FORCE-ROM remap (the ROM answers at every
   address after reset); the branch target $F003 has A15 high, which ends the remap.
2. `MVIW R1,STACK` — the stack pointer to `$0EFF`.
3. UART set-up through P0/P1: LCR ← $80 (DLAB), DLL ← 3 (**38400 baud**; the commented alternative `12` was 9600),
   DLM ← 0, LCR ← 3 (8 bits, no parity, 1 stop). Register offsets `UARTA0..A7` = 0, 8, … $38 OR `UARTCS` $40
   ([IO-PORTS.md](IO-PORTS.md)).
4. `monmode` ← `NOMODE` (0), `interupt_cnt` ← 5.
4a. (2026-09-25) `JSR vidreset`: mirroring and the CRTC cursor off, the video cursor home, the $D000 probe
   (`VIDPRES`); with `VIDAUTO` = 1 also the CRTC table, a clear and mirroring on (section 11). `VIDAUTO` is 0: the
   card is only probed.
5. `JSR lblink` (a long LED blink), the banner `hello` → `YACC 2020: HELLO WORLD  ROM 2026-11-30` (upper-cased by
   the assembler, see [ASSEMBLER.md](ASSEMBLER.md) quirk 1; `ROM 2026-10-21` on the chip, `ROM 2026-11-30` in the tree), then `VIDEO CARD FOUND` when the probe found the card,
   `JSR basic_cold` (initialise the BASIC interpreter: it clears the token buffer at $1000).
6. Proof of life: `showaddr`/`show16` of the first 16 ROM bytes at $F000, `showregs`, then the address of `tttt`
   (the start-up test entry) printed as `F060:`.
7. `iaddr isrcode` / `INTE` — the interrupt vector is set to $FF90 and interrupts enabled.
8. `BRINH cmdloop` — **if the input-switch line is high the monitor goes straight to its prompt**; otherwise it
   falls into `tttt:`, prints `Run test code` (the tests themselves are gone) and branches to `cmdloop` anyway.

The emulators reproduce this: the interpreter starts at PC = $F000 with the images loaded (`main.c`); ucemu starts
from a real reset with FORCE-ROM set (`software/ucemu/README.md`).

## 3. The command loop and the commands (`cmdloop:` $F06A)

The prompt is `>`. The loop reads one byte with `uartin` (which echoes it), upper-cases it and dispatches by
comparing against a list of `LDTI 'x' / BREQ` pairs (`testexamine:`). Anything else prints `UNRECOGINIZED COMMAND`
and the help. A bare CR/LF is `continue` (below). The `H` text is the command reference; each command explained
from its code:

| Key | Command | What it does (`monitor.asm` label) |
|---|---|---|
| `H` | help | prints `helpmenu` ($FB82; reworded shorter 2026-09-25) |
| `0` | exit | `cmd_exit`: `BRDEV stop` — on the machine it loops forever at `stop:` (`BRDEV` branches); on the interpreter it falls into a `DB 0` = opcode $00 = `START`, which the interpreter reports as a bad opcode and exits. "Exit (emulator only)" |
| `B AAAA` | dump block | `dumpblock`: mode ← BLOCKMODE, reads 4 hex digits into R7 (`getaddress`), prints 256 bytes from the 16-byte-aligned address (`show256`), saves the next address in `continue_addr`; CR shows the next 256 |
| `C` | copy | `cmd_basic_copy`: `JSR basic_copy` ($E060) — copies BASIC's built-in test program into the interpreter buffer |
| `D AAAA` | dump | `dump`: 16 bytes at the address (`showaddr` + `show16`); CR shows the next 16 |
| `E AAAA` | examine / modify | `examine`: prints `AAAA: XX` and waits. Two hex digits replace the byte and advance (the value is read with `getbytec`, the two-digit reader shared with `getaddress` and `V` since 2026-09-25, stored with `STAVR R7`); CR or LF advances without change; Esc ($1B) or `-` ends. Byte by byte from the console; a whole program goes in with `:` (below, `tools/monload.py`) |
| `F AAAA` | fill | `fillblock`: writes 0 into 256 bytes from the address (`morefill`: `LDAI 0 / STAVR R7 / INCR R7` until the low byte wraps); CR fills the next 256 |
| `G AAAA` | go | `go` ($F261): prints `GO ADDRESS:`, reads the address into R7, **`JSRUR R7`** (a call), then `BR cmdloop`: the program ends with `RET` and lands back at the prompt. History: until 2026-09-22 it was `BRVR R7`, an indirect jump through the word at AAAA that pushed no return, so `G AAAA` never ran the code at AAAA (the microcode's `branch()` fetches the target through the register). Compiled images for the old chip start with a 2-byte vector (`y1cc --vector`) |
| `I` | BASIC | `interpreter`: `JSR BASIC_INTERPRTER` ($E040) |
| `L` | list | `cmd_basiclist`: `JSR basic_list` ($E000) |
| `P` | parse | `cmd_basicparse`: prints `Enter Line:`, reads a line into `line_buffer` ($0F80) until LF, shows it, `JSR BASIC_PARSE` ($E050) — enters one program line into BASIC's token buffer |
| `R` | registers | `dumpreg`: `showregs` — R0..R7 as four hex digits each, then `C`/`X` for the carry flip-flop |
| `:` | Intel-hex load | `hexload` (2026-09-23): the rest of the record is read without echo and stored; `.` good, `?` bad digit or checksum, `!` address outside $1000-$DFFF or read back wrong; records up to the end record (`LOADED` / `LOADED WITH ERRORS`); ESC or NUL abandons anywhere; CR/LF at the prompt afterwards do nothing (`LOADMODE`); error flag `lderr` at $0F01. Host side `tools/monload.py`; about 39 instructions per received character |
| `O` | boot | `boot` ($F479): boot Y1/OS from the CompactFlash card (section 6) |
| `V` | video | `cmd_video` ($F73E, 2026-09-25): the video unit, a second letter picks the subcommand (section 11); `V?` lists them |
| `Y` | BASIC test | `cmd_basic_test`: `JSR basic_test` ($E030) |
| `Z` | run | `cmd_basic`: `JSR basic_run` ($E010) — run the BASIC program in the buffer |
| CR / LF | continue | `continue`: according to `monmode` (BLOCKMODE 3, DUMPMODE 2, EXAMINEMODE 1, FILLMODE 4) repeats the last B/D/E/F from `continue_addr`; NOMODE just re-prompts. The loop accepts both $0D and $0A because the hardware sends CR and the emulator's terminal sends LF |

Addresses are typed as exactly four hex digits with no space (`getaddress` reads four nibbles through `uartin`,
each echoed); lower-case hex is accepted (`getnibble` → `toupper`). There is no line editing.

## 4. The BIOS vectors ($FFC0, `org 0ffc0h`)

Sixteen entries of 4 bytes, each `JSR routine / RET`, so a caller uses `JSR $FFxx` and the entry address never
moves when the monitor is re-assembled. Conventions (`firmware/abi/README.md`): a pointer travels in **R7**, a byte
in **ACC**; a routine may clobber R5, R6, TMP and, unless stated, R7. The first eleven date from 2020/21 (BASIC calls
them by these addresses: `basic.asm` lines 4–14), four were added 2026-09-22 and the last one 2026-09-23 (`firmware/abi/README.md`
lists all sixteen).

| Vector | Name | In | Out / effect | Body |
|---|---|---|---|---|
| $FFC0 | STRINGOUT | R7 → NUL-terminated string | prints it; R7 left at the NUL | `stringout` $FA45: `LDAVR R7 / BRZ / JSR uartout / INCR R7` |
| $FFC4 | CHAROUT | ACC = byte | to the console; with `VIDMIR` set (and `VIDPRES`) also to the screen (2026-09-25) | `charout` = `uartout` $FA53 |
| $FFC8 | UARTOUT | ACC | same routine (BASIC prints through it, so it mirrors too) | |
| $FFCC | SHOWADDR | R7 = word | prints `HHHH: ` | `showaddr` |
| $FFD0 | TOUPPER | ACC | ACC upper-cased (`LDTI 'Z' / BRGT lower / SUBI 20h`) | `toupper` |
| $FFD4 | SHOWR7 | R7 | prints four hex digits, no suffix | `showr7` (= `shownum`) |
| $FFD8 | SHOWBYTE | R7 → byte | prints two hex digits of [R7] | `showbyte` |
| $FFDC | SHOWREGS | | prints R0..R7 and the carry | `showregs` $F981 |
| $FFE0 | SHOWBYTEA | ACC | prints ACC as two hex digits (ACC preserved) | `showbytea` |
| $FFE4 | SHOWCARRY | | prints `C` or `X` | `showcarry` $FA19 |
| $FFE8 | UARTIN | | ACC = next console byte; **waits, echoes it, CR becomes LF**, also shows it on the LEDs (`JSR LEDOUT`); a key on the video card V1.4's keyboard first (2026-11-30) | `uartin` $FA7D |
| $FFEC | CFINIT | | ACC = 0 ok, 1 error (an absent card reads $FF and the bounded wait times out) | `cfinit` $F2AA |
| $FFF0 | CFREAD | CFLBA0..2 = sector, R7 → 512-byte buffer | the sector in the buffer, R7 += 512, ACC = 0 ok / 1 error | `cfread` $F2DA |
| $FFF4 | CFWRITE | CFLBA0..2, R7 → buffer | the buffer written, R7 += 512, ACC = 0 ok / 1 (the ERR bit) | `cfwrite` $F303 |
| $FFF8 | CONST | | ACC = 1 when a console byte is waiting (on the interpreter always 1); a key on the V1.4's keyboard counts (2026-11-30) | `const` $F32C |
| $FFFC | UARTINNE | | ACC = next console byte **without echo** (waits; CR becomes LF; no LED); port 2 on the interpreter; the V1.4's keyboard first (2026-11-30) | `uartinne` (2026-09-23) $FA8C |

Below the table, not a vector but at a fixed address like one (2026-09-25; the table is full): **$FFBC VIDCTL**,
`JSR vidctl / RET` — ACC = 0 probe, 1 init, 2 clear; ACC comes back = `VIDPRES` (section 11). An older ROM has $FF
there, so a caller checks for the $04 (`JSR`) first.

The CF routines clobber R6 and TMP. `uartout` and `uartin` are the two `BRDEV` switches: `BRDEV emulator2 / outa
p2 / ret` — on the interpreter (where `BRDEV` never branches) the console is port 2; on the machine and on ucemu the
code after the label polls the 16550: `OUTI P0,(UARTCS!UARTA5) / INP P1 / ANDI 40h` (LSR bit 6, transmitter empty)
before `OUTI P0,UARTCS / OUTA P1`; `uartinne` polls LSR bit 0 (data ready) then reads `INP P1`. `const` polls the same
bit without waiting; `uartin` is `uartinne` plus the `LEDOUT`/`uartout` echo (since 2026-11-30 its machine path is a
`JSR` into `uartinne`'s, which made room for the keyboard). On the machine all three first ask `kbst` whether the
video card V1.4's PS/2 keyboard has a byte (section 11, "The V1.4 keyboard"): if so the byte is `INP PE`, CR made LF
as on the UART. With sixteen vectors the table
ends at `$FFFF`; the `ZZZZ: DB 0` end byte that sat at `$FFFC` in the 2026-09-22 build is gone (`firmware/rom/README.md`).

The monitor's own helpers, not vectored but at known addresses in this build (`monitor.lst`): `getaddress` $F8FC
(four hex digits into R7), `getbyte` $F907 (two, into ACC), `getnibble` $F91D, `show16`, `show256` $F9E0,
`shownibble`, `ledout` $FA41 (LEDs ← ACC), `uartin` $FA7D, `blink` $FAAE, `lblink` $FAC3, the strings from `hello`
$FAD8, `helpmenu` $FB82; the video driver from `vidreset` $F515 to `vcrtab` $F8F0 (section 11). `switchin`,
`TIL311out`, `LONGDELAY`, `SHORTDELAY`, `switchtoggle` and `nblink` (never called) and the T-menu's help strings were
removed 2026-09-25 for room (git history has them). Addresses in this document are from the current `monitor.lst`
(the `ROM 2026-11-30` build; in `ROM 2026-10-22`, the build before it, the routines from `consthw` to `uartin` sit 6 bytes lower, `uartinne` 9 higher and the rest from `blink` on 1 lower; in `ROM 2026-10-21` on the chip, as in `ROM 2026-10-07`, everything from `cmd_video`
on sits lower, e.g. `uartout` $F9E0, `helpmenu` $FB12); they move whenever the monitor is rebuilt, so programs use the
vectors.

## 5. The variables page ($0F00) and the stack

`monitor.asm` equates (all in the low 62256):

| Address | Name | Use |
|---|---|---|
| $0F00 | `monmode` | which command CR continues (0 none, 1 examine, 2 dump, 3 block, 4 fill) |
| $0F02 | `continue_addr` | the next address for B/D/E/F |
| $0F04 | `interupt_cnt` | how many blinks the ISR does (5) |
| $0F06–$0F0B | (`SYSARG0..2`) | not the monitor's: Y1/OS's three syscall argument words (`os/lib_abi.c`, `y1cc.py`), in the page's free space |
| $0F0C | (`SYSRES`) | the syscall result word (idem) |
| $0F10–$0F12 | `CFLBA0..2` | the 24-bit sector number for CFREAD/CFWRITE, **low byte first** |
| $0F14–$0F3F | (`SYSTAB`) | the OS's 22-entry syscall jump table, big-endian words, filled by Y1/OS at boot (idem) |
| $0F40–$0F7F | `ARGBUF` | 64 bytes to the monitor: the command tail Y1/OS leaves for a program, NUL-terminated (`y1cc` `argstr()`). The OS uses 128 (`ARGMAX` 127 + NUL, `$0F40–$0FBF`), overlaying `line_buffer`, which is idle while the OS runs |
| $0F80–$0FEF | `line_buffer` | the monitor's line buffer (`P` command): 112 bytes since 2026-09-25 (was 128; nothing checks the length) |
| $0FF0 | `VIDPRES` | 1 = the video card answered at $D000 at reset (or the last `V P` / VIDCTL 0) (2026-09-25) |
| $0FF1 | `VIDMIR` | nonzero = CHAROUT/UARTOUT also write to the screen (acts only while `VIDPRES` is 1); 0 at reset |
| $0FF2 | `VIDCUR` | nonzero = the driver keeps the CRTC's cursor registers R14/R15 at the text cursor (set by `V I`) |
| $0FF3 / $0FF4 | `VROW` / `VCOL` | the text cursor, row 0..23, column 0..`VCOLSV`-1 |
| $0FF5 | `VCHAR` | the driver's scratch byte |
| $0FF6–$0FF7 | `VLINE` | the address of the cursor row's first byte (big-endian, `LDR`/`STR`) |
| $0FF8 | `VCOLSV` | (2026-10-22) the screen's columns, 80 or 64, set by `vmode` from the card's latch |
| $0FF9 | `VSCRLN` | the scroll's passes for that width, `VCOLSV`*23/8 (230 or 184) |
| $0EFF downward | `STACK` | R1 at reset; `$0C00` is the informal floor, nothing checks |

Below the page: BASIC's variables at $0100–$02FF, its line and token-line buffers at $0300/$0400, and the token
buffer at $1000–$1FFF, which the `O` command reuses as the OS load address ([MEMORY-MAP.md](MEMORY-MAP.md)).

## 6. The CompactFlash driver and the `O` command (2026-09-22)

The card sits on two ports (`docs/system/OS-PLAN.md` decision 1): **P8** = a write-only register-select latch (ATA
task-file register 0–7 in bits 0–2), **P9** = the data port; reading or writing P9 strobes the selected register. The
hardware is the memory card v2.0's CF section (the CF card v1.0 circuit, [`docs/cards/cf.md`](../cards/cf.md)), built
and in use: `O` boots Y1/OS from it on the machine since 2026-11-03.
8-bit True IDE mode. Register numbers (`CFSEL_*` equates): 0 data, 1 error/feature, 2 sector count, 3–5 LBA0–2,
6 drive/head, 7 status/command.

- `cfwait` — polls status until BSY (bit 7) clears, bounded to 65,536 polls (`MVIW R6,0 / DECR R6` until both bytes
  are zero); returns the status in ACC. `cfdrq` — the same until DRQ (bit 3) is set.
- `cfinit` — `cfwait`; drive/head ← $E0 (LBA mode, drive 0); feature ← 1 and command ← $EF (SET FEATURES: 8-bit
  transfers); `cfwait`; ACC ← status AND 1 (the ERR bit). An absent card reads $FF everywhere, so the wait times out
  and the result is 1.
- `cfsetl` — task file ← `CFLBA0..2`, drive/head $E0, sector count 1.
- `cfread` — `cfwait`, `cfsetl`, command $20 (READ SECTORS), `cfdrq`; if DRQ is not set → `cferr` (ACC = 1); else
  select the data register once and loop 512 times `INP P9 / STAVR R7 / INCR R7` (R6 counts down). ACC = 0.
- `cfwrite` — the same with command $30 and `LDAVR R7 / OUTA P9`, then `cfwait` and ACC ← ERR.
- `const` — `BRDEV consthw / LDAI 1 / RET`; on hardware `kbst` (1: a key waits on the V1.4's keyboard), else LSR bit 0.

The **`O` command** (`boot:` $F479) prints `BOOT FROM CF`, `cfinit` (error → `CF ERROR`), reads LBA 0 to
`OSBASE` = $1000, checks bytes 0–1 = `P8` and byte 3 = OSCNT ≠ 0 (else `NO OS ON THE CARD`), then reads LBA 1..OSCNT
to $1000 onward (R7 advancing 512 per sector, `CFLBA0` incremented — so OSCNT ≤ 255 and the OS ≤ 32 sectors by the
P8XFS rule), `MVIW R7,OSBASE`, **`JSRUR R7`**, `BR cmdloop`. The OS returns with `RET`. Both emulators model the card
with `-c disk.img` (`software/cfmodel.h`).

## 7. BASIC in ROM ($E000–$EFFF)

`firmware/basic/basic.asm` is the hand-assembled port of Adam Dunkels' uBASIC (`software/ubasic-c/` is the C
original) as burned in 2021 (git ff7d85a). It occupies $E000–$EFFF with a jump table of entry points at 16-byte
spacing, which the monitor calls (`monitor.asm` equates):

| Entry | Name | Used by |
|---|---|---|
| $E000 | `basic_list` | `L` |
| $E010 | `basic_run` | `Z` |
| $E020 | `basic_cold` | the monitor's boot (initialises the interpreter) |
| $E030 | `basic_test` | `Y` |
| $E040 | `basic_interprter` | `I` |
| $E050 | `basic_parse` | `P` (one line from `line_buffer`) |
| $E060 | `basic_copy` | `C` (the built-in test program into the buffer) |

BASIC's RAM: 26 two-byte variables at `BASIC_VARS` $0100 (256-byte aligned; low byte first, `exe_set_variable`), internal state at $0200–$02FF
(text/token pointers, the FOR-NEXT stack at $0280, the GOSUB stack at $02C0), `parse_input_line` $0300,
`parse_token_buffer` $0400, the token buffer $1000–$1FFF (`bas_tok_buf_start`/`_end`). Tokens include LET PRINT IF
THEN ELSE FOR TO NEXT GOTO GOSUB RETURN CALL REM PEEK POKE END LIST RUN NEW EXIT INPUT INP OUTP (`basic.asm` lines
19–62). It calls the monitor only through the BIOS vectors. `tests/basic/test` is a small program for it. The OS plan
moves BASIC out of the ROM into `/bin/basic` later (`docs/system/OS-PLAN.md`); `firmware/basic/candidates/` holds
never-burned later versions (ON/OFF statements, break-in). **To verify:** the exact `P`-line syntax and the meaning
of `Y`'s test program are not documented outside `basic.asm`; running `C` then `L` on the emulator would show the
built-in program.

## 8. The interrupt service routine ($FF90)

`org 0ff90h / isrcode:` — `PUSH`, `PUSHR R7`, `LDA interupt_cnt`, blink the LED that many times (`JSR BLINK / SUBI 1
/ BRNZ`), `POPR R7`, `POP`, `IRET`. Installed at boot by `iaddr isrcode` and `INTE`. **To verify:** nothing in the tree
raises an interrupt (no source on the bus in the emulators' models, `software/ucemu/README.md`; `-INTA` never
asserted, `docs/isa/MICROCODE-REVIEW-NOTES.md` L-8), so the ISR path has not been exercised from this tree.

After it, at $FFA2-$FFBB (2026-11-30), sits `kbst`, the V1.4 keyboard's status (section 11): the body of the monitor
had 4 bytes left, and this gap between the ISR and the video entry at $FFBC had 26, which `kbst` fills. 3 bytes stay
free, at the end of the body ($FF8D-$FF8F): the monitor half holds 4,093 of 4,096 bytes.

## 9. The ROM build and its proofs

- **Assemble**: in `software/assembler` `make check` assembles `firmware/monitor/monitor.asm` and
  `firmware/basic/basic.asm` in `build/` (each with `yacc1.def` and the `-l -x -h` `rcasm.rc`) and diffs the `.img`
  files against the committed ones; `make install` copies a deliberate rebuild into `firmware/`.
- **`makerom`** (`firmware/rom/makerom`): `awk` drops the last line of `basic.img` (its end-of-file record), then
  `cat basic.img-without-EOF monitor.img > rom`. `rom` is therefore one Intel-hex file: BASIC at $E000 followed by the
  monitor at $F000. (The script's assembler path is the old NetBeans one; the Makefile and `verify_firmware.py`
  reproduce its two shell lines.)
- **`shipped/rom.bin`** = the same as a flat 8,192-byte file for the programmer: `python3 tools/img2bin.py
  firmware/rom/shipped/rom firmware/rom/shipped/rom.bin --base 0xE000 --end 0x10000 --fill 0xFF --size 8192`. Offset
  0 = $E000; bytes the sources never write are $FF like a blank part; MD5 in `firmware/rom/README.md`. Device: 28C64, Visual Minipro / `minipro`.
- **Telling builds apart**: the banner ends `ROM 2026-11-30` on the tree's build (not burned; `ROM 2026-10-22`, the
  build before it, was not burned either) and `ROM 2026-10-21`
  on the chip (burned 2026-10-21; MD5s in `firmware/rom/README.md`; both, like `ROM 2026-10-07`, hold $04 at $FFBC,
  the video entry); `ROM 2026-09-23` (MD5 d2d7b027e7c6951d7dd93412a8fd9cd8, CF on P8/P9) has $FF at $FFBC; the 2021 chip
  prints the banner alone and has `00` at $FFEC; the 2026-09-22 build has `04` at $FFEC and `00` at $FFFC. Vector targets
  move with every monitor edit, so compare whole images by MD5.
- **`tools/verify_firmware.py`** rebuilds everything from source in a scratch directory — the assembler from its C
  sources, both images, `rom` via the `makerom` lines, and the microcode `test.hex` via the generator — and diffs
  against the committed files: `FIRMWARE VERIFIED` or exit 1. Part of `make check` at the root.
- **Chip captures**: `tests/memory/rom_verify.py` (~30 s) reads every ROM byte through the bus tester and compares
  with `tools/romimage.py`'s image (basic.img + monitor.img, gaps $FF); `memory_status.py` also checks the boot
  remap and the block map. After burning `shipped/rom`, re-capture and compare.
- `firmware/rom/builds/2021-09-02-3bcacf3-not-working/rom` is a never-burned git-HEAD build; `firmware/monitor/
  candidates/` and `monnew-2025/` hold other never-burned monitors (`BACKLOG.md`: 8afde21 adds a `charavail`
  vector at $FFEC — note the same address the new CFINIT now uses; the two are not compatible).

## 10. Running the monitor on the emulators

`software/emulator/emulator` with no arguments (or `-m`) loads `basic.img` + `monitor.img` found relative to the
executable and starts at $F000 in raw-tty mode; `software/ucemu/y1ucemu -m` does the same from a real reset. Type `H`
at the `>` prompt. The interpreter's input needs LF after a command (the CR/LF handling in `cmdloop`); ucemu shows the
echo the machine produces. Under the interpreter the `0` command exits; under ucemu it loops.

## 11. The video unit (2026-09-25)

The video card ([`docs/cards/video.md`](../cards/video.md): an MC6845 CRTC and an IDT7134 dual-port RAM in the $D000
block) is in the machine with its 6845 fitted (2026-10-21, RS on A1) and works: a picture with the CPU out on
2026-10-21, and from the CPU `VI`/`VW`/`VM1` the same day (`docs/system/MACHINE.md`). The ROM carries the whole
driver; **it does not start the card by itself** (`VIDAUTO EQU 0`). All of it is plain 2021-set code: no `LDZ`/`STZ`/
`ADDIW`/`SHL16`, no `BRUR`, no R2, so it runs on the sequencer EEPROM's current image and on the 2026-09-24 one.

**Equates** (one edit each, top of `monitor.asm`): `VIDAUTO` 0, `VIDRAM` $D000, `VIDSIZE` 2048, `VROWS` 24, `VLATCH` $D801,
`VCRTCA` $D800 (6845 address register) and `VCRTCD` $D802 (data register). The CRTC addresses follow the card
(ADDR11 selects the CRTC half, A1 the register after the RS-to-A1 bench fix): video RAM $D000-$D7FF, 6845 half
$D800-$DFFF, confirmed 2026-09-25. Geometry: the 2K the CPU reaches holds 80 x 24 = 1,920 characters, one byte each (with the card's 11.0592 MHz
crystal; a 9 MHz one fits only 64 columns on a TV-rate monitor); the card
latches bits 0-5 (a 64-glyph character EPROM) and bit 7 (inverse); the driver stores ASCII with lower case moved up
($60-$7F → $40-$5F), which a 2513-style character set (code = ASCII bits 0-5) shows as sent - the character EPROM
(`firmware/video/chargen-remapped.bin`, burned 2026-10-20) is such a set. The columns times 23 must be a multiple of 8
(the scroll moves 8 bytes a pass) and at most 2,040: 64 x 24 and 80 x 24 both qualify.

**The card's geometry** (`vmode`, 2026-10-22, from `ROM 2026-10-22`): the probe then reads the latch at
`VLATCH` ($D801, read only - a write fights the latch) and sets `VCOLSV` ($0FF8), `VSCRLN` ($0FF9) and the CRTC's
R0..R3 for `V I` (R4..R15 are common, `vcrtab`). Bit 2 is the card ID, bit 0 a V1.3 or V1.4 card's DOTS jumper (a V1.4 reads the same rows: its bit 3 = 0 is the keyboard's, below):

| $D801 bit 2 | bit 0 | Card | Screen, CRTC R0..R3 |
|---|---|---|---|
| 1 | either | V1.0-V1.2 (the card in the machine: a jumper on JP1 3-4 holds bit 2 high) | 80 x 24, 116, 80, 94, 9 (11.0592 MHz, 6 dots) |
| 0 | 1 | V1.3 or V1.4, DOTS open | 80 x 24, 126, 80, 98, 10 (12 MHz, 6 dots, 15.75 kHz) |
| 0 | 0 | V1.3 or V1.4, DOTS fitted | 64 x 24, 94, 64, 75, 8 (12 MHz, 8 dots, 15.79 kHz) |

`V P` and `V I` read the latch again; `V S` ends with `COLS` and the width in hex (50 or 40). Every use of the width
in the driver (wrap, line feed, scroll, `V W`'s column check, `V D`'s rows) reads `VCOLSV`. The emulators' latch is
`Y1VID_LATCH` (default FF; `tests/video/emu.py` case `dots` runs FF, FB and FA).

**The V1.4 keyboard** (`kbst`, `ROM 2026-11-30`, not burned). The video card V1.4
([`hardware/cards/video/kicad/v1.4/README.md`](../../hardware/cards/video/kicad/v1.4/README.md)) is the V1.3 with the
V4.0's PS/2 keyboard on the I/O ports **PD** (IN: bit 0 FULL, 1 SRC, 2 BUSY; OUT: a command) and **PE** (IN: the
byte, already ASCII, Enter = CR; read only after IN PD showed FULL = 1), and it ties bit 3 of the $D801 latch low to
say so (the V1.4 has no JP1: the latch's other free inputs are on VCC and read 1). A V1.0-V1.3 card reads bit 3 = 1 with JP1 5-6 open, and nothing drives PD or PE then, so the ROM must not
read them (a V1.3 with a jumper on JP1 5-6 reads as a V1.4; the guard below keeps the floating $FF from being a key):

| $D801 bit 2 | bit 3 | Card | `kbst` |
|---|---|---|---|
| 1 | either | V1.0-V1.2 | 0, PD never read |
| 0 | 1 | V1.3 (JP1 5-6 open) | 0, PD never read |
| 0 | 0 | V1.4 | IN PD bit 0 (FULL) |

`kbst` ($FFA2, section 8): ACC = 0 unless `VIDPRES` is exactly 1 and the latch reads bits 2 and 3 = 0; then ACC = 1
when IN PD reads FULL = 1 with bits 7..3 = 0 (the card's '244 drives them low), else 0: a status with any of those bits
set is a bus that nothing drives (the latch misread, the I/O bus floating to $FF) and no key. ACC, TMP and the flags
change, and R2 (its `LDA`s). On the machine's path (after `BRDEV`) `const` returns 1
when `kbst` does, before it looks at the UART; `uartinne` and `uartin` (which calls `uartinne`'s path) take `INP PE`
when `kbst` says a key waits, else the UART's byte, and either way make CR into LF, so a program sees the keyboard and
the terminal alike, whichever has a byte first; the keyboard is asked first. It is polled: the card's interrupt
circuit stays off (its INT-EN jumper open). The output side is unchanged: the screen is the V1.3's, and the console
output goes to the screen only while mirroring is on (`V M1`, `video on`), as before. A latch read at every poll is a
read of $D801, which the V1.0 card in the machine answers (its bit 2 held at 1 by the jumper on JP1 3-4, so its
floating bit 3 does not matter).

**Detection** (`vprobe`, at reset and by `V P`): the byte at $D000 is saved, $55 written and read back, then $AA,
and the old byte put back; `VIDPRES` = 1 only when both came back. An undecoded block reads whatever was last on the
bus, and between each `STA $D000` and its `LDA $D000` the `LDA`'s own opcode and operand bytes ($E4 $D0 $00) cross
the bus, so a floating bus reads $00, never the pattern. The banner then says `VIDEO CARD FOUND`.

**The driver** (`vputc`, entered from CHAROUT): CR → column 0; LF → column 0 of the next row (Y1/OS ends lines with LF
alone, the monitor sends LF CR: both come out right); BS → one column left, nothing erased; TAB → spaces to the next
multiple of 8; FF → clear + home; other control bytes and DEL are ignored; a character in the last column wraps; LF on row 23
scrolls (rows 1-23 move up, 8 bytes a pass, row 23 blanked). With `VIDCUR` set every character also writes the
cursor's offset from $D000 into the CRTC's R14/R15. It keeps R3-R7 and TMP (Y1/OS relies on CHAROUT keeping every
register, ACC and TMP); R2 changes as in every `LDA`; the carry is not kept (the monitor's own `SHR`s change it on
the machine anyway).

**Cost**: with mirroring off CHAROUT does `PUSH / LDA VIDMIR / BRZ / POP` more than before (71 microcode steps a
byte); the UART path is unchanged. With mirroring on a character costs about 650 steps more (measured on ucemu: the
help text 884K steps plain, 1,625K mirrored), a scroll about 90K steps; at the machine's clock that is several
times slower console output, which is why mirroring is off unless asked for.

**Mirroring** is `VIDMIR`: `V M1`/`V M0` in the monitor, `video on`/`off` in Y1/OS (`os/man/video`), or a program
writing $0FF1. CHAROUT and UARTOUT are the same routine, so the monitor, BASIC (which prints through UARTOUT), Y1/OS
and every program show on the screen; what goes to a `>` file or a pipe is not console output.

**The V command** — `V` then a letter (blanks skipped), numbers in hex with optional blanks between them. An error
prints ` ?` after dropping the rest of the line (a stray `0` would otherwise stop the machine at `stop:`).

| Command | Effect |
|---|---|
| `V?` (or any other letter) | the two-line list of these commands |
| `VS` | status: `VIDEO 01  MIRROR 00  CRTC 00  ROW 00  COL 00` — `VIDPRES`, `VIDMIR`, `VIDCUR`, `VROW`, `VCOL` |
| `VP` | probe $D000 again, then the status |
| `VI` | init: the 16 CRTC registers from `vcrtab`, `VIDCUR` on, clear, home; then the status |
| `VC` | clear (every byte of the 2K a space), cursor home |
| `VM1` / `VM0` | mirroring on / off; then the status |
| `VW rr cc text` | the text (upper-cased) at row rr, column cc — hex, rows 00-17, columns 00-3F; one blank after cc separates; runs to CR, on into the next rows, never past the 2K; the text cursor does not move |
| `VB aaaa bb bb ..` | bytes stored from aaaa (must be in $D000-$DFFF; stops with ` ?` at the block's end); the raw way to write glyph codes, attributes or the CRTC ($D800 even = address register, $D802 = data). **An odd address in $D800-$DFFF is the JP1 latch, which drives the bus even on a write: don't** |
| `VF bb` | fill all 2K with bb (a RAM test by eye: `VF55` then `VD`) |
| `VD` | the screen as text over the console: 24 lines, each its hex row number and 64 characters, each byte shown as its glyph would be under the 2513 assumption (bits 0-5: 00-1F = `@`..`_`, 20-3F = blank..`?`); mirroring is paused meanwhile. `B D000` shows the bytes in hex |
| `VR rr [vv]` | CRTC register rr ← vv; with no vv, select rr and read the data register (Motorola's MC6845 reads back R14-R17 only; R12/R13 too on some second sources) |

**The CRTC table** (`vcrtab`, R0-R15, ROM 2026-10-21): 116, 80, 94, 9, 31, 6, 24, 27, 0, 7, $67, 7, 0, 0, 0, 0 —
the card's 11.0592 MHz crystal (SV4 on 1-2), 6 dots a character (IC28 a 74163) and 8 scan lines a row: 117
characters = 63.5 µs a line (15.75 kHz), 32 rows + 6 lines = 262 lines (60.1 Hz), non-interlaced, a blinking
underline cursor; 80 columns take 43.4 µs of the line and sit with even margins inside a TV-rate monitor's visible
~48 µs (the picture measured 2026-10-21, the CPU out). R1/R6 come from `VCOLS`/`VROWS`. Until ROM 2026-10-21 the
table was 126, 80, 98, 10, 31, 6, 24, 28 for an assumed 10 MHz, 5-dot clock; with a 9 MHz crystal 94, 64, 75, 8, 31,
6, 24, 27 (`VCOLS` 64) fits; `VR` tries values by hand first.

**Turning auto-start on**: `VIDAUTO EQU 1` in `monitor.asm`, rebuild the ROM (`software/assembler`
`make check`, copy the images, `makerom`, `img2bin.py`, `tools/verify_firmware.py`), burn. Reset then also runs `V I`
and sets `VIDMIR` when the card is found, so the banner is on the screen too.

**Y1/OS**: `/bin/video` (`os/commands/video.c`): `video` (status), `video on|off|clear|init|probe`. It reads and writes
the flags and calls `VIDCTL` ($FFBC); on an older ROM it says so and changes nothing. The kernels need nothing: their
console output is CHAROUT.

**Emulators** (`software/videomodel.h`, both): the display RAM is RAM at $D000-$D7FF as before, the 6845 is modelled at
$D800/$D802 (R14-R17 read back, R12/R13 too with `Y1VID_R12READ=1`), odd addresses read the latch as $FF; `-V` prints the screen and the CRTC registers on
stderr at the end, `-W` logs CRTC writes, `-N` removes the card ($D000-$DFFF reads $FF, writes are lost).
`tests/video/emu.py` runs the monitor and Y1/OS on both ([EMULATORS.md](EMULATORS.md)). `Y1VID_CARD=v1.4` (2026-11-30)
is the V1.4: the latch reads $F3 (bits 2 and 3 low) unless `Y1VID_LATCH` says otherwise, and PD / PE are its PS/2
controller, a queue of keys (`Y1VID_KEYS=TEXT`; `Y1VID_KBD=stdin` makes the console input the keyboard and the UART
receive nothing, and on the instruction-level emulator makes `BRDEV` branch so the ROM takes the machine's path);
`y1ucemu -D`'s `ps2 key TEXT` types live. `-V` counts any IN PD or IN PE on a card without the keyboard.
`tests/video/kbd.py` checks the keyboard through the monitor, `const` and `uartinne`, and that a V1.0 or V1.3 card
(or none) is never read at PD or PE.

**Bring-up on the real card** (as done 2026-09-25 to 2026-10-21): without the 6845, `VS` (the banner already said whether $D000 answered); `VF55` then `VD`
(every character `U`), `VFAA` / `VD` (`*`); `VC`, `VW0000 HELLO`, `VD`; `B D000` for the bytes; `VM1`, type, `VD`
shows the console. With the 6845 fitted with the RS-to-A1 fix (as it is since 2026-10-21): `VR0E 12` then `VR0E` must read back `12` (R14, the cursor
high byte: readable on every 6845; R12/R13 are write-only on Motorola's MC6845); `VI`, then a picture; adjust timing with `VR`. Details in [`docs/cards/video.md`](../cards/video.md)
section 8 and [`docs/procedures/VIDEO-BRINGUP.md`](../procedures/VIDEO-BRINGUP.md).

---
*Public copy: `software/assembler/` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
