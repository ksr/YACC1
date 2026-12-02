# Video card 2 - a drawing engine on the video card V4.1

**A design note (2026-11-26), not ordered; stopped 2026-11-29 with the V4.1 (the V4.0, without the second card's
headers, is back on the next order; held, not ordered, since 2026-12-02).** On main this note is all there is. The branch `card2-schematic` (not merged)
has the card drawn: its schematic, its logic in HDL and a four-layer board routed 2026-11-27; there the stack's parts
were settled on 2026-11-29 (ESQ-120-23 sockets on the V4.1, TSW-120-07 headers, 16 mm spacers), which replaces "The
height" below. The second card that stands on the video card V4.1 through its
headers J5 and J6 and draws in the graphics RAM in the slots the CPU leaves. The interface it keeps to is the V4.1's,
`docs/cards/video-v4.md` section 14 (the signals, the two headers' pins, the timing rules). This note was written
before the V4.1's order, to find out whether such a card needs anything of the V4.1 that it does not have.

**What it means for the V4.1: nothing on its board changes.** The headers carry everything the card needs, the card
fits over the V4.1 with the front connectors free, and its timing is met with the V4.1 as it is (`tests/video/
card2_netsim.py`). What it does ask is a choice of parts on the card itself (fast ones on its slot path) and, when the
V4.1 is stuffed, the height of the sockets J5 and J6 (below).

## 1. What it does

The graphics RAM has a CPU slot every 318 ns. The CPU uses about 0.3% of them; the card uses the rest. The CPU gives it
commands on OUT PE (a byte at a time: a command and its operands) and reads its state on IN PF. The first commands
are the ones the CPU is slowest at: fill a rectangle, draw a line, copy a block (the screen, or the RAM's other 64K and
its off-screen pages, to the screen), and write a character from a font held in the RAM's upper 64K. A full screen of
32,000 bytes takes the card about 10 ms where the CPU takes about 3.5 s. It raises -INT when a command is done (open
collector: the V4.1's own -INT is a 7416 through JP1) if the command asks for it.

## 2. Its place on the V4.1

Measured on `hardware/cards/video/kicad/v4.1/video-v4.1.kicad_pcb` (mm from the V4.1's bus edge, x, and its top edge as
drawn, y):

| What | x | y | |
|---|---|---|---|
| J5, J6 (the card's headers plug in from above) | 90-96 | 1-105 | |
| H1, M3 standoff | 93 | 109 | just below J6 |
| H2, M3 standoff | 240 | 25 | at the front |
| Y1, the PS/2 controller's crystal (HC-49/U, about 13.5 mm high) | 235-241 | 30-42 | taller than the gap: not under the card |
| OSC1, the dot clock's can in its socket | 99-120 | 99-112 | close to the gap: a notch in the card over it |
| J2, J3 (PS/2), J1 (VGA), J4, JP1 | 246 on | | the front edge: not under the card |

The card is then at most about 155 x 114 mm (x 85 to 244), held by J5/J6, H1 and H2; its edge passes Y1 at about
y 29.5 (H2's pad ends at 28.1, Y1 begins at 30.5) and ends 3.6 mm short of the PS/2 jacks. The VGA, PS/2 and J4
cables plug in at the front edge as without the card.

**The height.** J5 and J6 are 8.5 mm sockets (the V4.1's parts list); with a male header's 2.5 mm body the boards are
11 mm apart, and the standoffs at H1 and H2 are M3 x 11 mm. A DIP in a socket stands 8.5 to 9 mm, so the card's own
leads (about 1.5 mm under it) would clear the V4.1's chips by 0.5 to 1 mm: too little. Either the V4.1's J5 and J6 are
taller sockets of the same 2x20, 2.54 mm footprint (a choice when the V4.1 is stuffed, not on its board), or the card
keeps its underside clear over the V4.1's chips. To decide with the card's parts.

**In the machine.** The backplane is radial (`docs/system/BUS.md`: eight slots 45 degrees apart, each 144.78 mm from the
centre): at a card's inner edge, about 88 mm from the centre, the next card's plane is about 62 mm away, where the V4.1
with this card needs about 25 mm (11 + 1.6 + the card's parts). To be measured at the machine; the cage is not recorded.

## 3. The interface, checked

Every line of J5 and J6 has its use, and none is missing:

| Need | On the headers |
|---|---|
| the RAM's 128K, its bytes | GA0-GA15 and XA16; GD0-GD7 |
| taking a slot, writing in it | XTK#, XADIS, XWR; XD2 (the slots' clock), XWE# (the -WE), GWR and GRDOE# (the CPU in the window) |
| knowing when to draw | GFXON (slot mode only), SVS (VSYNC), SDE (DE) |
| the CPU | DATA0-7, PSEL_E# and PSEL_F# (the bare 74LS138 outputs: the card qualifies them with -IO-WR and -IO-RD; IN PE is the V4.1's own PS/2 data), -RESET, -INT, XPRES (the card ties it high) |
| power | 7 VCC and 23 GND pins: the card takes under 0.5 A |

No wait line is needed: the card takes only slots the CPU leaves, deciding at XD2's fall. The one thing that is not
there is a clock locked to the dot clock (25.175 MHz): the card has XD2 (3.15 MHz) only. It does not need one with the
front end below; an FPGA that ran the slots on a clock of its own would (section 5). **Decided 2026-11-26: the V4.1
stays as routed (`54cb0e78`), no dot clock on its headers; the card works with XD2 only.**

## 4. The slot front end

The slots are run by a few fast parts clocked by XD2, not by the engine: `v41_netsim.py`'s model of a second card made
real, with one delay added.

- **The decision**: a 74F74 takes "an operation is ready" at XD2's fall, when GWR is low and GRDOE# high (the CPU is
  not in the window); its output is XTK#.
- **The slot**: at XD2's rise, XADIS from it; the address on GA from two FCT574-class latches (the engine loaded them
  before the slot) whose output enable is XADIS through **a delay of 9 to 16 ns with a small spread** (an RC into a
  Schmitt input, or a delay-line part), so that the V4.1's 74ACT257s have let GA go (up to 14.6 ns) before the card
  drives it. XWR a gate after the enable, for a write.
- **The byte**: a write's byte from a third latch, enabled while XWE# is low (one gate); a read's byte taken from GD
  into a latch at XD2's fall, for the engine to collect.
- **The end**: at XD2's fall the address off, then XADIS, XWR and XA16.

**The parts must be fast ones** (74F, FCT): with 74ACT's slowest figures at 50 pF no delay meets both rules. A delay
long enough for the 74ACT257s to let go puts a slow card's address on GA after a fast V4.1 has begun the -WE pulse;
delaying XWR with it leaves a slow pair 22.9 of the 25 ns of data set-up the RAM needs (section 6). With 74F/FCT
figures the window has room.

## 5. The engine

Behind the front end, in a clock domain of its own: it loads the next operation (address, byte, read or write, which
half of the 128K) into the latches and sets "ready"; the front end does the slot and clears it. Recommended: **a 3.3 V
FPGA module** (a Tang Nano-class board: Bresenham lines, fills and block copies need some hundreds of flip-flops and
16-bit adders, beyond a 5 V CPLD such as the ATF1508AS's 128 macrocells) behind 5 V-tolerant 74LVC buffers on its
inputs. Its outputs drive the latches and the front end's TTL inputs directly.

Not chosen: the slot path in the FPGA itself. With a clock of its own (100 or 200 MHz) and XD2 through a synchroniser
it knows where a slot began only to within a clock, and it fails where the card and the V4.1 are at opposite ends of
their parts' figures (section 6). It would work with a clock locked to the slot's: a PLL on XD2 (3.15 MHz x 64 =
201 MHz, if the FPGA's PLL takes so low an input - not confirmed) or the dot clock on the headers (a change of the
V4.1, not wanted).

## 6. Proved

`tests/video/card2_netsim.py` runs the front end against the V4.1's netlist (`tests/video/v41_netsim.py`'s engine:
random writes and reads over the 128K with the CPU in the window in between, the picture watched), in all four pairs
of corners, the mixed ones judged too (2026-11-26):

| The front end | Card slow, V4.1 slow | Card fast, V4.1 slow | Card slow, V4.1 fast | Card fast, V4.1 fast |
|---|---|---|---|---|
| 74F/FCT, address 14 / 9 ns after the enable path (slow / fast) | PASS | PASS | PASS | PASS |
| 74ACT, no delay (`v41_netsim.py`'s model) | PASS | GA driven by both for 9.5 ns | PASS | PASS |
| 74ACT, address 13 / 9 ns later | PASS | PASS | address moves in the -WE pulse | PASS |
| 74ACT, address and XWR 13 / 9 ns later | data set-up 22.9 of 25 ns | GD driven by both for 6.5 ns | address moves in the -WE pulse | PASS |
| an FPGA at 200 MHz, its own clock | PASS | PASS | address moves in the -WE pulse | PASS |

With 74F/FCT parts and the delay, the closest margins are the V4.1's own (holds of 2.0 ns), the RAM's data set-up has
33 ns to spare, and nothing overlaps on GA or GD. The parts' figures are 0-70 C sheet figures, to be checked on the
sheets of the parts bought; the delay's spread with them.

## 7. Open

- The command set and its bytes on OUT PE / IN PF; the engine's HDL.
- The parts and their sheets (the delay above all); then the schematic, its netlist in the simulation as the V4.1's is,
  and a layout when wanted.
- J5/J6's socket height, with the card's parts (section 2).
- The cage, at the machine.
