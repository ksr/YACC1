# Memory card v1 (v1.3) — theory of operation

64K of address space on one card: two 62256 SRAMs, one 28C64 EEPROM, the 4K-block map jumpers, the FORCE-ROM boot
remap, and the two 16-bit TMP registers that the microcode uses as scratch words. This page describes v1.3, the card
in the machine until 2026-11-09; v2.0, the card that replaced it, the same card plus the CompactFlash interface, is on [its own page](memory-v2.md).

The same card explained with pictures, for a first reading: [Memory card: how it works](memory-how-it-works.md).

Written 2026-09-23 from the YACC1-D tree; **revised 2026-09-24 for the built card** (below).

Sources: `hardware/cards/memory/eagle/v1.3/Memory V1.3.sch` and `.brd` (**the built card**:
the Fusion 360 export of the design JLCPCB fabricated on 2025-06-27, proven against the order's gerbers by
`tools/verify_fab_vs_brd.py`; parts and nets parsed from the Eagle XML; KiCad conversion with netlist proof 116/116 in
`hardware/cards/memory/kicad/v1.3/`), `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/Notes.md` (the notes
kept with the earlier save), `hardware/cards/memory/README.md`,
`hardware/cards/memory/eagle/deprecated/v1.1/Notes.md`, `.../v1.2/Notes.md`, `.../v1.2/Build Notes.md`,
`hardware/cards/memory/reviews/v1.3-datapath-2026-09-21.md` (findings M1–M8), `hardware/reviews/datapath-2026-09-21.md` (S1, S3), `hardware/cards/sequencer-logic/reviews/v2.1-control-io-2026-09-21.md`
(1.3), `hardware/bus/backplane/reviews/v2.0-control-io-2026-09-21.md` (5.1), `docs/isa/MICROCODE-REVIEW-NOTES.md` (1.3, 1.6, H-1/H-2 status), `firmware/microcode/yaccsignaldata2.h`,
`firmware/microcode/ucode-generator2/main.c` (the -VMA "hack"), `software/ucemu/y1ucemu.c` (the memory model),
`firmware/monitor/monitor.asm` (the reset entry), `docs/system/MACHINE.md`, `hardware/FABRICATED.md`,
`tests/memory/*.py` and their logs, `BACKLOG.md`.

> **2026-09-24: the first version of this document described an earlier save.** It was written from
> what was then `hardware/cards/memory/eagle/v1.3/` (now `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/`),
> which turned out to be an earlier save of the design (notes 2025-03-06), not the card that was fabricated. The
> built card differs in one circuit detail and in the board: **IC15 (74ALS11)** makes the 74LS245's enable the AND of
> the card's three chip selects instead of `-VMA` (section 3.5), and the TMP registers IC26-IC29 with RN5/RN6 are
> placed and routed on the board (in the earlier save they sat off the board, unrouted).
> Everything else below (the decode, FORCE-ROM, the strobes, the TMP wiring) is the same in both files.

## 1. Purpose and place in the machine

The memory card is the only card that answers a memory cycle. The sequencer puts an address on ADDR0-15 through the
index-register cards (the register selected by ADDR-REG-ID0..3 drives the address bus while -VMA is low), and this
card turns the address into one of three chip selects: low RAM (IC1, $0000-$7FFF, always), high RAM (IC2, any 4K
block of $8000-$FFFF jumpered "up") or the EEPROM (IC13, any 4K block jumpered "down"). Data moves between the 8-bit
memory chips and the low byte of the 16-bit data bus through a single 74LS245 (IC5).

Two things make the card more than "RAM plus ROM":

- **The FORCE-ROM boot remap.** The CPU starts fetching at $0000 after reset, but the monitor lives at $F000. A 74LS74
  flip-flop (IC12) is preset by -RESET and, while set, forces the top four address bits seen by the chips to 1111, so
  every address reads the $F000 block of the EEPROM. The first bus cycle whose ADDR15 is high clears the flip-flop and
  the real map appears. The monitor's first instruction is a `BR` to $F003, which is exactly that cycle
  (`firmware/monitor/monitor.asm` lines 58-61).
- **TMP0 and TMP1.** Two 16-bit registers built from four 74LS374 (IC26-IC29) sit on DATA0-15. They are the
  microcode's scratch words (the second operand of the ALU instructions, the return address during JSR, the swap
  space of PUSHR). They have nothing to do with memory decoding; they are on this card because it had the board space
  (`Notes.md`: "Should tmp registers be moved to ALU - I do not see why").

