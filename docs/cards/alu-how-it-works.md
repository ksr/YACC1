# ALU card: how it works

The ALU card does the YACC1's arithmetic. It holds the **accumulator** (AC), the one 8-bit register that every
arithmetic and logic instruction works on, and the **ALU**, the arithmetic and logic unit: an adder, AND, OR and
XOR gates, and a shift register. It also holds the **carry**, a one-bit store, and it answers the sequencer's branch
questions ("is the accumulator zero?", "is the carry set?") on a line called BR-COND. The card in the machine is
**V3.2** (2020).

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation, with every net, gate and design-review finding, is on the
[ALU](alu.md) page.

Every picture on this page is a link: click it to open it full size.

[![The ALU card V3.2 from the machine, photographed](images/alu-v3.2-photo.jpg){ width="400" }](images/alu-v3.2-photo.jpg "Open full size")
[![The ALU card V3.2 with its areas coloured](images/alu-v3.2-render-tinted.png){ width="400" }](images/alu-v3.2-render-tinted.png "Open full size")

*Left: the V3.2 card from the machine. Right: the same board as a KiCad render, each colour marking the parts that
share one job; the block diagram, the code picture and the table in section 2 use the same colours. Both stand as
the card does in the machine, with the bus connector at the bottom. The board was laid out in 2020, before the YACC1
cards' lettering was turned to read upright with the card standing, so much of it reads sideways or upside down. It
carries the project's earlier web address, onepagecomputer.com.*

The photo is the record of the card as built. The chip types, the jumper positions, the two empty resistor-network
sockets at the bottom left (RN1 and RN2, which the render draws fitted) and the extra LED on SV1 at the top are all
read from it.

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit CPU made of 74-series logic. There is one machine. Its CPU is spread over several
cards, and every card plugs into one **bus**: a [backplane](backplane-how-it-works.md) of 96-pin DIN 41612 connectors. Each connector has three
rows of 32 pins, called A, B and C, so a pin is named by its row and number: pin C24 is pin 24 of row C.

