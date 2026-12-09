# Video card V1 (V1.0–V1.4) — theory of operation

A memory-mapped alphanumeric display: an MC6845 CRTC reads a dual-port RAM that the CPU writes through the bus, a
character-generator EPROM and a shift register turn the characters into dots, and the result leaves the card as
separate video/HS/VS on a DB9 and as video and sync combined (a simple TTL composite) on an RCA jack (section 3.6). Built once and in the machine: the RAM half
proven 2026-09-21, **the MC6845 fitted 2026-10-21** (RS on A1) and a picture the same day, first from the bus tester
and then from the CPU (`docs/system/MACHINE.md`).

The same card explained with pictures, for a first reading: [Video card: how it works](video-how-it-works.md).

Written 2026-09-23 from the YACC1-D tree; section 8 (the ROM's driver, the `V` command, bring-up with it) added
2026-09-25; section 9 (the card at gate level in the microcode emulator) 2026-10-11.

Sources: `hardware/cards/video/eagle/v1.0-fusion-export-2026-09-18/Video_1.0.sch` and `.brd` (the built card, as
exported from Fusion 360; parts and nets parsed from the Eagle XML), `hardware/cards/video/kicad/v1.1/README.md` (the
design master since 2026-09-21), `hardware/cards/video/kicad/v1.0-fusion-export-2026-09-18/README.md` (the netlist
proof that found the rail fault), `hardware/cards/video/README.md`, `hardware/cards/video/docs/fix-6845-register-
select.md`, `hardware/cards/video/reviews/v1.1-mechanical-2026-09-21.md`, `hardware/cards/video/reviews/v1.1-control-io-2026-09-21.md` (section 6), `docs/system/
MACHINE.md`, `docs/system/OS-PLAN.md` (decisions 2 and 4), `tests/video/README.md`, `tests/video/video_ram_test.py`,
`tests/video/hold_address.py`, `tests/memory/memory_full_test.py` and `full-run-2026-09-21.log`, `tools/alias_min.py`,
`BACKLOG.md`, `hardware/FABRICATED.md`.

## 1. Purpose and place in the machine

The memory card leaves the $D000 4K block undecoded (its block jumper is absent, `docs/cards/memory.md` section 3.2)
so that this card can answer there. A 4-bit comparator on the card matches ADDR12..15 against four jumpers, and
while the match holds and -VMA is asserted the card owns the bus cycle: with ADDR11 low it is the CPU-side port of
an IDT7134 dual-port RAM (2K reachable: A11 of the chip is grounded on that port), with ADDR11 high it is the 6845's
register interface (and, at odd addresses, a jumper read-back latch). The CRTC-side port of the same RAM is scanned
by the 6845's MA0..11 continuously, so the CPU never has to wait for the display and the display never sees the CPU.

The video generator is the textbook 6845 chain: a crystal dot clock, a counter that makes one character clock every
few dots, a 2732 character generator addressed by the character code and the CRTC's row address, a 74LS166
parallel-to-serial shift register, a cursor/attribute XOR, and display-enable gating, all through 7416 open-collector
drivers to the connectors.

```
    bus ADDR12..15 --> IC18 74S85 <-- SV3 jumpers (RN2 pull-ups)  --BOARDSEL--+
    -VMA --IC20/F--> IC18 A=B_in                                              |
                                                                              v
    ADDR0..10 ------> IC15 IDT7134 right port  <-- -CER = NAND(BOARDSEL, /ADDR11)   [IC19/B]
    DATA0..7  <-----> (A11R = GND, -OER = -MEM-RD, R/-WR = -MEM-WR)
                          | left port (read only, always enabled)
                          | VADDR0..11 <---- IC17 MC6845 MA0..11      IC17: -CS = NAND(BOARDSEL, ADDR11./ADDR0)
                          v VDATA0..5,7                                     RS = ADDR0, R/-W = -MEM-WR, E = one-shot
    IC23 74LS174 (char code, CHARCLOCK) --> IC25 2732 char gen <-- RA0..2 (IC17)
                                                | O3..O7
    IC22 74LS175 (cursor^attr, DE pipeline)     v
                                          IC24 74LS166 shift (DOTCLOCK, load on CHARCLOCK) --QH--> IC26/B XOR --> IC19/D NAND DE --> IC27/A --> DB9 pin 7 (R11 to the sync node)
    Q2 crystal + IC20 --> IC21 74LS90 /2 --> SV4 --DOTCLOCK--> IC28 74HC160 --QC--> CRTCCLOCK (IC17 CLK)
                                                                 \--NAND(QA,QC)--> CHARCLOCK (and IC28 -CLR)
    IC17 HS, VS --> IC27/C, /B (wired-OR, R12 to +5V, R11 to the video) --> RCA U$3 (composite);  HS --> DB9 pin 8, VS --> DB9 pin 9
    JP1 (2x7) --> IC2 74LS373 --> DATA0..7 at odd addresses with ADDR11 high
```

## 2. Bus signals used

| Signal | Bus pin | Dir | What it does on this card |
|---|---|---|---|
| ADDR0 | A3 | in | RAM A0R; the 6845's RS (as built); one term of the latch/CRTC select (through IC27/D, open collector) |
| ADDR1..10 | A4..A13 | in | RAM A1R..A10R (ADDR1 is also the pickup point for the RS fix) |
| ADDR11 | A14 | in | RAM half (0) or CRTC/latch half (1): IC19/B, IC1/B, IC1/D, IC20/E |
| ADDR12..15 | A15..A18 | in | IC18 comparator B inputs: the block select |
| DATA0..7 | A19..A26 | bidir | RAM right-port I/O, 6845 D0..7, IC2 latch outputs. No bus buffer |
| -MEM-RD | B23 | in | RAM -OER; one input of the E one-shot XOR (IC26/C) |
| -MEM-WR | B24 | in | RAM R/-WR; the 6845's R/-W; the other XOR input |
| -VMA | C12 | in | inverted by IC20/F into the comparator's A=B cascade input: no match without a valid address |
| -RESET | C30 | in | the 6845's -RES |
| VCC / GND | power pins | power | see the +5V rail note in section 4: as built, half the card's supply net had no connector pin |
| C3..C6 | | — | carry Blank V3.1's stale names (-ADDR-REG-RD0/LD0/RD1/LD1); connector only, unused |

DATA8..15, -BUS-EN, the strobes of the register/ALU/TMP world and the I/O lines are connector-only nets.

## 3. Schematic walkthrough, IC by IC

Chip types from `Video_1.0.brd`: IC1 74ALS08, IC2 74LS373, IC15 `VRAM` (deviceset `7134P`, IDT7134 4K x 8 dual-port,
DIL48), IC17 `6845` (DIL40; the socket was empty until 2026-10-21), IC18 74S85 (the built card's is a 74LS85, read
off the chip 2026-11-25: `tools/gen_bom.py`), IC19 74LS00, IC20 74LS04, IC21 74LS90, IC22 74LS175, IC23
74LS174, IC24 74LS166, IC25 `CHARGEN` (deviceset `2732`, DIL24), IC26 74LS86, IC27 7416, IC28 74HC160 (from the
`74xx-eu` library — the one HC part on a card of LS; a 74163 on the card since 2026-10-18), Q2 crystal HC49U-V (value empty), R1 10K, R8/R9/R10 1K, R11 33,
R12 270, RN2 RNX4 (RN-5), C1 "1", C16 10.0 µF electrolytic, C3/C17-C29 0.1 µF, PWR LED with R2 330, U$3 RCA, X2 DB9
(`F09`), JP1 2x7, SV3 2x4, SV4 1x3.

The photo of the built card (`media/video v1.0 top.jpeg`, in the tree since 2026-11-29; the day it was taken is not recorded) shows a Synertek SY6545-1 at IC17
(Synertek's version of the 6845), an MM74HC373N at IC2, an SN74HC175N at IC22 and an SN74HC166N at IC24, and no
DB9 at X2: the board's X2 footprint is empty and the picture leaves by the RCA jack only. The record of the card
(section 5, MACHINE.md) names an MC6845 and a 74LS373, both fitted 2026-10-21.

### 3.1 Board select: IC18 (74LS85; drawn as a 74S85), SV3, RN2, IC20/F

IC18 compares A (jumpers) with B (ADDR15..12: B3 = ADDR15, B0 = ADDR12). SV3 pins 1/3/5/7 go to A3/A2/A1/A0 (nets
N$51..N$48) with RN2 pulling them up to +5V; pins 2/4/6/8 are GND. A fitted jumper makes that bit 0. The cascade
inputs are A<B = GND, A>B = GND and A=B = N$89 = IC20/F(-VMA) = VMA, so A=B_out (BOARDSEL) is high only when the four
bits match *and* -VMA is asserted. For $D000 the pattern is 1101: A1 is the only 0, so the only jumper is SV3 5-6
(README; MACHINE.md's memory-card table reserves $D000 for it).

### 3.2 The RAM: IC15 (IDT7134) and IC19/B, IC20/E

Right (CPU) port: -CER = N$52 = IC19/B = NAND(BOARDSEL, N$87), N$87 = IC20/E(ADDR11) = /ADDR11 — selected for the
lower 2K of the block. -OER = -MEM-RD, R/-WR = -MEM-WR, A0R..A10R = ADDR0..10, A11R = GND (so the CPU reaches 2K of
the 4K chip, at $D000-$D7FF as the nets are named). Left (CRTC) port: -CEL and -OEL grounded, R/-WL tied to the +5V
net (read only), A0L..A11L = VADDR0..11 from the 6845's MA0..11, I/O0L..7L = VDATA0..7. The IDT7134 has **no**
arbitration: its data sheet describes it as a part for systems where on-chip port arbitration is not needed, with no
BUSY output, and leaves it to the designer to keep the two ports off one location at one moment. Nothing on the card
sequences the two ports either. Only the CPU port writes, so a clash can at worst give the display an old, new or
changing byte for one scan line (snow); none has been seen.

### 3.3 The CRTC interface: IC17 (MC6845), IC1, IC19/A, IC27/D, IC2, JP1

- **Select.** N$5 = IC27/D(ADDR0) = /A0 (open collector, **no pull-up**: it reads high only because it floats);
  N$2 = IC1/D = ADDR11 AND /A0; N$91 = IC19/A = NAND(BOARDSEL, N$2) = the 6845's -CS. So the chip is selected at even
  addresses in the upper half of the block.
- **Register select.** RS = ADDR0 directly. Since -CS needs A0 = 0 and RS = A0, the chip is only ever selected with
  RS = 0: **the data register cannot be reached as built.** This is the finding in `docs/fix-6845-register-select.md`;
  the fix moves IC17 pin 24 from ADDR0 to ADDR1 (section 5).
- **Read/write and E.** R/-W = -MEM-WR (low = write, the 6845 convention). E = CLK net = IC1/A = N$1 AND N$4. N$1 =
  IC26/C = -MEM-RD XOR -MEM-WR, high while exactly one strobe is active — for *every* memory cycle in the machine,
  BOARDSEL is not a term. N$3 = IC27/F(N$1) (open collector) through R1 10K to N$4 with C1 to GND: when a strobe starts
  the 7416 pulls N$3 low and C1 discharges through R1; E is the AND of the strobe and the not-yet-discharged C1 — an RC
  one-shot that bounds the E pulse even under single-stepping. When the strobe ends the 7416 releases, but the only
  charging path for C1 is IC1's input (there is no pull-up on N$3). Review finding 6.1 (section 4).
- **-RES** = -RESET (active low, correct). **LPSTB** floats (6.5). MA12/13, RA3/4 unconnected.
- **The read-back latch IC2 (74LS373).** Its eight D inputs are JP1 pins 1, 2, 4, 6, 8, 10, 12, 14; LE is JP1 pin 13;
  JP1 pin 3 is VCC, pin 5 GND. Its outputs sit on DATA0..7 and its -OC is N$16 = IC27/E(N$6), N$6 = IC1/C = N$17 AND
  ADDR0, N$17 = IC1/B = BOARDSEL AND ADDR11: the latch drives the bus at every **odd** address of the upper half, read
  or write (6.4). With JP1 open the inputs float and the latch reads as $FF — which is what `memory_full_test.py`'s
  phase F2 saw ("$D800-$DFFF ... reads 00 FF after writing 77 / 88").

### 3.4 Dot clock and character clock: Q2, IC20, IC21, SV4, IC28, IC19/C, R10

IC20/A and IC20/B with R8/R9 (1K) and Q2 form a Pierce oscillator; IC20/C buffers it onto N$57, which goes to SV4
pin 1 and to IC21's CKA. IC21 (74LS90, R0/R9 inputs grounded) divides by two on QA; IC20/D re-buffers QA onto N$59 =
SV4 pin 3. SV4 pin 2 is DOTCLOCK: the jumper picks the crystal or half of it. Q2's value is empty in the design;
the card had no crystal until 2026-10-21. A **9 MHz** crystal went in first (SV4 on 1-2): with IC28 a 74163 (below)
a 1.5 MHz character clock, and 80 columns took 53.3 of the 63.3 µs line, more than a TV-rate monitor shows (about 72
characters were visible) - 64 x 24 fitted. The crystal is now **11.0592 MHz** (fitted the same day, SV4 on 1-2:
DOTCLOCK = 11.0592 MHz): a 1.8432 MHz character clock, and the ROM's table (section 8) gives 15.75 kHz lines, a
60.1 Hz frame and **80 x 24 with even margins** (43.4 µs of text), measured with the CPU out. The character EPROM
gets about 540 ns a character (the MBM2732A is a 450 ns part).

IC28 (74HC160) counts DOTCLOCK with A..D grounded and LD/ENT/ENP on N$73 (R10 to +5V, also the CLR of IC22/IC23/IC24).
CHARCLOCK = IC19/C = NAND(QA, QC), low only while the count is 5 (0101); it is IC28's own asynchronous -CLR, so the
counter divides by five and CHARCLOCK is a runt as wide as the clear propagation (6.2). QC is also CRTCCLOCK = the
6845's CLK. CHARCLOCK clocks IC22 and IC23 and is the SH/-LD of IC24. **On the card since 2026-10-18 IC28 is a 74163**
(synchronous clear): the clear takes effect at the next DOTCLOCK edge, so the count is 0..5 - divide by six - and
CHARCLOCK is a full dot wide; the 74LS166's sixth shift is its grounded input, a blank dot column between characters.

### 3.5 Character pipeline: IC23, IC25, IC24, IC22, IC26/A, IC26/B, IC19/D

IC23 (74LS174) latches the character code VDATA0..5 on CHARCLOCK (D1 = VDATA5 ... D6 = VDATA0) and its Q6..Q1 drive
IC25's A3..A8; A0..A2 are the 6845's RA0..2 (row within the glyph); A9..A11 are grounded — a 64-character set, 8
rows, in the low 512 bytes of the 2732 (-CE and -OE grounded). O3..O7 go to IC24's D..H; O0..O2 are unused; IC24's
A, B, C, SER and INH are grounded. IC24 shifts on DOTCLOCK and loads when SH/-LD (CHARCLOCK) is low at a DOTCLOCK
edge; QH is the dot stream.

IC22 (74LS175) is a two-stage delay for the attribute and display-enable so they line up with the shifted glyph: D1 =
N$75 = IC26/A = CURSOR XOR VDATA7 (bit 7 of the character byte is an inverse-video attribute; VDATA6 is unused), Q1
to D2, Q2 to IC26/B; D3 = DE from the 6845, Q3 to D4, Q4 to IC19/D. IC26/B XORs the dot with the attribute; IC19/D
NANDs that with delayed DE; IC27/A (open collector) drives DB9 pin 7 (video) directly. (Corrected 2026-10-20 from the
netlist: R11 is not in series with the video; it joins pin 7 to the sync node, section 3.6.)

### 3.6 Sync outputs: IC27/B, IC27/C, R12, U$3, X2

HS goes to IC27/C and DB9 pin 8, VS to IC27/B and DB9 pin 9. The two 7416 outputs are wired-OR on one node (the
netlist's `Net-(IC27B-O)`: IC27 pins 4 and 6, R12, R11, the RCA jack U$3) with R12 (270 Ω) to +5V. **R11 (33 Ω) joins
that node to the video line** (IC27/A's output, DB9 pin 7). So the video has a pull-up, through R11 and R12 (about
300 Ω), and is pulled low during either sync, which blanks it; and the RCA jack carries video and sync combined (a
simple TTL composite), not sync alone (corrected 2026-10-20 from the netlist; this section said "a combined sync").
DB9 pin 1 is GND. The DB9 pins are the board's design; on the built card X2 is not fitted (section 3), so only the
RCA output is in use.
The `archive/eagle-projects/` LM1881 sync-separator project the README mentions is the related composite-video
experiment, not part of this card.

### 3.7 Power

The design has two 5 V nets. `VCC` reaches the bus pins A2/B2/C2/A31/B31/C31, R2, JP1 pin 3 and the *implicit* power
pins of IC17-IC28 (Eagle supplies those from the VCC symbol). `+5V` feeds IC1, IC2, IC15 pin 2 (R/-WL), RN2, R10,
R12, C16 and every decoupling capacitor — and reaches no connector pin. The KiCad netlist proof
(`kicad/v1.0-fusion-export-2026-09-18/README.md`: "MISMATCH (115/117 nets)", the two rails listed) found it on
2026-09-20; on the bench IC1, IC2 and the jumper pull-ups had been running on phantom power through input clamp
diodes, which is what produced the write-through fault below. The rails were joined with a wire on 2026-09-21; the
v1.1 master folds `+5V` into `VCC` with a joining track (proof 116/116).

## 4. Timing and the design-review findings

Two timing chains matter. The **bus side** is the memory card's: BOARDSEL needs IC20/F + IC18 (a 74LS85 on the built card; the drawing's 74S85 is faster) and
IC19/B before -CER is valid, which happens within the address set-up step the microcode gives every memory access.
The **video side** runs on DOTCLOCK: IC24 must reload once per character and the 6845 must see an E pulse of at
least 450 ns (280 ns for the faster grades, per the review) for each register access. On 2026-10-21, CPU out: the
register path passed through the bus tester (E from the one-shot, about 12 ms with C1 = 1 µF on a slow strobe) and
the 11.0592 MHz dot clock gave a stable 80 x 24 picture (9 MHz: 64 x 24); the E pulse at the CPU's speed is Phase B's `estrobe.img`.

| ID | Severity | Finding | Status 2026-09-23 |
|---|---|---|---|
| README, `fix-6845-register-select.md` | HIGH (functional) | RS = A0 while -CS requires A0 = 0: the 6845 data register is unreachable; the JP1 read-back latch occupies the odd addresses, so simply dropping /A0 from the select would make a bus fight. Fix: RS to A1 — a bent pin 24 wired to IC15 pin 41 (ADDR1) or bus A4 | **Resolved**: bench wire 2026-10-21, in the `kicad/v1.2` design. After the fix: even addresses select the CRTC, A1 picks address (0) or data (1) register, odd addresses read the latch |
| 6.1 | HIGH (untested) | the E one-shot's capacitor C1 has no charging path except IC1's input current (no pull-up on IC27 pin 12); at run speed memory strobes arrive every few µs, N$4 sits below threshold, E is short, ragged or absent — the CRTC's registers cannot be written even after the RS fix | **Confirmed and resolved on the bench 2026-10-21.** C1 is 1 uF: every memory cycle in the machine discharges it (N$1 has no board-select term) and it recharges through 20k (the 10k on N$3 plus R1), a 20 ms time constant, so at 1 MHz E never rose: `crtcreg.img` read FF from every register and writes did not land, while the bus tester (tens of ms between accesses) passed. Fix: IC1 pin 2 (N$4, the one-shot) bent out of the socket and wired to IC1 pin 14 (VCC), 2026-10-21: E = the strobe XOR (IC26/C), high for the whole of every memory read and write; the 6845 acts only while -CS is low. `crtcreg.img` then passed at speed (R14/R15, 256 repeats, R12/R13 = MC6845). Correction 2026-12-08: R12/R13 reading 00 00 shows that they are write-only, as on Motorola's MC6845; it does not tell the maker, and the photo of the card shows an SY6545-1. R1, C1 and the N$3 10k stay, inert. `kicad/v1.2` drops the one-shot |
| 6.2 | MED | CHARCLOCK is a ~30-60 ns self-clear runt used as the 74LS166's load: the load only happens if the runt is still low at the next DOTCLOCK edge, i.e. for dot clocks above ~16-20 MHz; slower crystals give a blank display. A synchronous-clear counter (74HC162) holds the state for a full period | **Resolved 2026-10-18**: IC28 a 74163 (synchronous clear), a clean one-dot CHARCLOCK (MACHINE.md); in the `kicad/v1.2` design |
| 6.3 | MED | 74HC160 inputs (CLK, -CLR) driven by 74LS outputs: LS VOH 2.7 V min against HC VIH 3.15 V — works on typical parts, not by specification. 74HCT160 or pull-ups | Gone with the 74HC160: IC28 a 74163 since 2026-10-18 (MACHINE.md) |
| 6.4 | LOW | IC2's enable has no -MEM-RD term: a *write* to an odd upper-half address turns the latch onto the bus against the writer. Software must never write there | Open; noted for the fix document |
| 6.5 | LOW | LPSTB floating (NMOS input): tie low | **Resolved 2026-10-21**: LPSTB to GND when the 6845 was fitted (MACHINE.md); in the `kicad/v1.2` design |
| README | MED | 7416 outputs (IC27) drive IC1, IC2, IC26 with no pull-ups; /A0 (N$5) only reads high because it floats | **Resolved on the bench 2026-10-21**: 4.7k from IC2 pin 1 to pin 20 (N$16) and from IC27 pin 8 to pin 14 (N$5); N$3 has the 10k of 6.1, the video and sync outputs R11/R12. In the `kicad/v1.2` design as R13/R14 |
| README | HIGH | +5V rail unfed (section 3.7) | **Resolved on the bench 2026-09-21** (wire), fixed in the v1.1 design |
| README | HIGH | write-through fault of 2026-09-18: a write to block 0 or 9 landed in the video RAM regardless of BOARDSEL | **Resolved 2026-09-21**: cause was the unpowered rail; `tests/video/video_ram_test.py` 8/8, `tools/alias_min.py` clean |
| `hardware/cards/video/reviews/v1.1-mechanical-2026-09-21.md` (mechanical) | MED | open-collector nets N$5 (IC27 p8) and N$16 (IC27 p10) without pull-up | Same as the 7416 item: resolved on the bench 2026-10-21. Without the N$16 pull-up the latch drove the bus on **every** memory read in the machine (2026-10-20/21, CPU out: ROM and RAM read 3F/7F/07; with a 74LS374 wrongly fitted as IC2, its power-up bytes E1/E9/E5). Bisected by pulling chips: clean with IC2 out, broken with it in, clean again with the pull-up |
| README / FABRICATED.md | LOW | inherits Blank V3.1's pre-V3.2 names on C3-C6 | Harmless (unused pins); start the next card from Blank V3.2 |
| Naming (this document) | doc | the README, the fix document and the reviews quoted the CRTC at `$D400`/`$D402` | **Resolved 2026-09-25: video RAM is $D000-$D7FF (2K), the 6845/latch half $D800-$DFFF** - the netlist reading; the fix document and README are corrected; the ROM (2026-09-25) already uses $D800/$D802. `video_ram_test.py` tests $D000-$D3FF only; the monitor's `VF`/`VD` check covers all 2K |

The memory-side conventions (floating LS inputs read high while the sequencer is off the bus; no pull-ups on the
backplane) apply here as on every card; this card adds the open-collector nets to the list of lines that depend on
it.

## 5. Jumpers, headers, connectors — and how the card is set

| Item | Pins / meaning | Setting in the machine (`docs/system/MACHINE.md`, README) |
|---|---|---|
| SV3 (2x4) | pairs 1-2 (A3), 3-4 (A2), 5-6 (A1), 7-8 (A0); fitted = 0, open = 1 (RN2 pull-up); compared with ADDR15..12 | only 5-6 fitted: block $D000 |
| RN2 | the SV3 pull-ups | 10k as designed (was 1k from the 2026-09-18 tests until 2026-09-21) |
| SV4 (1x3) | 1 = crystal, 2 = DOTCLOCK, 3 = crystal/2 | 1-2: DOTCLOCK = the crystal, 11.0592 MHz (Q2 fitted 2026-10-21; 9 MHz before it the same day) |
| JP1 (2x7) | eight latch inputs (pins 1, 2, 4, 6, 8, 10, 12, 14), LE on 13, VCC on 3, GND on 5: a byte the CPU can read back at odd upper-half addresses (a configuration/ID byte; the README does not say what it was for) | **2026-10-22: a jumper on pins 3-4** (VCC to 3D) on the card in the machine: $D801 bit 2 = 1 tells `ROM 2026-10-22` and later that this is a V1.0-V1.2 card (open, the input floats and usually reads 1 - it read $FD and $3C once each on 2026-10-21). V1.3 ties 3D low and puts DOTS on 1D, JP1 pins 1 and 4 unconnected |
| IC17 socket | MC6845 (record); the photo shows an SY6545-1 (section 3) | fitted 2026-10-21 (RS on A1, LPSTB to GND); `crtc_regs.py` ALL PASS. C1 measured 1 uF: E lasts ~12 ms on a slow strobe |
| X2 DB9 female | 7 video (R11), 8 HS, 9 VS, 1 GND (the design) | not fitted in the photo: the RCA is the output |
| U$3 RCA | video and sync combined: HS and VS wired-OR with R12, joined to the video by R11 (section 3.6) | — |
| C16 10 µF, C17-C29 0.1 µF | bulk and per-IC decoupling — all on the former `+5V` net | — |
| Rail wire | +5V to VCC, added 2026-09-21 | fitted |
| Pull-ups | 4.7k IC2 pin 1 - pin 20 (N$16), 4.7k IC27 pin 8 - pin 14 (N$5), 10k IC27 pin 12 - pin 14 (N$3, 6.1) | fitted (the 4.7ks 2026-10-21) |
| E | IC1 pin 2 (N$4, the one-shot) bent out of the socket and wired to IC1 pin 14 (VCC), 2026-10-21: E = the strobe XOR (IC26/C), high for the whole of every memory read and write (finding 6.1) | fitted 2026-10-21 |
| IC2 | 74LS373 (record); the photo shows an MM74HC373N (section 3) | a 74LS374 was in the socket until 2026-10-21 (pin 11 is a clock there, not LE) |
| Pins | two bent pins straightened 2026-09-18 | — |
| X1 | DIN 41612, Blank V3.1 names on C3-C6 | slot not recorded |

## 6. Bring-up and test

The plan from here, with the bus-tester scripts, the CPU test programs and the picture emulator:
[`docs/procedures/VIDEO-BRINGUP.md`](../procedures/VIDEO-BRINGUP.md) (2026-10-10).

What was done, in order (`tests/video/README.md`, README, MACHINE.md):

1. 2026-09-18: card installed, two bent pins straightened, RN2 changed to 1k while chasing a fault; the bus-tester
   RAM test showed the **write-through fault** — writes to $0010/$9010 (block 0 or 9, A0 = 0, A11 = 0) also landed in
   $D010. `tools/alias_min.py` is the 20-line reproduction.
2. 2026-09-20: the KiCad conversion's netlist proof reported the two 5 V nets; 2026-09-21 they were joined with a wire.
3. 2026-09-21: `tests/video/video_ram_test.py` **8/8 PASS**, quick and full (1K, patterns, inverse, neighbour
   isolation, the four write-through checks, read stability with memory traffic in between — necessary because
   $D000 is undecoded on the memory card and a floating bus can fake a good read); RN2 restored to 10k, quick test
   8/8 again; `tests/memory/memory_full_test.py` phases E1-E5 and F2 PASS in the 14/14 run.
4. 2026-10-21: the MC6845 fitted with RS on A1 and LPSTB to GND, the E one-shot bypassed (6.1), the 4.7k pull-ups,
   IC2 a 74LS373, Q2 11.0592 MHz: `crtc_regs.py` and `crtc_picture.py` pass through the bus tester (80 x 24 on a
   TV-rate monitor), then Phase B with the CPU at 1 MHz: `vram`, `crtcreg`, `testcard`, `vstress` and the ROM's
   `VI`/`VW`/`VM1` (MACHINE.md). `hold_address.py HEX [--rd]` was written for the RS-fix verification table in the
   fix document (park an address, meter IC17 pins 24/25).
5. 2026-11-09: back in the machine with the memory card v2.0; IC28 was found missing and refitted with a 74x163;
   from the CPU `vram` 0 errors with the 6845 stopped and running, `crtcreg` all OK, the test card on the screen
   (MACHINE.md, `BACKLOG.md`).

If it misbehaves:

| Symptom | Check |
|---|---|
| RAM reads back what was written even at an address nothing should answer | the memory card's $D000 block echoes the bus; use `video_ram_test.py`'s ordering (other traffic between write and read) |
| writes elsewhere land in the video RAM | the +5V/VCC wire (IC1 pin 14, RN2 pin 1 must be at 5 V); BOARDSEL at IC18 pin 6 must be low for non-$Dxxx addresses |
| RAM answers at the wrong block | SV3 against ADDR15..12; RN2 pull-ups |
| (with a 6845) registers cannot be written | E (IC1 pin 3) per 6.1; -CS per the RS finding (CRTC at $D800/$D802) |
| no picture | DOTCLOCK at SV4 pin 2; CHARCLOCK width at IC19 pin 8 against IC28 pin 2 (6.2); glyph bits on IC24 pin 13; DE and HS/VS from the 6845 |

## 7. Revision history and what the next revision changes

| Rev | Date | Status | Notes |
|---|---|---|---|
| V1.0 | designed in Fusion 360, export 2026-09-18 | **built, in the machine**; MC6845 fitted 2026-10-21 | drawn on Blank V3.1; the board file was exported under the template's name and stored as `Video_1.0.brd`; no fab files in the tree (`hardware/FABRICATED.md`: "none in tree") |
| v1.1 | KiCad master 2026-09-21 .. 2026-10-22 | design only, superseded | `+5V` folded into `VCC` with a joining track (proof 116/116, DRC clean) |
| v1.2 | KiCad master 2026-10-22, superseded by v1.3 the same day | design only, not ordered | v1.1 plus every bench fix up to 2026-10-21: the 6845's RS on ADDR1, LPSTB to GND, R13/R14 4.7k pull-ups on N$16 (the latch's -OC) and N$5 (/A0), E straight from the strobe XOR (IC1 pin 2 to VCC; R1, C1 and the one-shot removed), IC28 a 74163, Q2 11.0592 MHz (`hardware/cards/video/kicad/v1.2/README.md`: proof 114/114, DRC 0 unconnected). The next revision (BACKLOG): the 6845 on I/O ports, PS/2, an IBM-monitor DB9, the graphics overlay and 8-dot characters |
| v1.3 | KiCad master 2026-10-22, superseded by V2.0 the same day | design only, not ordered | v1.2 plus **6 or 8 dots a character by one jumper** (JP2 DOTS, R15 4.7k pull-up): IC28 loads 8 or 10 on its carry (divide by 8 or 6), CHARCLOCK = NOT RCO (IC19/C), IC24 loads all eight EPROM bits, DOTS on EPROM A10 (two fonts: `firmware/video/chargen-v13.bin`) and on latch input 1D (`$D801` bit 0; the latch's LE tied high), Q2 12 MHz: 80 x 24 (6 dots) or 64 x 24 (8 dots), both 15.75 kHz / 60 Hz. **A 4-layer board routed from scratch**: In1 GND plane, In2 VCC plane, power never routed, signals 0.25 mm / 0.2 mm, vias 0.8/0.4 (the memory card v2.0's rules), v1.2's outline and placement (`hardware/cards/video/kicad/v1.3/README.md`, `build.sh`: proof 116/116, DRC 0 unconnected). The 6-dot mode's 6845 clock is low for 167 ns at 12 MHz (MC6845 minimum 160 ns: a faster grade advised). Next: the ROM reads `$D801` bit 0 and picks its table |
| V2.0 | KiCad master 2026-10-22 .. 2026-11-12 | design only, never built; removed 2026-11-18 (the git history has it) | v1.3 plus a **graphics layer** (8-dot mode: 512 x 192, a time-shared 62256 behind the window $D800-$DFFF, two pages), the **6845 and every register on I/O ports PA-PE** (the JP1 latch and the memory-mapped 6845 gone), **two PS/2 ports** on an ATmega328P (`embedded/video-ps2`) with an INT jumper; 218 mm, 4 layers, schematic and board generated from `v20_netlist.py` (both removed 2026-11-18) |
| V4.0 | KiCad master 2026-11-12 .. 2026-11-24 | design only, not ordered; was on the next PCB order (back in the V4.1's place since 2026-11-29; the V4.1 had taken it 2026-11-24); **held, not ordered (Ken, 2026-12-02)**, to be ordered later; FTDI silk tidied 2026-12-01 | the 6845 on VGA at 16 dots a count: 80 x 25 of 8 x 16, 640 x 400 graphics, registers on ports PA-PF, PS/2 keyboard and mouse; 250 mm, 4 layers ([video-v4.md](video-v4.md)) |
| V1.4 | KiCad 2026-11-30 | **ordered 2026-12-02 at JLCPCB, order Y65-2000765A (5 pcs), as routed without X2; not built yet**; routed 2026-11-30, the pre-order check without a failure | the V1.3 plus a **PS/2 keyboard**: the V4.0's PS/2 section (ATmega328P, `embedded/video-ps2`) on I/O ports PD / PE, keyboard only, polled (INT-EN jumper JP3 fitted off); $D801 latch bit 3 = 0 says so, and `ROM 2026-11-30` (not burned) reads it; the latch drives DATA only in a read (gated with -MEM-RD); JP1 removed (2026-11-30: the latch's free inputs, bits 1 and 4-7, on VCC); X2, the DB9, removed (2026-12-01): the video output is the RCA, J3 (composite); 220 x 114 mm, 4 layers, 24 ICs (`hardware/cards/video/kicad/v1.4/README.md`). Never in the machine with a V4: both answer at $D000 and both decode PD / PE |
| V4.1 | KiCad master 2026-11-24 .. 2026-11-29 | design only, not ordered; routed 2026-11-26; stopped 2026-11-29 (the V4.0 took its place on the order list, and is itself held since 2026-12-02) | the V4.0 with two headers for a second card that draws in its graphics RAM, and its 6845 (HD68B45SP) only written; 260 mm, 6 layers ([video-v4.md](video-v4.md) section 14) |

The v1.1 board as KiCad renders it, populated (`hardware/cards/video/kicad/v1.1/video-v1.1.kicad_pcb`, rendered
2026-10-27 by `tools/render_populated.py`, which gives each Eagle-converted part KiCad's standard 3D model in a copy of
the board: plain chips without markings; the RCA jack has no model and shows as its pads):

[![Video card v1.1, populated](images/video-v1.1-render-angled.png)](images/video-v1.1-render-angled.png "Open full size")

[![Video card v1.1, top](images/video-v1.1-render-top.png)](images/video-v1.1-render-top.png "Open full size")

[![Video card v1.1, bottom](images/video-v1.1-render-bottom.png)](images/video-v1.1-render-bottom.png "Open full size")

Beyond v1.1, `docs/system/OS-PLAN.md` decision 2 changes the architecture: **the next video card puts the 6845
registers on I/O ports** — PA = address register, PB = data register, with RS = IO-ADDR0 and no latch (V2.0 did,
removed 2026-11-18, never built; the V4 does, on PA-PF: section 7a) — so the card needs only its
2K of display RAM in the memory map and the whole -CS/RS/E problem of the memory-mapped interface goes away
(the E pulse becomes a function of -IO-RD/-IO-WR on those two ports). The memory map then has two jumper-only
variants (decision 4): A, video stays at $D000 (nothing to change on the cards today); B, video moved to $E000 with
the memory card's $D000 jumper set to RAM for a 36K TPA. Phase 4 of the plan pairs the card with a PS/2 keyboard
controller behind the console vectors. The review items 6.2/6.3/6.5 (character clock, HC levels, LPSTB) and the
crystal/C1 values belong in that redesign whichever interface it keeps.

## 7a. The next video card: V4

The card after V1 is the V4 (VGA, 80 x 25 characters of 8 x 16 dots, 640 x 400 graphics, registers on ports PA-PF,
PS/2 keyboard and mouse), on its own page: [Video card V4](video-v4.md). Two designs came between and were never
built: V2.0 (v1.3 plus a 512 x 192 graphics layer, the registers on ports, PS/2; designed 2026-10-22) and V3 (the
HD63484 ACRTC on VGA, 2026-11-11). Both were removed on 2026-11-18; the git history has them.

Beside it, the V1 line has one more card: the **V1.4** (2026-11-30, `hardware/cards/video/kicad/v1.4/README.md`), the
V1.3 with the V4.0's PS/2 keyboard on ports PD / PE, so that the machine as built gets a keyboard with the TV-rate
monitor and main's software. The V1.4 was ordered on 2026-12-02 (JLCPCB, Y65-2000765A, 5 pcs; not built yet); the
V4.0 is held, not ordered (Ken, 2026-12-02). Only one of them is ever in the machine at a time (both answer at $D000
and both decode PD / PE).

## 8. Software: the ROM's driver and bring-up with the `V` command (2026-09-25)

`ROM 2026-09-25` and later drive this card (`ROM 2026-10-21`, the 80 x 24 table below, is burned 2026-10-21 on the T48 (`minipro -p AT28C64B -u -P -w`, verify OK, read back and `cmp` identical)); the full description is
[`docs/programming/MONITOR.md`](../programming/MONITOR.md) section 11, the addresses are in
[`firmware/abi/README.md`](../../firmware/abi/README.md). In short:

- **Detection**: at reset the ROM writes $55 and $AA to $D000 and reads each back (the old byte restored); both must
  come back. A floating bus reads the `LDA`'s own operand byte ($00) instead, so an absent card is not mistaken for
  one. The result is `VIDPRES` ($0FF0) and the banner line `VIDEO CARD FOUND`.
- **No auto-start**: `VIDAUTO EQU 0` in `monitor.asm`, so reset never touches the CRTC or the screen. Set it to 1 and
  rebuild once the card works: reset then programs the CRTC, clears and turns mirroring on.
- **Mirroring**: while `VIDMIR` ($0FF1) is set, CHAROUT/UARTOUT (the console of the monitor, BASIC, Y1/OS and every
  program) also write each byte at the screen's cursor: CR, LF, BS, TAB, FF, wrap and scroll handled in software.
- **Geometry from the card** (from `ROM 2026-10-22`; in the tree's `ROM 2026-11-30`, not burned): after the probe the ROM reads the latch at
  $D801 and picks the columns and the CRTC's R0..R3 (`vmode`; `docs/programming/MONITOR.md` section 11):

  | $D801 bit 2 | bit 0 | Card | Screen, CRTC R0..R3 |
  |---|---|---|---|
  | 1 | either | V1.0-V1.2 (the card in the machine: a jumper on JP1 3-4 holds bit 2 high) | 80 x 24, 116, 80, 94, 9 (11.0592 MHz, 6 dots) |
  | 0 | 1 | V1.3 or V1.4, DOTS open | 80 x 24, 126, 80, 98, 10 (12 MHz, 6 dots, 15.75 kHz) |
  | 0 | 0 | V1.3 or V1.4, DOTS fitted | 64 x 24, 94, 64, 75, 8 (12 MHz, 8 dots, 15.79 kHz) |

- **Geometry**: 80 x 24 from $D000 (1,920 of the 2K), one byte a character, the
  driver storing ASCII with lower case moved up (right for the 2513-style set in the EPROM: glyph = ASCII bits 0-5);
  CRTC table 116, 80, 94, 9, 31, 6, 24, 27, 0, 7 for the 11.0592 MHz crystal, 6 dots a character, 8 lines a row
  (15.75 kHz, 60.1 Hz), the table the picture was proven with on 2026-10-21 (before `ROM 2026-10-21`: 126, 80, 98,
  10, 31, 6, 24, 28 for an assumed 10 MHz, 5-dot clock). Since `ROM 2026-10-22` the columns are the variable
  `VCOLSV` and R0..R3 come from one of three 4-byte tables (above).
- **Y1/OS**: `video [on|off|clear|init|probe]` (`/bin/video`, `os/man/video`).
- **Emulators**: `-V` prints the screen, `-W` logs CRTC writes, `-N` removes the card; `tests/video/emu.py`.

**Bring-up on the machine, in order** (written before the 6845 was fitted; steps 1-8 were done with the 6845 fitted
on 2026-10-21, Phase B in section 6; the monitor's `V?` lists the commands):

| Step | Type | Expect / what it shows |
|---|---|---|
| 1 | (reset) | `VIDEO CARD FOUND` under the banner; missing = the $55/$AA probe failed: `E D000` by hand, then this document's section 6 |
| 2 | `VS` | `VIDEO 01  MIRROR 00  CRTC 00  ROW 00  COL 00` |
| 3 | `VF55`, `VD` | 24 rows of `U` (the RAM as text over the serial line); `VFAA`, `VD`: `*` everywhere. Any other character = a stuck or crossed data bit in the upper 1K too ($D400-$D7FF was never tested by `video_ram_test.py`) |
| 4 | `VC`, `VW0000 HELLO`, `VW1700 LAST ROW`, `VD` | the text in rows 00 and 17; `B D000` shows the bytes ($48 $45 ...) |
| 5 | `VM1`, then any command, `VD`, `VM0` | the console's own output in the screen RAM, scrolled at the bottom |
| 6 | (6845 fitted, RS moved to A1, E fixed) `VR0E 12`, then `VR0E` | `12` read back from R14 (the cursor high byte, readable on every 6845; R12/R13 are write-only on Motorola's MC6845): the register interface works. `00`/`FF` = -CS, RS or E (section 4) |
| 7 | `VI` | the CRTC programmed from the ROM's table (`VR rr` reads back R14-R17 only on Motorola's MC6845; R12/R13 too on some second sources, `software/videomodel.h`); `VS` shows `CRTC 01`. Then a monitor on the RCA (the built card has no DB9 fitted): sync first (`VR00 5E`, `VR02 4B`, `VR04 1F`, `VR07 1B` to move it), then the text of step 4 |
| 8 | `VM1` | from here the console shows on the screen; the CRTC cursor follows (R14/R15) |
| 9 | (card debugged) | `VIDAUTO EQU 1`, rebuild the ROM, burn: the card starts at reset (`BACKLOG.md`) |

`VB aaaa bb ..` writes raw bytes anywhere in $D000-$DFFF (glyph codes, inverse video with bit 7, or the CRTC at
$D800/$D802); **never an odd address above $D800**: that is the JP1 latch, which drives the bus even on a write
(finding 6.4). The addresses are confirmed (2026-09-25): RAM $D000-$D7FF, 6845 $D800/$D802.

## 9. The gate-level model in the microcode emulator (2026-10-11)

`software/ucemu/y1ucemu -G v1.0` (also `--video-rev v1.0`; the debugger passes it with `python3 software/y1dbg
--video-rev v1.0`) replaces the behavioural card of `software/videomodel.h` with this card's bus path built from its
netlist, `hardware/cards/video/kicad/v1.0-fusion-export-2026-09-18/reports/netlist.net`, the way the ELF repository's
System-5 emulator builds its 6845 card. Without `-G` the emulator keeps the behavioural card, and its speed is
unchanged.

### 9.1 What is modelled

`software/gatemodel` (Python) reads the netlist, puts every pin the board connects differently from the schematic on
its board net (the "ONLY ON BOARD" groups of `reports/netlist-compare.txt`: IC1 pin 14 and IC2 pin 20 are on `+5V`;
the KiCad net names go back to the Eagle names this document uses), applies the jumper settings and the reworks as
netlist edits, and traces back from every control and address pin of the three bus devices:

| Part | On the bus path as |
|---|---|
| IC18 74S85 (as drawn; a 74LS85 on the card) | the block compare: A = SV3 (RN2 pull-ups, SV3 5-6 fitted), B = ADDR12..15, cascade A=B = /-VMA (IC20/F): BOARDSEL |
| IC20 74LS04 | /-VMA (section F), /ADDR11 (section E) |
| IC1 74ALS08 | E = N$1 AND N$4 (A), BOARDSEL AND ADDR11 (B), AND ADDR0 (C: the latch), ADDR11 AND /A0 (D: the 6845) |
| IC19 74LS00 | -CS of the 6845 (A), -CER of the RAM (B) |
| IC27 7416 | /A0 (D), the latch's -OC (E), the one-shot's discharge (F) - open collector, no pull-ups |
| IC26 74LS86 | N$1 = -MEM-RD XOR -MEM-WR (C) |
| R1/C1 | the E one-shot: N$4 keeps the level it had before the strobe for the length of the access |
| IC15 IDT7134 | bus device: the right port (-CER, -OER = -MEM-RD, R/-WR = -MEM-WR, A0R..A10R = ADDR0..10, A11R grounded) |
| IC17 MC6845 | bus device: -CS, E, R/-W = -MEM-WR, RS; its register file stays behavioural (`videomodel.h`: R14-R17 read back, the rest read 0, the address register is write-only) |
| IC2 74LS373 | bus device: drives DATA0..7 while -OC is low, from its D inputs (JP1, all open: they float and read as 1) |

The trace refuses to build a card whose bus path reaches a part with no model, a bus data line or a device's own
output. IC21-IC25 and IC28 (dot clock, character clock, character pipeline, character generator) are checked to be
off it and are not simulated: the picture stays with `tools/vidsim.py`, as before. Since no data line feeds the
decode, the decode is a pure function of ten bus inputs (ADDR0, ADDR1, ADDR11, ADDR12..15, -VMA, -MEM-RD, -MEM-WR):
the gates are evaluated once for each of the 1024 combinations, in three-valued logic (0, 1, X; a floating TTL input
reads 1, a floating NMOS or CMOS input X; a chip on a rail with no source drives nothing), and written into
`software/ucemu/videogate.h`. Each microcode step looks its decode up, so the card is evaluated every step, with or
without a strobe.

### 9.2 Revisions and reworks

The reworks are data in `software/gatemodel/video.py`, each with the document it comes from; `y1ucemu -G list`
prints them.

| Edit | What | Source |
|---|---|---|
| jumper SV3 5-6 | the block $D000 | section 3.1, the card's README |
| short `+5V` to `VCC` | the rail wire of 2026-09-21 | section 3.7, `hardware/cards/video/README.md` |
| lift IC17 pin 24, wire it to IC15 pin 41 | RS from ADDR0 to ADDR1 | `hardware/cards/video/docs/fix-6845-register-select.md` |
| lift IC1 pin 13, wire it to VCC | the fix that document warns against (/A0 tied high) | the same, "Don't do that" |

| `-G` | The card |
|---|---|
| `v1.0` | as fitted: the rail wire, a 6845 with RS on A1 - what the ROM's driver and `videomodel.h` assume |
| `v1.0-no6845` | as in the machine until 2026-10-21: the rail wire, the 6845 socket empty |
| `v1.0-no-rs` | `v1.0` without the RS fix: a 6845 fitted as drawn |
| `v1.0-no-5v` | `v1.0-no6845` without the rail wire: the card on the bench on 2026-09-18 |
| `v1.0-drawn` | neither rework, a 6845 fitted |
| `v1.0-a0fix` | the rail wire and the wrong fix |

### 9.3 What it shows

- **The card as fitted behaves as the behavioural model.** `tests/video/gate.py` runs the monitor's video unit (VS,
  VC, VW, VB, VF, VD, VR, VI, VM1), Y1/OS's `video` command and the bring-up programs (`vram`, `crtcreg`, `testcard`,
  `vstress`, `estrobe`) with both cards: the console output, the screen, the CRTC registers, the step counts and the
  disk are identical, and there are no bus events, except `crtcreg`'s two deliberate reads of the JP1 latch, which
  report its floating inputs.
- **Without the RS fix the data register is unreachable**, as section 4 and the fix document say: `VR0E 12` writes
  $12 into the address register, `VR0E` reads $FF (nothing drives the bus: the address register is write-only), R14
  is never written, and `crtcreg` prints `BAD` for R14, R15 and the repeat. With the socket empty (`v1.0-no6845`)
  `crtcreg` prints the same; only the events tell the two apart ("socket empty" against "read with RS = 0").
- **Without the rail wire the write-through fault comes back**: with IC1, IC2 and RN2 on a rail with no source, the
  three open SV3 inputs follow it, IC18's compare is undefined in every block with ADDR13 = 0 (0, 1, 4, 5, 8, 9, C,
  D), and so is -CER at ADDR11 = 0. A write to $9010 lands in the display RAM at $D010. The bench saw blocks 0 and 9
  (and not block 1, the control in `tools/alias_min.py`): which way an undefined select falls is analog; the model
  takes it as selected and reports it.
- **The wrong fix is a bus fight**: a read of $D801 has the 6845's data register and the latch on DATA0..7 together.
- **The latch drives on -VMA alone** (finding 6.4 is wider than writes): its -OC has no strobe term, so in every step
  whose address bus shows an odd address in $D800-$DFFF, IC2 drives DATA0..7, read or write or neither. The
  microcode asserts -VMA in every step, so any step with such an address in the selected register while another
  source drives the data bus is a fight; `-G` reports it as contention. None of the programs `tests/video/gate.py`
  runs does it.

### 9.4 What is not modelled

Timing: the E pulse is taken as long enough for every access and C1 as recharged between accesses (finding 6.1 is
a timing question: the pulse width, and whether the input current alone recharges C1 at run speed); a strobe held
over several steps gives E in each of them. The display side (the 6845's counters, the character pipeline) is the
picture model's. V1.1's netlist is not wired in (it is not built); the instruction-level emulator keeps the
behavioural card.
