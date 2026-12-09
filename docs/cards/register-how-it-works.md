# Index register card: how it works

The index register card holds the YACC1's sixteen-bit registers. An **index register** is a register that holds an
address: it points into memory, a program reads or writes memory through it, and steps it along by counting it up
or down. Each card has **four** of them, and the machine has **two** cards: card 0 holds R0-R3, card 1 holds R4-R7.
Every register is a **counter**: it counts up or down by one on a single strobe, so the machine steps the program
counter through memory, moves the stack pointer and walks a pointer along a string without passing an address
through the ALU. Any register can also drive the address bus, and be loaded or read over the data bus. The cards in
the machine are **V1.1** (2020).

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation, with every net, gate and design-review finding, is on the
[Index registers](register.md) page.

Every picture on this page is a link: click it to open it full size.

[![Index register card 0 from the machine, photographed](images/register-v1.1-photo.jpg){ width="400" }](images/register-v1.1-photo.jpg "Open full size")
[![The index register card V1.1 with its areas coloured](images/register-v1.1-render-tinted.png){ width="400" }](images/register-v1.1-render-tinted.png "Open full size")

*Left: card 0 from the machine. Right: the same board as a KiCad render, each colour marking the parts that share
one job; the block diagram and the table in section 3 use the same colours. Both stand as the card does in the
machine, with the bus connector at the bottom. The board was laid out in 2020 and carries the project's earlier web
address, onepagecomputer.com. Both cards are this same board; only their jumpers differ.*

The photo of card 0 is the record of the card as built: the chip types and its jumper positions are read from it.
Card 1 has not been photographed.

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic. There is one machine. Its CPU is spread over
several cards that plug into one **bus**: a [backplane](backplane-how-it-works.md) of 96-pin DIN 41612 connectors. Each connector has three rows
of 32 pins, called A, B and C, so a pin is named by its row and number: pin C25 is pin 25 of row C.

