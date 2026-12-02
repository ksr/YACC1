---
hide:
  - toc
---

# YACC1 — Yet Another Custom CPU

![YACC1 on the bench: the sequencer memory card and the I/O card in front of the stack on the bus, LEDs, hex displays and LCD lit](media/system1-cropped.jpg)

*YACC1 on the bench (cropped from the photo of the whole bench, whose Mac screen showed a login name; that photo is
kept out of the repository since 2026-11-27).*

**YACC1 is a computer built from scratch out of 74-series TTL logic chips** — no microprocessor, no FPGA, not even a
74181 ALU chip. Its CPU is spread over cards plugged into a backplane, and every instruction is carried out by
**microcode**: a table of 64-bit control words, one per clock step, that switches the cards' signals on and off.
Around the hardware sits a complete software stack: a monitor in ROM, BASIC, a disk operating system, and a C compiler
written for it.

I'm Ken Rother, and I designed and built YACC1. Claude, Anthropic's AI, has been directly involved in its design,
coding and documentation.

[:material-play-circle: Watch it run](https://youtu.be/6pjIE4_MxIA){ .md-button .md-button--primary }
[:material-github: Source on GitHub](https://github.com/ksr/YACC1){ .md-button }

## At a glance

| | |
|---|---|
| **Data path** | 8-bit, accumulator-based ALU with carry, shifts and a compare unit |
| **Registers** | eight 16-bit registers, R0–R7 (R0 is the program counter, R1 the stack pointer) |
| **Address space** | 64K: 52K of RAM, the 8K ROM, and 2K of video memory at $D000 |
| **Instructions** | around 80, all microcoded: 256 opcodes × up to 64 steps × a 64-bit control word |
| **Construction** | TTL chips on cards plugged into an 8-slot, 96-pin backplane |
| **Clock** | 1 MHz (it has been seen running at 6 MHz) |
| **Console** | serial at 38400 baud, to a Mac over USB |

## What it runs

- **The monitor ROM** — examine and change memory and registers, load programs from a Mac, run them; BIOS entry points
  for programs. ([Monitor guide](docs/programming/MONITOR.md))
- **BASIC** — a Tiny BASIC I wrote for YACC1, in the same ROM.
- **Compiled C** — programs built by **y1cc**, a C compiler for YACC1, run on the machine and pass the same tests as on
  the emulator. ([C compiler](docs/programming/C-COMPILER.md))
- **Y1/OS** — a disk operating system with a shell, pipes and dozens of commands, among them an editor, an assembler
  and a C compiler that run on YACC1 itself. It runs on the emulators, and on the machine it boots from the
  CompactFlash disk on the memory card v2.0. ([Y1/OS](docs/programming/OS.md))
- **Two emulators** on the Mac: one runs YACC1 programs instruction by instruction; the other runs the real microcode
  step by step through models of every card. ([Emulators](docs/programming/EMULATORS.md))

## The cards

<div class="grid cards" markdown>

-   ![Sequencer logic and memory cards](media/sequencer-top.jpg)

    **Sequencer** — two cards, the logic card with the memory card riding on top: it fetches each instruction and
    steps through its microcode.

-   ![Sequencer logic card V2.1](media/sequencer-logic-v2.1-top.jpg)

    **[Sequencer logic](docs/cards/sequencer-logic.md)** — latches the opcode, counts the microcode steps and sends
    the control word to the bus; the run, reset and single-step switches.

-   ![Sequencer memory card V2.1](media/sequencer-memory-v2.1-top.jpg)

    **[Sequencer memory](docs/cards/sequencer-memory.md)** — the microcode: eight RAMs, filled at power-up from two
    EEPROMs.

-   ![ALU card](media/alu-v3.2-top.jpg)

    **[ALU](docs/cards/alu.md)** — the 8-bit arithmetic and logic unit, the accumulator, carry and the branch
    conditions.

-   ![Index register card](media/index-register-v1.1-top.jpg)

    **[Index registers](docs/cards/register.md)** — two cards of four 16-bit counting registers each.

-   ![Memory card](media/memory-v1.2-top.jpg)

    **[Memory](docs/cards/memory.md)** — RAM, the ROM and the boot logic (V1.2 shown; V1.3 was in the machine
    until 2026-11-09, when V2.0 replaced it).

-   ![Memory card v2.0, KiCad render](docs/cards/images/memory-v2.0-render-top.png)

    **[Memory v2.0](docs/cards/memory-v2.md)** — the memory card in the machine since 2026-11-09, with the CompactFlash
    disk interface on board: Y1/OS boots from it (KiCad render, populated).

-   ![I/O card](media/io-v1.1-top.jpg)

    **[I/O](docs/cards/io.md)** — the serial console, switches, LEDs, hex displays and an LCD (V1.1, in the machine).

-   ![I/O card V1.2, KiCad render](docs/cards/images/io-v1.2-render-top.png)

    **[I/O V1.2](hardware/cards/io/kicad/v1.2/notes.md)** — the next I/O card: V1.1's circuit with a data buffer and a
    battery-backed real-time clock (KiCad render; ordered 2026-12-02, not built yet).

-   ![Video card V1.0, photo](media/video-v1.0-top.jpg)

    **[Video](docs/cards/video.md)** — an MC6845 alphanumeric display: the V1.0 works, with the console mirrored on the
    screen (photo of the V1.0 as built).

-   ![Video card V4.0, KiCad render](docs/cards/images/video-v4.0-render-top.png)

    **[Video V4](docs/cards/video-v4.md)** — the next video card: VGA, 80 x 25 characters, 640 x 400 graphics and two
    PS/2 ports (KiCad render; held, not ordered yet). Ordered 2026-12-02 in its place: the V1.4, the V1 card with
    the same PS/2 keyboard, for the TV-rate monitor (not built yet).

-   ![Bus tester](media/test-board-v1.1-top.jpg)

    **[Bus tester](docs/cards/bus-tester.md)** — drives or reads every bus line from a serial console, to test each
    card without a CPU.

-   ![Mem Switch card](media/mem-switch-v1.1-top.jpg)

    **[16-byte switch ROM](docs/cards/mem-switch.md)** — sixteen bytes of "ROM" set on DIP switches, built on principle
    to prove that a machine could be built with a minimum of complex chips.

-   ![Mem Register card](media/mem-register-v1.0-top.jpg)

    **[16-byte RAM](docs/cards/mem-register.md)** — sixteen bytes of RAM made of latches, built on principle with the
    switch ROM to prove the same thing.

-   ![Backplane V2.0, KiCad render](docs/cards/images/backplane-v2.0-render-top.png)

    **[Backplane](docs/cards/backplane.md)** — eight slots around an octagonal board (KiCad render of V2.0, the one in
    the machine, without its connectors).

-   ![CompactFlash card v1.0, KiCad render](docs/cards/images/cf-v1.0-render-top.png)

    **[CompactFlash](docs/cards/cf.md)** — the disk interface as a card of its own (KiCad render; not built: the
    circuit went onto the memory card v2.0).

</div>

## Where to start

| If you want to... | Read |
|---|---|
| understand how it works | [Architecture](docs/system/ARCHITECTURE.md), then [Microcode](docs/system/MICROCODE.md) |
| see what one instruction does, clock by clock | the [timing diagrams](docs/isa/README.md) |
| program it | the [instruction set](docs/programming/ISA-REFERENCE.md), the [memory map](docs/programming/MEMORY-MAP.md) and the [monitor](docs/programming/MONITOR.md) |
| look at the hardware | the [cards](docs/cards/README.md) and the [boards that were made](hardware/FABRICATED.md) |
| know what is in the machine right now | [What is in it today](docs/system/MACHINE.md) |
| see what is being worked on | [Status and backlog](BACKLOG.md) |

## Status (November 2026)

- **Working on the machine:** the monitor, BASIC, and compiled C programs — all 15 bench tests pass (2026-11-09).
  The memory card v2.0 is in the machine, and Y1/OS boots from its CompactFlash disk. The video card works, with the
  console mirrored on the screen.
- **Ready, waiting to be loaded into the machine:** new microcode (the hold-step pass) and a ROM that reads the video
  card's screen size and takes the V1.4's PS/2 keyboard (`ROM 2026-11-30`).
- **Next:** finding out how fast the machine can be clocked.
