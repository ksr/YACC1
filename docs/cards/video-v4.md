# Video card V4 — design note (6845, VGA, 16 dots a count)

**A design note, begun 2026-11-12. Nothing is ordered or built; "V4" is a working name.** The circuit is
written as a netlist (2026-11-12: `hardware/cards/video/kicad/v4.0/v40_netlist.py`, 46 ICs) and simulated with the
parts' data-sheet delays, with no fault left (sections 5 and 11). Its schematic is drawn and its board, 250 mm long,
is placed and routed, all checks passing (section 11). A design review (2026-11-13:
`hardware/cards/video/reviews/v4.0.md`) found nothing that stops the card working and four things to settle before
an order; they are settled and the board is routed again (2026-11-13; and once more 2026-11-14, its four clocks
laid first). The pre-order check finds no failure (2026-11-14, one warning: section 11). The V4.1 (2026-11-24;
section 14), this circuit with two headers for a second card and a write-only 6845, 260 mm long, six layers, routed
2026-11-26, took its place on the order until 2026-11-29: since then the V4.0 was on the next order again and work
on the V4.1 is stopped. **On 2026-12-02 the V4.0 was held, not ordered (Ken)**: the order of that day took the Video
V1.4 and the I/O card V1.2; the V4.0 is to be ordered later (its FTDI header's silk tidied 2026-12-01, the board's
README). The card in the machine is the [V1.0](video.md). Two earlier designs
were never built: the V2.0 (the 6845 at TV rate with a 512 x 192
graphics layer and the PS/2 section this card keeps) and the V3 (round the HD63484 ACRTC, on VGA). This card replaced
both (decided 2026-11-14 and 2026-11-17), and both designs left the tree on 2026-11-18; they are in the git history,
and V3's is kept for another machine.

The aim is the V2.0 card's picture on monitors sold today: a **VGA** monitor at 31.47 kHz, **80 x 25 characters of
8 x 16 dots** and a **640 x 400 graphics layer**, still made by a **6845**, with V2.0's ports, PS/2 section and
software model. The way there: the 6845 counts **16 dots at a time**, and the card fetches **two bytes in each of its
counts**. The 6845 then runs at 1.57 MHz, inside every grade of the part, where 8 dots a count would need 3.15 MHz.

The figures for the monitor are VGA's. The 6845's are the Motorola data sheet's (read 2026-11-12): the clock low and
high at least 150 ns each and 3.0 MHz at most; the memory address and RA 160 ns after the clock's falling edge, DE,
CURSOR and the syncs 250 ns; no minimums given. The circuit's timing is the simulation's (section 5). The 6845's
tables of section 3 are checked by `tools/vidsim.py timing --card v4` (and `--v4raster 70`; 2026-11-14): the line
and frame rates, the porches, and the monitor's lines the text lands on.

## 1. The idea: the 6845 counts pairs of bytes

A 6845 does not know how many dots a character has. It counts clock periods: so many in a line, so many shown, a
sync pulse from here to there; and for each one it puts out a memory address (MA) and the scan line within the row
(RA). On the V1 and V2.0 cards a clock period is one character, 6 or 8 dots. Here it is **16 dots: two characters, or
two bytes of graphics**. IBM's CGA does the same in its graphics modes.

| | 8 dots a count | 16 dots a count |
|---|---|---|
| The 6845's clock at VGA's 25.175 MHz | 3.147 MHz | **1.573 MHz** |
| Which 6845 | above the 3.0 MHz of Motorola's data sheet; Hitachi's S type is said to reach 3.7 MHz, not seen on its sheet | any |
| Time for the 6845's outputs to settle | 318 ns, of which MA takes up to 160 | 636 ns |
| A line | 100 counts, 80 shown | 50 counts, 40 shown |
| VGA's porches and sync (16, 96, 48 dots) | 2, 12, 6 counts | 1, 6, 3 counts: whole counts either way |
| The cursor | a character wide | a count is two characters: one bit more picks the half (section 6) |

What does not change is the dot path. A byte is wanted every 8 dots, 318 ns, whichever way the 6845 counts: the
character generator looks up a character in that time and the shift registers run at 25 MHz. Those parts are 74F and
74ACT, as on the V3 design, and the look-up has a pipeline stage of its own.

## 2. Against the other cards

| | V2.0 (6845, TV rate) | V4 (6845, VGA) | V3 (HD63484, VGA; never built, removed 2026-11-18) |
|---|---|---|---|
| Monitor | 15.75 kHz; 18.4 kHz with an MDA table | VGA, 31.47 kHz | VGA, 31.47 kHz |
| Dot clock | 12 MHz | 25.175 MHz | 25.175 MHz |
| Text | 80 x 24 (6 dots) or 64 x 24 (8 dots), 8 lines a row | 80 x 25 of 8 x 16 | in the bitmap, or a character screen |
| Graphics | 512 x 192, 8 planes of 2K | 640 x 400, 16 planes of 2K | 640 x 480 |
| Who draws | the CPU, through a 2K window | the CPU, through a 2K window | the chip, by command |
| The window against the CPU's clock | to 1.8 MHz with the layer shown; to the machine's own limit, about 6 MHz, with it hidden (direct mode) | to 3.5 MHz shown (the simulation: 3.76); to the machine's 6 MHz hidden (direct mode, as V2.0's; the card alone 8.1) | no window |
| The CPU's view | text RAM at $D000, the window at $D800, ports PA-PE | the same, and port PF | ports only |
| Text RAM / graphics RAM | IDT7134 / 62256 (32K, two pages) | IDT7134 / 128K part (64K used, two pages) | two 128K RAMs |
| Keyboard and mouse | PS/2 on an ATmega328P | the same section | the same section |
| Outputs | RCA, DB9 | DE-15 | DE-15 |
| ICs | 40 | 46 (the netlist) | 47 |

## 3. Monitor timing and the 6845's table

A count is 16 dots, 635.6 ns. A line is 800 dots, 50 counts: 31.469 kHz.

**640 x 480 at 60 Hz, the text in a band of 400 lines** (the card's table, and what the driver sets at power-on:
decided 2026-11-14):

| Register | Value | What |
|---|---|---|
| R0 | 49 | 50 counts a line |
| R1 | 40 | 40 shown: 80 characters, 640 dots |
| R2 | 42 | the sync from count 42: with the card's pipeline (section 5) a front porch of about 19 dots and a back porch of about 45, where VGA's are 16 and 48 |
| R3 | $26 | the horizontal sync 6 counts (96 dots); the vertical sync 2 lines on Hitachi's S type (Motorola's ignores the upper half and makes 16: section 10) |
| R4, R5 | 31, 13 | 32 rows of 16 lines and 13 more: 525 lines, 59.94 Hz |
| R6 | 25 | 25 rows shown: 400 lines |
| R7 | 28 | the vertical sync at row 28, line 448: the text lands on lines 42-441 of the monitor's 480 |
| R8 | 0 | not interlaced |
| R9 | 15 | 16 scan lines a row |
| R10, R11 | $6E, 15 | the cursor on scan lines 14-15, blinking every 32 frames ($60, 15: a block) |
| R12, R13 | 0 | the start address, in counts |
| R14, R15 | | the cursor's count: the start address + row x 40 + column / 2 (section 6) |

Both syncs negative. 80 lines of the monitor's 480 stay black, 42 above the text and 38 below.

**640 x 400 at 70 Hz** (VGA's own text raster, the same clock; the picture fills the screen; a second table for
the driver to offer, to try on a monitor): R4, R5 = 27, 1 (449 lines, 70.09 Hz), R7 = 26 (the sync at line 416),
the rest as above; HSYNC negative, VSYNC positive. The 6845 places the vertical sync by whole rows, so the picture
starts 4 lines above where VGA's 400-line mode has it: for the monitor's own adjustment to take up, and to try. The
two polarities are control bits (section 9), so the driver chooses the raster with its table.

A screen is 2,000 characters, which the 2K at $D000 holds. Thirty rows on the 480 lines would be 2,400: not on this
card (section 13).

## 4. Block diagram

```
 YACC1 bus                    as V2.0                              25.175 MHz oscillator
 ADDR, -MEM-RD/-WR --> block select ($D000) ----+                        |
 IO-ADDR, -IO-RD/-WR --> port decode PA-PF      |                 74F163A: dots 0-15 of a count
 DATA0-7 <--> the 6845's registers (PA, PB)     |                   |  top bit, a dot late --> the 6845's clock
          <--> control 1, control 2, status     |                   |
          <--> PS/2 latches (PD, PE)            |   6845: MA, RA, DE, CURSOR, HSYNC, VSYNC
                                                |                   |  taken as each count ends
                              CPU port          |             the stage registers (2 x 74ACT574)
 $D000-$D7FF <--> IDT7134 text RAM <-- display port: MA9..0, then the half (0 left, 1 right)
                        |
                  code register --> character generator (code, RA, cursor) --> 74F299 --+
                                                                                        |--> mix, retime
 $D800-$DFFF <--> 128K RAM, four slots a count: display, CPU, display, CPU              |    --> R G B
                        |          address: page, RA, MA, half / page, plane, ADDR      |
                        |          GFX-ON = 0, direct mode: the CPU's alone             |
                  byte latch --> 74F299 -------------------------------------------------+
                                                 HSYNC, VSYNC --> 1.8 lines --> polarity --> DE-15
 PS/2 keyboard and mouse: the V2.0 card's section
```