[![The index register cards among the YACC1's cards on the bus](images/register-in-the-machine.svg)](images/register-in-the-machine.svg "Open full size")

The bus is a set of shared wires. Every card sees every line, but only one card may drive a group of lines at a
time; the others listen. If two drive the same line at once, one pulling it high and the other low, a large current
flows between them, and the line's level is anyone's guess. The sequencer decides, step by step, which card drives.
There is no clock on the bus: a card acts when one of its control lines changes, and the sequencer times those
changes.

- **The sequencer** is the CPU's control unit, in two parts. The [sequencer memory card](sequencer-memory-how-it-works.md)
  stores the microcode; it plugs onto the [sequencer logic card](sequencer-logic-how-it-works.md), which plays the
  microcode out onto the bus. In every step it names three registers (which one drives the address, which one is
  read or counted, which one is loaded) and sends the strobes that make it happen.
- **The [ALU card](alu-how-it-works.md)** holds the 8-bit accumulator and does the arithmetic. A register byte goes
  to the accumulator, or comes from it, over the data bus.
- **The [main memory card](memory-how-it-works.md)** holds the RAM and the ROM, and two 16-bit scratch registers,
  TMP0 and TMP1, that the microcode uses. The address that memory sees comes from this card.
  **The [I/O card](io-how-it-works.md)** has the serial console, switches and lights; **the
  [video card](video-how-it-works.md)** has the screen.

**The address bus.** This card drives the address lines, ADDR0-15: one register at a time puts its sixteen bits
there, and that is the address memory reads or writes. Most of the time it is R0, the program counter. The card never
decodes an address: it does not care where in memory its registers point.

**Why 16 data lines on an 8-bit machine.** Memory and the accumulator are 8 bits wide and use only DATA0-7. The bus
has sixteen data lines, DATA0-15, so that a whole register can travel on it at once: from one register to another,
or to and from TMP0 and TMP1 on the memory card. To get a single byte to or from DATA0-7, this card has a third,
crossed connection that brings a register's high byte down to DATA0-7 (section 6).

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. The list for one
instruction is its **record**, and all the records together are the **microcode**. Each step is one stored word,
with one bit for each control line saying whether that line is active in that step. A step is two clock periods,
2 µs at the YACC1's 1 MHz clock. Loading a register takes three steps (section 9).

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-REG-UP` low means "count up". A name without the "-" is **active high**. A number starting with "$" is
hexadecimal. A **strobe** is a line that goes active for a short time to make something happen, such as a register
load. The **trailing edge** of an active-low strobe is its rising edge, where it goes high again.

The control lines this card obeys, all from the sequencer logic card:

- `REG-RD-ID0-3`, `REG-LD-ID0-3`, `ADDR-REG-ID0-3`: three register numbers (section 4).
- `-REG-FUNC-RD`, `-REG-FUNC-LD`: "the read number is valid", "the load number is valid".
- `-VMA` (valid memory address): "the address number is valid; drive the address bus". The microcode holds it low in
  every step, so some register always drives the address.
- `-REG-RD-LO`, `-REG-RD-HI`, `-REG-LD-LO`, `-REG-LD-HI`: read or load the low byte, the high byte.
- `-REG-UP`, `-REG-DN`: count up, count down.
- `-HL-SWAP`: use the crossed connection.
- `-BUS-EN`: the machine is running. The logic card holds it high until the sequencer memory card is ready (it says
  so on a line called READY), and nothing on this card acts until it goes low.
- `-RESET`: clear every register to 0.

Section 11 lists every bus line the card uses, with its pin.

## 2. What the registers are for

[![A register as a pointer: LDAVR R7 and INCR R7](images/register-pointer.svg)](images/register-pointer.svg "Open full size")

- **R0 is the program counter** (PC): the address of the next instruction byte. In nearly every step R0 drives the
  address bus, and the fetch counts it up after each byte it reads. A jump loads it.
- **R1 is the stack pointer** (SP). Calls (JSR), returns (RET), pushes and pops use it as their address, and count it
  down and up.
- **R2 belongs to the microcode.** LDA, STA, LDR, STR, LDT and STT put their operand's address into R2 and use it to
  reach memory; they leave it changed. Programs must not keep anything in R2. The emulators keep a separate register
  for this, so a program that uses R2 runs there and fails on the machine.
- **R3-R7 are the program's own**: pointers into memory and 16-bit counters.

The picture shows the plainest use of an index register, from the monitor's routine that prints a string. R7 holds
the address of the next character. LDAVR R7 (load the accumulator via R7) makes R7 drive the address bus for steps
3-7 of its record, while memory puts the byte there on DATA0-7 and the accumulator takes it. INCR R7 then counts R7
up by one, in a single step. The two cards work side by side: card 1's R7 drives the address while card 0's R0 is
off the address bus, and the next fetch puts R0 back.

**At reset** every register is cleared to 0, so R0 points at $0000 and the machine starts fetching there. The main
memory card makes the ROM answer at that address for the first instruction; its
[page](memory-how-it-works.md) (section 7) shows how.

## 3. The card at a glance

<table>
<thead><tr><th></th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>Register 0</b> (R0 or R4)</td><td>IC3-IC6 74HC193; IC7, IC8 and IC41, IC42 74HC244; IC1 74HC32</td>
<td>The counter, its read buffers, its address buffers, and the gates for its count and load strobes.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td><b>Register 1</b> (R1 or R5)</td><td>IC9-IC12 74HC193; IC13, IC14 and IC17, IC18 74HC244; IC15 74HC32</td>
<td>The same.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>Register 2</b> (R2 or R6)</td><td>IC19-IC22 74HC193; IC23, IC24 and IC27, IC28 74HC244; IC25 74HC32</td>
<td>The same.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>Register 3</b> (R3 or R7)</td><td>IC29, IC30, IC43, IC44 74HC193; IC45, IC46 and IC49, IC50 74HC244; IC47 74HC32</td>
<td>The same.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Card and register select</b></td><td>IC32, IC33, IC38 74HC139; IC31, IC40 74HC32; IC2, IC26 74HC32 (the read gates: IC2 for registers 0 and 1, IC26 for 2 and 3); IC34 CD4077; J1, J2, J3</td>
<td>Decide whether this card is picked, which of its registers, and for which job.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td><b>Data transceivers</b></td><td>IC35, IC36, IC37 74HC245; RN1, RN2 10k x 8</td>
<td>Join the bus's data lines to the card's own data lines: straight, or crossed to bring the high byte to DATA0-7.</td></tr>
</tbody>
</table>

Card 0 carries a mix of HC and LS parts (section 12); the table gives the HC types.

**The chips.**

- A **counter** (here the 74HC193) holds a 4-bit number. A short low pulse on its UP input adds one when the pulse
  ends; on its DN input, takes one away. When it passes from 15 to 0 (or 0 to 15) it sends a **carry** (or
  **borrow**) pulse to the next chip, so four of them in a chain count sixteen bits. It can also be **loaded**: while
  its LD input is low its outputs follow its four data inputs.
- A **buffer** (the 74HC244) passes eight signals through unchanged when it is enabled ("on"). When it is off, its
  outputs let go of the lines, so that another chip can drive them.
- A **transceiver** (the 74HC245) is a buffer that works in both directions; one input picks the direction.
- A **decoder** (the 74HC139, two to a chip) turns a 2-bit number into one of four outputs, and only when it is
  enabled. The card has three 74HC139 chips, so six decoders.
- The **74HC32** holds four OR gates. With active-low signals an OR works as an AND: its output is low only when
  both inputs are low.
- The **CD4077** is four XNOR gates (output 1 when both inputs are equal). The card uses them as inverters and as a
  "both or neither" test.
- **J1-J3** are jumper headers; **RN** is a resistor network, eight resistors in one package. A **pull-up** is a
  resistor to the supply that makes a line read 1 when nothing drives it.

## 4. Naming a register

[![The register number, the three fields, and one number worked through](images/register-ids.svg)](images/register-ids.svg "Open full size")

The sequencer names a register with a 4-bit number, 0 to 7 in use. It sends **three** such numbers on the bus at
once, each for a different job:

- **REG-RD-ID0-3**, with `-REG-FUNC-RD` low: the register to **read** onto the data bus, or to **count** up or down.
- **REG-LD-ID0-3**, with `-REG-FUNC-LD` low: the register to **load** from the data bus.
- **ADDR-REG-ID0-3**, with `-VMA` low: the register that **drives the address bus**.

The three fields are independent, so in one step R0 can drive the address while R4 is loaded: MVIW does that
(section 7).

**How a card answers.** Each field goes through two decoders and a jumper. Take REG-RD-ID = 6, binary 0110:

1. The first decoder, IC32A, looks at bits 3-2 (01) and drives its output Y1 low. It works only while
   `-REG-FUNC-RD` and `-BUS-EN` are both low (an OR gate in IC31 combines them).
2. The jumper J1 joins one of IC32A's four outputs to a line called `-RDSEL`. On card 1 its cap is on position 1,
   so Y1 reaches `-RDSEL`: "this card is picked to read".
3. `-RDSEL` enables the second decoder, IC33A, which looks at bits 1-0 (10) and picks register 2 of the card: R6.

On card 0 the cap is on position 0. Y0 stays high, so IC33A picks nothing, and card 0 ignores the number. The load
field uses IC32B, J2 and IC33B in the same way, and the address field IC38B, J3 and IC38A.

[![The jumper settings of the two cards](images/register-jumpers.svg)](images/register-jumpers.svg "Open full size")

J1 (RD: read and count), J2 (LD: load) and J3 (AD: address) are 2 x 4 headers at the bottom corners of the card.
Each takes one cap, in one of four positions marked 0 to 3 on the silk: the value of bits 3-2 this card answers to.

- **Card 0 (R0-R3):** all three on position 0 (pins 1-2), as the photo shows.
- **Card 1 (R4-R7):** all three on position 1 (pins 3-4). Card 1 has not been photographed; that it answers as R4-R7
  is proven by the programs that use them.

There are three headers because each field has its own decoders. All three of a card must carry the same position,
or the card would answer to one number for reading and another for loading. Two cards on the same position both
answer; a read then gives a mix of the two registers. With four positions the bus could take four cards, sixteen
registers; the machine has two.

## 5. Inside the card

[![Block diagram of the index register card V1.1](images/register-block-diagram.svg)](images/register-block-diagram.svg "Open full size")

The picture has the bus on the left. Blue is address, green is data and red is control. Register 0 is drawn in
full; the other three are the same, with their own part numbers.

**The card's own data bus.** The bus's data lines, DATA0-15, reach the card through three transceivers. On the card
the same lines are called **ADATA0-15**. IC35 and IC36 join them straight (DATA0-7 to ADATA0-7, DATA8-15 to
ADATA8-15); IC37 joins DATA0-7 to **ADATA8-15**, the crossed connection. RN1 and RN2 pull ADATA up when nothing on
the card drives it.

**One register.** Four 74HC193 counters, IC3-IC6, make one 16-bit counter, bits 0-3 to bits 12-15. Their data inputs
are ADATA0-15, so a load takes what is on ADATA. Their outputs go to three sets of buffers: **IC7** puts the low
byte on ADATA0-7 and **IC8** the high byte on ADATA8-15 (the read path), and **IC41 and IC42** put all sixteen bits
on ADDR0-15, the address bus.

**The strobe gates.** Each strobe from the bus reaches a register only if that register is picked. An OR gate does
it: its inputs are the register's "picked" line and the strobe, both active low, and its output is low only when
both are low. **IC1** has four such gates for register 0: `-REG-UP` and `-REG-DN` (to the lowest counter only; the
others count by the carry and borrow chain), `-REG-LD-LO` (to IC3 and IC4) and `-REG-LD-HI` (to IC5 and IC6).

**Reading.** The read strobes go through the same kind of gate, in IC2 (registers 0 and 1) and IC26 (registers 2
and 3): `-REG-RD-LO` switches on IC7, `-REG-RD-HI` switches on IC8. A read of both puts all sixteen bits on ADATA.

**The address.** The address field's "picked" line switches on IC41 and IC42 directly, with no strobe: a register
picked by ADDR-REG-ID drives ADDR0-15 for as long as it stays picked.

**The select logic** is section 4's decoders and jumpers, IC31 and IC40 (the OR gates that combine `-REG-FUNC-RD`,
`-REG-FUNC-LD` and `-VMA` with `-BUS-EN`), and IC34, which chooses the transceiver (section 6).

## 6. How the card joins the data bus

[![The four cases of how the card joins the data bus](images/register-paths.svg)](images/register-paths.svg "Open full size")

IC34 and two OR gates in IC31 decide which transceivers are on. They look at whether this card is picked to read
(or count), picked to load, or both, and at `-HL-SWAP`. The direction is set by whether the card is picked to load:
then the bus drives ADATA; otherwise ADATA drives the bus.

- **Picked for one job, `-HL-SWAP` high:** IC35 and IC36 on, straight through. Reading, the register drives the
  bus; loading, the bus drives the register. A copy from a register on one card to a register on the other moves
  all sixteen bits this way in one load.
- **Picked for one job, `-HL-SWAP` low:** IC37 on. A register's high byte meets DATA0-7, the side the accumulator
  and memory use. MVRHA (the high byte to the accumulator) and the high byte of MVIW go this way.
- **Picked to read and to load:** all three off. The copy runs from one register to another over ADATA, inside the
  card. MOVRR R0,R3, for example, copies all sixteen bits in one load. The crossed connection needs the bus, so a
  copy within one card cannot move a byte from one half to the other.
- **Not picked:** all three off; the card is off the data bus.

**A count drives the bus too.** The transceivers switch on for the "picked" line alone. In a count step,
`-REG-FUNC-RD` picks the register but no read strobe switches on its read buffers, so ADATA sits at the pull-ups'
$FFFF and the straight transceivers put that on DATA0-15. Nothing takes it, and the microcode makes sure no other
card drives the data bus in a count step (section 7).

## 7. Following one instruction: MVIW

MVIW R4,$2011 ("move immediate word": load R4 with the 16-bit number that follows the opcode) loads R4 with $2011.
In memory it is three bytes: the opcode $1C, then $20, then $11. The YACC1 keeps 16-bit words in memory high byte
first. In the microcode loaded in the machine its record is 15 steps. "low" means the line is active in that step;
a blank means it is not.

<table>
<thead><tr><th>Step</th><th><code>-MEM-RD</code></th><th>Read/count</th><th>Load</th><th>Strobe</th><th><code>-HL-SWAP</code></th><th>DATA0-7</th><th>R4</th><th>What happens</th></tr></thead>
<tbody>
<tr><td>0</td><td>low</td><td></td><td></td><td></td><td></td><td>$1C</td><td>old</td><td>fetch: R0 drives the address, memory puts the opcode on the bus</td></tr>
<tr><td>1</td><td>low</td><td></td><td></td><td></td><td></td><td>$1C</td><td>old</td><td>the sequencer takes the opcode and goes to MVIW's record</td></tr>
<tr><td>2</td><td></td><td>R0</td><td></td><td>UP</td><td></td><td>$FF</td><td>old</td><td>R0 counts up; card 0 drives $FFFF</td></tr>
<tr><td>3</td><td>low</td><td></td><td></td><td></td><td></td><td>$20</td><td>old</td><td>memory puts the high byte on the bus</td></tr>
<tr><td>4</td><td>low</td><td></td><td>R4</td><td></td><td>low</td><td>$20</td><td>old</td><td>set-up: card 1 picked to load R4, through IC37</td></tr>
<tr><td>5</td><td>low</td><td></td><td>R4</td><td>LD-HI</td><td>low</td><td>$20</td><td>$20xx</td><td>strobe: R4's high byte follows $20</td></tr>
<tr><td>6</td><td>low</td><td></td><td>R4</td><td></td><td>low</td><td>$20</td><td><b>$20xx</b></td><td>hold: the strobe has ended; $20 stays</td></tr>
<tr><td>7</td><td></td><td>R0</td><td></td><td>UP</td><td></td><td>$FF</td><td>$20xx</td><td>R0 counts up; card 0 drives $FFFF</td></tr>
<tr><td>8</td><td>low</td><td></td><td></td><td></td><td></td><td>$11</td><td>$20xx</td><td>memory puts the low byte on the bus</td></tr>
<tr><td>9</td><td>low</td><td></td><td>R4</td><td></td><td></td><td>$11</td><td>$20xx</td><td>set-up: card 1 picked to load R4, straight</td></tr>
<tr><td>10</td><td>low</td><td></td><td>R4</td><td>LD-LO</td><td></td><td>$11</td><td>$2011</td><td>strobe: R4's low byte follows $11</td></tr>
<tr><td>11</td><td>low</td><td></td><td>R4</td><td></td><td></td><td>$11</td><td><b>$2011</b></td><td>hold</td></tr>
<tr><td>12</td><td></td><td>R0</td><td></td><td>UP</td><td></td><td>$FF</td><td>$2011</td><td>R0 counts past the instruction; card 0 drives $FFFF</td></tr>
<tr><td>13</td><td>low</td><td></td><td></td><td></td><td></td><td>next</td><td>$2011</td><td>memory puts the next opcode on the bus</td></tr>
<tr><td>14</td><td>low</td><td></td><td></td><td></td><td></td><td>next</td><td>$2011</td><td>the record ends</td></tr>
</tbody>
</table>

"Read/count" is the register REG-RD-ID names with `-REG-FUNC-RD` low; "Load" the register REG-LD-ID names with
`-REG-FUNC-LD` low. ADDR-REG-ID is 0 throughout: R0 drives the address in every step, and card 1 never touches the
address bus.

Two cards worked in this instruction. Card 1's R4 was loaded. Card 0's R0 drove the address and counted three
times; in each count step (2, 7 and 12) card 0 is picked to count, so it also puts $FFFF on the data bus
(section 6). Those are the steps in which `-MEM-RD` is high: memory has let go of the bus before R0 is picked, so the
two never drive it at once.

## 8. Reading a register: MVRHA

MVRHA R7 ("move register high to accumulator") copies R7's high byte into the accumulator. Its record, after the
fetch:

<table>
<thead><tr><th>Step</th><th>What the sequencer sends</th><th>What happens</th></tr></thead>
<tbody>
<tr><td>3</td><td>nothing</td><td>a gap after the fetch</td></tr>
<tr><td>4</td><td><code>-REG-FUNC-RD</code> with REG-RD-ID = 7, <code>-REG-RD-HI</code>, <code>-HL-SWAP</code>; the ALU's <code>-ALU-FUNC</code></td><td>set-up: card 1 is picked to read R7. IC46 puts R7's high byte on ADATA8-15, and IC37 carries it to DATA0-7</td></tr>
<tr><td>5</td><td>the same, and <code>-AC-LD</code></td><td>strobe: the accumulator takes the byte</td></tr>
<tr><td>6-7</td><td>the same, without <code>-AC-LD</code></td><td>hold; step 7 ends the record</td></tr>
</tbody>
</table>

A read is a load seen from the other side: the register drives the bus for three steps, and the card that takes the
byte (here the ALU) strobes in the middle one. With the monitor's delay loop, `DECR R7 / MVRHA R7 / BRNZ loop`, this is
how a program tests a 16-bit counter: count it, read its high byte, branch while it is not zero.

## 9. Loads

[![The timing of a register load](images/register-load-timing.svg)](images/register-load-timing.svg "Open full size")

A 74HC193 load is **level-sensitive**: while LD is low, the counter's outputs follow its inputs; when LD goes high,
they keep the last value. So the value that stays is the one on ADATA at the **trailing** edge of the strobe. If the
byte changed during the strobe step, the register would briefly hold the wrong value and keep whatever was there at
the end, so the byte must be steady for the whole strobe step.

The microcode therefore loads in three steps, **set-up**, **strobe**, **hold**: the register is picked and the source
(memory, the accumulator, another register) is on the bus in the set-up step, the strobe is low in the middle step,
and everything stays for the hold step after it. In MVIW, memory already has the byte on the bus in step 3, a step
before the set-up.

## 10. Counting

[![DECR on a register that holds $2000, and the timing of a count](images/register-counting.svg)](images/register-counting.svg "Open full size")

A 74HC193 counts at the **rising** edge of its UP (or DN) input. That input is IC1's OR of the register's "picked"
line and the count strobe: it goes low when both are low, and rises when either goes away, which is the count. Only
the lowest counter receives it. A counter that wraps, $0 to $F counting down, sends a borrow to the next, so DECR on
$2000 ripples through all four chips and gives $1FFF.

In the microcode loaded in the machine, DECR picks the register a step before the strobe; INCR, and the PC's counts
during the fetch, pick it in the same step as the strobe. In every case the picked line and the strobe end together,
at the end of the strobe step. They must: if the register were let go while the strobe was still low, the OR would
rise at that moment and the register would count early, and if another register were picked while the strobe was
still low, that register would count as well. The review of 2026-09-21 checked every record: no record does either.

## 11. The bus signals the card uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>On the card</th></tr></thead>
<tbody>
<tr><td style="border-left:5px solid #2563eb"><b>Address, out</b></td>
<td>ADDR0-15</td><td>A3-A18</td><td>the picked register, when ADDR-REG-ID names it and <code>-VMA</code> is low</td></tr>
<tr><td style="border-left:5px solid #15803d"><b>Data</b></td>
<td>DATA0-15</td><td>A19-A30, B3-B6</td><td>in: a load. Out: a read (and $FFFF in a count step)</td></tr>
<tr><td rowspan="11" style="border-left:5px solid #dc2626"><b>Control, in</b></td>
<td><code>-REG-FUNC-RD</code></td><td>B7</td><td>REG-RD-ID is valid: read or count</td></tr>
<tr><td><code>-REG-FUNC-LD</code></td><td>B8</td><td>REG-LD-ID is valid: load</td></tr>
<tr><td><code>REG-RD-ID0-3</code></td><td>B9-B12</td><td>the register to read or count</td></tr>
<tr><td><code>REG-LD-ID0-3</code></td><td>B13-B16</td><td>the register to load</td></tr>
<tr><td><code>-REG-RD-LO</code>, <code>-REG-RD-HI</code></td><td>B17, B19</td><td>read the low byte, the high byte</td></tr>
<tr><td><code>-REG-LD-LO</code>, <code>-REG-LD-HI</code></td><td>B18, B20</td><td>load the low byte, the high byte</td></tr>
<tr><td><code>-REG-DN</code>, <code>-REG-UP</code></td><td>B21, B22</td><td>count down, count up</td></tr>
<tr><td><code>ADDR-REG-ID0-3</code></td><td>C3-C6</td><td>the register that drives the address</td></tr>
<tr><td><code>-VMA</code></td><td>C12</td><td>valid memory address: drive the address bus</td></tr>
<tr><td><code>-HL-SWAP</code></td><td>C25</td><td>use the crossed connection, IC37</td></tr>
<tr><td><code>-BUS-EN</code>, <code>-RESET</code></td><td>C28, C30</td><td>the machine is running; clear every register to 0</td></tr>
<tr><td style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>VCC, GND</td><td>A2, B2, C2, A31, B31, C31 / A1, B1, C1, A32, B32, C32</td><td>power for every chip, and the PWR LED</td></tr>
</tbody>
</table>

A pin such as C25 is a connector pin, row C, pin 25; it is not an address line. The [full page](register.md)
(section 2) lists every pin, and [The bus](../system/BUS.md) describes every line.

## 12. Things to know

- **A missing card reads $FF.** With only card 0 fitted, nothing answers to R4-R7: a read of one of them leaves the
  data lines undriven, and loads and counts to them are lost. On the machine such a read gave $FF. That is how the
  absent second card was found on 2026-09-22. The test program `romdiag` checks it at stage 9 (`MVIW R7,$2011`,
  then `MVRHA R7`: $20 with two cards, $FF with one). The card's own pull-ups do not reach the bus when its
  transceivers are off, and the bus has no pull-ups of its own, so why undriven lines read $FF is not recorded.
- **No power-on reset.** The counters start at random values. `-RESET`, low while the sequencer logic card's
  RUN-RESET toggle is on RESET, clears them all to 0 (through IC34, used as an inverter).
- **The $FFFF of a count step.** Until 2026-09-29 the microcode counted R0 in steps where memory was also driving
  the bus, so the two drove the data lines against each other. The microcode was changed (loaded 2026-10-04) so that
  the fetch no longer does it; the card was not changed. Two records of the loaded microcode still have such a step:
  in step 5 of JSRUR ($06) and BRUR ($AD) the card reads R0 (`-REG-FUNC-RD`) while `-MEM-RD` still holds the
  operand byte, so for that one step the card and the memory card drive the data lines together. A fix is in the
  microcode generator (2026-12-08: the read moves to step 6, with the count), not loaded. The instructions work on
  the machine; how the two drivers settle in that step has not been measured.
- **IC34's input levels.** The CD4077 wants 3.5 V for a 1. On card 0 one of its inputs comes from an LS part, IC32,
  which promises only 2.7 V. It works on these parts; a measurement on IC34 would settle the margin. The
  [full page](register.md) (section 4, review item R1) has the details.
- **The chip types.** The board's files name 74LS192 counters; card 0 carries 74HC193s. A 74LS192 counts in decimal
  and would not work here. Card 0 also has a mix of HC and LS gates: IC32 is a 74LS139, IC1 and IC26 are 74LS32s.
  This page follows the card. Card 1 has not been photographed.
- **The microcode on other pages.** The step numbers on this page are read from the microcode the machine runs. A
  newer version, not yet loaded, numbers some records differently.

*Testing.* The two cards have run every program the machine has run; `romcount` ran overnight into 2026-09-23 and
the bench tests pass (15 of 15 on 2026-11-09). The [full page](register.md) (section 6) has the 2020 bus-tester
script and what to measure if a register misbehaves.
