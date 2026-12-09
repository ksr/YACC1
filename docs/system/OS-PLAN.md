# YACC1 disk operating system — the plan (decisions of 2026-09-22)

Bring the P8X system (a RAM-resident OS loaded from CompactFlash, a hierarchical filesystem, a shell, C commands in
`/bin`) to the YACC1. Serial console first; the video card and a PS/2 keyboard come later behind the same console
vectors. BASIC leaves the ROM and returns as a `/bin` command. The decisions are in this file; the phases at the end
are the order of work. Built since (the status at the end): the CF interface, as the memory card v2.0's CF section
(built 2026-11-03), and Y1/OS, which boots from it on the machine since 2026-11-03. The video card v2 of decision 2
was never built and was removed on 2026-11-18.

## Decisions

1. **CF card in I/O space, two ports.** P8 = register-select latch (write-only, the ATA register number 0-7 in
   the low three bits), P9 = data port (reading or writing it strobes -IOR/-IOW on the selected task-file register).
   The driver writes the select once per register access; a 512-byte transfer selects the data register once and
   then loops `INP P9 / STAVR Rn / INCR Rn`. Chosen over eight direct ports to keep six of the sixteen ports free:
   the I/O card already holds P0-P7 (its 74138 decodes IO-ADDR0..2; IO-ADDR3 goes to a strap) for the two it uses.
   Chips: 74245 data buffer, a 74LS174/273 select latch, the port decode (IO-ADDR3 high, IO-ADDR0..2 = 0/1), strobe
   gating from -IO-RD/-IO-WR, the CF status pull-ups, activity LED. True IDE 8-bit mode (SET FEATURES $EF/$01 at
   init), the P8X card's circuit otherwise (`p8x/hardware/cf-card/`). First KiCad-native card of the machine.

   **Note 2026-09-23/24:** the ports were moved to P4/P5 for an I/O card v2.0 carrying the interface (commit
   24378cb) and moved back the next day when that plan was dropped (65851b0). The CF stays on **P8/P9** as above; the
   circuit (the CF card v1.0, `hardware/cards/cf/kicad/v1.0`, `docs/cards/cf.md`) is now planned onto the memory card,
   still I/O-mapped (schematic done 2026-09-24; the card is being laid out again with it, `hardware/cards/memory/kicad/v2.0`).
2. **Video card v2 puts the 6845 registers on ports too** (PA = address register, PB = data register: RS is
   IO-ADDR0, no latch), so the card needs only its 2K of display RAM in the memory map. Until then the built card
   stays as it is: 2K block, RS-to-A1 fix pending (`hardware/cards/video/docs/fix-6845-register-select.md`).

   **Note 2026-11-26:** the built card V1.0 got the RS-to-A1 fix with the 6845 on 2026-10-21 (6845 at $D800/$D802,
   `docs/system/MACHINE.md`). The video card v2 was removed on 2026-11-18, never built; the next video card is the
   V4 (`docs/cards/video-v4.md`), which puts its registers on PA-PF.
