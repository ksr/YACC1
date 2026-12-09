# YACC1 I/O ports

The sixteen I/O ports: what is on each today, how the I/O card's select-latch scheme works, the CompactFlash ports,
what the emulators model, and what the OS plan reserves. Written 2026-09-23 from the YACC1-D tree.

Sources: `firmware/abi/README.md` (the port table), `docs/system/OS-PLAN.md` (decision 3, the port map with the
proposed uses), `firmware/monitor/monitor.asm` (the equates and every port access the ROM makes), `hardware/cards/io/README.md`,
`docs/isa/MICROCODE-REVIEW-NOTES.md` 1.5 (how the I/O card decodes), `software/assembler/yacc1.def` (port names),
`software/cfmodel.h` (the CF card model), `software/rtcmodel.h` (the clock model), `docs/cards/rtc.md`,
`docs/cards/cf.md`, `docs/system/MACHINE.md`, `software/emulator/main.c`, `software/ucemu/README.md`,
`tests/assembler/romcount/README.md`, `docs/datasheets/PC16550D.pdf` (the UART's register names).

## 1. How ports work on the bus

The port number is a 4-bit field of the microcode word (`IOADDR0..3`), driven for the duration of an `INP`/`OUTA`/
`OUTI` record; the strobes are `-IO-RD` and `-IO-WR`. The I/O card decodes `IO-ADDR0..2` with a 74LS138 (IC5) and
takes `IO-ADDR3` through the `IO-ADDR-HL` jumper, so the card answers to P0–P7 or P8–P15; it is strapped to the low
half (`OS-PLAN.md`). Of its eight selects only two are wired (P0, P1); P2–P7 reach the card's header. A port write
is latched at the trailing edge of `-IO-WR`; a read drives the bus while `-IO-RD` is low (review 1.5). The
microcode's `-IO-ADDR-LD` strobe has no consumer.

Instructions: `OUTA Pn` (port ← ACC), `OUTI Pn,byte` (port ← immediate), `INP Pn` (ACC ← port); port names
`P0`–`P9`, `PA`–`PF` (`yacc1.def`). From C: `outp(port, v)`, `inp(port)` with a constant port.

## 2. The port map

| Port | Today (hardware) | Interpreter (`software/emulator`) | ucemu | Proposed (`OS-PLAN.md`) |
|---|---|---|---|---|
| P0 | I/O card **select latch** (write): which device P1 talks to — see section 3 | stored; `$40` selects the UART path for `OUTI P1` | modelled (control latch) | unchanged |
| P1 | I/O card **data port** for the device selected in P0 | `OUTI P1`/`OUTA P1` with P0 = $40 prints; `INP P1` with P0 = 1 returns $FF once (the switches); with P0 selecting the UART (2026-09-26) RBR and LSR as ucemu models them | modelled: 16550 (stdin/stdout), switches (`-s`), LEDs (`-L`) | unchanged |
| P2 | `-IO-SEL2` on the I/O card's header, nothing wired | **the console**: `OUTA P2` prints, `INP P2` reads a key | also a console (kept as the old shortcut) | stays the emulator console; reserved to the I/O card |
| P3–P5 | `-IO-SEL3..5` on the header, nothing wired | nothing | nothing | reserved to the I/O card (a second UART, a printer port…); since nothing on the card uses them, probably usable by another card that decodes them itself - verify on the board first (BACKLOG, 2026-09-24) |
| P6 | `-IO-SEL6` on the V1.1 card's header, nothing wired; on the I/O card V1.2 (designed 2026-11-18, ordered 2026-12-02, not built yet) the DS12885 clock's **register number** (write only) | nothing; with `Y1IO_CARD=v1.2` the clock (`rtcmodel.h`; a read gives $FF) | the same | the real-time clock (`docs/cards/rtc.md`) |
| P7 | `-IO-SEL7` on the V1.1 card's header, nothing wired; on the I/O card V1.2 the DS12885's **data**: the register P6 chose | nothing; with `Y1IO_CARD=v1.2` the clock | the same | the real-time clock |
| P8 | the memory card v2.0's CF section (built, in use since 2026-11-03) | CF register select (`cfmodel.h`) | same | **CF register select** (write-only latch): bits 0–2 = ATA register 0–7, bit 3 = CF reset (1 = held; the ROM never sets it, the model ignores it), 4–7 ignored |
| P9 | the CF section's data port | CF data (`cfmodel.h`) | same | **CF data**: a read/write strobes -IOR/-IOW on the selected register |
| PA, PB | free (the V1.0 video card in the machine is in memory, $D000-$DFFF) | nothing | nothing | video card V4: OUT PA the 6845's address register, OUT PB its data; IN PB reads R14-R17 on the V4.0, nothing on the V4.1 (its 6845 is only written) |
| PC | free | nothing | nothing | video card V4: IN the status (the card ID $7x, VSYNC, DE), OUT control 1 |
| PD | free | with `Y1VID_CARD=v1.4` the V1.4's PS/2 status and command (`videomodel.h`, 2026-11-30) | the same | video card V4: IN the PS/2 status, OUT a PS/2 command; the video card V1.4 the same (its PS/2 keyboard) |
| PE | free | with `Y1VID_CARD=v1.4` the V1.4's PS/2 data | the same | video card V4: IN the PS/2 data; OUT PE free (a second card on the V4.1's J5 / J6 may take it); the video card V1.4: IN the PS/2 data |
| PF | free | nothing | nothing | video card V4: OUT control 2; IN PF free (a second card on the V4.1's J5 / J6 may take it) |

PA-PF were the video card V2.0's here until it was removed (2026-11-18, `4f9950f`, never built); they are now the
video card V4's (`docs/cards/video-v4.md` section 9). Its model in the emulators is on the branch `video-v4-software`.

PD and PE are also the video card V1.4's (designed 2026-11-30, ordered 2026-12-02, not built yet:
`hardware/cards/video/kicad/v1.4/README.md`): the V1.3 card with the V4.0's PS/2 section, keyboard only, on the same
two ports with the same bits (IN PD: bit 0 FULL, 1 SRC, 2 BUSY; OUT PD: a command; IN PE: the byte, read only after
IN PD showed FULL = 1). It is polled: the ROM's console routines read it (`ROM 2026-11-30`, not burned;
`MONITOR.md` section 11, "The V1.4 keyboard"), and its interrupt circuit is fitted with the INT-EN jumper (JP3)
off, so the card never drives -INT. PA-PC and PF stay unused on the V1.4. The V1.4 and the V4 are never in the
machine together: both answer at $D000 and both decode PD / PE, so only one of the two is in the machine at a time. The ROM reads PD only on a
card whose $D801 latch reads bits 2 and 3 = 0 (a V1.4); with a V1.0-V1.3 card with JP1 5-6 open (bit 3 = 1),
or no card, it never reads PD or PE. A V1.3 with a jumper on JP1 5-6 reads bits 3..2 = 00 as a V1.4 does, and the ROM
then reads PD; nothing drives it, and the guard in `kbst` (a key only when IN PD AND $F9 is 1: bits 7..3 = 0 and FULL)
does not take the floating $FF for a key.