[![The ALU card among the YACC1's cards on the bus](images/alu-in-the-machine.svg)](images/alu-in-the-machine.svg "Open full size")

The bus is a set of shared wires. Every card sees every line, but only one card may drive the data lines at a time;
the others listen. The sequencer decides, step by step, which card that is. There is no clock on the bus: a card acts
when one of its control lines changes, and the sequencer times those changes.

- **The sequencer** (two cards: the [sequencer logic](sequencer-logic-how-it-works.md) and the
  [sequencer memory](sequencer-memory-how-it-works.md)) is the CPU's control unit. It drives every control line, and
  it tells this card what to do: which function, and when to load the accumulator.
- **The [index registers](register-how-it-works.md)** (two cards) hold the sixteen-bit registers R0-R7. R0 is the
  program counter (PC). They count up and down by themselves, so 16-bit register arithmetic never passes through
  this card.
- **The [main memory card](memory-how-it-works.md)** holds the RAM, the ROM and two 16-bit scratch registers, TMP0
  and TMP1, that the microcode uses. **The [I/O card](io-how-it-works.md)** has the serial console, switches and
  lights, including the IN switch this card can test; **the [video card](video-how-it-works.md)** has the screen.

**Why 16 data lines on an 8-bit machine.** The registers R0-R7 are 16 bits wide and move whole over the bus, so the
bus has 16 data lines, DATA0-15. The accumulator is 8 bits, and this card works on the low eight, DATA0-7. It looks
at the high eight only for one test (section 8). It never looks at the address lines: what it works on is whatever
another card puts on the data bus (memory, TMP0, a register).

**The accumulator going out.** The card also drives the bus when asked. A store, STA, is the everyday case: the card
puts the accumulator on DATA0-7, and the memory card writes that byte.

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. The list for one
instruction is its **record**, and all the records together are the **microcode**, stored on the sequencer memory
card. Each step is one stored word, with one bit for each control line saying whether that line is active in that
step. A step is two clock periods, 2 µs at the YACC1's 1 MHz clock. Loading the accumulator takes three steps
(section 6).

**What the sequencer does with BR-COND.** For a conditional branch the microcode asks this card a question by
setting a code (section 4). The card answers on BR-COND: 1 means yes. The sequencer reads the answer in the next
step. If it is 1, the branch's load of the PC goes through and the program jumps; if it is 0, the load is blocked
and the program carries on with the next instruction. The [sequencer logic page](sequencer-logic-how-it-works.md)
(section 6) shows how.

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-AC-LD` low means "load the accumulator". A name without the "-" is **active high**. A number starting with
"$" is hexadecimal. A **strobe** is a line that goes active for a short time to make something happen, such as a
register load. The **leading edge** of an active-low strobe is its falling edge, where it goes low.

The control lines this card obeys, all driven by the sequencer:

- `-ALU-FUNC`: the card is at work; its link to the data bus is switched on.
- `ALU0-3`: the code, a number that picks the function, the branch test and the shift register's move.
- `-AC-LD`: load the accumulator (and, for some functions, the carry).
- `-AC-RD`: put the accumulator on the data bus.
- `-AC-LD-INV`: load the accumulator inverted, and invert the branch answer.
- `-SR-LD`: clock the shift register.

Section 11 lists every bus line the card uses, with its pin.

## 2. The card at a glance

<table>
<thead><tr><th></th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td><b>Bus transceivers</b></td><td>IC10, IC11 74HC245; RN1, RN2 10k x 8</td>
<td>Join the bus's data lines to the card's own data lines, inwards or outwards.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>Accumulator and load path</b></td><td>IC5 74HC374 (the accumulator); IC2 74HC240, IC3, IC12, IC13 74HC244</td>
<td>Hold the accumulator, load it straight or inverted, and put it on the bus.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td><b>Adder</b></td><td>IC35, IC36 74HC283; IC33, IC34 74HC86; IC37 74HC244</td>
<td>Add and subtract.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>AND, OR, XOR, zero</b></td><td>IC18, IC19 74HC08; IC21, IC22 74HC32; IC14, IC15 74HC86; IC16, IC17, IC20, IC23 74HC244</td>
<td>The logic functions, and a constant 0.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>Shift register</b></td><td>IC29, IC30 74HC194; IC28, IC32 74HC153; IC31 74HC244</td>
<td>Shift and rotate.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ecfccb;border:3px solid #4d7c0f;border-radius:3px"></span></td>
<td><b>Compare and branch test</b></td><td>IC24, IC25 74HC85; V1, V2 CD4078; IC26 74HC251</td>
<td>Compare, test for zero, and answer the branch question on BR-COND.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Function select, carry, gates</b></td><td>IC8 74HC138; IC9 74HC74 (the carry and the shift-out bit); IC1 74HC04, IC4 74HC00, IC6 74HC08, IC7 74HC32, IC27 74HC86; JP1, JP2</td>
<td>Pick the function, keep the carry, and the small gates between.</td></tr>
</tbody>
</table>

The board's files name 74LS parts; the card itself carries 74HC parts, with CD4078 chips for V1 and V2. This page
follows the card.

**The chips.**

- A **buffer** (the 74HC244) passes eight signals through unchanged when it is enabled. When it is not, its outputs
  let go of the lines, so that another chip can drive them. The **74HC240** does the same but inverts each signal.
- A **transceiver** (the 74HC245) is a buffer that works in both directions; one input picks the direction.
- A **flip-flop** register (the 74HC374, eight bits) takes the value on its inputs at the moment its clock input
  rises, and holds it. The **74HC74** holds two single flip-flops.
- The **74HC283** is a 4-bit adder: it adds two 4-bit numbers and a carry-in, and gives a 4-bit sum and a carry-out.
  Two of them, chained, add eight bits.
- The **74HC194** is a 4-bit shift register: on each clock it holds, shifts one place either way, or loads all four
  bits at once, as its two select inputs say.
- Gate packages: the **74HC08** holds four AND gates, the **74HC32** four OR, the **74HC86** four XOR (exclusive
  OR: the output is 1 when the two inputs differ), the **74HC00** four NAND, the **74HC04** six inverters.
- A **decoder** (the 74HC138) turns a 3-bit number into one of eight outputs. A **selector** (the 74HC251, eight
  inputs, and the 74HC153, two selectors of four) does the opposite: a number picks which input reaches the output.
- A **magnitude comparator** (the 74HC85) compares two 4-bit numbers and says less, equal or greater. Two of them in
  a chain compare eight bits. A **4078** is an 8-input NOR gate: its output is 1 only when all eight inputs are 0.
- **R** is a resistor and **RN** a resistor network, eight resistors in one package. A **pull-up** is a resistor to
  the supply that makes a line read 1 when nothing drives it.

**The words.**

- The **opcode** is the first byte of an instruction, the number that says which instruction it is ($B0 is ADDI).
  The **mnemonic** is its name in assembly language (ADDI).
- The **operand** is the byte the card works on together with the accumulator: whatever another card has put on the
  data bus. For ADDI it is the byte after the opcode, read from memory.
- The **carry** is the ninth bit of an addition: 1 when the sum is too big for eight bits ($FF + $01 = $100, so the
  accumulator gets $00 and the carry 1). After a shift it is the bit that fell off the end.
- The **borrow** is the carry of a subtraction: 1 when the result went below zero ($05 - $06), 0 otherwise.

## 3. Inside the card

[![Block diagram of the ALU card V3.2](images/alu-block-diagram.svg)](images/alu-block-diagram.svg "Open full size")

The picture has the bus on the left. Green is data, red is control, and violet is the accumulator's value on its way
back to the blocks.

**The card's own data bus.** The bus's data lines, DATA0-15, reach the card through two transceivers, IC10 and
IC11. On the card the same sixteen lines are called **BDATA0-15**. The transceivers are switched on only while the
sequencer drives `-ALU-FUNC` low ("the ALU is at work") and `-BUS-EN` is low (the machine is running). Their
direction is set by `-AC-RD`: high, the bus drives BDATA, and the byte on the bus comes in as the operand; low, the
card drives the bus, and the accumulator goes out.

**The function blocks.** Seven blocks offer a result at every moment. DATA passes the operand unchanged; ADD/SUB
adds or subtracts; AND, OR and XOR combine the operand with the accumulator, bit by bit; ZERO gives a constant 0; and
SHIFT gives the shift register's contents. Each block ends in a buffer, and **IC8** switches on exactly one of them:
the one that the sequencer's **ALU0-2** lines select. That block's result appears on the lines INV-IN0-7. The code
numbers are in the next section.

**The accumulator's loop.** The accumulator, IC5, takes its byte from INV-IN0-7 through one of two buffers: IC3
passes the lines straight, IC2 (a 74HC240) inverts them. The control line `-AC-LD-INV` picks which. IC5 takes the
byte when `-AC-LD` goes low (the strobe's leading edge: an inverter, IC1, turns that fall into the rise that clocks
the 74HC374). The accumulator's outputs, ACO-DATA0-7, go back as the second input of the adder, of the AND, OR and
XOR gates and of the comparators, and to the shift register's load inputs. They also reach IC12, a buffer that puts
them on BDATA when `-AC-RD` is low; from there IC10 drives them onto the bus.

So the accumulator feeds the adder, and the adder feeds the accumulator. That is safe because the accumulator copies
its inputs only at the instant its clock rises (section 6).

**INVA.** INVA inverts the accumulator. Its record drives `-AC-RD` low, so IC12 puts the accumulator on BDATA; it
selects code 0, so the DATA block passes BDATA to INV-IN; and it drives `-AC-LD-INV` low, so IC2 inverts the byte on
its way back into the accumulator. It is an ordinary three-step load (section 6), with the accumulator as its own
operand.

**The carry.** The carry is IC9A, one flip-flop of a 74HC74. Its input is "carry-out OR shift-out":

- **Carry-out** comes from the adder, and only during an add or a subtract: a gate passes it only while the code is
  ADD or SUB, and for every other function it is 0. The adder runs all the time, but its carry cannot reach the
  carry flip-flop during a shift or a logic function.
- **Shift-out** is the bit the shift register last pushed out of one end. It is held in IC9B, the other flip-flop of
  the 74HC74, which is clocked together with the shift register by `-SR-LD`. A selector, IC32, chooses what IC9B
  takes: bit 7 for a shift towards bit 7, bit 0 for a shift towards bit 0, and 0 for a load. **A load of the shift
  register therefore clears the shift-out bit.**
- The carry flip-flop is clocked with the accumulator by `-AC-LD` (through JP2, section 6), but only for an add, a
  subtract or a shift. AND, OR, XOR, DATA and ZERO leave the carry as it was.

Shift-out is not gated by the function, so an old 1 left there by an earlier shift would reach the carry of the next
add. That is why the microcode loads the shift register before every add and subtract (ADDI's steps 4-5, section 5):
the load clears the shift-out bit. Before 2026-09-23 it did not, and an add after a shift could pick up a wrong
carry. The card was not changed; the microcode was.

**Subtraction.** The adder only adds. For a subtract, the SUB code drives a line called SUB high, and two things
happen. The XOR gates IC33 and IC34 invert every bit of the operand on its way into the adder (an XOR with 1
inverts), and the adder's carry-in is set to 1. Inverting a number and adding 1 makes its negative (two's
complement), so the adder computes AC + (-operand). The carry-out of that sum is 1 when no borrow was needed, so one
more XOR with SUB inverts it: what reaches the carry flip-flop is the **borrow**.

$05 - $06: the operand $06 is inverted to $F9, and $05 + $F9 + 1 = $FF with carry-out 0; inverted, the borrow is 1.
The accumulator gets $FF (-1) and the carry 1, saying the result went below zero.

**ALU3.** The fourth code line, ALU3, feeds the carry into the adder's carry-in for an add. That is ADDIC and ADDTC,
add with carry, for adding numbers longer than eight bits one byte at a time. For a shift, ALU2 and ALU3 together pick
the bit that comes in (section 7).

**The branch test.** The comparators, the zero detectors and a selector, IC26, answer the branch question on
**BR-COND** (pin C24). Section 8 shows how.

## 4. One code, three meanings

[![The eight codes, each with its function, its condition and its shift-register move](images/alu-codes.svg)](images/alu-codes.svg "Open full size")

The sequencer drives four lines, **ALU0-3**. The low three, ALU0-2, are a number from 0 to 7, and that number does
three jobs at once:

- It picks the **function**: which block's result reaches the accumulator's input. The accumulator only takes it when
  the sequencer also sends `-AC-LD`; otherwise nothing changes.
- It picks the **condition**: which test's answer goes out on BR-COND. The sequencer only looks at BR-COND in a step
  where it sends its own `BR-TEST`; otherwise the answer is ignored.
- Its low two bits, ALU0-1, pick the **shift register's move**. The register only makes it when the sequencer sends
  `-SR-LD`.

<table>
<thead><tr><th>ALU0-1</th><th>On <code>-SR-LD</code> the shift register</th><th>and the shift-out bit takes</th></tr></thead>
<tbody>
<tr><td>0</td><td>holds</td><td>(not used by the microcode)</td></tr>
<tr><td>1</td><td>shifts one place towards bit 7</td><td>bit 7</td></tr>
<tr><td>2</td><td>shifts one place towards bit 0</td><td>bit 0</td></tr>
<tr><td>3</td><td>loads all eight bits from the accumulator</td><td>0</td></tr>
</tbody>
</table>

So a code is used for its function, its condition or its shift, depending on which strobe the microcode sends with
it. ADDI uses code 3 with `-SR-LD` to load the shift register (its OR function and its "greater than" test are
ignored), then code 7 with `-AC-LD` to add.

`-AC-LD-INV` also inverts the condition: BRNZ ("branch if not zero") is BRZ with `-AC-LD-INV` low.

## 5. Following one instruction: ADDI

ADDI $01 adds 1 to the accumulator. In memory it is two bytes: the opcode $B0, then the operand $01. Here the
accumulator holds $FF before it, so the answer is $00 with a carry of 1. In the microcode loaded in the machine its
record is 12 steps. "low" means the line is active in that step; a blank means it is not.

<table>
<thead><tr><th>Step</th><th><code>-MEM-RD</code></th><th><code>-ALU-FUNC</code></th><th>Code</th><th><code>-SR-LD</code></th><th><code>-AC-LD</code></th><th>DATA0-7</th><th>AC</th><th>Carry</th><th>What happens</th></tr></thead>
<tbody>
<tr><td>0</td><td>low</td><td></td><td></td><td></td><td></td><td>$B0</td><td>$FF</td><td>old</td><td>fetch: memory puts the opcode on the bus</td></tr>
<tr><td>1</td><td>low</td><td></td><td></td><td></td><td></td><td>$B0</td><td>$FF</td><td>old</td><td>the sequencer takes the opcode</td></tr>
<tr><td>2</td><td></td><td></td><td></td><td></td><td></td><td>PC</td><td>$FF</td><td>old</td><td>the PC counts up, to the operand</td></tr>
<tr><td>3</td><td>low</td><td></td><td></td><td></td><td></td><td>$01</td><td>$FF</td><td>old</td><td>memory puts the operand on the bus</td></tr>
<tr><td>4</td><td>low</td><td>low</td><td>3</td><td></td><td></td><td>$01</td><td>$FF</td><td>old</td><td>the transceivers bring the operand in</td></tr>
<tr><td>5</td><td>low</td><td>low</td><td>3</td><td>low</td><td></td><td>$01</td><td>$FF</td><td>old</td><td>the shift register loads; shift-out becomes 0</td></tr>
<tr><td>6</td><td>low</td><td>low</td><td>7</td><td></td><td></td><td>$01</td><td>$FF</td><td>old</td><td>set-up: the adder settles on $00, carry-out 1</td></tr>
<tr><td>7</td><td>low</td><td>low</td><td>7</td><td></td><td>low</td><td>$01</td><td><b>$00</b></td><td><b>1</b></td><td>strobe: at the falling edge the accumulator and the carry load</td></tr>
<tr><td>8</td><td>low</td><td>low</td><td>7</td><td></td><td></td><td>$01</td><td>$00</td><td>1</td><td>hold: nothing else changes as <code>-AC-LD</code> goes high</td></tr>
<tr><td>9</td><td></td><td>low</td><td>7</td><td></td><td></td><td>PC</td><td>$00</td><td>1</td><td>the PC counts past the operand</td></tr>
<tr><td>10</td><td>low</td><td>low</td><td>7</td><td></td><td></td><td>next</td><td>$00</td><td>1</td><td>memory puts the next instruction's opcode on the bus</td></tr>
<tr><td>11</td><td>low</td><td>low</td><td>7</td><td></td><td></td><td>next</td><td>$00</td><td>1</td><td>the record ends</td></tr>
</tbody>
</table>

`-MEM-RD` stays low from step 3 to step 8, so the operand never leaves the bus while the card works on it. In steps 2
and 9 the index register card drives the bus with the PC as it counts; in step 9 this card's transceivers are on,
but nothing on the card is loaded.

## 6. The accumulator load

[![The timing of the accumulator load](images/alu-load-timing.svg)](images/alu-load-timing.svg "Open full size")

The microcode loads the accumulator in three steps: **set-up**, **strobe**, **hold** (steps 6, 7 and 8 of ADDI).

- In the **set-up** step the code and the operand are on their lines, but `-AC-LD` is still high. The adder has the
  whole step, 2 µs, to settle on its answer.
- In the **strobe** step `-AC-LD` goes low. Its leading edge clocks the accumulator, so the accumulator takes what the
  adder settled on during the set-up step.
- In the **hold** step `-AC-LD` goes high again, and the code and the operand stay where they are. Nothing should
  happen at that moment, and the hold step makes sure that no other line changes at the same instant: the strobe ends
  first, and only in the next step may the code or the bus move on.

How can the accumulator take the correct value, when the adder works on the accumulator's own output? Because a
74HC374 copies its inputs only at the instant its clock rises, and then holds. After the edge the adder sees the new
accumulator and computes a new sum ($00 + $01 = $01 in the picture), but the accumulator is not listening any more:
it listens again only at the next `-AC-LD`.

**The carry's moment, and JP2.** JP2 sets when the carry flip-flop is clocked. On pins 2-3 (AC-LD) it is clocked at
the same falling edge as the accumulator, and takes the carry of the sum the accumulator takes. On pins 1-2 (-AC-LD)
it would be clocked at the strobe's other end, when `-AC-LD` goes high. By then the accumulator already holds the new
value and the adder is working on that: in the $FF + $01 example it would be adding $00 + $01, whose carry-out is 0,
and the carry would wrongly end up 0. **Pins 2-3 is the correct position**, and the card has its jumper there.

## 7. Shifting

[![SHL through the shift register](images/alu-shift-example.svg)](images/alu-shift-example.svg "Open full size")

The accumulator cannot shift by itself: the shift register, IC29 and IC30 (two 74HC194, four bits each), does it,
in three moves. The picture follows SHL (shift left: every bit one place towards bit 7, a multiply by 2) with $96 in
the accumulator, as the microcode loaded in the machine does it:

1. **Load (steps 3-5).** Code 3 with `-SR-LD` in step 4: the register copies the accumulator, and the shift-out bit
   takes 0.
2. **Shift (steps 6-8).** Code 1 with `-SR-LD` in step 7: every bit moves one place up. A 0 comes in at bit 0, and
   bit 7 goes into the shift-out bit.
3. **Read back (steps 9-12).** Code 5 (SHIFT) with `-AC-LD` in step 10: the accumulator takes the register, and the
   carry takes the shift-out bit. Step 11 holds, and step 12 ends the record.

Result: $2C, and the carry is 1, the bit that fell off the top.

**The bit that comes in.** IC28, a 74HC153, picks the bit that enters the empty end, by ALU2 and ALU3:

<table>
<thead><tr><th>ALU3, ALU2</th><th>The bit that comes in</th><th>Used by</th></tr></thead>
<tbody>
<tr><td>0, 0</td><td>0</td><td>SHL, SHR</td></tr>
<tr><td>0, 1</td><td>the bit leaving the other end (a rotate)</td><td>RSHL, RSHR</td></tr>
<tr><td>1, 0</td><td>bit 7 again, so a number's sign is kept (right shifts only)</td><td>PSHR</td></tr>
<tr><td>1, 1</td><td>the carry</td><td>CSHL, CSHR</td></tr>
</tbody>
</table>

**One shift per load.** The two 4-bit halves of the register are not chained to each other: the bit that enters bit
4 comes from the accumulator's bit 3, and the bit that enters bit 3 from the accumulator's bit 4. Right after a load
the register and the accumulator are the same, so the first shift is correct, and a second one would not be. The
microcode always loads, shifts once and reads back, so this never shows.

## 8. The branch question

[![How BR-COND is chosen](images/alu-condition.svg)](images/alu-condition.svg "Open full size")

A conditional branch asks this card a question, and the [sequencer logic card](sequencer-logic-how-it-works.md)
(section 6) acts on the answer. Eight answers are ready at every moment:

- **0:** always 1, for jumps and calls (BR, JSR, RET), which use the same machinery as the branches.
- **1, 2, 3:** the operand compared with the accumulator, from the comparators IC24 and IC25: less, equal, greater.
  The comparison is unsigned: $FF is greater than $01. The compare branches (BRLT, BREQ, BRGT, BRNEQ) put the TMP0
  register of the memory card on the bus as the operand.
- **4:** the low byte on BDATA is zero, from V2.
- **5:** the IN line (pin C26), from the I/O card's IN switch.
- **6:** all sixteen BDATA lines are zero, from V1, V2 and a gate in IC6. As built, no branch can use this answer
  (section 12).
- **7:** the carry.

IC26 passes the answer that ALU0-2 select, and IC27, an XOR gate, inverts it while `-AC-LD-INV` is low. The result
is **BR-COND**.

For BRZ, the record sets code 4 and drives `-AC-RD` low in step 10: IC12 puts the accumulator on BDATA, and V2 tests
those lines for zero (IC10 passes the same byte out to the bus, where nothing uses it). In step 11 the sequencer's
`BR-TEST` reads BR-COND.

## 9. Jumpers, headers and the LED

[![The jumpers and headers of the ALU card](images/alu-jumpers.svg)](images/alu-jumpers.svg "Open full size")

- **JP2** sets the carry's clock (section 6). The card has it on pins 2-3, AC-LD, the correct position.
- **JP1** sets when IC26, the condition selector, drives its output: on pins 1-2 (-ALU-FUNC), only while
  `-ALU-FUNC` is low; on pins 2-3 (GND), always. The card has it on pins 1-2. Between ALU steps IC26 then lets go of
  its output; IC27 still drives BR-COND, but from an input that nothing drives, so its level is undefined. That does
  no harm: every branch test the microcode makes is in a step with `-ALU-FUNC` low.
- **RN1 and RN2** are 10k pull-ups on BDATA0-7 and BDATA8-15, in sockets. When the card drives the bus, nothing on
  the card drives BDATA8-15, so with RN2 fitted the card puts $FF on DATA8-15. Both sockets are empty in the photo;
  whether resistor networks are in them today is not recorded.
- **SV1** brings out the accumulator (pins 1-8) and the carry (pin 9), with ground on pin 10, for a logic analyser
  or a row of lights. A red LED with a resistor is soldered to one of its pins. Which signal it shows is not
  recorded.
- **PWR** lights when the card has power.

The two jumper positions are read from the photo; the [full page](alu.md) reads both the other way round. They are
to be checked on the card (section 12).

## 10. The instructions that use the card

<table>
<thead><tr><th>Instructions</th><th>What they do</th><th>What the card does</th></tr></thead>
<tbody>
<tr><td>LDAI, LDA, MVTA</td><td>load the accumulator (from the next byte, from memory, from TMP0)</td><td>code 0 (DATA) with <code>-AC-LD</code></td></tr>
<tr><td>STA, MVAT</td><td>store the accumulator (to memory, to TMP0)</td><td><code>-AC-RD</code>: the accumulator goes onto the bus</td></tr>
<tr><td>ADDI, ADDT</td><td>add the next byte, or TMP0</td><td>code 7 (ADD); the carry takes the carry-out</td></tr>
<tr><td>ADDIC, ADDTC</td><td>add with carry</td><td>code 7 with ALU3: the carry goes into the adder</td></tr>
<tr><td>SUBI, SUBT</td><td>subtract</td><td>code 1 (SUB); the carry takes the borrow</td></tr>
<tr><td>ANDI, ANDT; ORI, ORT; XORI, XORT</td><td>AND, OR, XOR with the next byte, or TMP0</td><td>codes 2, 3, 4; the carry is left alone</td></tr>
<tr><td>INVA</td><td>invert the accumulator</td><td>code 0 with <code>-AC-RD</code> and <code>-AC-LD-INV</code> (section 3)</td></tr>
<tr><td>SHL, SHR</td><td>shift left, right; 0 comes in</td><td rowspan="4">load, shift, read back (section 7); the carry takes the bit shifted out</td></tr>
<tr><td>RSHL, RSHR</td><td>rotate left, right</td></tr>
<tr><td>PSHR</td><td>shift right, keeping the sign</td></tr>
<tr><td>CSHL, CSHR</td><td>rotate through the carry</td></tr>
<tr><td>BR, JSR, RET</td><td>jump, call, return</td><td>condition 0: always yes</td></tr>
<tr><td>BRGT, BREQ, BRNEQ, BRLT</td><td>branch on the accumulator compared with TMP0</td><td>conditions 1, 2, 2 inverted, 3</td></tr>
<tr><td>BRZ, BRNZ</td><td>branch if the accumulator is zero, not zero</td><td>condition 4 (inverted for BRNZ)</td></tr>
<tr><td>BRINH, BRINL</td><td>branch if the IN line is high, low</td><td>condition 5 (inverted for BRINL)</td></tr>
<tr><td>BR16Z, BR16NZ</td><td>branch on a 16-bit zero</td><td>condition 6; does not work as built (section 12)</td></tr>
<tr><td>BRC</td><td>branch if the carry is set</td><td>condition 7</td></tr>
</tbody>
</table>

The [instruction set reference](../programming/ISA-REFERENCE.md) describes every instruction.

## 11. The bus signals the card uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>On the card</th></tr></thead>
<tbody>
<tr><td rowspan="2" style="border-left:5px solid #15803d"><b>Data</b></td>
<td>DATA0-7</td><td>A19-A26</td><td>in: the operand. Out: the accumulator</td></tr>
<tr><td>DATA8-15</td><td>A27-A30, B3-B6</td><td>in: for the 16-bit zero test. Out: the pull-ups' value ($FF with RN2 fitted)</td></tr>
<tr><td rowspan="9" style="border-left:5px solid #dc2626"><b>Control, in</b></td>
<td><code>-ALU-FUNC</code></td><td>C15</td><td>the card is at work: the transceivers are on</td></tr>
<tr><td><code>ALU0-3</code></td><td>C16-C19</td><td>the code: function, condition and shift</td></tr>
<tr><td><code>-AC-LD-INV</code></td><td>C20</td><td>load the accumulator inverted; invert the condition</td></tr>
<tr><td><code>-AC-RD</code></td><td>C21</td><td>put the accumulator on the bus</td></tr>
<tr><td><code>-AC-LD</code></td><td>C22</td><td>load the accumulator (and the carry)</td></tr>
<tr><td><code>-SR-LD</code></td><td>C23</td><td>clock the shift register</td></tr>
<tr><td><code>IN</code></td><td>C26</td><td>the I/O card's IN switch, for BRINH and BRINL</td></tr>
<tr><td><code>-BUS-EN</code></td><td>C28</td><td>the machine is running: the transceivers may switch on</td></tr>
<tr><td><code>-RESET</code></td><td>C30</td><td>clears the carry and the shift-out bit</td></tr>
<tr><td style="border-left:5px solid #dc2626"><b>Control, out</b></td>
<td><code>BR-COND</code></td><td>C24</td><td>the answer to the branch question</td></tr>
<tr><td style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>VCC, GND</td><td>A2, B2, C2, A31, B31, C31 / A1, B1, C1, A32, B32, C32</td><td>power for every chip, and the PWR LED</td></tr>
</tbody>
</table>

A pin such as C24 is a connector pin, row C, pin 24; it is not an address line. The [full page](alu.md) (section 2)
lists every pin, and [The bus](../system/BUS.md) describes every line.

## 12. Things to know

- **BR16Z and BR16NZ cannot work as built.** The 16-bit zero test needs a 16-bit value on BDATA, but these branches
  put the accumulator on the bus, and only its low byte is driven. No program uses them. The
  [full page](alu.md) (section 4, H-3) has the details.
- **Subtract sets the carry to the borrow, and every shift sets the carry** to the bit shifted out. The YACC1's
  instruction-level emulator (`software/emulator`) does not model this yet; the microcode-level emulator
  (`software/ucemu`) follows the card.
- **The jumpers, to check on the card.** JP2 on pins 2-3 and JP1 on pins 1-2 are read from the photo; nobody has
  yet looked at the card itself.
- **The microcode on other pages.** The step numbers on this page are read from the microcode the machine runs. A
  newer version, not yet loaded, may number the steps differently.

*Testing.* The card has run every program the machine has run, and the bench tests pass on it (15 of 15 on
2026-11-09). The [full page](alu.md) (section 6) lists what to measure if it misbehaves.