3. **Port map** (16 ports, IO-ADDR0..3, strobes -IO-RD/-IO-WR; `yacc1.def` had `P8=9`, fixed 2026-09-22). The "Proposed"
   column is the 2026-09 plan; PA-PF as they are now are in the note below the table and in
   `docs/programming/IO-PORTS.md`:

   | Port | Today | Proposed |
   |---|---|---|
   | P0 | I/O card select latch (write): UART = `UARTCS` $40 + register 0/8/…/$38, `SWITCHLED` $01, `LCDENABLE` $02, `LCDREGISTER` $04, `TIL311` $80 | unchanged |
   | P1 | I/O card data port for the device selected in P0 (UART registers, switches in / LEDs out, LCD, TIL311) | unchanged |
   | P2 | -IO-SEL2 on the I/O card's header, nothing wired; the emulator's console (`OUTA P2`/`INP P2`) | stays the emulator console; reserved to the I/O card |
   | P3-P7 | -IO-SEL3..7 on the I/O card's header (its 74138 decodes all eight, the card wires two) | reserved to the I/O card (a second UART, a printer port…); since nothing on the card uses them, probably usable by another card that decodes them itself - verify on the board first (BACKLOG, 2026-09-24). The I/O card V1.2 (designed 2026-11-18, ordered 2026-12-02, not built yet, `docs/cards/io.md`) puts a DS12885 clock on P6/P7; both emulators model it with `Y1IO_CARD=v1.2` |
   | P8 | free on 2026-09-22; the memory card v2.0's CF since 2026-11-03 | **CF register select** (write-only latch): bits 0-2 = ATA register 0-7, bit 3 = CF reset (1 = held; 2026-09-23: the card design chose a hardware reset over the CS1 control block, `docs/cards/cf.md` section 5), bits 4-7 ignored |
   | P9 | free on 2026-09-22; the memory card v2.0's CF since 2026-11-03 | **CF data**: reading/writing it strobes -IOR/-IOW on the selected register |
   | PA | free | video card v2: 6845 address register (RS = 0); v2 removed 2026-11-18, the V4 uses PA-PF |
   | PB | free | video card v2: 6845 data register (RS = 1); v2 removed 2026-11-18 |
   | PC | free | PS/2 keyboard controller data (or on the video v2 card as a terminal card) |
   | PD | free | PS/2 keyboard status/control |
   | PE, PF | free | free (second CF select+data, sound; the RTC went to P6/P7 on the I/O card V1.2) |

   **Note 2026-11-30:** PA-PF are the video card V4's (`docs/cards/video-v4.md` section 9: the 6845 on PA / PB, the
   status and control on PC / PF, the PS/2 section on PD / PE). The video card V1.4 (designed 2026-11-30, ordered
   2026-12-02, not built yet, `hardware/cards/video/kicad/v1.4/README.md`) is the V1.3 with the V4.0's PS/2 section, keyboard only, on
   **PD / PE** with the same bits; polled, its INT-EN jumper off by default. The two cards are never in the machine
   together: both answer at $D000 and both decode PD / PE, so only one of the two is in the machine at a time
   (`docs/programming/IO-PORTS.md` section 2).

   The I/O card's IO-ADDR3 strap puts it in P0-P7 or P8-P15; it stays in the low half. Every new device follows
   the select+data pattern when it has more than one register, so the port space lasts.
4. **Memory map** — two variants, both jumper-only on the hardware (memory card block jumpers, video 7485 SV3):

   | Range | A: video stays at $D000 (no card change today) | B: video moved to $E000 |
   |---|---|---|
   | $0000-$0FFF | system page: monitor/BIOS variables, sector buffer, stack $0EFF down | same |
   | $1000-$4FFF | OS, loaded from CF into RAM (16K reserve = LBA 1-32 as on P8X) | same |
   | $5000-$CFFF | transient program area, 32K | $5000-$DFFF, 36K ($D000 jumper up = RAM) |
   | $D000-$D7FF | video (2K); $D800-$DFFF the 6845 ($D800 address, $D802 data; the odd addresses the JP1 latch) | RAM |
   | $E000-$EFFF | ROM (spare 4K: free for later, blank in the image) | video (2K used) |
   | $F000-$FFFF | ROM: monitor + CF driver + boot loader, vectors $FFC0 | same |

   Start with A (nothing to change on the cards); B is a jumper move later if the 4K of TPA is wanted. The
   software must not care which: the OS's TPA top is one constant.
5. **ROM holds only sectors, never the filesystem** (the CP/M arrangement): monitor, CF init/read/write by LBA,
   a B command that reads N sectors from LBA 1 to $1000 and JSRURs into them, three new $FFC0 vectors. The
   monitor's T-menu tests (1,062 bytes) and BASIC entry points go; the boot code is ~300 bytes. The filesystem
   primitives live in the RAM-resident OS, so an OS change never needs a ROM burn.