## 5. The clock and the stage: one count, dot by dot

**The dot counter.** A 25.175 MHz oscillator clocks everything. A 74F163A counts the 16 dots of a count: its bits
are D3..D0, and "as dot n begins" below is the clock edge at which it becomes n.

**The 6845's clock** is D3 passed through a flip-flop: the counter's top bit a dot late, low 8 dots and high 8
(318 ns each; Motorola's part wants 150 ns of each). The 6845 steps as its clock falls, as
dot 1 begins.

**The stage.** Two 74ACT574 take the 6845's outputs **as dot 0 begins**: MA9..0, DE, CURSOR, HSYNC and VSYNC, all for
the count that is just ending. They have had 596 ns to settle, against 160 ns (MA) and 250 ns (the others); and the
6845 does not step until a dot later, so nothing is taken while it changes: with the parts at their worst the 6845's
clock falls 19 ns after the stage's (the stage's clock up to 24 ns after the dot clock's edge, the 6845's at least
43 ns), which is the hold the stage has from a 6845 that answers its clock in no time. From here on nothing depends
on the 6845's own delays: the rest of the card sees addresses and flags that change once a count, on a clock edge, and stay
16 dots. RA needs no register: it changes once a line, in the blanking.

**No clock is a decode of the counter** (the V3 design's rule, from its timing check: a gate that decodes two counter
bits can give a pulse a nanosecond wide where one rises as another falls). The clocks here are counter bits
themselves, or a flip-flop's output; decodes go only to D inputs and to loads.

**The clocks' wiring (2026-11-13, from the design review).** Four nets carry edges of 2 to 3 ns to clock inputs
across the card: the dot clock CK (seven 74F clock inputs), the counter's D2 and D3, and the stage's clock STG. Each
has a 33 ohm resistor in series at its source: R20 at the oscillator's pin, R21 and R22 at the counter's two outputs,
R23 at the inverter that makes STG. A line with several inputs along it and nothing at its far end rings; the
resistor, with the driver's own output resistance, is about the track's impedance and damps that, so that an edge
arrives at each clock input rising or falling once. The price is an edge up to 2 ns later, which is in the
simulation. The chips that make these clocks stand next to the registers they clock (section 11), and the
oscillator is to be one rated for 50 pF or ten TTL loads. On the board the four are laid before anything else, each
as a tree from its resistor, and kept as laid while the rest is routed (section 11).

The count after the stage has taken MA, dot by dot:

| As dot begins | Text | Graphics RAM |
|---|---|---|
| 0 | the stage has the count's MA; the half is 0: the text RAM reads the **left** character | **display** slot: the left byte |
| 4 | the code register takes the left character's code, with its cursor flag (clock: D2) | the byte latch takes the left byte (clock: D2); the **CPU's** slot begins |
| 5, 6 | | -WE, when a write waits |
| 8 | the half is 1 (D3): the **right** character; DE moves a stage on (SDE2), for the two loads to come | **display** slot: the right byte; the CPU's read latch has taken its byte |
| 12 | the code register takes the right code; the shift register loads the left character's dots | the byte latch takes the right byte; the shift register loads the left byte; the **CPU's** slot |
| 13, 14 | | -WE, when a write waits |
| 4, in the next count | the shift register loads the right character's dots | the shift register loads the right byte |

So a count's 16 dots leave the shift registers from dot 12 of the count after, text and graphics side by side, and
reach the connector a dot later (the retiming flip-flop of section 8).

**The time each stage has**, with the parts at their slowest:

| Stage | Has | Needs |
|---|---|---|
| The 6845's outputs to the stage registers | 596 ns | 160 ns (MA); 250 ns (the others) |
| The text RAM: address to the code register | 159 ns a half | about 31 ns for the address and 55 ns for the IDT7134 (its commercial grade; 70 ns is the slowest the sheet has, and there is no 90) |
| The character generator: code to the shift register's load | 318 ns | about 22 ns for the code and 150 ns for the AT28C64B-15 |
| The graphics RAM, a display slot: the stage, direct mode's gate in the select and the multiplexer, then the RAM, to the byte latch | 159 ns | about 45 ns and 55 ns |
| The graphics RAM, a CPU slot's write | 159 ns | a write pulse of 79 ns (45 wanted), the data 25 ns before it ends |
| The graphics RAM, a CPU slot's read: the multiplexer, then the RAM, to the read latch | 159 ns | about 35 ns and 55 ns |

The table is slot mode's. In direct mode (section 7) the graphics RAM follows the CPU's strobes and not the dot
counter.

**The simulation (2026-11-12).** `tests/video/v40_netsim.py` (in `make check`) runs the netlist as a circuit, gate
for gate, with every part's delays from its data sheet at both ends of their ranges: the 6845 slow and fast, the
card's parts all slow and all fast, and the two mixed corners that set rising outputs against falling ones (what
shows a runt pulse on a clock). The 6845 is a model that steps a script of counts and checks the clock it is given;
the bus is a model of the microcode's strobes, started at every phase of the count. The simulator and the models of
the 74F and 74ACT parts are `tests/video/netsim.py` (first written for the V3 design's check). The four series resistors of the clocks
are in it as a delay of 0.3 to 2 ns each: the resistor with its net's load and wire, taken together.

51 runs, none failing: every count's two characters and two graphics bytes come out as sections 6 and 7 say, 27
dots after the 6845 stepped and a dot later on the guns; the cursor on the half CURH names; nothing where DE is low;
OR and XOR, the pages, the colour bits; the window written and read in both modes while the picture goes on (at 32
phases of the count in every corner, and at 160 phases, 4 ns apart, with the parts slow); a stack's or a vector
table's read in the window at 2.8 MHz (section 7); the mode switched at every phase of the count with nothing
written; the text-only build; the ports; the syncs. No pulse shorter than 5 ns on any clock, clear or -WE, and no
two outputs on a net for more than 3 ns. The check itself was checked: 23 wiring faults put into the netlist in
memory, one at a time (`--faults`), are each reported by a run.

| The closest margins, over all runs | To spare |
|---|---|
| **Hold**: a register takes a signal that the same edge of the clock is about to change | |
| The 6845's clock flip-flop (74F74) takes the counter's D3 | 2.0 ns |
| The vertical sync's second flip-flop (74HCT74) takes the first's output | 2.0 ns |
| The shifters (74F299) load a byte as the code register and the byte latch take the next | 2.5 ns |
| The shifters' load itself, as it ends | 3.7 ns |
| The stage, the code register, the byte latch (74ACT574) | 9.6 ns |
| The read latch (section 7) | 10.7 ns |
| **Set-up and widths** | |
| The retimed dot: a shifter's output through two gates to the flip-flop | 5.6 ns |
| The shifters' load (the mode input) | 14.7 ns |
| The RAM's write pulse, 69.6 ns at its shortest | 24.6 ns over the 45 wanted |
| The RAM's data before the pulse ends | 34.6 ns |
| A byte read in slot mode at 3.5 MHz, on the bus before the microcode takes it | 40 ns |
| The RAM to the read latch | 52.1 ns |
| The RAM's address before a write pulse ends | 57.6 ns |
| The text RAM, as the 70 ns grade, to the code register | 61.9 ns |
| A byte read in direct mode at 6 MHz, on the bus before it is taken | 88 ns |
| The 6845's clock, low and high | 161 ns over the 150 wanted |

**The holds are the smallest margins on the card, and they are of one kind.** A flip-flop takes a signal that
another flip-flop, on the same edge of the same clock, is just changing. That is how every counter and shift
register works, and it is safe at any frequency by the parts' own figures: the sender's output cannot move sooner
than its least delay (2.7 ns for the 74F163A, 1.5 ns for a 74ACT574 with the character generator's 0 ns behind it)
and the taker wants its input held 1 to 2 ns. What such a path needs is that the clock does not reach the taker
later than the sender, by more than the margin: a matter of the wiring (section 11), and the reason the clocks'
chips stand together. With typical parts the shifters' margin is about 9 ns. The first table here gave set-up
margins and one hold; the design review found the others, and the simulation lists them now.

The smallest set-up, 5.6 ns, is three parts' slowest delays (a 74F299, a 74ACT02, a 74ACT32) and a set-up time in
one dot of 39.7 ns. Not in the simulation: the 6845's own minimum delays (its sheet gives none; the stage has 19 ns
of hold from a 6845 that answers in no time), Hitachi's part, each wire's own delay (the four clock nets have one
delay each, for the resistor, the load and the wire together; the others none), the bus's signal quality, and a
bench.

**74F at the dot clock: the other families (2026-11-22 and 23).** The shifters and their load's gate cannot be
exchanged for their 74LS or 74HCT namesakes; a 74ACT299, and a 74ALS21A or a 74AS21, pass. The simulation was run
with each part's data-sheet figures put into `netsim.py`'s tables in memory and nothing else changed: the 74LS
parts' at 25 C, 5 V and 15 pF, which is all their sheets give, and the 74HCT parts' at 25 C, 4.5 V and 50 pF, both
with the 74F parts' least delays, their sheets giving none; the 74ACT, 74ALS and 74AS parts' over their temperature
ranges at 50 pF, with their own least delays.

| In place of | The 51 runs | Why |
|---|---|---|
| a 74F299 (IC19, IC33): a 74LS299 | 47 fail | It wants its mode input 35 ns before the clock and 10 ns after (the 74F299: 8.5 and 0): the load, TLOAD, is steady 23.2 ns before and may move 3.7 ns after. Its output follows the clock by 22 to 26 ns as a typical part and by 33 to 39 at most (the 74F299: 10 at most), so the dot, two gates on, misses the retiming flip-flop's edge: it comes out a dot late, or changes as it is taken (20 runs fail on the typical delays alone, 36 on the slowest). Not in the simulation: it is guaranteed to shift at 25 MHz (35 typical) and wants its clock high 25 ns, where the dot clock is 25.175 MHz with halves of 19.9 ns |
| a 74F299: a 74HCT299 | 36 fail | It wants its mode input 32 ns before the clock (40 over its temperature range): TLOAD's 23.2 ns are 8.8 short. Its output follows the clock by 22 ns as a typical part and by 37 at most (46 over temperature), and the dot is late as the 74LS299's (20 runs fail on the typical delay alone). Not in the simulation: it is guaranteed to shift at 25 MHz (20 over temperature) and wants its clock's halves 20 ns (25) |
| a 74F299: a 74ACT299 | none fail | TI's CD74ACT299 follows the clock by 3.3 to 11.7 ns (-40 to 85 C): the retimed dot keeps 3.9 ns, where the 74F299 leaves 5.6, and 2.7 ns at the 12.9 ns of -55 to 125 C. Its set-up and hold times are not in TI's sheet as read (the web copy has no such table; onsemi's part wants its mode input about 5.5 ns before the clock). The card gives the mode input 23.2 ns before the clock and 3.7 ns after, and the data 4.5 ns after: the runs pass with a part that wants 8.5 and 3.5 ns of the mode and 4.0 ns of hold of the data. TI makes it in the 20-pin SOIC only (2026-11-23); in the DIP it is old stock (Fairchild's 74ACT299PC) |
| the 74F21 (IC21): a 74LS21 | none fail with a typical part (8 and 10 ns), the load keeping 10.2 ns; 18 fail at the sheet's slowest (15 and 20 ns) | Its falling output is the limit: the D of the write pulse's flip-flop (P56, IC35) lacks 1.3 ns and the load keeps 0.2 ns. The gate may take 16.7 ns rising and 18.7 ns falling at most |
| the 74F21: a 74HCT21 | none fail with a typical part (15 ns), P56's D keeping 1.7 ns and the load 5.2; 36 fail at the sheet's slowest (27 ns; 34 over temperature) | The load lacks 6.8 ns and P56's D 2.0 ns |
| the 74F21: a 74ALS21A or a 74AS21 | none fail at their sheets' slowest | The 74ALS21A takes 4 to 15 ns rising and 2 to 10 falling: P56's D keeps 1.7 ns and the load 6.7. The 74AS21 takes 1 to 6 ns: the margins are the 74F21's to within a nanosecond. There is no 74ACT21 from TI, onsemi or Toshiba (TI's 74ACT11021 is the same gates in another pinout) |

