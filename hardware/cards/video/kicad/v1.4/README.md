# video-v1.4 — design note: V1.3 with a PS/2 keyboard (2026-11-30)

**Ordered 2026-12-02 at JLCPCB, order Y65-2000765A (5 pcs); not built yet.** Decided 2026-11-30 (section 6); routed 2026-11-30, pcb-check without failures (again after the silk changes and JP1's removal, 5e829a66, and after X2's removal, 3e01f81c); X2, the DB9, removed 2026-12-01 ("X2 removed", below), so the board as ordered has no DB9. The files sent are in `order-2026-12-02-rev1.4/` (the gerber zip, the placement and schematic PDFs, the parts list and the pcb-check report), recorded in `FABRICATED.md` beside this README (section 7). V1.4 is the V1.3 card (`../v1.3/`: the DOTS jumper,
80 x 24 or 64 x 24 on a TV-rate monitor, 4 layers, the 2K window at $D000, the 6845 at $D800 / $D802 and the
read-back latch at $D801, JP1 on V1.3) with a **PS/2 keyboard**, so that the machine has a console of its own: the screen it already has,
and a keyboard in place of the serial terminal. The choices are settled (section 6).

## 1. The circuit: the V4.0's PS/2 section

The V4.0 card (`../v4.0/`, `docs/cards/video-v4.md`) carries the PS/2 section designed for the V2.0 card
(2026-10-22, reviewed twice): an ATmega328P does the PS/2 protocol and the scan-code translation, and hands the CPU
finished ASCII through latches, so the CPU never waits for it. The firmware is `embedded/video-ps2` (5,838 bytes,
compiled by `make check`; run on no hardware yet). V1.4 takes that section as it is, with the same parts, nets and
firmware, so that one design and one sketch serve both cards and any fault found on one is fixed for both.