`yacc1.def` had `P8=9` until 2026-09-22 (no firmware used P8 before the CF driver); it is `P8=8` now
(`tools/patched_files.txt`).

## 3. The I/O card: P0 selects, P1 transfers (`monitor.asm` equates)

The byte written to P0 chooses the device and, for the UART, its register:

| P0 value | Name | Device behind P1 |
|---|---|---|
| `$01` | `SWITCHLED` | the switch/LED board: `INP P1` = the eight switches; `OUTA P1` = the eight LEDs (`switchin`, `ledout`) |
| `$02` | `LCDENABLE` | the LCD (`$04` `LCDREGISTER` selects its register); only in commented-out code |
| `$40` + n | `UARTCS` + `UARTAn` | the 16550 UART, register n where `UARTA0..A7` = `$00, $08, $10, $18, $20, $28, $30, $38` |
| `$80` | `TIL311` | the TIL311 hex displays (`TIL311out`) |

The UART registers by their offset (16550 names, `docs/datasheets/PC16550D.pdf`; the monitor uses exactly these):

| P0 | Register | Used for |
|---|---|---|
| `$40` (UARTA0) | RBR / THR (DLL with DLAB) | `INP P1` receives, `OUTA P1` transmits; at boot DLL ← 3 |
| `$48` (UARTA1) | IER (DLM with DLAB) | at boot DLM ← 0 |
| `$50` (UARTA2) | IIR / FCR | the ROM never writes FCR (no FIFO: one character of buffering); `/bin/kermit` writes `$07` (FIFOs on, cleared) for a transfer and `$00` after (2026-09-26, `os/kermit_io.asm`) |
| `$58` (UARTA3) | LCR | at boot `$80` (set DLAB) then `$03` (8N1) |
| `$68` (UARTA5) | LSR | bit 0 data ready (`uartin`, `const`), bit 5 transmit holding register empty (`kermit_io`'s `ktx`), bit 6 transmitter empty (`uartout` waits for `$40`) |

Baud: divisor 3 = **38400** (`monitor.asm`: `OUTI P1,3 ;38400`; the commented `12 ;9600` implies a 1.8432 MHz UART
clock: 1.8432 MHz / 16 / 12 = 9600). **To verify:** the UART crystal value against the I/O card schematic
(`hardware/cards/io/eagle/v1.1`).

The console idioms (`monitor.asm`):

```
uartout:   OUTI P0,(UARTCS!UARTA5) / INP P1 / ANDI 40h / BRZ uartout   ; wait THRE
           OUTI P0,UARTCS / OUTA P1                                     ; send ACC
uartin:    OUTI P0,(UARTCS!UARTA5) / INP P1 / ANDI 01h / BRZ uartin     ; wait data ready
           OUTI P0,UARTCS / INP P1                                      ; receive (then CR -> LF, LEDs, echo)
ledout:    OUTI P0,SWITCHLED / OUTA P1
```

Under the `BRDEV` switch the same routines use P2 on the interpreter ([MONITOR.md](MONITOR.md) section 4).
`uartinne` (vector `$FFFC`, 2026-09-23) is `uartin` without the echo and the LED write, for the OS's `CONIN`.

The input-switch line tested by `BRINH`/`BRINL` is not a port: it is the ALU condition mux's `IN` input, fed from the
I/O card (`tests/assembler/romcount/README.md`: "the I/O card's input-switch line"). The ON/OFF LED (`ON`/`OFF`) is a
latch on the sequencer, not a port either.

## 4. The CompactFlash ports P8/P9 (`monitor.asm` driver, `cfmodel.h`)

- `OUTI P8,n` selects ATA task-file register n: 0 data, 1 error (read) / feature (write), 2 sector count, 3 LBA0,
  4 LBA1, 5 LBA2, 6 drive/head (`$E0` = LBA mode, drive 0), 7 status (read) / command (write).
- `INP P9` / `OUTA P9` / `OUTI P9,v` transfer one byte with the selected register. A 512-byte sector is one select
  of register 0 and 512 transfers (`cfread`: `INP P9 / STAVR R7 / INCR R7`).
- Commands used: `$EF` SET FEATURES (feature 1 = 8-bit transfers, at init), `$20` READ SECTORS, `$30` WRITE SECTORS;
  the model also answers `$EC` IDENTIFY. Status bits: 7 BSY, 6 DRDY, 3 DRQ, 0 ERR.
- The model (`software/cfmodel.h`): BSY never asserted; DRQ up while a buffer streams; ERR on an unknown command;
  with no image attached every read returns $FF so a bounded poll times out; a missing image file is created
  zero-filled (256 sectors). Attach with `-c disk.img` on either emulator.
- Bit 3 of the select byte holds the CF in reset while 1 (the hardware's addition; the ROM never sets it and the model
  ignores it).
- The hardware is the memory card v2.0's CF section, I/O-mapped: the CF card v1.0's circuit
  ([`docs/cards/cf.md`](../cards/cf.md)), moved onto the memory card 2026-09-24: a 74LS138 decoding P8/P9 (enabled by
  IO-ADDR3 high), 74LS32 strobe gating from -IO-RD/-IO-WR, a 74LS175 select latch, a 74LS08 (buffer enable, CF reset,
  ACT LED), a 74LS245 data buffer, status pull-ups and a 40-pin IDE header for a CF-to-IDE adapter (set to master).
  Built and bench-tested with the bus tester (`tests/memory/cf_test.py` ALL PASS); Y1/OS boots from it on the
  machine since 2026-11-03, and the whole v2.0 card is in the machine since 2026-11-09 (`docs/system/MACHINE.md`).

## 5. Design rules from the plan

Every new device with more than one register follows the select+data pattern (one port pair), so the sixteen
ports last; the I/O card keeps the low eight. The console stays two BIOS vectors (CHAROUT/UARTIN + CONST) so the
video card and a PS/2 keyboard can replace the UART without the OS or the programs knowing.

---
*Public copy: `software/assembler/` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