The parts list's one exchange of the kind is a 74LS85 for the 74S85 (IC1, the board select). The V4.1 has the 74LS85
(since 2026-11-25; section 14 has its figures); on the V4.0, whose parts list names the 74S85 and allows the other, the
51 runs were made with the 74S85, and only the shortest direct-mode steps with the 74LS85 (section 7).

## 6. Text

**The RAM** is V2.0's: one IDT7134 dual-port RAM, the CPU on one port at $D000-$D7FF, the display on the other. The
CPU never waits and the display never sees it. The display's address is **MA9..0 from the stage, then the half**:
character n of the screen is byte n at $D000, n = row x 80 + column, as today. The card reads the RAM twice a count,
the left character in the count's first 8 dots and the right one in the last 8.

**The character generator** is addressed by the code, the scan line RA3..0 and the cursor flag: 256 glyphs of 16
lines, twice: 8K, an AT28C64B-15 as on V2.0. Bit 7 of a byte is the left-hand dot. The image is
`firmware/video/chargen-v40.bin` (2026-11-14; its README has every code): Terminus Font's bold 8 x 16 for ASCII
with lower case at $20-$7E; lines, blocks, arrows and symbols at $00-$1F, which the driver never stores; and at
$80-$FF the same 128 glyphs inverted, so **inverse video is code + $80** - the text RAM has no attribute bits. All
eight dots of a cell are shown and the rows touch: a frame's lines and the blocks join from cell to cell.

**The pipeline.** A code waits in the code register (74ACT574) while the generator looks it up, a whole 8 dots; its
dots load into a 74F299 as the next code is taken. The right character of a count is so on the screen directly after
the left one, and the count after it follows without a gap.

**Blanking.** DE travels with the characters: the stage, then a flip-flop as dot 8 begins. A character whose DE is low
is not loaded, and the shift register, its serial input low, runs empty: the picture ends on a character's last dot
with no gate in the dot's path (the V3 design's way).

**The cursor.** The 6845 compares MA with R14 / R15 and raises CURSOR for a whole count, on the scan lines R10 / R11
name, blinking as R10 says. A count is two characters, so one control bit, **CURH**, says which: the cursor flag of a
character is CURSOR AND (its half = CURH), taken with its code. The flag is an address line of the character
generator: the upper half of the EPROM holds each glyph's cursor form (turned over, or what the image holds), so the
cursor is in the dots when they are loaded and needs no gate after the shift register. The driver writes R14 / R15
with **the start address + row x 40 + column / 2**, and the column's lowest bit to CURH. The 6845 compares all 14
bits of its address counter, which runs on past 1,024 where the text RAM's address wraps: the cursor's registers
hold the counter's own value, not wrapped. With the start address 0 that is the character's number halved.

**Scrolling** can be the 6845's: the start address (R12 / R13) moves the screen a row for 40 counts, and the RAM's
address wraps at 1,024 counts, 2,048 characters, 48 more than a screen. The graphics layer is addressed by the same
MA and moves with the text.

## 7. Graphics

**640 x 400, one bit a dot, two pages.** A plane is one scan line of every row, laid out as the text is: byte n of
plane p holds scan line p of the cell under character n. Sixteen planes of 2K are a page of 32K; two pages, one shown
(DPAGE) and one the CPU reaches (CPAGE), are 64K: half of a 128K x 8 static RAM of 55 ns (AS6C1008-55, DIP-32, the
part of the V3 design).

**The CPU's window** is V2.0's, $D800-$DFFF: 2K, one plane, chosen by the control register's PLANE (now four bits)
and CPAGE. Dot (x, y) is bit 7 - (x mod 8) of the byte at

```
$D800 + (y / 16) x 80 + x / 8        in plane y mod 16
```

**The RAM's address.** For the display: DPAGE, RA3..0, MA9..0, the half. For the CPU: CPAGE, PLANE3..0, ADDR10..0.
Four 74ACT157 choose between them.

The RAM has two modes, as on V2.0, chosen by the control bit GFX-ON: **slot mode** with the layer shown, and
**direct mode** with it hidden.

**Slot mode (GFX-ON = 1): four slots a count.** The RAM belongs to the display in dots 0-3 and 8-11 and to the CPU in
dots 4-7 and 12-15: the multiplexers' select is the counter's D2, through direct mode's gate. A display slot reads one
byte, which a latch takes at the slot's end (the clock of the text's code register) and the graphics 74F299 loads
with the text's dots. A CPU slot comes every 318 ns and is 159 ns long:

