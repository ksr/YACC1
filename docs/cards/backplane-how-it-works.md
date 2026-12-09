# Backplane: how it works

The backplane is the board every other card of the YACC1 plugs into. It consists of eight 96-pin sockets, wired pin
for pin to one another, and a power feed. It has no chips; the copper only joins the pins. It becomes a **bus**
because every card follows the same rules: which pin carries which signal, which card drives it, and when. The
machine uses version 2.0 of the backplane, made in 2021 (the board itself is printed "BUS BOARD V2.0").

This page explains the backplane and the bus with pictures. It is written for a reader who knows some logic and
electronics but has never seen the YACC1. The full description, with the known problems and the history of the bus,
is on the [Backplane and bus](backplane.md) page, and [The bus](../system/BUS.md) describes every line in detail.

Every picture on this page is a link: click it to open it full size.

[![Cards standing in a backplane, photographed](images/backplane-machine-photo.jpg){ width="560" }](images/backplane-machine-photo.jpg "Open full size")

*The YACC1 running, in 2020 or 2021. Its cards stand in the backplane: the I/O card, with its display and switches,
is in front; the memory and sequencer cards are behind it. The backplane is the strip of green board at the bottom.
It is not known whether this is the V2.0 board or the older V1.1, which had seven sockets. Two pairs of red and black
wires can be seen at the bottom; which pair is the supply is not recorded.*

## 1. Where the backplane sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic. Its CPU is not on one board: it is spread over
several cards, each with one job, and the cards talk to one another over the bus.

The CPU's cards:

- the [sequencer logic](sequencer-logic-how-it-works.md) card, with the
  [sequencer memory](sequencer-memory-how-it-works.md) card plugged onto it: together they are the **sequencer**, the
  control unit. It steps through the microcode and puts each step's control word on the bus;
- the [ALU](alu-how-it-works.md) card, which does the arithmetic and holds the accumulator;
- two [index register](register-how-it-works.md) cards, which hold the sixteen-bit registers R0-R7. R0 is the
  program counter, and the registers are what put addresses on the bus.

Three more cards are not part of the CPU:

- the [memory card](memory-how-it-works.md): the RAM, the system ROM and the
  [CompactFlash interface](cf-how-it-works.md) for the disk;
- the [I/O card](io-how-it-works.md): the serial port for the console (a terminal on another computer), switches,
  lights and a small display;
- the [video card](video-how-it-works.md), which drives a screen.

So seven cards stand in the eight sockets, and one socket is free. Which card stands in which socket is not
recorded; it does not matter to the bus.