| Part | V4.0 ref | Job |
|---|---|---|
| ATmega328P-PU (Uno bootloader burned before fitting), 16 MHz crystal, 2 x 22 pF | IC41, Y1, C50, C51 | the PS/2 protocol, set 2 to ASCII, the queue (64 bytes) |
| 74LS374 | IC42 | the data latch: the next byte, read with IN PE |
| 74HCT374 | IC43 | the command latch: OUT PD (keyboard LEDs, reset, interrupts on / off) |
| 74LS244 | IC44 | the status, IN PD: bit 0 FULL, 1 SRC, 2 BUSY |
| 74HCT74 | IC45 | the FULL and BUSY flags |
| 74HCT08 | IC9 (shared there) | INTREQ AND FULL; the -RESET buffer; FULL's clear (IN PE or -RESET) |
| 7416 | IC46 | open collector: the ATmega's reset from the bus -RESET, and -INT |
| Mini-DIN-6 (Same Sky MD-60SM), 0.5 A PTC | J2, F1 | the keyboard and its +5 V |
| 6-pin header | J4 | FTDI: the bootloader and a debug console at 38400 |
| 2-pin header | JP1 there (JP3 on V1.4: JP2 is the V1.3's, and V1.3's JP1 was the latch's header, removed on V1.4) | INT-EN: fitted, the card may drive -INT |
| 10k x 4, 4.7k x 5, 100 nF | R11-R19, C52 | reset, LDDATA / RDCMD pull-ups, INTREQ pull-down, the PS/2 lines' pull-ups, DTR auto-reset |

**Keyboard only, or the mouse jack too.** The firmware serves two ports. With the mouse jack left off, its two lines
keep their 4.7k pull-ups (INT1 must not float) and the firmware's mouse reset at start simply gets no answer: the
keyboard works, and the sketch needs no change. Fitting the mouse jack as well (the V4.0's J3) costs one more Mini-DIN, two resistors and 14 mm
of front edge, and gives the mouse that `/bin/paint` and the desktop use on the V4 line. Since nothing on the V1
line draws, keyboard only is the plain choice, and the one taken (section 6).

**Anything simpler?** A keyboard alone can be read without a processor: an 11-bit shift register clocked by the
keyboard's clock, a bit counter, a flag and a read buffer (five or six chips), and the scan codes translated by the
ROM. It was considered and is not proposed:
- the CPU gets raw set-2 scan codes: the ROM needs the translation table, the shift, Ctrl and Caps Lock state and the
  break codes, a few hundred bytes, and the ROM had 30 bytes free in the monitor half and 90 in BASIC's;
- it can only receive: no Caps Lock LED, no keyboard reset, no parity check and no recovery from a broken frame;
- it is a third design, where the ATmega section is already drawn, reviewed and modelled in the emulators.

## 2. How the CPU sees it: the I/O ports PD and PE

V1.3 has no I/O ports: everything is in its window. The keyboard could go in the window or on ports.

**Proposed: the ports, exactly as on the V4.0.**

| Port | IN | OUT |
|---|---|---|
| PD | PS/2 status: bit 0 FULL, 1 SRC (0 keyboard, 1 mouse), 2 BUSY | PS/2 command |
| PE | PS/2 data (only after IN PD showed FULL = 1) | - |

The bus already carries what this needs to the card's connector, unused on V1.3: IO-ADDR0..3 (C7..C10), -IO-RD
(B25), -IO-WR (B26), -INT (C13). PA..PC and PF stay unused on V1.4 (the V4.0 has its 6845 and control registers
there, but the two cards both answer at $D000 and both decode PD / PE, so they are never in the machine together).

The decode is the V4.0's, cut down to the two ports: a **74LS138** with IO-ADDR0..2 on A..C, IO-ADDR3 on G1 and
-G2A / -G2B on GND gives -PSEL_D (Y5) and -PSEL_E (Y6); a **74LS32** ORs them with the strobes: -RD_PD (the status
'244's enable), -WR_PD (the command latch's clock and BUSY's set) and -RD_PE (the data latch's enable and FULL's
clear). The fourth OR gate gates the $D801 latch (below). The P8 / P9 outputs (the memory card's CompactFlash) and the rest are left open.

**Why not the window.** Every odd address of the upper half ($D801, $D803, ... $DFFF) is the $D801 latch and every
even one the 6845 (RS on ADDR1): there is no free address there without narrowing both decodes with more address
bits, which changes the V1.3's select logic (IC1, IC19, IC27) and the ROM's probe, and puts the keyboard where no
other card has it. On the ports, the keyboard is where the V4.0 has it, the same `INP PD` / `INP PE` code reads it,
and nothing of the V1.3's window changes.

**The card says it has a keyboard.** A V1.0-V1.3 card has nothing on PD / PE, and a port that no card drives reads
the bus as it floats, so the ROM must not read PD unless the card is a V1.4. The $D801 latch has room: V1.3 ties
**bit 2** to GND (a V1.3 or later) and reads DOTS on **bit 0**; V1.4 ties **bit 3** (latch 4D, IC2 pin 8, JP1 pin 6
on V1.3) to GND as well: **bit 3 = 0, a keyboard on PD / PE**. The built V1.0 card reads bit 3 = 1 (JP1 pin 6 open,
the input floats high), as an unbuilt V1.3 would.

**The latch drives the bus in a read only (decided 2026-11-30).** On V1.0-V1.3 the latch IC2's -OC is N$16, IC27/E's
open collector (pulled up by R13), decoded from the address and -VMA with no strobe (the V1 card's review, finding
6.4): the latch drives DATA in a write to its addresses too, and for a moment whenever the address bus passes through
them. V1.4 ORs N$16 with -MEM-RD in the decode's fourth OR gate (IC30/D) and takes the latch's -OC from its output
(LATCHOE#). The OR goes after the 7416, with R13 kept on N$16, the gate's input: before the 7416 the gate would have to
be an AND of the select with MEMRD (an inverted strobe, a part more), and N$16, the open collector with its pull-up,
stays exactly as V1.3 draws it. The LS input on the pulled-up open collector is the same load the latch's -OC was.

**Polled or interrupt.** Polled. The ROM's console routines poll the UART today and poll the keyboard the same way
(below); Y1/OS takes its console through the ROM. The interrupt circuit stays on the board as on the V4.0 (one AND
gate, one open-collector gate and the INT-EN jumper, fitted off), so that a later interrupt-driven console needs no
new board.

**The software.** The V4 line's ROM (`video-v4-software`, since 2026-11-10) already reads this keyboard: `kbst` (IN PD
bit 0), and `const`, `uartin` and `uartinne` take a waiting key before the UART. On main, for V1.4:
- `kbst` tests VLATCH bit 3 (and VIDPRES) instead of the V4's card ID; the rest is the V4 code unchanged. Written
  2026-11-30 (`ROM 2026-11-30`, not burned; `firmware/rom/README.md`): `kbst` is 26 bytes at $FFA2-$FFBB and the
  monitor half holds 4,093 of its 4,096 bytes (it had 30 free); `docs/programming/MONITOR.md` section 11. The output side
  needs nothing: the screen driver is the V1.3's (`ROM 2026-10-22`).
- the emulators: main's card model (`software/videomodel.h`) gets a V1.4 card, Y1VID_CARD=v1.4: the V1.3 window and
  the PS/2 ports, whose queue and `Y1VID_KBD=stdin` are the V4 model's (on `video-v4-software`), brought across.
- Y1/OS, BASIC and the commands: nothing; they take the console through the ROM's vectors.
- the firmware: none, if the mouse jack is left off or fitted (section 1).

## 3. The board

**What it adds:** nine ICs (ATmega328P, 74LS374, 74HCT374, 74LS244, 74HCT74, 74HCT08, 7416, 74LS138, 74LS32), a
crystal, one Mini-DIN-6 (two with the mouse), the PTC, the FTDI header, the INT-EN jumper, nine resistors,
three small capacitors and nine bypass capacitors. The V1.3 has fifteen ICs: V1.4 has twenty-four.

**It does not fit the V1.3's outline.** The V1.3 board is 177.8 x 114.0 mm and its parts fill it: the free space is
about 30 x 45 mm between the clock section and the character generator, and a strip by the 6845. The new section
needs about 2,700 mm² of parts and twice that with room to route. Proposed: **the board made longer**, to about 220
mm (the height stays 114 mm, the card cage's; the V4.0 is 250 mm long), the V1.3's section placed as it is and the
PS/2 section in the new length, routed again from scratch on the same four layers (In1 GND, In2 VCC). The final
length comes from the placement.

**The front edge** (the right-hand edge, the bus connector X1 on the left) has the RCA socket (J3,
`COMPOSITE`) at the top, the card's one video output (the DB9 above it, X2, was removed on 2026-12-01); the keyboard
jack (and the mouse's) go below it, right-angle, the opening facing off the board; the power LED
stays at the bottom corner. The FTDI header goes at the bottom edge beside the ATmega, the INT-EN jumper beside it.

**The layout rules apply in full**: V1.4 is a new board. The V1.3's silkscreen is the Eagle conversion's, drawn to be
read lying flat and with labels under the parts (its DRC lists 199 silk-over-copper items). V1.4's silk is written
afresh: every text at KiCad angle 270 (upright with the card standing in the backplane), every reference and value
beside its part, never under it, IC types (`IC30 74LS138`), resistor and capacitor values, the crystals' frequencies,
the jumpers' and LEDs' functions (DOTS, INT-EN, PWR), the jacks' (KEYBOARD, COMPOSITE), and `YACC1 Video Card V1.4` with
`cottageworker.com` along an edge. Bypass capacitors on 0.1-inch (2.54 mm) lead spacing.

**How it is built.** V1.3's board comes from the converted Eagle schematic with `gen_v13.py`'s changes on top; the
silk rules and pcb-check's label checks are what the V4.0's tooling already meets. Proposed: V1.4 drawn the V4.0's
way, a `v14_netlist.py` (the V1.3's circuit, written out from its netlist and checked pin for pin against it, plus
the PS/2 section from `v40_netlist.py`) and a `gen_v14.py` / `build.sh` from the V4.0's (schematic, placement, silk
placer, Freerouting, checks, the order's files), with the PS/2 jacks rendered fitted.

## 4. What it costs

| | |
|---|---|
| ICs | +9 (15 -> 24); every one a part the V4.0 already uses |
| Other parts | crystal, Mini-DIN-6 (x1 or x2), PTC, 6-pin and 2-pin headers, 9 resistors, 3 small capacitors, 9 bypass capacitors |
| Board | about 220 x 114 mm, 4 layers: longer than the V1.3, so a little dearer |
| Firmware | none: `embedded/video-ps2` as it is (an ATmega with the Uno bootloader, flashed through the FTDI header) |
| ROM | `kbst`, `const`, `uartin`, `uartinne`: `ROM 2026-11-30`, not burned (`kbst` 26 bytes at $FFA2-$FFBB; the monitor half 4,093 of 4,096) |
| Emulators | a V1.4 card in `software/videomodel.h` (the V4 model's PS/2 queue), both emulators |
| Board tooling | `v14_netlist.py`, `gen_v14.py`, `build.sh` from the V4.0's; the V1.3 circuit checked against its netlist |
| Tests (`make check`) | the netlist's own checks; a `v14_netsim.py` as `v40_netsim.py` (the port decode, FULL / BUSY, the data latch at the parts' delays); the V1.4 card in `tests/video` on both emulators (a key in, the ROM's console out); the sketch already compiled |
| Before an order | pcb-check `--layers 4 --tests` (done; ordered 2026-12-02) |

## 5. Against the V4.0

The V4.0 has this keyboard already, with VGA, 80 x 25, a graphics layer and the mouse; it was to be on the same
order, and is held, not ordered (Ken, 2026-12-02).
V1.4 is for the TV-rate monitor and the V1 line's software as it is on main: a keyboard for the machine as built,
without waiting for the V4 line. If the V4.0 replaces the V1 card in the machine, a V1.4 is not needed.

## 6. Decided (2026-11-30)

| # | Question | Decided |
|---|---|---|
| 1 | Build V1.4 at all, beside the V4.0? | **Yes, on the next order**, with the V4.0 (ordered 2026-12-02; the V4.0 held) |
| 2 | Keyboard only, or the mouse jack too? | **Keyboard only**: the mouse jack (the V4.0's J3) left off, its two pull-ups kept; the firmware unchanged |
| 3 | Ports PD / PE, or addresses in the window? | **The I/O ports PD / PE, as the V4.0** |
| 4 | Polled, or by interrupt? | **Polled** (the default): the interrupt circuit fitted, its INT-EN jumper off |
| 5 | A longer board, or the V1.3's 177.8 mm packed? | **About 220 mm**, the length from the placement |
| 6 | The V4.0's tooling, or the converted V1.3 schematic? | **The V4.0's tooling**: `v14_netlist.py`, `gen_v14.py`, `build.sh` |

## 7. The board (2026-11-30): placed and routed; ordered 2026-12-02

**Ordered 2026-12-02 at JLCPCB, order Y65-2000765A, 5 pcs**, by `pcb-check --archive` from the board at f1d02a88
(zip SHA-256 4b61a87f6e0c...): the files sent are in `order-2026-12-02-rev1.4/`, the order in `FABRICATED.md`. Not
built yet. Laying the MD-60SM and the RCA on the 1:1 print (below) was not recorded as done before the order: do it
when the parts are in hand, before soldering.

The circuit, the schematic and the routed board are drawn the V4.0's way:

| File | What it is |
|---|---|
| `v14_netlist.py` | the circuit: the V1.3 card's nets written out from `../v1.3/reports/netlist.net` (its net names and pin numbers), the changes below, the decode and the PS/2 section with the V4.0's nets; `python3 v14_netlist.py` runs its three checks |
| `gen_v14.py`, `build.sh` | the schematic, the project rules, the board, the silkscreen, the checks; `PLACE=1 ./build.sh` stops after the placement, `./build.sh` routes with Freerouting, runs the reports and the checks and writes the order's files; `SILK=1 RELABEL="REF"` places those parts' labels again on the routed board |
| `video-v1.4.kicad_sch` + seven sheets | Bus, CRTC and RAM, Clock, Text, Video out, PS2, Power |
| `video-v1.4.kicad_pcb` | the routed board |
| `gerbers/`, `video-v1.4-gerbers.zip`, `video-v1.4-jlcpcb-order.txt` | the order's files and its parameters (the parameters file's own header still says NOT ORDERED: `gen_v14.py fab` writes it; the order is in `FABRICATED.md` and `order-2026-12-02-rev1.4/`) |
| `pcb-check.ini` | pcb-check's settings for this board |
| `reports/` | netlist, ERC, DRC, the netlist proof, the schematic PDF, the renders (top and bottom, the PS/2 jack fitted) |
| `video-v1.4-placement.pdf` | the placement drawing (outline, bodies, silkscreen) |
| `BOM.md` | the bill of materials, from `v14_netlist.py` |
| `../../../../../firmware/video/chargen-v13.bin` | the character EPROM's image (IC25, a 2732): the v1.3's, unchanged, both fonts with DOTS on A10 (`firmware/video/README.md`); written by `tools/vidsim.py chargen --card v1.3`, not burned |

**The circuit.** 84 parts (85 until X2 was removed, 2026-12-01; 86 until JP1 was, 2026-11-30), **24 ICs**: the V1.3's fifteen with their references, and nine new ones - IC29
74LS138 and IC30 74LS32 (the decode of PD and PE), IC31 ATmega328P, IC32 74LS374 (data, IN PE), IC33 74HCT374
(command, OUT PD), IC34 74LS244 (status, IN PD), IC35 74HCT74 (FULL, BUSY), IC36 74HCT08, IC37 7416. The keyboard
jack J2 (MD-60SM) with F1, the FTDI header J4, the INT-EN jumper JP3, Y1 16 MHz, R16-R24, C41-C43; one 100 nF per
IC (C30 is IC2's: the V1.3 had fourteen for fifteen ICs, C31-C39 the new ICs', C40 the ATmega's AVCC). The V1.3's
other parts are now KiCad's own symbols and footprints (DIP sockets, axial resistors, 2.5 mm disc capacitors, pin
headers); the RCA keeps the V1.x card's footprint, X1 is the blank V3.2 card's. Two V1.3 parts
are renamed: the RCA jack U$3 is **J3**, the power LED PWR0 is **LED1** (the pin-for-pin check maps the names).

The changes to the V1.3 circuit, and the only differences the pin-for-pin check allows (466 pins of 47 parts; JP1 and X2, the V1.3's 48th and 49th, are removed):

| Pin | V1.3 | V1.4 |
|---|---|---|
| IC2 pin 8 (latch 4D, bit 3) | N$12 = JP1 pin 6 | GND: bit 3 = 0, a keyboard on PD / PE |
| IC2 pins 4, 13, 14, 17, 18 (latch 1D, 5D-8D: bits 1, 4-7) | N$14, N$10, N$9, N$8, N$7 = JP1 pins 2, 8, 10, 12, 14 | VCC: they read 1, as with JP1 bare (2026-11-30) |
| JP1 (2x7: the latch's free inputs, VCC on 3, GND on 5) | fitted | removed (2026-11-30) |
| X2 (the DB9: 7 video, 8 HSYNC, 9 VSYNC, 1 GND) | fitted | removed (2026-12-01); its three nets keep their other pins and feed J3 |
| IC2 pin 1 (the latch's -OC) | N$16 (IC27/E, R13) | LATCHOE# = N$16 OR -MEM-RD (IC30/D): the latch drives DATA in a read only |

The new parts join the V1.3's nets only on VCC, GND, DATA0-7, -RESET, the bus pins V1.3 left unused (IO-ADDR0-3,
-IO-RD, -IO-WR, -INT) and the latch's gate (N$16, -MEM-RD). Two values differ from V1.3's: C16 47 uF (was 10 uF; the V2.0 design's review), IC28 a 74F163A
(the V2.0 design's review R3-1; V1.3's value said 74163).

**The board.** 220.0 x 114.0 mm (V1.3: 177.8 x 114.0), the blank V3.2 card's X1 in V1.3's place, 4 layers (In1.Cu
GND, In2.Cu VCC, as V1.3). Eight columns of sockets, 18.5 mm apart (11 mm between two 300-mil sockets' pin rows), a
capacitor beside every VCC pin; from the bus connector: the text RAM (turned: its CPU port towards X1) and the block
select, SV3 and RN2 under them; the code latch, the bus gates and the $D801 latch (JP1 under it until 2026-11-30); the 6845, the XORs,
the delays; the 2732, the shifter and the dot counter, JP2 (DOTS) under it; the crystal, the oscillator and the
divider, SV4 under them; the port decode and the PS/2 gates, JP3 (INT-EN) under them; the PS/2 latches; the 7416 by
the front edge, the ATmega (turned: its PS/2, crystal and serial pins towards the front), J4 (FTDI) under it. The front edge:
the RCA (J3 COMPOSITE) at the top, where V1.3 has it (the DB9 above it until 2026-12-01), the keyboard jack below it with its opening on the edge, the
power LED at the bottom corner. Jumpers and headers stand at the bottom edge.

Every silkscreen text is at angle 270 (upright with the card standing in the backplane) but the board's name and
`cottageworker.com`, one line at angle 0 (up a side edge with the card standing) along the top edge as drawn:
"YACC1 Video Card V1.4  cottageworker.com", 1.5 mm high (0.225 mm strokes), x 60-110 mm, its ink 0.6 mm inside the
edge and clear of the sockets' end walls below it. The placement drawing is made from a copy of the board moved 12 mm
on the sheet, so that the sheet's frame no longer lies over the board's top edge and this line; every reference
has its type or value beside it, outside the part's socket or body; the jumpers' positions are labelled (SV3's
address lines, SV4 1-2: 12MHz / 2-3: 6MHz, JP2 `DOTS: ON=8` over `OFF=6`, JP3 ON: -INT), J4's pins by name (pin 1 `GND BLK`: the FTDI cable's black wire), the LED PWR,
the jacks KEYBOARD (PURPLE) and COMPOSITE (the RCA jack J3, its value field on the silk).

**Checks (PLACE=1, before JP1's removal; since then 152 nets, 152 of 152 and 167 key connections, below):** `v14_netlist.py` (every pin accounted for, the V1.3 part as above, 135 key connections);
the schematic's netlist = `v14_netlist.py` (157 nets); ERC no findings; the placement check (no courtyards overlap,
every DIP socket's outline clear: closest 0.40 mm, the ATmega's and Y1); `gen_v14.py verify` 164 key connections on
the schematic and the board's pads; the board's netlist = the schematic's (157 of 157). `tests/video/v14_netsim.py`
(the bus side as a circuit, four corners): 36 runs PASS; the latch drove DATA 24 times, every one inside a read of its
addresses (a write to them, an I/O cycle at $D801 and the address bus moving: none); 30 of 30 wiring faults noticed,
the latch gate's -MEM-RD input on GND, on VCC and on -MEM-WR and its decode input on GND among them.

**The route (2026-11-30).** `./build.sh`, the placement unchanged: four Freerouting runs (1.9, one per component
order, 4 minutes), the planes not routed (GND and VCC reach their pads through In1 and In2 only):

| Order | Unrouted | Vias | Track | Copper DRC |
|---|---|---|---|---|
| 0 | 0 | 100 | 11.92 m | 5 clearance |
| 1 | 2 | 95 | 11.87 m | 3 clearance, 4 shorting |
| 2 | 2 | 114 | 11.86 m | none |
| **3 (kept)** | **0** | **86** | **12.05 m** (F.Cu 5.12, B.Cu 6.93) | **none** |

Each plane is one piece (X1's supply pins, SV3's and JP1's GND and VCC pins connected solid; JP1 is gone since 2026-11-30). After the route J2's
label was placed again, above its legend (`J2 KEYBOARD (PURPLE)`): beside the jack's top the jack's body covered it in
the render with the parts fitted. No track moved.

**The connectors' and J4's silk (2026-11-30).** The RCA jack reads `J3 COMPOSITE` (it read `J3 RCA`), the value in
`v14_netlist.py`, shown on the silk through the footprint's own value field (as X1's); the schematic and the board
follow it, and the BOM's line reads COMPOSITE beside its RCA footprint. The DB9 read `X2 TTL 5151` from that day until
X2 was removed (2026-12-01, below). J4, the
FTDI header: the two lines `PIN 1 GND: BLACK` and `PIN 3 VCC: NC` beside it are gone, and pin 1's name reads
`GND BLK`. JP2 reads `DOTS: ON=8` with `OFF=6` on the line below, under ON=8 (it read `DOTS: ON=8`: the jumper off gives 6 dots
a character). `SILK=1 RELABEL="..." ./build.sh` placed those labels again, at 270; the other texts and every copper,
mask, outline and drill file are as they were (only F_Silkscreen differs in the gerbers).

**JP1 removed (2026-11-30).** JP1, the 2x7 header the V1 cards carry under the $D801 latch, brought the latch's free
inputs out: bit 1 (IC2 pin 4) and bits 4-7 (pins 13, 14, 17, 18), with VCC on pin 3 and GND on pin 5. Nothing reads
those bits: the ROM reads bit 0 (DOTS), bit 2 (`vmode`) and bit 3 (`kbst`). The header is gone and the five inputs are
tied to VCC, so they read 1 as they did with JP1 bare; the latch reads $F3 with DOTS open, $F2 with it fitted, as the
emulators' V1.4 model already has it (`software/videomodel.h`). They go straight to VCC, with no resistor: a 74LS
input is a Schottky diode input, which may be tied to VCC (the series resistor of the old rule is for standard TTL's
multi-emitter inputs), and the same latch's LE (pin 11) is tied straight to VCC on V1.3 and V1.4 already.

**X2 removed (2026-12-01).** X2, the DB9 the V1 cards carry above the RCA, was the TTL video output: pin 7 the dots
(IC27/A), 8 HSYNC and 9 VSYNC straight from the 6845, 1 GND. Its label named a monitor it could not drive: an IBM
5151 runs at 18.432 kHz and 50 Hz only and wants VSYNC low-going on pin 9, and this card makes 15.75 kHz (DOTS open)
or 15.79 kHz (fitted), 60 Hz, with the 6845's high-going VSYNC, so a 5151 would not lock, and a fixed-frequency
monitor driven so far off its line rate risks its horizontal output stage. The card's video output is the RCA, J3:
the dots and both syncs combined, for a TV-rate composite monitor. X2 is gone, and nothing went with it: its three
signal nets keep their other pins and still make J3's signal - N$82 (VSYNC, IC17.40 to IC27.3), N$83 (HSYNC, IC17.39
to IC27.5) and N$86 (the dots, IC27.2 to R11.2) - and its GND pins (1, and the shell tags G1 / G2) reached the planes
with no track. IC27/A-C, R11 and R12 stay.

On the routed board (`gen_v14.py x2`, then `gen_v14.py planes` and `SILK=1 RELABEL="X2" ./build.sh`): X2's footprint
(11 holes: nine 1.02 mm pins and the two 3.30 mm shell tags) and the 12 track segments that served it alone, no
vias, removed - each stub cut back, segment by segment, to the pad of the part that still needs the net (IC27.3,
IC27.5, R11.2): 6 on N$82 (B.Cu), 4 on N$83 (F.Cu), 2 on N$86 (B.Cu); 0 unconnected after. Both planes filled again
(each one piece). No other track, via, part or text moved (the silk pass with `RELABEL="X2"` places no label: X2's,
`X2 TTL 5151`, was its footprint's value field and went with it).

On the routed board (`gen_v14.py jp1`, then `gen_v14.py planes` and `SILK=1 RELABEL="JP2" ./build.sh`): JP1's footprint
(14 plated holes) and the 13 track segments of its five nets (IC2 to JP1, no vias) removed; the five pads on VCC,
which they reach through the In2 plane as every VCC pin does; both planes filled again (each one piece; a refill
redraws a plane's outline by hundredths of a millimetre all over, so In1 and In2 differ throughout in the gerbers).
No other track or via moved, and no other part or label (JP1's reference, its `LATCH $D801` and the two lines
`2=BIT 1, 8-14=BITS 4-7` / `3=VCC, 5=GND` went with it). build.sh: ALL CHECKS PASS - 85 parts, 152 nets, the board's
netlist = the schematic's (152 of 152), DRC 0 unconnected, no copper finding, schematic parity 0, the cosmetic counts
as before, ERC no findings, `gen_v14.py verify` PASS (167 key connections), 790 plated holes.

**The routed board's checks** (since X2's removal, 2026-12-01; `SILK=1 RELABEL="X2" ./build.sh`: ALL CHECKS PASS):
DRC 0 unconnected, no copper finding, schematic parity 0; the rest is cosmetic, the library outlines of the
connectors (silk_edge_clearance 6: X1 and J3 over the edge; silk_over_copper 8: X1's mounting-hole circles, J3's
outline over its pads; lib_footprint_mismatch 1: X1, the blank card's copy; 8 and 10 while X2 was there). ERC no
findings; 84 parts; the board's netlist = the schematic's (152 of 152 since JP1's removal; 157 before); placement and
sockets clear; `gen_v14.py verify` PASS (167 key connections: X2's six replaced by the kept pins of its three nets;
164 before JP1's removal, no track on GND or VCC); 779 plated holes. The top render shows every reference and value
readable with the parts fitted (X1 has no 3D model and shows as its outline).

**The 1:1 print** (2026-12-01): `video-v1.4-1to1.pdf`, US Letter portrait, the card standing as in the backplane,
written by `build.sh` (`gen_v14.py geom`, then `print_1to1.py`, both from the I/O card V1.2's; slots drawn as their
outlines). Print it at 100 %, measure its two 100 mm bars, and lay on it the keyboard jack J2 (MD-60SM: 6 pins of
1.00 mm holes, three shield slots, the face on the front edge) and the RCA jack J3 (four 2.54 mm holes); the sheet
lists what the board has for each.

**pcb-check, after X2's removal** (`pcb-check video-v1.4.kicad_pcb video-v1.4-gerbers.zip --layers 4 --tests`,
pcb-check 2f642bc, 2026-12-01, finished 09:55, at 3e01f81c): **no failures, 1 warning** (BODIES: J3, below); the
system's tests (`make && make check`) PASS; NETLIST 152 of 152; COPPER and INDEPENDENT (779 plated and 2 unplated
holes, 693 pads, 152 nets) no shorts or opens; DAMAGE 16 of 16 noticed; COMMITTED as 3e01f81c; LAYOUT PASS (the panel
parts at the right edge: X2's warning went with it); DRC 0 errors. Notes as below.

**pcb-check before it** (2026-11-30 22:03, at 5e829a66: after the silk changes and JP1's removal above; report
`pcb-check/orders/reports/yacc1-video-v1.4.txt`):
**no failures, 1 warning**; the system's tests (`make && make check`, with `tests/video/v14_netsim.py` and
`tests/video/kbd.py`) PASS; NETLIST 152 of 152; COPPER and INDEPENDENT (790 plated holes, 704 pads, 152 nets) no
shorts or opens; DAMAGE 16 of 16 noticed. The run before it, at db053720, failed only in the tests: the native
assembler's transcripts list `monitor.asm`'s size, which JP1's comment edits had changed (50470 to 50467 bytes);
5e829a66 brought them up to date. The warning:
- BODIES: J3 (the V1.x card's RCA footprint) has no body on the fab layer; its courtyard stands in.
- LAYOUT passed in this run, where the first run (at 7beb801e) warned that X2, the DB9, stood away from the front
  edge. X2 had not moved: pcb-check then knew a D-sub only by a shell's name (`DB9`, `DE-9`) or KiCad's DSUB
  footprints, and X2's value had become `TTL 5151` on Eagle's F09HP footprint, so the check no longer saw it. With
  pcb-check 2f642bc (2026-12-01), which knows Eagle's D-sub footprints by name, LAYOUT would have warned for X2 again,
  until X2's removal on 2026-12-01; the warning had been accepted (2026-11-30, "Accept the DB9": X2 was to stay where
  the V1 cards have it). The run after the removal, above, passes LAYOUT.
The first run (7beb801e, before these changes): no failures, 4 warnings - BODIES (J3), COMMITTED (two: files not yet
committed) and LAYOUT (X2, accepted).
Notes: INTOC pulled up on another board (the bus -INT); sourcing: the 6845, the 2732 and the 74S85 (the IDT7134 in
hand, `sourcing_ok`).