```
                 ADDR0..15 (A3..A18)                      DATA0..15 (A19..A30, B3..B6)
                       |                                            |
          +------------v------------+                  +------------v-------------+
          | IC8, IC9  74LS244 x2    |                  |  IC26/IC27  TMP0 (374x2) |<- -TMP-REG-LD0 / -RD0
          | ADDR -> BADDR0..15      |                  |  IC28/IC29  TMP1 (374x2) |<- -TMP-REG-LD1 / -RD1
          +--+---------+------------+                  +--------------------------+
             |         | BADDR12..15 (raw)                          | DATA0..7
             |   +-----v------+   FORCE-ROM   +--------+            |
             |   | IC11 74157 |<--------------| IC12   |<- -RESET   |
             |   | mux, B=1111|               | 74LS74 |<- ADDR15.VMA.BUS-EN (IC10, IC3)
             |   +-----+------+               +--------+            |
             |         | BADDR12..15 (mapped)                       |
             |   +-----v------+  Y0..Y7  +-------------+     +------v------+
             |   | IC7 74LS138|--------->| U$1 3x8 hdr |     | IC5 74LS245 | DIR = -MEM-RD
             |   | G1=BADDR15 |          | jumpers     |     | G = IC15 AND|  of the 3 -CS
             |   | G2A=-VMA   |          +--+-------+--+     +------+------+
             |   | G2B=JP1    |    ROM row  |       | RAM row        | BDATA0..7
             |   +------------+   +--------v-+   +--v-------+        |
             |                    | IC18 7430|   | IC4 7430 |        |
             |                    +----+-----+   +----+-----+        |
             |          -ROM-CS (IC6/F) |    -HI-RAM (IC6/E)|        |
      BADDR0..14 -----+-----------------+---------+---------+        |
                      |                 |         |                  |
              +-------v------+  +-------v------+  +--------v-----+   |
              | IC1 62256    |  | IC13 28C64   |  | IC2 62256    |<--+
              | low RAM      |  | EEPROM 8K    |  | high RAM     |
              | -CS=-LO-RAM  |  | -CE=-ROM-CS  |  | -CS=-HI-RAM  |
              +--------------+  +--------------+  +--------------+
                    -OE (all three) = -MEM-RD via IC6/C+IC6/A;  -WE (all three) = -MEM-WR via IC6/D+IC6/B
```

## 2. Bus signals used