[![The YACC1's cards on the bus](images/backplane-in-the-machine.svg)](images/backplane-in-the-machine.svg "Open full size")

The picture shows what each card does on the bus: an arrow into a card means it listens to those lines, an arrow out
of it means it drives them. Every card is connected to every line, but only one card drives a line at a time, and
cards that have no use for a line ignore it. The card that drives the data lines changes from step to step; the
sequencer decides which card it is.

## 2. The board at a glance

[![The backplane V2.0 from above](images/backplane-top-view.svg)](images/backplane-top-view.svg "Open full size")

[![The backplane V2.0, drawn by the design program](images/backplane-v2.0-render-crop.png){ width="400" }](images/backplane-v2.0-render-crop.png "Open full size")

*The backplane V2.0 as the design program draws it, from above. The octagon is 304.8 mm (12 inches) across.*

<table>
<thead><tr><th>Colour</th><th>Group</th><th>Components</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Sockets</b></td><td>X1-X8, DIN 41612 sockets of 96 pins</td>
<td>Hold the cards. Each pin is wired to the same pin of the other seven sockets.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>Power</b></td><td>the +5 V and ground wire pads; C1-C8; the PWR LED with R1 (330 Ω)</td>
<td>The pads bring +5 V and ground to the twelve power pins of every socket. A capacitor beside each socket steadies the supply. The LED shows that the power is on.</td></tr>
</tbody>
</table>

**The connector.** Each socket is a **DIN 41612** connector with 96 pins in three rows of 32, called A, B and C. A
pin is named by its row and number: pin B23 is pin 23 of row B. Pin names such as A3 or C30 are only positions on the
connector, never addresses; the address lines are always written ADDR0 to ADDR15. Each card has the matching plug
along one edge and stands in the backplane on that edge. On every socket of this board row A is on the inside of the
ring and row C on the outside; the drawing marks pin A1 of each with a black dot. The socket numbers, X1 to X8,
follow no order round the ring.

**Power.** Of the 96 pins of a socket, 84 carry signals and 12 carry power: +5 V on pins 2 and 31 of every row,
ground on pins 1 and 32. That puts power at both ends of every card, in all three rows.

**What is not on it.** No buffers, no pull-up or terminating resistors, no clock and no logic: each signal is a plain
copper track that joins the same pin of all eight sockets. The cards carry their own small decoupling capacitors
beside their chips; C1-C8 on the backplane are larger, electrolytic capacitors that steady the supply for the whole
machine.

## 3. The 96 pins

**How to read the names.** A signal whose name starts with "-" is **active low**: it is active when the line is low
(0 volts). `-MEM-WR` low means "write memory". A name without the "-" is **active high**. A number starting with "$"
is hexadecimal. A **strobe** is a line that goes active for a short time to make something happen. For an
active-low strobe the **leading edge** is the fall to 0 volts and the **trailing edge** the rise back to 5 volts.

[![The 96 pins of the bus](images/backplane-pinmap.svg)](images/backplane-pinmap.svg "Open full size")

The pin assignment has its own version number, V3.2, separate from the board's V2.0 (section 8). The signals come in
three groups, as the picture's colours show:

- **Address**, ADDR0-15 (A3-A18): sixteen lines, so the CPU can address 65,536 bytes of memory.
- **Data**, DATA0-15 (A19-A30 and B3-B6): sixteen lines. Memory and the I/O ports use only the low eight, DATA0-7;
  the registers and the ALU use all sixteen when they move a 16-bit value, such as an address.
- **Control**, everything else in rows B and C: 52 lines.

The three rows do not match the three groups. Row A has the address lines and twelve data lines; row B has the top
four data lines, the register controls, and the strobes for memory, I/O and the TMP registers; row C has the
register number for the address, the port number, the ALU's controls and the system lines.

**The control lines, family by family.** Each family is separated by a dark rule in the picture.

| Pins | Lines | What they do |
|---|---|---|
| B7-B8 | `-REG-FUNC-RD`, `-REG-FUNC-LD` | the index register cards are to read out a register, or load one |
| B9-B16 | `REG-RD-ID0-3`, `REG-LD-ID0-3` | the **register numbers**: which register is read out, and which is loaded |
| B17-B22 | `-REG-RD-LO`, `-REG-RD-HI`, `-REG-LD-LO`, `-REG-LD-HI`, `-REG-DN`, `-REG-UP` | which byte of the register is read or loaded; count the register down or up by one |
| B23-B24 | `-MEM-RD`, `-MEM-WR` | read or write memory |
| B25-B26 | `-IO-RD`, `-IO-WR` | read or write an I/O port |
| B27-B30 | `-TMP-REG-RD0`, `-TMP-REG-LD0`, `-TMP-REG-RD1`, `-TMP-REG-LD1` | read or load TMP0 and TMP1, two 16-bit scratch registers on the memory card |
| C3-C6 | `ADDR-REG-ID0-3` | the register number for the address: which register drives the address lines |
| C7-C11 | `IO-ADDR0-3`, `-IO-ADDR-LD` | the **port number** of an I/O read or write (`-IO-ADDR-LD` is not used) |
| C12 | `-VMA` | "valid memory address": the address on the bus is valid; the index registers drive the address lines, and memory and the video card act, only while it is low |
| C13-C14 | `-INT`, `-INTA` | the I/O card's interrupt request to the sequencer (`-INTA`, the answer, is never sent) |
| C15-C24 | `-ALU-FUNC`, `ALU0-3`, `-AC-LD-INV`, `-AC-RD`, `-AC-LD`, `-SR-LD`, `BR-COND` | the ALU card: connect it to the data lines (`-ALU-FUNC`), its function (`ALU0-3`), whether to invert its input, read out or load the accumulator, load the shift register; `BR-COND` is its answer to a branch test |
| C25 | `-HL-SWAP` | a register's high byte is read out onto DATA0-7, so an 8-bit card can take it |
| C26-C27 | `IN`, `OUT` | a switch on the I/O card that a program can test, and a light on the I/O card that a program can turn on and off |
| C28-C30 | `-BUS-EN`, `-RUN`, `-RESET` | the sequencer's drivers are on; not used; reset |

## 4. Who drives which lines

<table>
<thead><tr><th>Group</th><th>Lines</th><th>Driven by</th></tr></thead>
<tbody>
<tr><td style="border-left:5px solid #2563eb"><b>Address</b></td><td>ADDR0-15</td>
<td>The index register cards. The sequencer puts a register's number on ADDR-REG-ID0-3 (C3-C6), and that register puts its 16 bits on the address lines.</td></tr>
<tr><td style="border-left:5px solid #15803d"><b>Data</b></td><td>DATA0-15</td>
<td>The card that the sequencer selects for that step: the memory card (memory, or TMP0 and TMP1), the ALU card (the accumulator), an index register card, the sequencer logic card (its branch and interrupt registers), the I/O card, the video card.</td></tr>
<tr><td rowspan="3" style="border-left:5px solid #dc2626"><b>Control</b></td><td>48 of the 52</td>
<td>the sequencer logic card, from the control word of each step</td></tr>
<tr><td><code>BR-COND</code>, <code>IN</code>, <code>-INT</code></td>
<td><code>BR-COND</code> by the ALU card (the result of a branch test); <code>IN</code> by the I/O card (from its IN switch); <code>-INT</code> by the I/O card (the interrupt request of its serial chip)</td></tr>
<tr><td><code>-RUN</code></td><td>nothing</td></tr>
</tbody>
</table>

Three control lines are connected on the backplane, but no card acts on them: `-IO-ADDR-LD` (C11) and `-INTA` (C14),
which the sequencer drives, and `-RUN` (C29), which nothing drives.

**A card can release the address and data lines.** A card drives the address or data lines only through
**tri-state** buffers: buffers whose outputs can be switched off, which leaves the line free for another card. The
sequencer switches on the buffers of one card at a time, so two cards never drive the same line at once. When no card
drives the data lines they float: nothing on the backplane holds them.

**An example.** To read the low byte of R3 onto the data lines, the sequencer puts 3 on `REG-RD-ID0-3` and makes
`-REG-FUNC-RD` and `-REG-RD-LO` low. The index register card that holds R3 sees its number, switches on its buffers,
and drives the register's low byte onto DATA0-7. The card that is to take the byte, the ALU card for example, is told to
by its own strobe, in the same step or the next one: section 5 says which.

## 5. How the bus is timed

[![Three steps of a memory write on the bus: set-up, strobe, hold](images/backplane-step-timing.svg)](images/backplane-step-timing.svg "Open full size")

The bus has **no clock line**. The YACC1's 1 MHz clock stays on the sequencer logic card. One microcode step lasts
two clock periods, which is 2 µs. At the start of each step the sequencer puts that step's control word on the
control lines. All of them change together, and then they do not change again until the step ends. The other cards
have no clock of their own for the bus: they respond only to the control lines.

**Microcode.** Each machine instruction is carried out as a short list of steps, and all the lists together are the
**microcode**, stored on the sequencer memory card. For each step the microcode gives one **control word**: one bit
for each control line the sequencer drives, and a few more bits that the sequencer uses itself.

**Why a transfer takes several steps.** All the control lines change at the same moment, so a card cannot be told to
put its byte on the bus a little before a strobe within one step. To write a byte to memory, the microcode therefore:

1. **sets up**: the address and the byte go on the bus;
2. **strobes**: `-MEM-WR`, one bit of the control word, goes low for one step;
3. **holds**: the strobe ends, and the address and byte stay one step longer.

The memory takes the byte at the trailing edge of `-MEM-WR`, the start of step 3. The hold step is there because the
control word that ends the strobe could otherwise also switch off the byte's drivers at that same moment, and the
memory might see the byte vanish as it takes it.

The step in which the data must be ready depends on the chip that receives it:

- A register that takes its data at the **leading edge** of its strobe (the accumulator on the ALU card, the TMP
  registers on the memory card, the instruction register on the sequencer logic card) needs the data on the bus a
  step **before** the strobe.
- A chip that takes its data at the **trailing edge** (the memory chips, the I/O ports, the index registers when they
  are loaded or counted) needs the data to stay on the bus for the whole strobe step.

The microcode is written to follow this rule. The worked examples on the card pages follow it step by step: a memory
read and write on the [memory card's page](memory-how-it-works.md), an I/O write and read on the
[I/O card's page](io-how-it-works.md).

## 6. Weak points of the bus

- **The sequencer's drivers can be switched off.** The sequencer logic card can switch off the chips that drive 31 of
  its control lines. It does this when its line `-BUS-EN` (C28) is high, which it is while the microcode is being
  loaded at power-on (about a minute). While the drivers are off, those lines are not driven by anything, and the
  bus has no pull-up resistors to hold them. The cards stay quiet because `-BUS-EN` itself is always driven: the
  memory, register and ALU cards use it to switch off their own selects, and the I/O and video cards' strobe inputs
  are TTL chips, on which an undriven input reads as high, that is, inactive. The undriven active-high lines (the
  port number, the ALU's function lines) have no defined value, and on cards built with 74HC (CMOS) chips an undriven
  input may sit between high and low.
- **Seventeen lines are always driven.** The sequencer logic card drives 17 lines whether `-BUS-EN` is high or low:
  the register numbers (B9-B16 and C3-C6), the two register load strobes (B18, B20), `OUT`, `-BUS-EN` itself and
  `-RESET`.
- **The bus tester needs the sequencer logic card out.** The [bus tester](bus-tester-how-it-works.md) is a card that
  drives the bus from a computer over a USB serial cable, in place of the CPU, to test the other cards one line at a
  time. It drives the same 17 lines, and two drivers on one line fight each other, so the sequencer logic card must be taken out before the tester is
  used. The tester then drives `-BUS-EN` low itself, so that the cards act.
- **No power-on reset.** `-RESET` (C30) comes from a switch on the sequencer logic card. Until it is pressed,
  anything that a reset would clear (the registers' counters, the ALU's flags) holds whatever value it happened to
  power up with. No card except the sequencer logic card drives `-RESET`. A card that needs an active-high reset
  inverts the line on the card (the I/O card does, for its serial chip).

## 7. Where the pin names come from

The pin assignment is kept in one schematic, the **Bus Template** (now V3.2, from 2020); every card's schematic
starts as a copy of it, so the connector on every card has the same list of signal names. The four pins C3-C6 had
other names in V3.1, for an older card; three cards drawn before the change still show the old names there, and none
of them uses those pins. The [full page](backplane.md) has the history.

## 8. What is not yet confirmed

- **C1-C8.** The design files give no value for these capacitors, and the value fitted is not recorded.
- **The power feed.** The current rating of the wire pads and of the wires to the supply is not recorded.
- **Which card stands in which socket** is not recorded, nor what, if anything, is in the eighth socket.
- **The photo** was taken in 2020 or 2021. It is not known whether it shows the V2.0 backplane or the older V1.1.
- **The shape.** The reason for the octagon is not recorded; its effect is that the cards stand in a ring.
