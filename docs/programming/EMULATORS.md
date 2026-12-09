# The two YACC1 emulators

The instruction-level emulator (`software/emulator`) and the microcode-level emulator (`software/ucemu`): what each
models, its options, what it does not model, how to run the monitor, a program and Y1/OS on each, and how to turn a
session into a test. Written 2026-09-23 from the YACC1-D tree.

Sources: `software/emulator/main.c` and `README.md`, `software/ucemu/y1ucemu.c` (its header comment is the option
reference) and `README.md`, `software/cfmodel.h`, `software/rtcmodel.h`, `software/videomodel.h`, `software/README.md`, `tests/compiler/run.py`, `tests/ucemu/run.py`,
`tests/ucemu/isa.asm`, `tests/os/run.py`, `tests/assembler/{romcount,romdiag}/run.py`, `docs/isa/MICROCODE-REVIEW-NOTES.md`,
`tools/patched_files.txt`, `os/Makefile`, `Makefile` (root).

## 1. Which one to use

| | `software/emulator/emulator` (the interpreter) | `software/ucemu/y1ucemu` (the microcode emulator) |
|---|---|---|
| knows | what each opcode does (a `switch` per opcode, `main.c`) | nothing about opcodes: it steps the control store the sequencer holds (`test.hex`) through a model of the cards |
| speed | fast; ~1 s for the compiler suite | slower (a step per control word: the OS session runs 80 million steps within its limit) |
| fidelity | the reference of *intended* semantics; forgiving | reproduces the hardware's quirks and bus fights; the faithful one |
| use it for | developing a program, the compiler tests, the oracle comparison | proving a program will behave on the machine, microcode changes, bench-symptom reproduction |

Both load Intel hex (`.img`), both start the monitor with `-m`, both take a CF image with `-c`, both exit at `HALT`
in `-x` mode with a status line on stderr, and both are built by the top-level `make` (`mk/sdk.mk` picks an SDK that
still links). `tests/ucemu/isa.asm` runs every arithmetic, logic, shift, compare, register, memory and stack
instruction on both and the byte streams are identical apart from `BRDEV` (`software/ucemu/README.md`).

## 2. The instruction-level emulator (`software/emulator`)

`main.c` (~1,360 lines, 2020 with 2026 additions): 8-bit ACC/TMP, 16-bit R0–R7 plus a hidden ninth register for the
operand address, 64K, 16 ports, a carry flag.

Options (`print_usage`, `main`):