Names as in `firmware/microcode/yaccsignaldata2.h` (the sequencer's control-word table) and
`hardware/bus/bus-template/eagle/v3.2/Bus Template V3.2.sch`; pins from the card's own schematic. Direction is from
the card's point of view.

| Signal | Bus pin | Dir | What it does on this card |
|---|---|---|---|
| ADDR0..15 | A3..A18 | in | buffered by IC8/IC9 (74LS244) to BADDR0..15; ADDR15 is also taken raw into IC10 for the FORCE-ROM clock |
| DATA0..7 | A19..A26 | bidir | memory data through IC5 (74LS245); also the low byte of TMP0/TMP1 |
| DATA8..15 | A27..A30, B3..B6 | bidir | high byte of TMP0/TMP1 only; the memory chips never see it |
| -MEM-RD | B23 | in | direction of IC5 (low = memory drives the bus) and, through IC6/C then IC6/A, the -OE of IC1, IC2 and IC13 |
| -MEM-WR | B24 | in | through IC6/D then IC6/B, the -WE of IC1, IC2 and IC13 (see M2 in section 4) |
| -VMA | C12 | in | "valid memory address": IC7 G2A (high-32K decode), one input of the -LO-RAM NAND, one term of the FORCE-ROM clock; the clock for TMP loads is not gated by it. It reaches IC5's enable only through the chip selects (IC15, section 3.5); in the earlier save IC5 G was -VMA itself |
| -BUS-EN | C28 | in | one term of the FORCE-ROM clock (IC3/A ORed with -VMA); optionally IC7 G2B through JP1 |
| -RESET | C30 | in | presets IC12/A: FORCE-ROM = 1 |
| -TMP-REG-LD0 / -LD1 | B28 / B30 | in | inverted by IC14/A and IC14/F into the CLK of the TMP0 / TMP1 374s: the register latches at the **leading** edge of the strobe |
| -TMP-REG-RD0 / -RD1 | B27 / B29 | in | output enable of the TMP0 / TMP1 374s: the register drives all 16 data lines |
| VCC / GND | A2,B2,C2,A31,B31,C31 / A1,B1,C1,A32,B32,C32 | power | 24 x 100 nF-class decoupling C1-C24; PWR LED through R2 330 Ω. The board is 4 layers: inner layer 2 is a GND plane, inner layer 15 a VCC plane, signals on top and bottom (6 mil tracks) |

Every other bus signal reaches the connector symbol only (the template's full set is on X1) and has no other node on
the card. In particular -IO-RD/-IO-WR, the register strobes and the ALU lines are not used here.

How the sequencer drives these: `software/ucemu/y1ucemu.c` is the executable statement of the bus model. It reads
memory while -MEM-RD and -VMA are both asserted (`compute()`, "MEM" driver), writes at the trailing edge of a step
that has -MEM-WR and -VMA (`mem[cur.addr] = ...`), ignores writes at or above $E000 ("the EEPROM: ignore writes"),
applies FORCE-ROM as `addr | 0xF000` and clears it when `vma && (a & 0x8000)`, and latches TMP0/TMP1 from the
**previous** step's bus value when -TMP-REG-LDn appears (leading-edge latch, section 1.6 of
`docs/isa/MICROCODE-REVIEW-NOTES.md`).

## 3. Schematic walkthrough, IC by IC

Part values are from `Memory V1.3.brd` (the schematic's value fields are mostly empty); the two 62256 and the 28C64
carry no value in either file, only the deviceset (`62256P`, `28C64C`).

### 3.1 Address path: IC8, IC9 (74LS244), IC11 (74LS157), IC12 (74LS74)

IC8 and IC9 are plain buffers with both enables grounded (`IC8.G`, `IC8/B.G`, `IC9.G`, `IC9/B.G` on GND): BADDR0..11
follow ADDR0..11 with one gate delay, always. The card therefore always loads the address bus with one LS input per
line and nothing more.

BADDR12..15 are different. ADDR12..15 go through IC9's second half (`IC9/B`) to nets N$15..N$18, which are the **A**
inputs of the quad mux IC11; the **B** inputs are tied to VCC. IC11's select pin (`!A/B`) is the net FORCE-ROM
(IC12/A Q) and its enable `G` is grounded. So:

- FORCE-ROM = 0: BADDR12..15 = ADDR12..15 (normal).
- FORCE-ROM = 1: BADDR12..15 = 1111, whatever the address bus says. Every address falls into the $F000 block.

IC12/A is the boot flip-flop: PRE = -RESET, CLR = VCC, D = GND, Q = FORCE-ROM. Reset sets it; the first rising edge on
its CLK (N$19) clocks a 0 in, and it stays 0 until the next reset. IC12/B is unused (CLK, CLR, D, PRE all on GND).

N$19 is built by IC10 and IC3: IC3/A (74LS32) ORs -VMA with -BUS-EN (N$25, low only when both are asserted); IC10/D is
wired as an inverter (N$22 = VMA AND BUS-EN); IC10/B NANDs that with the **raw** ADDR15 (not BADDR15: `Notes.md` "ROM
address map triggered by HIGH on ADDR15 not BADDR15" — with the mapped BADDR15 the mux would feed the flip-flop its
own forced 1 and the remap could never release); IC10/C inverts again, so N$19 = ADDR15 AND VMA AND BUS-EN. In words:
FORCE-ROM is released by the first bus cycle that is valid, enabled, and addresses the upper 32K.

### 3.2 Block decode: IC7 (74LS138), U$1 (3x8 jumper block), IC4 and IC18 (74ALS30), IC6 (74LS04)

IC7 decodes BADDR12..14 (A, B, C) into eight active-low block selects Y0..Y7 = $8000, $9000, ... $F000. Its three
enables make the decode conditional: G1 = BADDR15 (upper half only), G2A = -VMA (valid cycles only — added in v1.2,
`Notes.md`), G2B = N$24 = pin 2 of JP1 (see section 5).

The eight outputs go to the middle row of the 3x8 header U$1 (pins 9..16 = Y0..Y7). The other two rows are the two
functions a block can have:

- pins 1..8 ("ROM row"): pulled up by RN7 (SIL9, common pin 1 to VCC) and fed into the eight inputs of IC18 (74ALS30
  8-input NAND). Pin 8 is I0, pin 1 is I7. A jumper from a block's centre pin to its ROM-row pin pulls that NAND input
  low when the block is selected; the NAND output N$1 goes high; IC6/F inverts it to -ROM-CS = IC13 -CE.
- pins 17..24 ("RAM row"): pulled up by RN8, into IC4 (74ALS30); N$14 through IC6/E gives -HI-RAM = IC2 -CS.

An unjumpered block leaves both NAND inputs high: nothing is selected, and a read returns whatever the bus was left
at ("looks like RAM that echoes the last write", `docs/system/MACHINE.md`). This is the mechanism behind
`tests/memory/memory_status.py`'s block classification (RAM / ROM / VIDEO / undecoded) and the reason the video card
can sit at $D000 without a change on this card.

Only BADDR0..12 reach the EEPROM (A0..A12, 8K), so with $E and $F both jumpered "down" both halves of the 28C64 are
reachable: $E000-$EFFF = EEPROM offset $0000 (BASIC), $F000-$FFFF = offset $1000 (monitor). `tools/img2bin.py`'s
`--base 0xE000` in the ROM test READMEs is this offset.

### 3.3 Low RAM select: IC10/A, IC14/B, IC14/E

Low RAM has no jumper. IC14/B inverts BADDR15 (N$13), IC14/E inverts -VMA (N$12) and IC10/A NANDs them: -LO-RAM = IC1
-CS is low whenever BADDR15 = 0 and -VMA is asserted (`Notes.md` v1.2: "Combine -VMA and LOW BADDR15 to generate -CS
for LOW RAM so LOW RAM cannot be selected with -VMA not asserted"; "7400 added back in to generate LOW RAM -CS").
Because it is BADDR15 and not ADDR15, low RAM is *not* selected during FORCE-ROM (BADDR15 is forced high), which is
what lets the ROM answer at $0000 after reset.

### 3.4 Read/write strobes: IC6 (74LS04)

IC6/C inverts -MEM-RD to MEM-RD, IC6/A inverts it back onto N$3, the -OE of IC1, IC2 and IC13. IC6/D and IC6/B do the
same for -MEM-WR onto N$4, the -WE of all three. The double inversion is a buffer, not logic: each chip's -OE and -WE
are the bus strobes re-driven by one LS gate. There is no address, -VMA or FORCE-ROM term in the write enable; the
chip *select* carries all the qualification. For the two RAMs that is fine (a 62256 write needs -CS and -WE both
low). For the EEPROM it is the M2 finding (section 4).

### 3.5 Data path: IC5 (74LS245), IC15 (74ALS11), RN5/RN6

IC5's A side is DATA0..7, its B side BDATA0..7 (the three memory chips' I/O pins). DIR = -MEM-RD; G (pin 19) = N$21,
the output (pin 12) of **IC15 gate A, a 3-input AND of -LO-RAM (pin 1), -HI-RAM (pin 2) and -ROM-CS (pin 13)**. All
three selects are active low, so N$21 is low, and the 245 on, exactly while one of the card's own chips is selected;
IC15's gates B and C have their inputs on GND. With the 74LS245 convention DIR high = A to B, the card receives the bus
(bus to memory) when a chip is selected and -MEM-RD is high, and drives the bus (memory to bus) while -MEM-RD is low.

Why IC15 is there: v1.3 added the IC7 jumper block so that any 4K block of the upper half can be left undecoded for a
memory-mapped device, and the video card uses that at $D000. With the earlier enable (`Notes.md` v1.2: "-VMA to
enable 74245 bus data buffer pin 19", which the earlier save of v1.3 still has) the 245 would turn on for every valid
cycle, including reads of the undecoded $D000 block, and drive the floating BDATA lines onto DATA0..7 against the
video card. With IC15 an undecoded block leaves the 245 off. (The design files carry no note of the change; this is
the evident reason, not a recorded one.) Cost: the enable now follows the decode (IC7 -> IC4/IC18 -> IC6 -> IC15, or
IC10/A -> IC15 for low RAM) instead of arriving with -VMA, one ALS gate (~10 ns) after the chip select; the chips'
own access time (62256 / 28C64, 150-250 ns) still dominates the read path. The datapath review notes the ~20-30 ns
BDATA overlap at the end of a read (the 245 turns around before the RAM's -OE releases) as normal for LS parts.

RN5 and RN6 (RN-9, common pin 1 on **GND**) hang on DATA0..7 and DATA8..15: they are pull-downs on the whole data
bus. Their value is empty in both `.sch` and `.brd` (M8). **To verify:** measure the resistance from bus pin A19
(DATA0) to GND with the card out of the bus; if it is below ~4.7 kΩ every LS driver on the bus is over its IOH budget,
and MACHINE.md's "undecoded block echoes the last value" observation suggests they are high-value or not fitted.

### 3.6 TMP registers: IC26-IC29 (74LS374), IC14/A and IC14/F

TMP0 = IC26 (DATA0..7) + IC27 (DATA8..15); TMP1 = IC28 + IC29. Each 374's D and Q pins are on the same bus line
(`DATA0: IC26.1D IC26.1Q ...`), the classic bus-register wiring. Output enable (`OC`) = -TMP-REG-RD0 / -TMP-REG-RD1
straight from the bus, so a TMP read drives all sixteen lines. The clock is -TMP-REG-LDn through an inverter
(IC14/A gives N$33 for TMP0, IC14/F gives N$47 for TMP1): a 374 clocks on the rising edge of CLK, which is the
**falling** edge of the bus strobe. The register captures what is on the bus about 10 ns after -TMP-REG-LDn goes
low (M3) — the source must already be on the bus when the strobe starts, which the microcode arranges by asserting
the source one step before the load (`memory.c:24-28`, `accumulator.c:343-349`, `branch.c:624-631` per the review).

IC14/B and IC14/E are the inverters of section 3.3; IC14/C and IC14/D are unused and their inputs (pins 5 and 9)
have no net in the PCB (M6).

On the built board the four 374s stand in a column at the right-hand end (IC26 at the top down to IC29, x = 154.9 mm)
with their decoupling caps C14-C17 beside them; IC15 is below them. RN5/RN6 are along the bottom edge. (In the
earlier save `eagle/deprecated/v1.3-do-not-use` these six parts sat outside the board outline with their connections unrouted; the 2025
order's gerbers, part list and pick-and-place all have them on the board.)

### 3.7 Gate-count check (what the review calls "checked, no issue")

- 62256 -OE = -MEM-RD (two inverters), -WE = -MEM-WR (two inverters): never both low from a sane control word.
- Write ordering: the generator asserts the address, -VMA and the source one step before -MEM-WR and holds the source
  one step after (`main.c:236-249`), so the decode (IC8/9, IC11, IC7, IC4/IC18, IC6) has a full step to settle
  before -WE falls.
- FORCE-ROM uses raw ADDR15, so the IC11 feedback cannot hold it set.
- Reset polarity: IC12/A PRE is active low and the bus -RESET is active low.

The Logisim file `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/ROM ZSelect.circ` is a simulation of this select logic (a 7400-
series library model); it is the designer's check of the jumper/NAND arrangement, not a source of any other fact.

## 4. Timing and the design-review findings

Timing facts come from `docs/isa/MICROCODE-REVIEW-NOTES.md` section 1: one microcode step is two clock periods; a
memory read must deliver its byte within the step that asserts -MEM-RD when the consumer is a leading-edge latch (the
instruction register at step 2, the operand register, TMP, the accumulator); a write is trailing-edge (the 62256
takes data at the rising edge of -WE) with the address stable through the strobe step. The review lists the
"one-step memory windows before leading-edge latches" (LDTI, LDIVR, LDT, BRANCH-LD, INT-LD) as the first thing to
fail at a faster clock; the memory card's part of that path is IC8/IC9 (244), IC7/IC4/IC18/IC6 (decode, ~4 gates),
the RAM access time, and IC5 (245). No measured figure for the maximum clock is in the tree.
**To verify:** the frequency at which `BR` mis-targets or `INP` reads $FF with a function-generator clock (the
review's bench item 6).

Findings that concern this card, with their status on 2026-09-23:

| ID | Severity | Finding | Status 2026-09-23 |
|---|---|---|---|
| M1 (`hardware/cards/memory/reviews/v1.3-datapath-2026-09-21.md`) | HIGH, fixed in the machine (v2.0's R15, 2026-11-09) | FORCE-ROM's clock is ADDR15·VMA·BUS-EN (three gates, ~35 ns after -VMA falls) while the register card needs ~75 ns to drive the address after -VMA; between cycles the address bus floats high, so the first -VMA after reset would clear FORCE-ROM regardless of the address. Masked since 2020 by the generator asserting -VMA in **every** step (`main.c:102,115` "Hack prevent ROM mapping from triggering"), which keeps the address bus driven at all times — and thereby removes the -VMA qualification from every chip select on this card (IC7 G2A and -LO-RAM are permanently active; on the built card IC5's enable follows the chip selects through IC15, in the earlier save it was -VMA itself). | **Fix designed 2026-09-30: a 470 Ω pull-down on ADDR15** (section 4.1): on v2.0 in the design (R15), on the built v1.3 as a two-pin bodge (never fitted: the card left the machine 2026-11-09). **Fixed in the machine 2026-11-09**: v2.0 with R15 fitted; with the address bus floating, 20 `-VMA` pulses leave FORCE-ROM set (`docs/system/MACHINE.md`). On v1.3, masked as before: the hazard returns if any microcode line drops -VMA or the tester drives -VMA with the address bus tri-stated. The tester tests pass because the tester drives the address before it lowers -VMA. |
| M2 | MED | The 28C64's -WE is raw -MEM-WR (N$4), with no write-protect jumper; during FORCE-ROM every address selects block $F, so a store before the first jump above $8000 writes the EEPROM; any later stray write into $E000-$FFFF does too, and a 28C64 then spends ~10 ms in an internal write cycle during which reads return the poll bits (code executing from ROM crashes). | Open on the built v1.3. **Fixed on v2.0 (2026-09-29): JP3**, a 3-pin write-protect jumper on IC13 pin 27 (1-2 = WRITE, -WE = -MEM-WR as on v1.3; 2-3 = PROTECT, -WE held at VCC; fitted on 2-3), which also closes the reset-time window of finding 1.3 below. The shipped monitor is safe by construction (`BR eprom` first). The ROM was byte-identical to the sources on 2026-09-18 and again in the 2026-09-21 full test (`tests/memory/full-run-2026-09-21.log`, phase A and F), so it has not happened yet or the fitted chip has data protection. The fitted chip is an **Atmel AT28C64B** (2026-10-07), which has software data protection (SDP: writes ignored without the unlock sequence); whether the 2026-09-23 burn left it on is not known. Burning with `minipro -p AT28C64B -u -P` sets it, which protected the v1.3 card in the machine against M2 (`firmware/rom/README.md`). **Since 2026-11-09 the machine has v2.0 with JP3 on 2-3**: inverted bytes written to $E000, $E001, $F000 and $FFFF leave the ROM identical (`docs/system/MACHINE.md`). |
| 1.3 (`hardware/cards/sequencer-logic/reviews/v2.1-control-io-2026-09-21.md`) | MED | The sequencer's pipeline is not reloaded while reset is asserted, only on its release; during reset the bus carries the last or power-up control word. With FORCE-ROM active and a stale word that has -MEM-WR and -VMA asserted, that is an EEPROM write during reset (same path as M2). | Open (a sequencer v2.2 item). Bench: scope B24 and C12 during power-up and with RESET held; run `tools/verify_firmware.py` after a batch of power cycles. |
| M3 | MED | TMP registers latch on the leading edge of -TMP-REG-LDn; correct only under the microcode's source-one-step-early rule. `moveRegtoTmp` in `branch.c:14-22` breaks the rule but has no callers. | Open, latent. |
| M4 / B1 | MED, configuration | Low RAM cannot be jumpered out; with a bring-up card (Mem Switch at $0000-$000F, Mem Register at $0010-$001F) on the bus at the same time, a read of $0000-$001F has two drivers on DATA0..7, three after reset with FORCE-ROM. | Open. MACHINE.md: the bring-up cards were re-fitted 2026-09-21 for CPU bring-up; whether the memory card was in at the same time is not recorded. **To verify:** which cards share the bus in the current bring-up configuration. |
| M5 / S3 | LOW | All control inputs (-MEM-RD, -MEM-WR, -VMA, the TMP strobes) are 74LS374 outputs on the sequencer whose OC is -BUS-EN; nothing pulls them up on any card or the backplane (5.1 in the control/IO notes). They float for the ~54 s microcode load and on every handover; LS inputs read that as high (inactive), but the 62256/28C64 -WE depends on it. | Open, by convention. Bench: B24 reads ~1.5-1.9 V with the sequencer not READY. |
| M6 | LOW | IC14 pins 5 and 9 open (no net). | Housekeeping. |
| M7 | LOW | IC7 G2B is JP1 pin 2 only; with no jumper the whole high-32K decode is dead. MACHINE.md's "jumper wire from IC7 pin 4, unconnected" — pin 4 is G2A = -VMA; if that wire ever replaces the track, the same symptom. | Open: the wire's purpose is not remembered (`BACKLOG.md`). |
| M8 | LOW | RN5/RN6 value unknown (section 3.5). | Open. |
| S1 | MED, system | No power-on reset anywhere: -RESET is a manual RS latch on the sequencer, so FORCE-ROM is undefined at power-up until the button is pressed. | Open. |
| H-1 / H-2 (`docs/isa/MICROCODE-REVIEW-NOTES.md`) | HIGH, microcode | PUSHR wrote both stack bytes while TMP1 (this card's IC28/IC29) and the register card both drove the data bus; BRZ/BRNZ loaded the PC while the ALU still drove the bus. Not faults of this card, but TMP1 is one of the fighting drivers in H-1. | **Fixed** in the generator 2026-09-22 and loaded into the sequencer EEPROM the same evening (MACHINE.md, BACKLOG). H-3 (BR16Z/NZ) stands. |

### 4.1 The M1 fix: a 470 Ω pull-down on ADDR15 (2026-09-30)

**Why a pull-down.** IC12's clock is ADDR15 · VMA · BUS-EN, and it is meant to clear FORCE-ROM on the first bus cycle
that really addresses the upper 32K. The race is that nothing drives the address bus between cycles (the register
card drives it only while `-VMA` is low, ~75 ns after it falls; the backplane has no pull resistors), and an undriven
LS input reads **high**: A15 "floats" to 1, so the clock term goes true ~35 ns after `-VMA` falls, before the real
address - $0000 after reset - arrives. Holding ADDR15 **low** when nothing drives it means the term can only go true
when a driver puts a 1 on A15: exactly the intended first access above $8000. (A pull-up would do the opposite: make
the false clock certain.) It also closes the same race at the moment `-BUS-EN` asserts after the microcode load, which
the `-VMA`-in-every-step hack does not cover. Only ADDR15 feeds the clock, so one resistor is the whole fix.

**Why 470 Ω.** The resistor has to sink the current that every undriven input on the line pushes out and keep the
level under an LS input's 0.8 V low threshold. On ADDR15 (the KiCad netlists of the cards in the machine): the memory
card's IC10 pin 4 (74ALS00, ~0.1 mA) and IC9 pin 17 (74x244, ~0.2 mA if LS), the video card's IC18 pin 1 (74x85:
1.2 mA if LS; 0.4 mA is its cascade inputs' figure, corrected 2026-11-25), and the tri-stated outputs of the register cards' four 74x244 per card (leakage, ~20 µA each): about
1.7 mA at worst. 1 kΩ would give ~1.7 V; **470 Ω gives ~0.78 V**, just under the 0.8 V, with every part at its sheet's
maximum (0.42 V was here until 2026-11-25, with the wrong figure). A register-card 74x244 driving A15
high then supplies ~7-10 mA (5 V / 470 Ω at VOH), inside an LS244's 15 mA and an HC244's rating; 53 mW in the
resistor while A15 is high, so any 1/4 W part. The bus tester has pull-**ups** on every address line (RN4, value not
recorded): with the usual 10 kΩ, an idle A15 sits at ~0.2 V and the tester still drives it high; if RN4 is 1 kΩ the
idle level would be ~1.6 V - **read RN4 before using the bus tester with the pull-down fitted**.

**The 74S85 (2026-11-25): not tried with R15.** The video cards V1.x and V4.0 are drawn with a 74S85, not the 74LS85 of
that sum. Its A and B inputs draw more; no sheet for it is in the tree, so the idle level with one fitted is not known and
may be above 0.8 V. **The built V1.0 has a 74LS85 at IC18** (the marking, read 2026-11-25), so the machine, booting with R15
and that card since 2026-11-09, is the proof of R15 with a 74LS85 and of nothing more (the bus tester's 20 `-VMA` pulses of
that day left FORCE-ROM set, but whether the video card was in its slot then is not recorded). Fit a 74LS85 in any video
card that goes in with R15: the V4.1 is drawn with one (`docs/cards/video-v4.md` section 14) and the V4.0's parts list
allows it. Before a 74S85 goes in, measure ADDR15 (IC10 pin 4) with the bus idle. The sums above leave out the tester's
RN4: its 10 kΩ adds about 0.2 V while the tester is in.

**On v2.0**: in the design as **R15** (470 Ω, 1/4 W axial, the same part as the CF section's R10-R14;
`mem_v2_netlist.py` rule 8, schematic sheet 2 beside the ADDR15 wire into IC10B). On the board it stands in the
strip between the bus connector X1 and the cap column (C16 / C4), pin 1 on the ADDR15 track that runs from X1 pin
A18 to IC9 (pad 1 at x 32.58 / y 65.56 mm, pad 2 10.16 mm below it), pin 2 on the GND plane
(`hardware/cards/memory/kicad/v2.0/README.md`, "The ADDR15 pull-down R15").

**On the built v1.3 (a bodge, never fitted: the card left the machine on 2026-11-09, replaced by v2.0 with R15)**: a 470 Ω resistor on the solder side from **IC10 pin 4** (ADDR15, the
FORCE-ROM clock input itself) to **IC10 pin 7** (GND). Both are on the same side of the 14-pin IC10, three pins
apart; the netlist has IC10.4 = ADDR15 and IC10.7 = GND (IC9 pin 17 to IC9 pin 10 is the same connection, seven pins
apart, if IC10's pins are crowded). Check before soldering: continuity from IC10 pin 4 to the bus connector pin A18,
and pin 7 to GND.

**After fitting**: with the machine powered and idle in the monitor, A15 is still driven (the microcode asserts
`-VMA` in every step), so a meter on IC10 pin 4 shows the PC's A15 ($F0xx: high). The test of the fix is the review's
M1 bench check turned round: with the bus tester (address lines left as inputs, `-BUS-EN` low) pulse `-VMA` low and
read FORCE-ROM (IC12 pin 5): without the resistor it drops, with it FORCE-ROM stays set. Then reset and check the
banner as usual. The `-VMA`-in-every-step hack (`ucode-generator2/main.c`) can go once the resistor is on the machine:
a microcode change of its own, which gives the chip selects back their `-VMA` qualification (section 3.2).

## 5. Jumpers, headers, LEDs, connectors — and how the machine is set

| Item | What it is | Setting in the machine (`docs/system/MACHINE.md`, verified with the bus tester 2026-09-18) |
|---|---|---|
| U$1, 3x8 header (`PIN_3X8`, `pinhead_3row`) | one column per 4K block $8000..$F000 (centre pins 9..16 = IC7 Y0..Y7); centre-to-RAM-row (pins 17..24) = high RAM, centre-to-ROM-row (pins 1..8) = EEPROM, no jumper = undecoded | $8000-$CFFF five jumpers to RAM ("up"), $D000 no jumper (reserved for the video card), $E000 and $F000 two jumpers to ROM ("down") |
| JP1, 1x3 (`PINHD-1X3`) | pin 1 = -BUS-EN, pin 2 = IC7 G2B, pin 3 = GND: 1-2 gates the high-32K decode with -BUS-EN, 2-3 enables it unconditionally; open = decode dead (M7) | **To verify:** which position is fitted (not recorded in MACHINE.md) |
| PWR LED + R2 330 Ω | power indicator on VCC | — |
| X1, DIN 41612 96-pin (`FABC96R`, "DIN41612-R") | the bus | the slot is not recorded. **To verify:** slot position |
| IC13 socket | the 28C64; the v1.2 build notes say to keep each EEPROM in its own machined socket and move the pair, never the bare chip | held the 2021 build (`firmware/rom/eprom-captured-2026-09-18.bin`) until 2026-09-23, then the tree's ROMs as burned; its last chip, `ROM 2026-10-21`, moved to the v2.0 card on 2026-11-09 (`docs/system/MACHINE.md`) |
| Unconnected wire from IC7 pin 4 | present on the board, purpose not remembered | see BACKLOG; trace it or remove it |

Which row of U$1 is physically "up" and which is "down" on the silkscreen is MACHINE.md's wording; the schematic only
gives pin numbers (ROM row = pins 1-8, RAM row = 17-24). **To verify:** the silkscreen orientation before moving a
jumper.

Memory map that results (also `docs/system/OS-PLAN.md` decision 4, variant A):

| Range | Chip | Notes |
|---|---|---|
| $0000-$7FFF | IC1 62256 | always; after reset it is shadowed by the ROM until the first A15-high cycle |
| $8000-$CFFF | IC2 62256 (blocks 8..C) | five jumpers "up" |
| $D000-$DFFF | none on this card | the video card: RAM $D000-$D7FF, the 6845 at $D800/$D802 and the JP1 latch at odd addresses above $D800 (`docs/cards/video.md`); $D800-$DFFF was silent in `memory_full_test.py` phase F2 on 2026-09-21, before the 6845 was fitted |
| $E000-$EFFF | IC13 offset $0000 | BASIC (`firmware/basic`) |
| $F000-$FFFF | IC13 offset $1000 | monitor, BIOS vectors $FFC0-$FFF8 (`firmware/abi/README.md`) |

## 6. Bring-up and test

How the card was proven (all through the Bus Test Card, `docs/cards/bus-tester.md`, host `tools/busdrv.py`):

1. `tests/memory/memory_status.py` (~1 min): pulses -RESET, asserts -BUS-EN and -VMA, puts the tester's address bus
   in write mode and data bus in read mode, then reads $0000-$000F and expects the ROM's $F000 page (the FORCE-ROM
   check); reads $F000 to release the remap; write/read spots in low RAM; classifies every 4K block above $8000.
2. `tests/memory/rom_verify.py` (~30 s): every byte of $E000-$FFFF against the image `tools/romimage.py` builds from
   `firmware/basic/basic.img` + `firmware/monitor/monitor.img`, the tree's image. The chip holds `ROM 2026-10-21` and
   the tree's image is `ROM 2026-11-30` (not burned), so it reports the bytes where the two differ (MACHINE.md).
3. `tests/memory/memory_full_test.py` (~16 min with the blocks-1 tester firmware): ROM, address-line independence
   (a unique byte at $0000 and at every 1<<n), two full RAM sweeps written and verified in separate passes (retention),
   the video RAM, ROM again, $D800-$DFFF silent. Result 2026-09-21: 14/14 PASS
   (`tests/memory/full-run-2026-09-21.log`; the three other logs in the folder are the aborted attempts of the same
   day — a USB link drop and a stop for the tester reflash).
4. The 2020 scripts in `tests/bus-tester-scripts/Memory Card Tests/` (`basic mem test low and eprom.txt`,
   `... low hi and eprom.txt`, `dump-eprom.txt`) do the same by hand: reset, `-VMA:1#`, `ADDRBUS-WR-MODE:1#`,
   `DATABUS-RD-MODE:1#`, `DUMP:0000-000F#`, `DUMP:F000-F00F#`, then a FOR loop of `WR-ADDRBUS`/`WR-DATABUS`/
   `-MEM-WR:1#`/`-MEM-WR:0#`.
5. With the CPU: `tests/assembler/romcount` (burned in place of the monitor) proves the fetch path from $F000 under
   FORCE-ROM and the release on the first `BR`; it ran overnight into 2026-09-23 without a fault (MACHINE.md).

The bring-up order in `eagle/deprecated/v1.2/Build Notes.md`: power check (the six GND and six VCC pins of the
connector), PWR LED, bus tester in, `bus-test` sketch for shorts, then all ICs and the memory test script.

What to measure if it misbehaves:

| Symptom | Where to look |
|---|---|
| $0000-$000F after reset is not the ROM's $F000 page | IC12/A pin 5 (FORCE-ROM) should be high after -RESET; if it drops on the first cycle, M1 (address bus floating when -VMA falls) — scope IC12 pin 3 against pin 5. IC11 select pin. |
| a jumpered block reads as undecoded | JP1 (M7): IC7 pin 5 must be low; IC7 pin 4 (-VMA) must follow C12; the jumper's NAND input (IC4/IC18) must go low when the block is addressed |
| writes to $E000-$FFFF change the ROM | expected as built (M2): -WE on IC13 pin 27 follows B24 one for one. Re-verify with `rom_verify.py`, re-burn from `firmware/rom/shipped/rom` |
| a byte reads back differently minutes later | RAM retention; `memory_full_test.py` phases C/D separate the write sweep from the read sweep for this reason |
| reads return the last value on the bus | the block is undecoded (no jumper; the 245 stays off, as designed) or the 245 is not turning around: IC5 pin 1 (DIR) = B23, pin 19 (G) = IC15 pin 12, which must go low whenever IC1 pin 20, IC2 pin 20 or IC13 pin 20 is low |
| TMP values wrong (JSR returns to the wrong place, ALU operands stale) | M3: the source must be on the bus before -TMP-REG-LDn falls; with the tester, put a value on DATA, assert -TMP-REG-LD0, change DATA while still low, release, read back with -TMP-REG-RD0: the first value must return |
| control lines at ~1.5-1.9 V | the sequencer is not READY or -BUS-EN is high (M5): nothing pulls them; not a fault of this card |

## 7. Revision history and what a next revision should change

| Rev | Date | Status | What changed (`hardware/FABRICATED.md`, the Notes files) |
|---|---|---|---|
| v1.0 | 2020-06 | fabricated, retired | first card; IN/OUT bus signals were still active-low in the template ("converted from active low to Active HI ... not used in memory board") |
| v1.1 | 2020-06-19 (files still named V1.0) | fabricated, retired | adds the boot ROM remap: IC11 74LS157 + IC12 74LS74 FORCE-ROM ("Add memory map ROM to 0x0000 until 0xf000 is accessed") |
| v1.2 | 2020-11-29 | fabricated (built), retired 2021 | -VMA arrives on the bus (Blank V3.1 note): -VMA enables IC5, gates IC7 (pin 4) and the low-RAM -CS; the remap trigger moves from BADDR15 to raw ADDR15; "RN3&4 BADDR pull-ups not needed, leave in design"; the 7400 removed then added back for -LO-RAM. `media/memory v1.2 top.jpeg` and `... solder.jpeg` are photographs of this build |
| v1.3 | design 2021-03-17, boards ordered 2025-06-27 (JLCPCB 2000765A, 4 layers) | **in the machine until 2026-11-09** (replaced by v2.0) | "ARGH": the 3x8 jumper block on IC7's outputs with pull-ups so any 4K block can be removed from the map (for memory-mapped I/O — the video card uses it); IC15 74ALS11 so the 74245 is enabled only by the card's own chip selects; TMP registers on the board. Built design = `eagle/v1.3` (the Fusion 360 export of 2026-09-24, verified against JLCPCB order 2000765A; KiCad `kicad/v1.3`, netlist proof 116/116). `eagle/deprecated/v1.3-do-not-use` is an earlier save, do not use (no IC15, TMP off the board; KiCad `kicad/deprecated/v1.3-do-not-use`, 115/115) |

**v2.0** (finished for fabrication 2026-09-25; ordered from JLCPCB 2026-10-09, order 2000765A-Y52; the CF section
built 2026-11-03, the card in the machine since 2026-11-09): the v1.3 card plus the CompactFlash interface, laid out again on the same outline. It has its own page:
[Memory card v2.0](memory-v2.md).

Open ideas from `eagle/deprecated/v1.3-do-not-use/Notes.md`, `BACKLOG.md` and the reviews, for a v1.4:

1. ~~**Gate the EEPROM write (M2).**~~ **Done on v2.0 (2026-09-29): the write-protect jumper JP3** on IC13 pin 27
   (1-2 WRITE, 2-3 PROTECT; v1.3 JP1's 3-pin header), rather than -WE = -MEM-WR OR FORCE-ROM, which would still let a
   stray store after boot through. On PROTECT it also closes the reset-time window of finding 1.3.
2. **The 4K-block EEPROM select** ("Jump select by 4k block EEPROM", Notes): today the EEPROM's A12 is BADDR12, so the
   chip's two halves are pinned to $E and $F. A jumper that picks which 4K of the 8K answers a given block would let a
   single block ($F000) carry either half, freeing $E000 for RAM (OS-PLAN's variant B moves video, not ROM, so this
   is independent).
3. **Hard-jumper a boot-loader enable** (Notes): a way to force or defeat FORCE-ROM from a header for bench work.
4. ~~**Fix M1 properly**~~ **Done on v2.0 (R15, designed 2026-09-30, fitted 2026-11-09; the v1.3 bodge was never fitted): a 470 Ω pull-down on ADDR15**
   (section 4.1), rather than clocking IC12 from the trailing edge or a delayed -VMA: one resistor, no logic change.
   With it fitted, the microcode can stop asserting -VMA in every step and the chip selects regain their -VMA gating.
5. **Pull-ups on the strobe inputs** (M5) or on the backplane (control/IO 5.1), so the EEPROM -WE has a defined level
   when the sequencer is off the bus.
6. **Jumper out low RAM** (M4) or at least the first 32 bytes, so the bring-up cards can coexist with the card.
7. Record RN5/RN6's value (M8); tie IC14 pins 5 and 9 (M6); decide the IC7-pin-4 wire.
8. The datapath review's question whether TMP should move to the ALU is answered "no" in the Notes; the H-1 fix
   removed the microcode fight that involved TMP1, so nothing in the hardware needs to move.

The 2025 gerbers came from Fusion's CAM. Done 2026-09-24: `tools/verify_fab_vs_brd.py` proves the Fusion export
(filed then as `eagle/v1.3-fusion-export-2026-09-24`, now `eagle/v1.3`) against them hole for hole and track for track,
and the same check shows the older board (then `eagle/v1.3`, now `eagle/deprecated/v1.3-do-not-use`) is not what was
ordered.

---
*Public copy: `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/ROM ZSelect.circ` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