- **A write** is taken as a slot begins (V2.0's WRQ) and -WE is low in the slot's two middle dots, a flip-flop's
  pulse. The write buffer is enabled by -WE itself, as on V2.0. A 2 us strobe writes the byte several times.
  **The pulse is always whole**: once the strobe is taken, -WE does not look at it again, and the microcode's step
  of hold after the strobe is longer than the rest of a slot. (On V2.0 the strobe is a term of -WE, so a strobe that
  ends inside a pulse cuts it short. The first netlist here had that too; the simulation's review took it out.)
- **A read**: a latch takes the RAM's byte as every CPU slot ends and drives the bus while the window is read. Its
  clock is a flip-flop's pulse in dots 8 and 0, so the whole slot is the RAM's access time. The latch's clock and the
  address's change then come from the same edge of the dot clock: the latch is a 74ACT574 for its 1 ns of hold, and
  10.7 ns are left at the worst corner (the multiplexers' own delay and the RAM's 10 ns of output hold against the
  flip-flop's delay).

A read needs a step that holds one whole CPU slot after the address has come: a wait of up to 318 ns for the slot
and the slot's 159. The simulation, with the bus's own delays as the V2.0 design's direct-mode budget had them, finds the
shortest step 531 ns: a CPU clock of 3.76 MHz (V2.0's slot mode: 1.8 MHz). **3.5 MHz** is the figure to use, and the
one every corner is run at; a byte read there is on the bus 40 ns before the microcode takes it, at the worst of 160
phases of the count. A write needs less: one slot's beginning inside the strobe.

That is for an address that stands on the bus from the step's beginning: a register selected in the step, 114 ns
after its edge. **An address that was counted in the step before comes later**, 218 ns after the edge when the
count stays within the window and 256 ns when it enters it (the V2.0 design's budget, at 85 C). Those are the
reads through a stack pointer (RET, IRET, POPR) and of the second byte of a BRVR vector: a stack or a vector table
that lies in the window. The step then has that much less for the slot:

| The address, after the step's edge | Slot mode works to | Direct mode works to |
|---|---|---|
| 114 ns: a register selected in the step | 3.76 MHz (a step of 531 ns) | 8.07 MHz (248 ns): the machine's 6 MHz comes first |
| 218 ns: counted, within the window | 3.15 MHz (635 ns) | 5.69 MHz (352 ns) |
| 256 ns: counted, into the window | 2.97 MHz (675 ns) | 5.15 MHz (388 ns) |

The simulation's shortest steps, the parts slow, **for the V4.0 with its 74S85**. A 74LS85 at IC1 (2026-11-25) takes
28.5 ns more in the path that turns the RAM's outputs on, which is direct mode's; slot mode's read does not wait for it:

| The address, after the step's edge | Direct mode, the V4.0 with a 74LS85 | Direct mode, the V4.1 (its 74LS85) | Slot mode, the V4.1 |
|---|---|---|---|
| 114 ns | 7.26 MHz (275 ns) | 7.03 MHz (285 ns): the machine's 6 MHz comes first | 3.74 MHz (534 ns) |
| 218 ns | 5.28 MHz (379 ns) | 5.15 MHz (388 ns) | 3.15 MHz (635 ns) |
| 256 ns | 4.81 MHz (416 ns) | **4.68 MHz (428 ns)** | 2.97 MHz (675 ns) |

The V4.1's 10 ns more than the V4.0 are IC47's gate. Its slot-mode figures are the same with either part. The
search is to 4 ns. At 2.8 MHz both counted cases are run in `make check` and pass,
with 44 ns to spare in the later one (the V4.1: 41.9); at 3.5 MHz they fail (the design review's V4-4: the first rules here allowed
them). Rule 2 below is the consequence.

**Direct mode (GFX-ON = 0, the reset state; decided 2026-11-12)** is V2.0's. The CPU owns the RAM and the window is a
plain static RAM, with no slot to wait for. The machine's own limit is about 6 MHz, where a strobe is 333 ns: less
than a slot-mode access needs, and enough for a RAM of 55 ns that is the CPU's alone. Without this mode the card
would hold a machine that draws to 3.5 MHz.

- **The address**: the multiplexers' select is D2 OR NOT GFX-ON, so the CPU's address is held for good. This is the
  one gate direct mode puts into slot mode's path (section 5).
- **A write**: -WE is the window's write strobe itself, through a gate of its own for this mode; the write
  flip-flop is held clear, so slot mode's pulse cannot come. The write buffer follows -WE, as in slot mode.
- **A read**: the RAM's outputs are on only while the window is read, and a buffer (74HCT244, V2.0's IC55) passes them
  to the bus in place of the read latch, whose outputs are then off. A 10k x 8 network holds the RAM's data lines
  between accesses, when nothing drives them.
- **The display**: the layer is not shown. GFX-ON low holds the graphics 74F299 clear (section 8), so what the byte
  latch takes in this mode never reaches the screen.

A program draws at full speed with the layer hidden and shows it with GFX-ON = 1. The second page does not change
that: to draw on the hidden page while the other is shown the display needs its slots, so that is slot mode's, to
about 3.5 MHz. Above it the order is hide, draw, show.

**The rules for the window** (from the V2.0 design, which had the same window):

1. No code in the window, at any clock.
2. A stack or a BRVR vector table in the window: in slot mode only to about 2.8 MHz, in direct mode only to about
   4.6 MHz (5.1 on a V4.0 with its 74S85; V2.0's rule names 6 MHz, where they fail on this card too). Simplest: neither in the window.
3. Above about 3.5 MHz, the window only in direct mode.
4. The instruction that writes control 1 does not access the window: the read path changes hands with the mode.
   (A write no longer needs the rule: the write flip-flop is clear as slot mode begins, and the simulation switches
   the mode at every phase of the count with nothing written.)
5. GFX-ON is switched in vertical blanking (IN PC bit 1): the bytes the pipeline took in direct mode are then never
   loaded, where they would show once as up to 16 dots.

Rules 1 and 2 are the register cards': a register counted in the step before it is read through settles late,
whatever the video card does, so faster parts here do not lift them. In the simulation direct mode works at the
machine's 6 MHz at every corner, with a byte read on the bus 88 ns before the microcode takes it (a register selected
in the step, the bus's delays at 85 C), and down to a step of 248 ns, 8.1 MHz: the machine's own limit comes first.
V2.0 has 38 ns at 6 MHz; the difference is the faster gates in the path to the RAM's -OE.

**The text-only build** is V2.0's: the graphics parts left off (eleven ICs and the network), with three 10k
resistors that are fitted in both builds: one holds the graphics dot low, one the write flip-flop's output, and one
pulls the status bit TEXT-ONLY high. No resistor is fitted for this build only.

## 8. The dot path, the syncs and the connector

- **Two 74F299**, one for each layer, shift bit 7 first. TEXT-OFF holds the text register clear and GFX-ON low the
  graphics register, so a layer that is off costs no gate in the path of the other.
- **The layers mixed**: text OR graphics, or XOR with the control bit, as V2.0; then a flip-flop on the dot clock, so
  that every dot reaches the guns one clock wide whatever the gates before it did.
- **Three guns**: a gate for each with its off bit (control 2), then 470 ohm to the DE-15's pins 1, 2, 3: 0.7 V
  into the monitor's 75 ohm. White, or one of seven other colours for the whole picture.
- **The syncs** come from the stage registers, so their edges are the dot clock's. VSYNC is cut short by two
  flip-flops that count HSYNC, which makes the card indifferent to the 6845's own pulse (section 10): it lasts from
  the staged VSYNC's rise, at a line's first count, to the second HSYNC after it, 92 counts or 1.84 lines (58.5 us;
  VGA's is 2 lines). Two XOR gates give each sync either polarity; pins 13 and 14; the returns pins 5-8 and 10.
- **VGA only**: one DE-15 at the front edge, right-angle, facing out. No RCA jack, no DB9, no halved clock: V1.0 and
  V2.0 are the cards for TV-rate monitors. (The crystal halved would give the TV rate with the same table.)
- **The socket** is Kycon's K61X-E15S-NJ (chosen 2026-11-13): its drawing's hole pattern is the footprint's within
  0.06 mm (the rows 1.95 mm apart, the front row 3.05 mm and the board locks 5.00 mm from the board's edge, the locks
  24.99 mm apart), with 4-40 jackscrews for the cable. Right-angle HD-15 sockets come in a second pattern that does
  not fit (the rows 2.54 mm apart, 8.89 mm from the edge): the part is to be laid on a 1:1 print before an order.

## 9. The bus side: ports and registers

V2.0's, with the spare port taken: the $D000 block (74S85 and SV3; the V4.1's IC1 is a 74LS85, section 14), the port decode (74LS138, two 74LS32), the 6845
on PA / PB with E made from the two I/O strobes, the PS/2 section on PD / PE.

| Port | IN | OUT |
|---|---|---|
| PA | - | 6845 address register |
| PB | 6845 data (R14-R17; the V4.0 only: the V4.1's 6845 is only written, section 14) | 6845 data |
| PC | status: bit 0 = 0, 1 VSYNC, 2 DE, 3 TEXT-ONLY, bits 7..4 = 0111, **the card ID $7x** | **control 1**: bits 3..0 PLANE, 4 CPAGE, 5 DPAGE, 6 GFX-ON (0 = direct mode), 7 XOR |
| PD | PS/2 status: FULL, SRC, BUSY | PS/2 command |
| PE | PS/2 data | - |
| PF | - | **control 2**: bit 0 TEXT-OFF, 1 CURH (the cursor on the right-hand character of its count), 2 HSYNC positive, 3 VSYNC positive, 4 spare, 5 red off, 6 green off, 7 blue off |

-RESET clears both control registers: plane 0, page 0, text on, graphics off and its RAM in direct mode, both syncs
negative, white. That is what 640 x 480 wants, so a driver that only loads the 6845's table has a picture.

The status's VSYNC and DE are the stage's: what the 6845's pins showed a count before. VSYNC there is the 6845's
own pulse, 16 lines of Motorola's part, not the 1.84 lines the connector gets.

Against V2.0: PLANE has a fourth bit, so CPAGE, DPAGE and TEXT-OFF have moved, and control 2 is new; the status has no
DOTS bit (8 dots only: the jumper is gone); the ID is $7x where V2.0 reads $5x and the V3 design $6x. The bits'
places are decided (2026-11-14; section 13, with the arrangements that were not taken).

The six port numbers are all in use, but not both halves of each. Free: **OUT PE** (PE is only read) and **IN PF**
(PF is only written). IN PA is not: PA selects the 6845 for a read as for a write. One more register that is only
written has its strobe in OUT PE and the spare OR gate.

The video card V1.4 (2026-11-30, `hardware/cards/video/kicad/v1.4/README.md`) carries this PS/2 section, keyboard
only, on the V1.3 card at the same ports PD / PE with the same bits. The two cards are never in the machine together:
both answer at $D000 and both decode PD / PE, so only one of the two is in the machine at a time.

## 10. Which 6845

Any grade runs at 1.57 MHz. Two things still differ between the makers' parts:

- **The vertical sync's width.** Motorola's MC6845 makes it 16 lines, always (its data sheet: "fixed at 16
  scan-line times", R3's upper half not implemented); Hitachi's S type is said to take it from the upper half of R3
  (a secondary note: Hitachi's HD6845R / HD6845S sheet was read for its bus timing in section 14, not for R3). VGA's is 2 lines. The card cuts it to 1.84 lines itself
  (section 8), so either part gives the same pulse; R3 = $26 is right for both.
- **The sheet's revision.** Older Motorola sheets give the clock 160 ns low and 200 ns high (2.5 MHz) and 300 ns for
  DE, CURSOR and the syncs; the figures used here (150 and 150 ns, 3.0 MHz, 250 ns) are the later revision's. The
  card has room for either: its clock's halves are at least 311 ns, and the stage takes the outputs 596 ns after
  the 6845 stepped.
- **The bus side.** As on V2.0: the B grade (HD68B45SP, MC68B45P) for a CPU clock above 1 MHz, where E is shorter than
  the 1 MHz grade's 450 ns.

At the machine's 1 MHz the 6845 of the V1.0 card can be tried on this card as it is.

## 11. The parts and the board

| Block | Parts | ICs |
|---|---|---|
| Bus, ports, registers | as V2.0: 74S85, 74LS138, 2 x 74LS32; two 74HCT273 where V2.0 has one; the status buffer (74LS244); 74HCT04, 74HCT08 | 9 |
| The 6845 and the clock | the 6845; a 25.175 MHz oscillator in a can of either size (since 2026-11-20: the full-size can's place, a 14-pin DIP's corners, with two pads more for the half-size can at its output end) in place of the crystal circuit and the DOTS logic; 74F163A, 74F74 (the 6845's clock, DE's delay), 74ACT04; four 33 ohm resistors in series with the clocks | 4 |
| Text | IDT7134; 2 x 74ACT574 (the stage); 74ACT574 (the code); AT28C64B-15; 74F299; 74F74 (the cursor flag, the retimed dot); 74F21 (the load); 74ACT86; 74ACT08 | 10 |
| Graphics, left off in the text-only build | 128K RAM; 4 x 74ACT157; the write buffer (74ACT244), the read latch (74ACT574), direct mode's read buffer (74HCT244), the byte latch (74ACT574); 74F299; 74F74 (the write flip-flop, TEXT-ONLY); a 10k x 8 network | 11 |
| Slot logic, dots and syncs | 74F74 (the -WE pulse, the read latch's clock); 74ACT32, 74ACT00, 74ACT11; 74ACT02 (the guns); a 74HCT74 for the vertical sync; 3 x 470 ohm, the DE-15 | 6 |
| PS/2 | V2.0's section as it is: ATmega328P, two latches, the status, the flags, the 7416; two Mini-DIN-6, the FTDI header | 6 |
| | | **46** |

The count is the netlist's (`hardware/cards/video/kicad/v4.0/v40_netlist.py`, 134 parts; its README has the list by
reference). The first estimate here was 42 or 43: the netlist needs four 74F74 where two were counted, and an
inverter and an AND package more. Every gate package is full or one gate short of it, but for the PS/2 section's
7416 (three of six used, as on V2.0).

The count stays at 46 (decided 2026-11-12: section 13).

**The schematic and the board (2026-11-12).** `gen_v40.py`, in the netlist's folder, draws the schematic (a root
and eight sheets; KiCad's netlist of it equals the netlist's 254 nets, its rules check finds nothing) and places the
board's 134 parts; `build.sh` routes it and runs the checks (`video-v4.0.kicad_pcb`, `video-v4.0-placement.pdf`; the
folder's README has what stands where).

**The card does not fit 218 mm.** The ICs stand in thirteen columns, eleven of 300-mil sockets and two of 600-mil
ones, a capacitor beside every chip:

| | Card length |
|---|---|
| Every long card today, V2.0 with its 40 ICs among them | 218 mm |
| One column fewer, every column full to the last socket, at V2.0's spacing: nowhere for the oscillator, the crystal, the jumpers and the resistors | 221 mm |
| The placement at V2.0's spacing (columns 14 mm apart) | 235 mm |
| The placement as it is, the columns 15.24 mm apart | **250 mm** |

235 mm is the shortest at V2.0's density, and V2.0's board routes on its two signal layers only for some component
orders; the 15 mm from there to 250 are between the columns, as room to route. **250 mm it is (decided
2026-11-12)**, the V3 design's length.

**The board is routed (2026-11-12; again 2026-11-13, with the design review's changes; and 2026-11-14, with the
four clocks laid first):** the clocks by the generator, everything else by Freerouting, on the two outer layers, GND
and VCC as planes inside. All 519 connections, 455 vias, 27.6 m of 0.25 mm track (the route of 2026-11-13, its
clocks the router's own: 377 vias, 27.4 m; the board before the review's changes: 515 connections, 350 vias,
26.2 m). Of four component orders one routed every connection, without an error of the router's own making; the
others left one or two open. The checks pass: the schematic's netlist equal to the netlist's, ERC nothing, DRC no
unconnected item and no copper violation, the board's nets equal to the schematic's, the placement clear, 433 key
connections right, the clocks as they were laid, every reference with its type or value on the silk outside its
part. The first placement of all did not route to the end (7 connections
left: the folder's README has which, and what was moved).

**The pre-order check (2026-11-14, and again 2026-11-18): no failures, one warning.** `pcb-check` rebuilds the
copper from the order's gerbers and drill files alone and finds the schematic's 254 nets, no short and no open; the
bus connector's 96 pins are the bus template's; the layout rules hold. Its one warning is an input with nothing on
it: pin 1 of the graphics RAM, which is not connected inside the 128K part (accepted 2026-11-18: it stays open).
Until 2026-11-18 it named the oscillator's pin 1 as well, an enable with its own pull-up on the cans that have one.
(2026-11-20: a place for the oscillator in a can of either size, and the labels by the power LED set apart, both
on the routed board; the check with the system's tests passed again on that board, with the same one warning:
section 13's list.)
**That pin is tied to +5 V since 2026-11-18**, on the VCC plane through its own pad, with no track or via moved:
the card then runs with a can whose pin 1 is not connected and with one whose pin 1 is an enable, on when high,
whether or not the enable has a pull-up (section 13 has what is left to read on the data sheet). The order's files
(`gerbers/`, `video-v4.0-gerbers.zip`) are in the board's folder, written anew by every build; nothing is ordered.
The folder's README has the check's results in full.

(Earlier versions of this note said 499 connections. That is the most that KiCad's rule check lists; its
connectivity count, which has no such limit, gives 515 for that board and 519 for this one, and 0 open on both.)

**The four clocks on the board: laid first (decided 2026-11-13).** Each has its series resistor (section 5). The
router does not know a clock from any other net: on the route of 2026-11-13 the way from a clock's resistor to its
farthest input was 100 to 190 mm, by chance (on another clean route of the same run the dot clock's was 137 mm
where the kept one had 188, and D2's 228 for 101). So the generator lays the four itself, on the empty board, before
Freerouting sees it (`gen_v40.py clockroute`): each net is a tree that grows from its resistor one input at a time,
always taking next the input that costs least in new track and in distance from the resistor. The tracks and their
nine vias are locked; Freerouting gets them as fixed wiring and routes the other 492 connections round them. The
clocks are the same on every build.

| Net | Track | Vias | The way to its farthest input | On the route of 2026-11-13: track, farthest input | Before the review's changes |
|---|---|---|---|---|---|
| CK, the dot clock | 187 mm, and 10 mm from the oscillator to R20 | 1 | 134 mm (IC35 pin 11) | 231 mm, 188 mm (IC35 pin 11) | 177 mm, 166 mm |
| D2 | 288 mm | 5 | 91 mm (IC17 pin 11) | 246 mm, 101 mm (IC36 pin 1) | 267 mm, 197 mm |
| D3 | 185 mm | 2 | 108 mm (IC24 pin 2) | 232 mm, 117 mm (IC14 pin 6) | 241 mm, 128 mm |
| STG | 172 mm | 1 | 102 mm (IC16 pin 11) | 237 mm, 153 mm (IC15 pin 11) | 239 mm, 200 mm |

Every clock's farthest input is nearer than on either route before. D2 has more track than the router gave it: a
tree spends track on short ways to its inputs, where the router's net was nearer one line through them all.
`reports/clocks.txt` has the way to every input.

**The clocks follow the layers' grain.** Freerouting lays this board's tracks across the board on the top and up
and down it on the bottom, so that the two layers can cross anywhere. A track laid the other way is a wall on its
layer: whatever crosses it needs two vias, or goes round. The first clock trees (2026-11-13) took the shortest way
on either layer, with no vias: 188 mm of them up and down on the top, 175 mm across on the bottom. Their farthest
inputs were at 131, 102, 98 and 90 mm, and the rest of the board could not be routed round them: 4 to 12
connections stayed open in each of four orders, with 580 to 680 vias. The trees as they are pay three times a
step's length across the grain and change sides in a via: 1 mm across the grain on each layer, and the board
routes. Fixed clocks still have their price: 455 vias where the router's own clocks left 377, and one order of
four routed to the end where three did.

At 6.5 ps a millimetre these wires move the closest holds of section 5 by little, and all three the right way: the
6845's clock flip-flop gains 0.2 ns (its clock arrives 19 mm after the counter's, its input 55 mm after the
counter's pin), the text shifter 0.4 ns (its clock 30 mm after the counter's, the code register's 97 mm after the
counter's pin) and the graphics shifter 0.1 ns (61 and 70 mm): 2.2, 2.9 and 2.6 ns to spare. On the route of
2026-11-13 the graphics shifter lost 0.2 ns.

The board: four layers with the planes, the blank card's connector, and the layout rules from the start - the DE-15
and the two PS/2 jacks at the front edge facing out, jumpers and the FTDI header at an edge, every reference and value
on the silk outside its part and reading upright with the card standing in the backplane (2026-11-18), bypass
capacitors on 0.1-inch leads, `cottageworker.com`. `pcb-check` passes
(above), and is run again before any order.

**From V2.0, unchanged:** the bus connector and the block select, the port decode, the 6845's bus side, the text
RAM's CPU port, the PS/2 section with its firmware (`embedded/video-ps2`), the text-only build's idea, direct mode
(its read buffer, its pull-ups and its rules).
**New:** the clock and the stage, the two fetches a count, the character generator's pipeline, the four slots, the
dot path at 25 MHz, the second control register, the syncs, the DE-15.
**Gone:** the DOTS jumper and the 6-dot mode, the RCA jack and the DB9 with their drivers and the VSYNC jumper, the
crystal circuit.

## 12. Software

On the branch `video-v4-software` (`video-v2` until 2026-11-18), not on main. **The emulators' model and the ROM's text
driver are written (2026-11-14)**; the ROM is `ROM 2026-11-24 V4` since 2026-11-24, and the desktop's drawing programs
`/bin/paint` and `/bin/view` draw on the graphics layer (2026-11-24, below).

- **The ROM driver (done 2026-11-14: `ROM 2026-11-14 V4`; since 2026-11-24 `ROM 2026-11-24 V4`, not burned)**: the
  card by its ID, $7x; the table of
  section 3 for 640 x 480 at 60 Hz; 80 columns and 25 rows; characters stored as they come, lower case with them;
  the cursor as R14 / R15, its offset halved, and CURH; a copy of control 2 kept in RAM (it cannot be read back).
  The keyboard is V2.0's code unchanged. Since 2026-11-18 it is the branch's only ROM (until then a second build of
  the same source beside the V2.0 ROM): `docs/programming/MONITOR.md` section 11a on that branch. Not in it yet: graphics
  (PLANE's four bits, GFX-ON left 0 on a text-only card and switched only in vertical blanking), the 70 Hz table,
  and Y1/OS, BASIC and the commands, which still take the screen for 24 rows. `ROM 2026-11-24 V4` (`d24c0ab7`) reads
  no 6845 register back, for the V4.1's write-only 6845 (section 14): `VR rr vv` writes as before, `VR rr` alone
  answers `?`; the test programs of `tests/video/v40` read none either.
- **The emulators' model (done 2026-11-14: `software/videomodel.h`, the branch's default card)**: 16 dots a count, two bytes,
  sixteen planes in two pages, the two control registers, the text-only build, the status's VSYNC and DE to the
  clock. `tests/video/v40/run.py` on that branch runs the model and the ROM on both emulators.
  `tools/vidsim.py timing --card v4` checks the table, and (2026-11-14) the tool draws the card's screen with the
  character generator's image: `testcard --card v4`, and `render` of an emulator's state file (the text, the cursor
  on its half, both control registers, the graphics layer; `--raster` in the monitor's frame).
- **Graphics**: drawing routines, in a library, at 640 x 400 and under the same rules for the window (section 7):
  drawn in direct mode with the layer hidden, or in slot mode with it shown. On the branch since 2026-11-24: `/lib/wkg`
  (`os/wm/wkg.asm`: plot, line, point, rows copied between the pages), `/bin/paint` (`f4565d0e`, the desktop's drawing
  program: pencil, eraser, line, box, oval, fill; undo on the card's second page; PBM files) and `/bin/view`
  (`b1c69a04`, the desktop's picture viewer for PBM files).

**Scrolling.** One address, the 6845's, goes to both RAMs, so the card cannot move one layer without the other in
hardware. The 6845's start address (R12 / R13, in counts) scrolls text and graphics together, by a row of text (40
counts, 16 scan lines) or by 16 dots sideways; each RAM is a ring of 1,024 counts for a screen of 1,000, so a
screen can start anywhere in it. What a program can do with that:

| | How | Work for one row |
|---|---|---|
| The text scrolls, the graphics stay | the driver copies 24 rows of text up and blanks the last (what the ROM does) | 8,800 instructions: 112 ms at 1 MHz, 32 ms at 3.5 MHz |
| The graphics scroll, the text stays | both scrolled with the start address, then the text copied back one row | the same 8,800 instructions; the text is out of place meanwhile, or blanked with TEXT-OFF |
| The graphics moved by copying | 1,920 bytes in each of the sixteen planes | 140,800 instructions: 1.8 s at 1 MHz, 0.5 s at 3.5 MHz; the second page hides it |

(The clocks are the microcode's in the tree, `software/opclocks.h`; the vertical blanking is 4 ms, so no scroll is
out of sight.) Graphics scrolled apart from the text in hardware would want an offset added to the graphics RAM's
address: section 13, "Possible later".

## 13. Decided, to decide, and to confirm

**Decided (2026-11-12)**
- 16 dots a count, two bytes fetched in each: the 6845 at 1.573 MHz.
- Direct mode, as V2.0's (GFX-ON = 0): the window follows the machine to its own limit, about 6 MHz, with the layer
  hidden; slot mode, with the layer shown, to about 3.5 MHz (a stack or a vector table in the window: 4.6 and
  2.8 MHz, section 7). One 74HCT244, a resistor network and about six gates.
- 25 rows of text. The ROM and Y1/OS use 24 today.
- One RAM read twice a count for each layer, not two RAMs side by side (which would give a slot of 318 ns in place
  of 159, at the price of a second 48-pin text RAM, a second graphics RAM and a second set of buffers and latches).
- The card is 250 mm long (2026-11-12, after the first placement: 218 mm does not hold it, 235 mm is the shortest at
  V2.0's spacing; section 11).
- 46 ICs: the two ways to 44 that were looked at are not taken (the read latch as a transparent latch that is also
  direct mode's buffer; one quad flip-flop, a 74F175, for two 74F74).
- The four clocks are laid on the empty board first and kept while the rest is routed (decided 2026-11-13, on the
  board since 2026-11-14; section 11): their lengths are a property of the placement and not of the router's luck.
  The dot clock's farthest input is 134 mm from its resistor.
- The raster (decided 2026-11-14; section 3): 640 x 480 at 60 Hz with the text in a 400-line band is the card's
  table and the driver's default, the raster that every VGA monitor takes; 640 x 400 at 70 Hz, which fills the
  screen, is a second table for the driver to offer. Nothing on the board depends on it: the clock is the same and
  the sync polarities are control bits.
- The control bits' places (decided 2026-11-14; section 9), as the netlist is wired. Control 1 is the graphics
  RAM's register: PLANE in bits 3..0 and CPAGE in bit 4, together the number of the 2K bank in the window, then
  DPAGE, GFX-ON and XOR, so a page flip is one write. Control 2 is the text's and the monitor's: TEXT-OFF, CURH,
  the syncs' polarities, the three guns. The text driver writes control 2 alone, and from its copy, at every move
  of the cursor: a program changes control 2 through that copy (`VIDC2`).
  Looked at and not taken:
  - V2.0's places kept (PLANE 2..0, CPAGE, DPAGE, TEXT-OFF, GFX-ON, XOR) with the fourth plane bit in control 2:
    the plane's number would lie in two registers, neither of which can be read back, and a V2.0 program does
    not run on this card unchanged whatever the places (the picture's size, the lines of a row, the columns,
    the ID).
  - TEXT-OFF in control 1's bit 7 beside GFX-ON, XOR in control 2, CURH in bit 0: both layers' switches in one
    write, and one instruction less at each move of the cursor; against it, bit 7 of port PC would be XOR on
    V2.0 and TEXT-OFF here. A small gain for a small loss.
  - A third register for CURH alone, on OUT PE (free: section 9), so that the driver never writes control 2
    after it has set it up: a 47th IC.

- The font (decided 2026-11-14; section 6): Terminus Font's bold 8 x 16 (SIL Open Font License 1.1;
  `firmware/video/upstream/terminus-font-4.49.1/`), as the image `firmware/video/chargen-v40.bin`. Seven were drawn
  as the card's screen, 80 x 25 in the 640 x 480 raster, and compared: Terminus bold and medium, Spleen, GNU Unifont,
  the X11 8x16, and the V2.0 font and the old EPROM's with each line doubled. The bold's strokes are two dots wide,
  which a monitor that samples the analog signal a little off still shows whole, and it keeps `0 O`, `1 l I |` and
  `5 S` apart. Looked at and not taken: Spleen (its capital V reads as a U at this size); the medium weight and
  Unifont (strokes of one dot); the X11 font (`0` and `O` alike); the doubled fonts (upper case only, or five dots
  wide with no descenders). The upper 128 codes are the lower 128 inverted, not a second set of glyphs: the card has
  no attribute bits, and inverse video is what a status line, a menu or a selection wants. The cursor's form is the
  glyph inverted, so the 6845's R10 / R11 still choose block or underline. Nothing on the board depends on any of
  it: the chip is an EEPROM and is burned again for another font or other glyphs at $00-$1F.

- V2.0 was not ordered (decided 2026-11-14) and will not be built (decided 2026-11-17): this card is the video card
  to build, alone. V2.0's design was removed on 2026-11-18 (the git history has it). This card shows all that
  V2.0 shows and more - lower case, 25 rows, 640 x 400, graphics shown to a 3.5 MHz CPU clock where V2.0's limit is
  1.8 - on a monitor sold today; a second card is a second set of parts and a second line of software to keep; and
  the V1.0 card in the machine is what the YACC1 falls back on while this card is on the bench. The branch of this
  card's software is `video-v4-software` (until 2026-11-18 `video-v2`, which also carried V2.0's).

**To decide**: nothing. The control bits' places, the raster, the font and V2.0's order were the note's open
questions; all four are answered (2026-11-14).

**Possible later, not in this design**
- 80 x 30 and 640 x 480 graphics: 2,400 characters and 1,200 counts a plane, more than the two 2K windows hold.
- The other two pages of the 128K RAM.
- A second font: a 32K EPROM and control 2's spare bit.
- The graphics layer scrolled apart from the text in hardware (asked 2026-11-14; section 12): an offset register
  and an adder between the 6845's address and the graphics RAM, about five chips (three 74F283, two for the
  register) and a write strobe for each of the register's two chips, where the card has one free: OUT PE
  (section 9). The adder stands in the display's
  read path, which has 52 ns to spare. It would move the layer by rows of text and 16 dots; by scan lines wants
  more. Not on the board as routed: a new placement and route.

**To confirm**
- On Hitachi's data sheet (the V4.1's 6845 is an HD68B45SP; its bus timing is checked against that sheet in
  section 14): its output delays, its clock and its R3 (the figures here are Motorola's sheet).
- On a monitor: the 16-dot granularity of the horizontal porches (19 and 45 dots for 16 and 48); the vertical sync
  of 1.84 lines, whose leading edge is not on an HSYNC; the 400-line raster's 4 lines.
- The 128K RAM in DIP-32 and the IDT7134 in stock; the grade of the IDT7134 in hand (55 ns is the commercial
  grade; the simulation takes 70). The 74ACT244 in DIP: TI's package list marked SN74ACT244N "last time buy" in
  2026-11.
- On a bench: the four clocks at the inputs farthest from their resistors (CK at IC35 pin 11, D2 at IC17, D3 at
  IC24, STG at IC16), each edge rising and falling once; the simulation's closest margins (the holds of 2 ns, the retimed dot); the
  6845's E against R/-W at the first `OUT PB` (as on V2.0; the V4.0 only: the V4.1's R/-W is on ground, section 14); and the bus's own delays, which are
  the V2.0 design's budget's.
- The VGA socket laid on a 1:1 print of the board.
- The oscillator: **its place takes a can of either size since 2026-11-20.** No full-size 25.175 MHz can was in
  stock; CTS's half-size MXO45HS-3C-25M1750 was. CTS's sheet answers the two questions left open: pin 1 is not
  connected (on the cans with an enable, MXO45T and MXO45HST, the output is on with pin 1 high or open), and the
  board ties that pin to +5 V (2026-11-18), so all four run; the output is rated for 50 pF or ten TTL loads, what
  the clock asks (section 5). The footprint is the full-size can's with two pads more: the half-size can stands at
  its output end, on the same output and ground pads, so the dot clock's track to R20 serves both cans and is as it
  was routed, with no stub on it. Two pads on the +5 V plane are all the copper added to the board the pre-order
  check passed (the folder's README has the measure). On the silkscreen a `1` beside each can's pin 1, and over
  the outline which is whose and what a full-size can asks: `HALF CAN: UPPER 1`, `FULL CAN: LOWER 1,`, `MIDDLE
  HOLES EMPTY`. The half-size can is square and goes into
  its socket four ways. Of another make: not a can whose output is off with pin 1 high. Socket pins in the four
  holes of the can that is used and in no others: under a full-size can the two middle holes are +5 V, and the
  can's case is its ground pin.

**Order of work**
1. This note, checked.
2. The netlist, from V2.0's, with its own checks: **written 2026-11-12**
   (`hardware/cards/video/kicad/v4.0/v40_netlist.py`; its checks pass and are in `make check`).
3. The netlist simulated and timed with the parts' data-sheet numbers, as V3's was: **done 2026-11-12**
   (`tests/video/v40_netsim.py`, in `make check`; two changes to the circuit came of it: the netlist's README).
4. Beside it: the emulators' model and the ROM driver: **done 2026-11-14** on the branch `video-v4-software` (the text
   driver; graphics since 2026-11-24: `/lib/wkg`, `/bin/paint` and `/bin/view`, section 12).
5. The schematic and the board: **the schematic drawn, the board placed and routed 2026-11-12** (`gen_v40.py`,
   `build.sh`: all checks pass). **Reviewed 2026-11-13** (`hardware/cards/video/reviews/v4.0.md`: HIGH 0, MED 4,
   LOW 12), **the review's changes made and the board routed again** the same day, and **once more 2026-11-14 with
   the four clocks laid first**. **`pcb-check`: no failures, one warning (2026-11-14).** To come: the order, when
   the things to confirm are confirmed.

## 14. V4.1: ready for a second card (2026-11-24)

**A design, not ordered; the V4.0 is as it was** (`hardware/cards/video/kicad/v4.0/`, untouched). **Stopped
2026-11-29: the V4.0 is back on the next order in the V4.1's place** (and held, not ordered, since 2026-12-02). V4.1
(`hardware/cards/video/kicad/v4.1/`) is the V4.0 with what a second card needs to draw in its graphics RAM: a drawing
engine, say, which has no bus connector and stands on this card as the sequencer's memory card stands on its logic
card. The second card is video card 2 (`hardware/cards/video-card2/`; on the branch `card2-schematic`, its schematic and a four-layer board routed 2026-11-27, not ordered); this section is the interface it has to keep to.

**Why.** The graphics RAM has a CPU slot every 318 ns, 3.15 million bytes a second. The CPU fills about 9,000 bytes a
second at 1 MHz (45,000 instructions a second, about five a byte): 0.3% of what the RAM can take. A card that uses the
slots the CPU leaves fills the 32,000 bytes of a screen in about 10 ms, where the CPU needs about 3.5 s.

**What is added**: two packages (48 ICs), five resistors, two 2x20 sockets, two 3.2 mm holes for standoffs, and 10 mm
of card (260 mm). The four multiplexers are 74ACT257 for 74ACT157: the same pins, three-state outputs. Without a second
card every one of its lines rests on a resistor and the card is the V4.0 to every program, apart from control 2's spare
bit, which is now **BANK**, and the 6845's registers, which are only written (below).

| Signal | From | What |
|---|---|---|
| XTK# | card 2, idle high | it takes the next CPU slot. It decides as a display slot begins (XD2's fall), by GWR and GRDOE# as they stand; a CPU write that comes later then waits for the slot after (WD = GWR AND XTK#, IC48/A, is WRQ's D) |
| XADIS | card 2, idle low | high in that slot: the multiplexers let GA0-GA15 go |
| XWR | card 2, idle low | that slot writes: W = WRQ OR XWR (IC47/A) makes the -WE pulse and the -OE as WRQ does, WBUF# (IC47/B) keeps the CPU's write buffer off, RDO# (IC47/D) the RAM's outputs if a CPU read begins in it |
| XA16 | card 2, idle low | the RAM's other 64K in that slot |
| GA0-GA15, GD0-GD7 | both | the RAM's address and data |
| XD2, XWE# | this card | D2 and the -WE, each from a gate of IC48, so the clock's own net ends here |
| GWR, GRDOE#, GFXON, SVS, SDE | this card | the CPU in the window (a write, a read), slot mode, VSYNC, DE |
| DATA0-7, PSEL_E#, PSEL_F#, -IO-RD, -IO-WR, -RESET, -INT | the bus | card 2's own ports: OUT PE and IN PF are free (section 9) |
| XPRES | card 2, idle low | a second card is there: IN PC bit 0 |

**The 6845 is only written (decided 2026-11-24; the review's V4-8).** On the V4.0 R/-W is -IO-WR itself and moves 1 to
10 ns from E at every OUT, where the sheet asks 70 to 160 before it. On the V4.1 R/W (IC10 pin 22) is on ground and E is
NOT -IO-WR (IC22/A, its other input on +5 V): no part more. E then rises with RS, CS and the data two steps old and
falls a step before they go. An IN of PA or PB gives no E, and the 6845 never drives the bus: R14-R17 cannot be read
back. Nothing but the monitor's `VR rr` and the test programs read them on main; on the branch `video-v4-software`
neither does (`ROM 2026-11-24 V4`, section 12). `tests/video/v41_netsim.py` writes the 6845 at
1, 3.5 and 6 MHz at four corners: the least to spare is E's width at 6 MHz, 104 ns over the B grade's 220. The figures
are Motorola's MC6845 sheet's, page 3 (1 MHz), and Hitachi's HD6845R / HD6845S sheet's, book page 141 (A and B grades).

Motorola's sheet also wants E high for 25 µs at most (Hitachi's gives no most). E is high for the one step of
`-IO-WR` in an OUT: 2 µs at 1 MHz, 0.33 µs at 6 MHz, and 25 µs only with a counter clock below 80 kHz, so a program
running free cannot pass it. A stop in that step can: single step (the SS/WAIT switch, the STEP-CLK switch or an external
step clock), RESET held with the pipeline on that word (it keeps the last word until RESET is let go), and the bus tester
driving `-IO-WR`. E is then high for as long as the stop lasts, RS, CS and the data steady. The V4.0 has the same in an
OUT, and in an IN of PA or PB as well. With a Motorola part, do not trust a register write that was single-stepped:
write the registers again.

**The RAM's other 64K.** GA16 = (BANK AND SELCPU) OR XA16: control 2's bit 4 puts the window in the upper 64K, two more
pages of off-screen room that the display never shows. BANK = 0 while the second card works.

**A second card's slot**: XTK# at XD2's fall; XADIS at its rise, a gate later its address on GA (74ACT257 or the like);
XWR a gate after that, so that the -WE pulse, which needs 45 of its 79 ns, begins with the address there; its byte on GD
while XWE# is low; at XD2's fall XWR and XA16 off, then its address, then XADIS. A read takes GD at XD2's fall. Slot
mode only (GFX-ON = 1): direct mode has no slots.

**The second card's timing rules (decided 2026-11-25: the V4.1's circuit stays as it is).** Read these first when
designing one:

| Rule | Why | Where from |
|---|---|---|
| XWR rises a gate after the address is on GA, and early enough that the -WE pulse keeps 45 ns of its 79 | the pulse must not begin before the address; the RAM's write pulse is 45 ns at least | `tests/video/v41_netsim.py`, the model's XWR; 45 ns: the AS6C1008-55's, not confirmed on a sheet |
| The address goes on GA no sooner than about 12 ns after XADIS rises | the 74ACT257s take up to 14.6 ns to let go, and 3 ns of overlap is allowed; a fast card 2 on a slow V4.1 overlapped for 9.5 ns in the simulation | TI SCHS248C (14.6 ns), `tests/video/netsim.py` (3 ns); **the 12 ns is worked out, not simulated** |
| With its slowest parts the address is there, and XWR high, in time for the pulse | in the simulation's slowest model the address is on GA about 46 ns after D2, when the pulse could begin at about 40: the XWR rule is what keeps it in order, and any delay added for the rule above eats into it | `Card2.SLOW` in `tests/video/v41_netsim.py`, worked out; check it again with the real parts |

A card 2 write in the slot right after a CPU write dips the RAM's -OE, 3.8 ns in the simulation (W = WRQ OR XWR is low
from WRQ's fall to XWR's rise). It does no harm: the RAM goes off at XWR's rise in that slot as in every other card 2
write slot. This is from reading the circuit and one traced run.

**IC1 is a 74LS85 (2026-11-25; the V4.0's is a 74S85)**, the block select. Its current from ADDR15 is known (1.2 mA at
most on the sheet), and R15 on the memory card has to hold that line low (`docs/cards/memory.md` 4.1). The sheet's only
timing is at 25 °C and 15 pF, 45 ns at most from A or B to A = B, where the 74S85's is 16.5. All of `v41_netsim.py` was run
with 45 ns: no failure, 34 of 34 wiring faults noticed. What it costs, the V4.1's parts slow: a window read in direct
mode at 6 MHz is on the bus 49.8 ns before it is taken (78.3 with the 74S85); the slot-mode margins do not move (40.0 ns
at 3.5 MHz); the runs with a second card pass. At 55 ns, as a guess at a warm part, direct mode keeps 39.8 ns and the
rest is unchanged. Not in the simulation: the CPU's own port of the text RAM (worked out: about 71 ns at 6 MHz, as the
70 ns grade) and the memory card, on the bus beside this one as one read follows another.

**What the CPU has while the second card is busy**: the window works to 2 MHz (a read may find its slot taken once, and
the one after is its own), where it is 3.5 MHz with no second card or an idle one. A program that waits for the card to
finish has the 3.5.

**Proved**: `tests/video/v41_netsim.py` runs all of the V4.0's 51 runs on this netlist, and 13 with a model of a second
card at the headers: random writes and reads over the 128K with the CPU reading and writing the window in between at up
to 96 phases of the count, its parts slow and fast against this card's four corners; BANK; XPRES. No fault; 23 + 10
wiring faults put in are each noticed. The closest margins of the V4.0 that the new parts are in: the RAM's data before
a write pulse ends 10.9 ns (the V4.0's own 34.6), its address 35.2 (57.6), a byte read at 3.5 MHz 40 ns before its
take, as before. The holds are the V4.0's, 2.0 ns. Not judged: handovers with one card's parts at their least
delays and the other's at their most (both stand in one machine, on one supply): up to 9.5 ns on GA there, a fast card
2 on a slow card 1, and none the other way.

**J5**, the address and the slots (both 2x20 sockets, 2.54 mm, odd pins nearer the multiplexers):

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | GND |
| 3 | GA0 | 4 | GA1 |
| 5 | GA2 | 6 | GA3 |
| 7 | GA4 | 8 | GA5 |
| 9 | GA6 | 10 | GA7 |
| 11 | GND | 12 | VCC |
| 13 | GA8 | 14 | GA9 |
| 15 | GA10 | 16 | GA11 |
| 17 | GA12 | 18 | GA13 |
| 19 | GA14 | 20 | GA15 |
| 21 | GND | 22 | VCC |
| 23 | XA16 | 24 | XADIS |
| 25 | GND | 26 | XTK# |
| 27 | GND | 28 | XWR |
| 29 | GND | 30 | XWE# |
| 31 | GND | 32 | XD2 |
| 33 | GND | 34 | GWR |
| 35 | GND | 36 | GRDOE# |
| 37 | GND | 38 | VCC |
| 39 | GND | 40 | GND |

**J6**, the data and the ports:

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | GND |
| 3 | GD0 | 4 | GD1 |
| 5 | GD2 | 6 | GD3 |
| 7 | GND | 8 | GND |
| 9 | GD4 | 10 | GD5 |
| 11 | GD6 | 12 | GD7 |
| 13 | VCC | 14 | VCC |
| 15 | DATA0 | 16 | DATA1 |
| 17 | DATA2 | 18 | DATA3 |
| 19 | GND | 20 | GND |
| 21 | DATA4 | 22 | DATA5 |
| 23 | DATA6 | 24 | DATA7 |
| 25 | VCC | 26 | VCC |
| 27 | PSEL_E# | 28 | PSEL_F# |
| 29 | -IO-RD | 30 | -IO-WR |
| 31 | GND | 32 | GND |
| 33 | -RESET | 34 | GFXON |
| 35 | SVS | 36 | SDE |
| 37 | XPRES | 38 | -INT |
| 39 | GND | 40 | GND |

**The place.** J5 and J6 stand end to end in a column of their own between the graphics RAM and its multiplexers, where
GA and GD run anyway. They are board-to-board connectors, in the middle of the card and not at its edge. The second
card stands over this one's component side on 8.5 mm sockets (11 mm between the boards, chips in sockets take about 9);
H1 under J6 and H2 at the front are for M3 standoffs. It must end short of the front edge: the VGA socket, the two
PS/2 jacks, the crystal and the bulk capacitor are taller. The pair takes two places in the card cage.

**Decided**: the length, 260 mm (confirmed 2026-11-25), and the V4.1 in the V4.0's place on the order (2026-11-24; reversed 2026-11-29: the V4.0 is on the next order and
the V4.1 is stopped; the V4.0 held, not ordered, 2026-12-02).
**To see before an order**: the headers' height against the sockets actually used.

**The 6845 is an HD68B45SP, Hitachi only (2026-11-25)**: the name on the silk and in the parts list; the V4.0 keeps
both makers' names.

**Six layers (2026-11-26).** F.Cu signal, In1.Cu GND plane, In2.Cu and In3.Cu signal, In4.Cu VCC plane, B.Cu signal
(`STACKUP` in `gen_v41.py`), with the V4.0's rules. On four layers the placement did not route: the J5/J6 stack is a
fence across the card (about 116 lines must cross it, room for about 92 between its pins). **Routed 2026-11-26**
(`build.sh`, four orders, optimised; order 1 kept): 0 unconnected, 259 vias, 28.2 m of track, no copper DRC error,
schematic parity 0, ERC none, each plane one piece, `build.sh: ALL CHECKS PASS`; pcb-check `--layers 6`: no failures,
1 warning (IC28 pin 1, NC, as on the V4.0). Not ordered. `hardware/cards/video/kicad/v4.1/README.md` has the rest.