6. **P8XFS v2 on the card, byte for byte as on the P8X**, so `p8x/tools/p8xfs.py` and the disk images work
   unchanged; the OS jump table at $1000 keeps the shape of P8X's `$20xx` syscalls so C commands port by
   swapping `lib_abi.c` (P1/A on the P8X become R7/ACC here, the monitor's own convention).
7. **The OS kernel is written in C with y1cc**, not ported from the 5,200 lines of P8X assembly (no indexed
   addressing here). Size is the risk (C is 2-3x assembly; a kernel without the window manager is ~10K of P8X
   assembly): the compiler's size levers are on its backlog and pay off across the OS and every command.
8. **Console = two BIOS vectors** (charout/uartin today). The video card and PS/2 keyboard replace them later
   without the OS or the commands knowing.

## Status 2026-09-22 (evening)

Phases 1 and 2 (read-only) are done on both emulators: the CF model (`software/cfmodel.h`, `-c disk.img`), the ROM's
CF driver and `O` boot command (`firmware/abi/README.md`), `tools/p8xfs.py` + `tools/img2bin.py`, and `os/y1os.c`
(5.1K: dir/cd/pwd/cat/load/run, implicit /BIN programs with arguments; `os/README.md`). `tests/os/run.py` replays a
session on both emulators. Not started: write support, the file API for programs, the card itself.

## Status 2026-11-26

Phases 1-3 are done. Write support and the file API came on 2026-09-23 (v0.1), the assembly kernel `os/y1os.asm` the
same day (v0.2, `os/README.md`), and `/bin` holds the C commands, BASIC and the assembler (`os/commands/`,
`os/commands-asm/`). The CF hardware is the memory card v2.0's CF section: built 2026-11-03 with a CF-to-IDE adapter
set to master; `tests/memory/cf_test.py` ALL PASS and **Y1/OS booted on the machine from it on 2026-11-03**; since
2026-11-09 the finished card is in the machine in place of the v1.3 card (`docs/system/MACHINE.md`). Phase 4 changed:
the video card v2 was removed (2026-11-18), the next video card is the V4, and its console, keyboard and software are
on the branch `video-v4-software`.

## Phases

1. **Emulator CF model** on ports P8/P9 backed by a disk image (`-d disk.img`, like p8xemu's `-c`), ~150 lines of
   C in `software/emulator/main.c`. **ROM side**: CF driver + B command in `monitor.asm`, tests removed, vectors
   added; proven on the emulator with a P8XFS image whose LBA 1.. holds a test program. Burn = the same ROM
   burn already pending for the G fix. Hardware in parallel: the CF card in KiCad (rails and pull-ups checked
   first, this week's lesson), built, bench-tested with the bus tester before the CPU touches it.
2. **OS kernel v0 in C**: boot into a shell over P8XFS v2 read-only (dir, cd, cat, run, load), then write support
   (save, del, mkdir, pack, format), fsck last. Host-side disk images from `p8xfs.py`.
3. **Commands**: `lib_abi.c` for the YACC1 addresses, then the P8X C commands that fit y1cc (static frames: the
   recursive ones — tree, find — waited for recursion, which y1cc has since 2026-09-24, or got rewritten iteratively). BASIC
   re-assembled at a TPA address with its RAM equates moved, as `/bin/basic`.
4. **Video console + PS/2 keyboard**: video card v2 (6845 on PA/PB, 2K RAM), a keyboard controller on a free
   port, both behind the console vectors. (The v2 was removed on 2026-11-18; the V4, `docs/cards/video-v4.md`,
   with PS/2 keyboard and mouse on its own ports, takes its place. The video card V1.4, designed 2026-11-30, gives the
   V1 card the V4.0's PS/2 keyboard on PD / PE, polled by the ROM's console routines (`ROM 2026-11-30`, not burned),
   so the machine as built gets a keyboard without the V4; one of the two cards is in the machine, never both.)

## Still open

- Whether the OS load address stays $1000 if the OS grows past 16K (the map has room to move it; P8X's did twice).
- Dual CF (P8X supports two volumes); a second card at PC/PD would be the direct copy.
- Settled: the RAM loader is the monitor's `:` Intel-hex loader (in `ROM 2026-09-23`; `tests/bench` loaded compiled
  programs with it on the machine on 2026-09-23, 14/14), and the CF card boots Y1/OS since 2026-11-03.