| Option | Effect |
|---|---|
| `-m` (default with no arguments) | load `firmware/basic/basic.img` + `firmware/monitor/monitor.img`, found relative to the executable (works from a Finder double-click or any directory) |
| `-f FILE` | load an Intel-hex image (relative to the current directory); after `-m` if both given |
| `-x` | scripted run: no load/dump chatter, no raw tty, stdout flushed, `HALT` exits with `HALT at aaaa after N instructions, R3=xxxx` on stderr |
| `-c IMAGE` | attach a CompactFlash image on ports P8/P9 (created zero-filled if missing) |
| `-C IMAGE` | the same as drive 1, the IDE slave (2026-11-05, `/bin/mkdisk`); with none, drive 1 reads $FF |
| `-l N` | stop after N instructions (`instruction limit reached at ... R3=...` on stderr) |
| `-V` | (2026-09-25) the video card: at exit print its screen (80 x 24 from $D000, or the CRTC's R1 x R6 from R12/R13 once written; each byte as its glyph, bits 0-5) and the 18 CRTC registers on stderr |
| `-W` | log every CRTC register write on stderr (and writes to the latch's odd addresses) |
| `-N` | no video card: $D000-$DFFF reads $FF, writes are lost (the monitor's "not found" path) |
| `Y1VIDSTATE=FILE` | (environment, 2026-10-10, with `-V`) also save the card's state (CRTC registers, the 2K display RAM) for `tools/vidsim.py render`, which draws the picture; `Y1VID_R12READ=1` models a 6845 that reads R12/R13 back (Motorola's MC6845 does not: only R14-R17) |
| `Y1VID_CARD=v1.4` | (environment, 2026-11-30, both emulators) which video card: `v1.0` (the default, the card in the machine: the latch at the odd addresses reads `Y1VID_LATCH`, default `FF`), `v1.3` (the latch's default `FB`: bit 2 = 0, DOTS open) or `v1.4` (the V1.3 with the PS/2 keyboard: the latch's default `F3`, bits 2 and 3 = 0, `F2` with DOTS fitted through `Y1VID_LATCH`; PD / PE are its PS/2 controller, keyboard only). `Y1VID_LATCH=HH` sets the latch's value. On a V1.4: `Y1VID_KEYS=TEXT` the keys the keyboard sends, in order (`\r \n \e \t \\ \xHH`); `Y1VID_KBD=stdin` makes the console input the keyboard (the UART receives nothing, and on the instruction-level emulator `BRDEV` branches so the ROM takes the machine's path); `Y1_CLOCK` the CPU clock for the PS/2 delays; `-W` also logs OUT PD, `-V` counts any IN PD / IN PE on a card without the keyboard. `software/videomodel.h`, `docs/programming/MONITOR.md` section 11, `tests/video/kbd.py` |
| `Y1IO_CARD=v1.2` | (environment, 2026-11-20, both emulators) the I/O card V1.2 (ordered 2026-12-02, not built yet): its DS12885 real-time clock answers on P6 (the register number, write only; a read gives $FF) and P7 (the register's data), `software/rtcmodel.h`. The default, `v1.1`, is the card in the machine: nothing on those ports. `Y1RTC_TIME="2026-11-20 12:34:56"` starts the clock at that time and runs it on the emulated machine's clocks (`Y1_CLOCK` Hz, default 1 MHz), so a transcript repeats; without it the clock has the Mac's local time. `Y1RTC_NEW=1` is a chip never set (oscillator stopped, BCD, 12-hour). Not modelled: the -IRQ pin (JP8 is left off), SQW, daylight saving, the cell. `tests/io/rtc/run.py` (in `make check`) |
| `-h` | usage |

Behaviour worth knowing (`main.c`):

- Starts with PC = `$F000`, memory zero, R1 = 0 (the monitor sets the stack).
- **Console = port 2**: `OUTA P2` writes the byte to stdout; `INP P2` reads one key (raw tty unless `-x`; CR becomes
  LF; 0 at end of input). A `q` is an ordinary byte since 2026-11-03 (before, `mygetchar()` returned 0 on it, the
  old quit key, and a typed `q` ended a Y1/OS command line there). Leave the emulator with `exit`, then the monitor's
  `0`. `OUTI P1` prints when P0 holds `$40` (the UART THR path). P6/P7 are the clock with `Y1IO_CARD=v1.2`
  (above). All other ports are plain bytes.
- **The UART** (2026-09-26, for `/bin/kermit`): `INP P1` while P0 selects the 16550 (`$40 | register << 3`) reads RBR
  (the next console byte) and LSR (`$60` | data ready, a non-blocking poll of stdin; after 20,000 empty polls each waits
  up to 1 ms), as ucemu does; `OUTA P1` with P0 = `$40` prints too. It shares the input stream with port 2, and `q` is
  an ordinary byte on this path. So a program that polls the UART itself can time out on both emulators.
- **`BRDEV` never branches**, so the monitor's `uartout`/`uartin` and the compiler runtime's `rt_putc`/`rt_getc`
  take their port-2 branch — this is the whole reason the same image runs here and on the machine.
- Writes above `$DFFF` print `Rom Write`, dump the registers and exit.
- An interactive debugger is wired to `HALT` (without `-x`) and to `PC == $0000`: keys `C` continue, `S` single-step
  (prints opcode, PC, ACC, TMP, R3, R7 per instruction), `R` run, `J` step over the current call depth, `D` dump
  $0200, $0F80, $0400, $1000 and the registers. `HALT` without `-x` prints those dumps too.
- `INP P1` returns `$FF` once when P0 = 1 (the first switch read), the UART's registers while P0 selects it (above);
  `INP P8`/`INP P9` go to the CF model (`$FF` from P8, the write-only select, and from P9 with no image); `INP P6`/`INP P7`
  to the clock with `Y1IO_CARD=v1.2`; `INP` of other ports leaves ACC unchanged.
- Bad opcodes (`$00`, `$A5`, `$AE`, `$F8–$FA`, `BR16Z/NZ`, `IRET`, `INT`) print `bad opcode [xx] pc[aaaa]`
  and exit.

What it does **not** model (the ISA reference has the full table): `BRDEV` on hardware, the carry flip-flop's loads
on SUB and on the plain shifts, R2 as the operand-address register, the suppressed loads of R0, bus fights,
timing, FORCE-ROM, interrupts, the UART's baud rate, FIFO and error bits (LSR is only data ready + transmitter empty). (`LDTVR`/`STTVR`, which ran here without
microcode, are gone: since 2026-09-24 their opcodes are `ADDIW`/`SHL16`, and $80-$8F `LDZ`/`STZ`, implemented as the
microcode does them.) Since 2026-09-22 `BRVR` (indirect jump, Rn += 2), `JSRUR` (PC ← Rn, bytes no
longer swapped) and `BRUR` follow the microcode (`tools/patched_files.txt`).

## 3. The microcode-level emulator (`software/ucemu`)

`y1ucemu.c` loads the control store (`firmware/microcode/ucode-generator2/test.hex`: 256 opcodes × 64 steps × 8 bytes;
the tree's image since 2026-11-06 has the hold-step pass and is not loaded on the machine, whose EEPROM holds the image
before it: `make keephold` in the generator folder builds that one for `-u`,
the signal-to-bit map from `firmware/microcode/yaccsignaldata2.h`) and executes it step by step against a model of
the cards, built from `docs/isa/MICROCODE-REVIEW-NOTES.md` section 1 (the netlists). It reproduces: R2 as the
operand-address register, `BRVR` as an indirect jump, `BRDEV` branching, SUB and every shift loading the carry
flip-flop, loads of R0 gated by the branch-taken latch, FORCE-ROM, and **bus fights** — every step where two sources
drive a data lane with different values is counted and can be listed.

Options (`y1ucemu.c` header):

| Option | Effect |
|---|---|
| `-u FILE` | another control store (default the tree's `test.hex`, relative to the executable) |
| `-m` | load `basic.img` + `monitor.img` (the ROM) as the interpreter does |
| `-f FILE` | load an Intel-hex image; repeatable, later files overwrite |
| `-c IMAGE` | the CF image on P8/P9 |
| `-C IMAGE` | a second CF image, drive 1 (2026-11-05) |
| `-Q FILE` | clocks per opcode, measured: `OP name count clocks length:count ...` (2026-11-05, `docs/system/SPEED.md`) |
| `-Y` | print `software/opclocks.h` from the microcode, and stop (with `-x`) |
| `-x` | scripted: quiet, stdout flushed, `SOFT-HALT` exits; a status line on stderr with instructions, steps, clocks, R3 and the bus-fight count (`... bus fights: N in M`) |
| `-t` | one line per instruction fetch on stderr; `-T` every step with the signals asserted |
| `-w` | list bus fights (opcode, step, drivers) as they first occur (the summary is always printed with `-x`) |
| `-F and\|src` | how a fight resolves: `and` (default) = a low output wins, the lane is the AND of its drivers (the usual TTL outcome, what made H-2 fatal); `src` = the ALU's `-AC-RD` drive loses to any other driver |
| `-s NN` | the byte the I/O card's switches read as (default 0) |
| `-i 0\|1` | the level of the input-switch line that `BRINH`/`BRINL` test (default 0) |
| `-I N` | flip that line every N steps (a bench hand on the switch; `romdiag`) |
| `-R 1\|2` | index-register cards fitted (default 2): with 1, R4–R7 are absent — reads leave the bus to its pull-ups ($FF), loads and counts are lost, as on the 2026-09-22 bench |
| `-L` | report writes to the LED board, the TIL311 displays and the ON/OFF LED on stderr as they change (`LED=25`, `TIL=25`, `ON`, `OFF`) |
| `-l N` | stop after N **steps** |
| `-V` / `-W` / `-N` | the video card, as on the interpreter (2026-09-25): the screen at the end, the CRTC write log, no card (nothing drives $D000-$DFFF: the pull-ups' $FF) |
| `-G REV` | (2026-10-11; also `--video-rev REV`) the video card at gate level, from its netlist with the bench reworks as netlist edits (section 3c): `v1.0` as fitted; `-G list` names the revisions |
| `-H` | (2026-10-10) an undriven data lane keeps the last value driven on it, instead of reading $FF |
| `-O` | (2026-10-10) the old address model; by default nothing drives ADDR-REG-ID while `-2-BYTE-OPERAND-SEL` is asserted (the sequencer's IC18B is off) and the address reads $FFFF, as on the machine |
| `Y1IO_CARD=v1.2` | (environment, 2026-11-20) the I/O card V1.2's clock on P6/P7, with `Y1RTC_TIME` / `Y1RTC_NEW`, as on the interpreter (section 2) |
| `-D PORT` | (2026-10-11) the debug server for `software/y1dbg` (section 3b): no terminal, one connection on 127.0.0.1:PORT (0 = any free port, printed on stdout), one-line commands answered by one JSON line each |

The model (`software/ucemu/README.md` "The model"): the sequencer (step counter, instruction register latched at the
leading edge of `LD-INS-REG`, operand register, branch register, interrupt vector, the level-sensitive branch-taken
latch, the `N$53` gate for R0 loads, `-2-BYTE-OPERAND-SEL`); two register cards of 74LS192 counters with byte-lane
reads, the straight and swap transceivers, `$FFFF` weak drive on `-REG-FUNC-RD` alone, level-sensitive loads, counts
at strobe end or selection change; the ALU card (function blocks 0–7, accumulator and carry at the leading edge of
`-AC-LD`, the 74LS194 shifter, the 74LS251 condition mux, `-AC-RD` driving `$FF` on DATA8..15); the memory card
(RAM/EEPROM, writes above $E000 ignored, FORCE-ROM, TMP0/TMP1); the I/O card (P0 latch, P1 with a 16550 model on
stdin/stdout — LSR data ready and THRE, DLAB divisor writes accepted — switches and LEDs; a port read sampled at the
leading edge of `-IO-RD`, a write at the trailing edge of `-IO-WR`; reading with nothing left gives 0 with "ready"
set; with `Y1IO_CARD=v1.2` the DS12885 clock on P6/P7, `software/rtcmodel.h`). Port 2 is also a console. Timing: a step is two clock periods, the `UCODE-COUNT-RESET` step one; leading-edge
latches take the previous step's bus, trailing-edge actions the strobe step's values.

**Reset is the real one**: registers and IR cleared, FORCE-ROM set, so the first fetch at $0000 reads ROM[$F000]; a
stand-alone image therefore needs the same first branch the monitor has (the compiler's `--boot` stub, `brur.asm`).
RAM starts as `$FF` (the interpreter's is zero: this found the compiler's uncleared BSS).

Not modelled yet (`README.md`): interrupts beyond the enable/pending latches (no source raises one); the video card's
picture (its bus side is: sections 3a and 3c);
a per-instruction cost table (the status line has steps and clocks); automatic trace comparison with the
interpreter.

What it found on 2026-09-22 (`README.md`): H-2 real and fatal under the AND rule (a taken `BRZ` landed on offset
$00; the monitor could not print a string), H-1 real (`PUSHR R3` with $ABCD pushed $21CC), two compiler bugs
(uncleared BSS, `DS` padding of partially initialised arrays); with the fixed image the whole compiler suite passes
through the monitor's real console path, the monitor boots from reset, takes `G3000` and returns, 0 fights over 6
million steps; the mechanical review's two-driver count went from 37 to 3.

## 3a. The video card model (2026-09-25)

Both emulators include `software/videomodel.h`: the display RAM stays plain RAM at $D000-$D7FF (so the ROM's probe
finds the card), the $D800-$DFFF half is the card's CRTC side (even addresses: the 6845's address register at A1 = 0,
its data register at A1 = 1, as after the RS-to-A1 fix; R14-R17 read back as on Motorola's MC6845, R12/R13 too with
`Y1VID_R12READ=1`, the rest read 0; odd addresses: the $D801
latch, $FF on the V1.0 card, $FB on a V1.3, $F3 on a V1.4, or `Y1VID_LATCH`). Since 2026-11-30 `Y1VID_CARD=v1.4` adds
the V1.4's PS/2 keyboard on PD / PE (section 2's options table; the same settings on y1ucemu, whose `-G` gate-level card refuses `v1.4`). Until 2026-09-25 $D800-$DFFF was plain RAM on both. `tests/video/emu.py` drives the monitor's `V`
command and Y1/OS's `video` with `-V`/`-N`.

## 3b. The debugger: y1dbg (2026-10-11)

`software/y1dbg` is an interactive debugger for the microcode emulator with the video card's screen drawn live. The
machine stays in C: `y1ucemu -D` serves a line protocol on 127.0.0.1 (the UART's output into a buffer, its input from
the debugger, the display RAM and CRTC registers on request), and the front end is Python, standard library only, in a
terminal or in a browser:

```
python3 software/y1dbg                                  # the terminal UI, the ROM loaded, stopped at the reset
python3 software/y1dbg --ui web                         # the browser UI on http://127.0.0.1:8803/ (--port N)
python3 software/y1dbg -f prog.img                      # + a program image
python3 software/y1dbg --disk os/disk.img               # + Y1/OS's CF image (key O boots it)
python3 software/y1dbg --ui web --video-card v1.4 --io-card v1.2   # (2026-12-06) the V1.4 with its PS/2 keyboard,
                                                        # the I/O card V1.2 with its clock and the I/O card's front
                                                        # panel (LEDs, TIL311s, switches, LCD): the page's Cards panel
python3 software/y1dbg -c "b cmdloop; c; key I; waitfor >>; key 10 print 42\r; key run\r; waitfor 42; console"
```

- **Commands** (the same in the terminal UI, the browser and `-c`/`--script`): `s [N]`, `n` (step over a JSR or
  JSRUR), `us [N]` (microcode steps), `c`, `pause`, `until ADDR`, `reset`; breakpoints `b`/`bd`/`bl`, memory watches
  `w r|w|rw ADDR`/`wd`/`wl`; `r`, `set R3=1234`, `m ADDR [LEN]`, `poke`, `d [ADDR] [N]` (the disassembler of
  `/bin/disasm`, from `yacc1.def`, `--xisa` instructions included), `trace [N]`; `screen` (the display as text),
  `video` (the CRTC registers); `key TEXT` into the UART, `console`, `waitfor TEXT`; `sym FILE` (RC/asm listings: the
  monitor's and BASIC's are loaded at the start), `load FILE`. Addresses are hex, `$hex`, symbols or registers.
- **The UI** (curses): the screen pane (the 6845's R1 x R6 from R12:R13, or 80 x 24 from $D000 before a program sets
  them; bit 7 inverse, the cursor from R14:R15), registers, code at PC, the UART console and the command output.
  F5 continue, F6/Esc pause, F7 step, F8 step over. While the machine runs, typed keys go to its UART and the panes
  refresh 10 times a second; Tab gives the command line the keys without stopping it.
- **The browser UI** (`--ui web`, 2026-10-11; bound to 127.0.0.1): the screen drawn dot by dot on a canvas with the
  character generator's font (`tools/vidsim.py`'s, or a 2732 image read from the card with `--chargen FILE`), 6 dots a
  character (`vidsim.DOTS`: IC28 a 74163), R9+1 scan lines a row, bit 7 inverse, the cursor on R10/R11's scan lines blinking at R10's rate, in a
  green, amber or white phosphor; click the screen and the keys go to the UART. Beside it the status, the registers
  (changes since the last stop coloured), the code from PC (click: a breakpoint), the breakpoints and watches, a memory
  window (`sp` follows the stack), the UART console with an input line, and the command line with the whole language.
  Run, Pause, Step, Over, Reset buttons (F5-F8). The page polls 10 times a second while the machine runs.
- **PC** is R0 at microcode step 0, where every instruction's fetch prologue begins; breakpoints, `s` and `pause`
  stop there. A run under the debugger goes at the emulator's full speed (about 22 million steps a second).
- The emulator exits when the debugger closes its connection, however the debugger ends.

`software/y1dbg/README.md` has the keys, every command and the protocol; `tests/y1dbg/run.py` (in `make check`)
tests both sides and both UIs. `--video-rev REV` starts the emulator with the gate-level video card (section 3c).
Planned (`BACKLOG.md`): the same debug mode in the instruction-level emulator.

## 3c. The video card at gate level (2026-10-11)

`y1ucemu -G v1.0` replaces the behavioural card of section 3a with the card's bus path built from the V1.0 netlist
(`docs/cards/video.md` section 9): `software/gatemodel` (Python: the netlist reader with the reworks as edits, the
part library, the bus-path trace) evaluates the block compare (IC18: a 74S85 in the netlist, a 74LS85 on the built
card, `docs/bom/video.md`; the same function), the ADDR11/ADDR0 decode, the 7416s and the E
one-shot for every combination of the ten bus inputs they reach and generates `software/ucemu/videogate.h`; each
microcode step looks its decode up. The display RAM and the 6845's registers are shared with the behavioural model,
so `-V`, `-W`, `vidsim` and the debugger's screen work as before.

```
software/ucemu/y1ucemu -G list                              # the revisions and their netlist edits
software/ucemu/y1ucemu -x -m -V -G v1.0 < session.txt       # the card as fitted (rail wire, RS on A1)
software/ucemu/y1ucemu -x -m -V -G v1.0-no-rs < session.txt # the 6845 as drawn: its data register unreachable
python3 software/y1dbg --video-rev v1.0-no6845              # the card before its 6845 was fitted (until 2026-10-21)
```

On the card's side it reports bus events as `-w` reports fights (once per event, opcode and step, a count after the
status line): two drivers on DATA0..7 whatever their values, a CPU read that finds DATA0..7 undriven while the card
is selected (the 6845's write-only address register, an empty socket), a read of the JP1 latch's floating inputs, an
undefined select. With the card as fitted the monitor's video unit, Y1/OS's `video` and the bring-up programs run
byte for byte as on the behavioural card, with no events (`tests/video/gate.py`); without the RS fix `crtcreg`
fails as the fix document predicts, without the rail wire the 2026-09-18 write-through fault comes back. Without
`-G` the emulator's speed is unchanged (13.68 s before, 13.63 s after on a 300-million-step BASIC loop); with it the
same run takes 15.2 s. Decided by measurement (`software/ucemu/README.md`): a C evaluator stepping the gates every
cycle would take about 51 s, the Python model over the debug connection hours.

## 4. Recipes

Build first: `make` at the root (or `make -C software/emulator`, `make -C software/ucemu`).

**The monitor, interactive**

```
software/emulator/emulator            # or: emulator -m ; raw tty, type H at the > prompt, 0 exits
software/ucemu/y1ucemu -m             # from a real reset; the echo is the machine's; 0 loops (BRDEV branches)
```

The interpreter's `cmdloop` accepts LF as "continue", so a terminal's Enter works; addresses are four hex digits with
no space (`E3000`, `G3000`).

**A compiled or assembled program, stand-alone** (image with a `$F000` stub and a `HALT`):

```
software/emulator/emulator -x -f prog.img < input.txt
software/ucemu/y1ucemu -x -m -f prog.img < input.txt      # -m: the runtime's BRDEV path needs the ROM's console
software/ucemu/y1ucemu -x -f brur.img                      # a port-2 program needs no ROM
```

**A program under the monitor** (assembled at $3000, ending in `RET`, no stub):

```
software/emulator/emulator -m -f prog.img      then  G3000  at the prompt
software/ucemu/y1ucemu -m -f prog.img          then  G3000
```

**Y1/OS**

```
make -C os run        # y1ucemu -m -c os/disk.img ; type O
make -C os run-int    # emulator -m -c os/disk.img ; type O
```

**A ROM-resident program** (`ORG 0F000H`, first instruction a branch above $8000): `y1ucemu -x -f romcount.img -s 0x25
-i 1 -L -l 1500000` — no `-m`, the image *is* the ROM; the interpreter can run it too (`emulator -x -f romcount.img`)
but has no switches or LEDs to show.

**Tracing**: `y1ucemu -x -m -f prog.img -t 2> trace.txt` (one line per fetch), `-T` for every step with the asserted
signals, `-w` for the fights. The interpreter's `S` key single-steps interactively.

**Reproducing a bench symptom**: `-R 1` (one register card), `-s`/`-i`/`-I` for the switches, `-F src` for the
other fight outcome, `-u old.hex` for a previous control store (e.g. the image the EEPROM held before 2026-09-22, if
kept: `cache` in the generator folder is what was last sent).

## 5. Capturing a session for a test

Every suite is a script that runs an emulator with a canned stdin and compares stdout with a committed expectation;
adding a case means adding files, not code:

- **Compiler program** (`tests/compiler/run.py`): add `NAME.c`, optionally `NAME.in` (stdin) and a `// y1cc: flags`
  line; generate `NAME.out` with `run.py NAME --oracle` (host `cc` through `host_shim.h`) or write it by hand and add
  `// no-oracle`; a `NAME.err` file instead expects a compile error. The same program then runs on ucemu via
  `tests/ucemu/run.py`; if the monitor's input echo changes the transcript, add `NAME.ucout`.
- **OS session** (`tests/os/run.py`): add `tests/os/NAME.session` (one shell line per line; `O\n` is prepended);
  run `run.py --update` to write `NAME.int.out` and `NAME.uc.out`, check them by eye, commit. The comparison runs
  from `BOOT FROM CF` to the prompt after `bye`; CR LF pairs are preserved (`newline=""`).
- **ROM program with LEDs** (`tests/assembler/romcount/run.py`, `romdiag/run.py`): the expectation is the list of
  `LED=`/`TIL=`/`ON`/`OFF` lines from `-L` on stderr plus the `bus fights: 0 in 0` status; the scripts also
  re-assemble the source and compare the `.img` and the `img2bin` `.bin` with the committed ones.
- **ISA differential** (`tests/ucemu/isa.asm`): write results raw to port 2; `tests/ucemu/run.py` compares the two
  emulators' byte streams. (`isa.asm` is run by hand today: the runner's list is the compiler programs plus `brur`.)
  **To verify:** whether `isa.asm` is wired into any runner — `grep isa tests/ucemu/run.py` finds nothing, so its
  comparison is a manual step.
- **A monitor session** by hand: `printf 'H\n0\n' | emulator -x -m` captures the help text; on ucemu use `-l` to
  bound the run since `0` loops there.

Exit codes: every runner exits 1 on any failure, so they chain in `make check` ([TOOLCHAIN.md](TOOLCHAIN.md)).

## Live console connections (2026-09-23)

The microcode emulator can now be driven by a live program on a pseudo-terminal, not only by a finished input file: its
UART status read no longer blocks waiting for input (see `software/ucemu/README.md`). `tests/monload/run.py` relays a pty
to `y1ucemu -x -m` and runs `tools/monload.py` against it, the same way it would talk to the machine's UART.
`tests/kermit/run.py` (2026-09-26) does the same on BOTH emulators with Y1/OS booted: `/bin/kermit` on the emulated
machine, `tools/y1kermit.py` on the pty. Neither emulator models the line's speed: a byte is there as soon as the host
wrote it, so what a real 38400-baud line and FIFO do to the receive loop is checked by arithmetic and by the
microcode emulator's clock count (`run.py --calib`), not by a run.
