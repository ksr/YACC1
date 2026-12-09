# docs/system

- `MACHINE.md` — **what is physically in the machine and what is loaded into it** (kept up to date; begun 2026-09-20), with the items still to confirm.
- `ARCHITECTURE.md` — the machine as a whole: the cards, the datapath, the register file, the instruction cycle, the
  memory map, reset and the FORCE-ROM boot remap, interrupts, I/O and the port map, the console, the clock (2026-09-23).
- `BUS.md` — every line of the 96-pin bus: pin, driver, listeners, level, and the timing rules.
- `MICROCODE.md` — the control store: the image's files and format, the 64 control bits, how the generator writes the
  records, how to add an instruction, and how the image gets into the sequencer card.
- `OS-PLAN.md` — the plan for Y1/OS, the CF interface and the port and memory maps (decisions of 2026-09-22), with its
  status.
- `SPEED.md` — where the machine's time goes, in clocks (first measured 2026-11-05).

- `connector/` — the bus pinout/signal spec, all four versions, V3.2 canonical; which card used which (README there).
- `YACC1-2020 Opcodes - Sheet1-3.pdf` — the opcode table (2023-11-03 export); machine-readable = `software/opcodes.h`,
  assembler syntax = `software/assembler/yacc1.def`.
- `waveforms/` — `REG-LD` / `REG-RD` index-register load/read timing diagrams (2020-08, WaveDrom: `.json` source + `.svg`).
- Elsewhere: the programmer's memory map and port map are `docs/programming/MEMORY-MAP.md` and `IO-PORTS.md`; the
  BIOS ABI is `firmware/abi/README.md`.

---
*Public copy: `software/assembler/` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
