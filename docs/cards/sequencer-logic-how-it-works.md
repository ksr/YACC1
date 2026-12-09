# Sequencer logic card: how it works

The sequencer logic card is the YACC1's control unit: it tells the other cards what to do, and when. It carries the
CPU's clock, the front-panel switches and buttons, and a counter that steps through each instruction. In every step
it reads one 64-bit **control word** from the sequencer memory card, which is plugged onto it, and uses that word to
drive the control lines of the bus: read memory now, load this register, add, and so on. It also holds the
instruction register, the registers a branch uses, and the gate that decides whether a branch is taken. The card
fitted in the machine is version 2.1, made in 2020.

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation, with every signal and gate and the findings of the design review,
is on the [Sequencer logic](sequencer-logic.md) page. The contents of the control words, the microcode itself, are on
the [Microcode](../system/MICROCODE.md) page.

Every picture on this page is a link: click it to open it full size.

[![The sequencer logic card v2.1 with its areas coloured](images/sequencer-logic-v2.1-render-tinted.png){ width="560" }](images/sequencer-logic-v2.1-render-tinted.png "Open full size")

*The v2.1 board (a KiCad render), shown as it stands in the machine: the bus connector X1 at the bottom, the front
panel along the top. Each colour marks the parts that share one job, and the same colours mark the same areas in
every picture on this page. The board's own lettering was drawn to be read with the card lying flat, so here much of
it is sideways or upside down; the white labels are added. The board carries the project's earlier web address,
onepagecomputer.com.*

## 1. Where the card sits in the machine

The YACC1 is a computer built from 74-series logic chips: an 8-bit CPU with 16-bit registers. Only one has been built.
Its CPU is spread over several cards, and six of them plug into one **bus**: a [backplane](backplane-how-it-works.md), a board of 96-pin DIN 41612
sockets wired pin to pin. Each socket has three rows of 32 pins, called A, B and C, so a pin is named by its row and
number: pin C28 is pin 28 of row C (a pin name, not a hexadecimal number).

[![The sequencer logic card among the YACC1's cards on the bus](images/sequencer-logic-in-the-machine.svg)](images/sequencer-logic-in-the-machine.svg "Open full size")

- **This card and the [sequencer memory card](sequencer-memory-how-it-works.md)** together are the **sequencer**,
  the CPU's control unit. The sequencer memory card has no bus connector: it is plugged onto this card through two
  40-pin headers, SV1 and SV2, and a small 4-pin one, JP1. It holds the microcode (below). After power-on, a
  microcontroller on it, **the loader**, copies the microcode from an EEPROM into fast RAM, which takes about a
  minute.
- **The [index register cards](register-how-it-works.md)** (two cards) hold the 16-bit registers R0-R7. R0 is the
  **program counter** (the PC): it holds the address of the next instruction byte. R1 is the **stack pointer**: it
  holds the address of the stack, the area of memory where a subroutine call saves its return address. In each step
  one register, picked by this card, puts its value on the address lines.
- **The [ALU card](alu-how-it-works.md)** holds the **accumulator**, the 8-bit register that arithmetic is done in,
  and the arithmetic and logic unit. It also answers the question a conditional branch asks (for example "is the
  accumulator zero?") on a line called BR-COND.
- **The [main memory card](memory-how-it-works.md)** holds the RAM and the ROM, and two 16-bit holding registers for
  the microcode's own use, TMP0 and TMP1. On this page it is always "the main memory card", to keep it apart from the
  sequencer memory card.
- **The [I/O card](io-how-it-works.md)** has the serial port for the console, switches and lights. **The
  [video card](video-how-it-works.md)** drives the screen.

**The data bus is 16 lines wide**, DATA0-15. Memory and the I/O ports use only the low eight, DATA0-7; the high eight
carry the upper byte when 16 bits move in one step, such as a branch address going into R0.

**How the other cards know when to act.** There is no clock on the bus. The other cards have no clock of their own
for CPU work: they act when a control line changes. A register loads when its load strobe goes active; memory drives
the data lines while `-MEM-RD` is low. That is why this card holds every step's control lines steady for the whole
step (section 4).

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. The list for one
instruction is its **record**, and all the records together are the **microcode**. It works like a music box: the
sequencer memory card holds the roll, this card turns it one step at a time, and the 64 bits of each step are the 64
notes that can sound together. Reading one byte from memory takes three steps (set up the address and the read, take
the byte, count the PC up: section 7). A **step** is two clock periods: 2 µs, since the YACC1's clock runs at 1 MHz.
An instruction takes from 5 to 43 steps, 9 to 85 µs.

**An instruction** is one to three bytes in memory: the **opcode** first, a byte that says which instruction it is,
then none, one or two more bytes (a register number, a value or an address).

**Registers by number.** The microcode names a register with a 4-bit number, 0 to 15. The index register cards answer
to the numbers set on their jumpers; the machine has two cards, so R0-R7 are fitted and 8-15 are unused. The
accumulator, TMP0 and TMP1 are not numbered: each has strobes of its own.

**One step across the machine.** In step 0 of every instruction this card sets the address-register number to 0, so
R0 puts the PC on the address lines, and pulls `-MEM-RD` low, so the main memory card puts the byte at that address
on DATA0-7. In step 1 this card's instruction register takes the byte. In step 2 R0 counts up. Section 7 follows that
fetch in a picture.

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-MEM-RD` low means "read memory now". A name without the "-" is **active high**. A number starting with "$" is
hexadecimal. A **strobe** is a line that goes active for a short time to make something happen, such as a register
load. A **data latch** or a **register** holds a value until it is told to take a new one; a **set/reset latch** is
different: one signal sets it to 1, another clears it to 0, and it remembers which came last. A **clock period** is
one cycle of the clock, 1 µs.

**The programs.** The ROM holds **the monitor**, the program that runs at start-up and talks to the console, and a
BASIC interpreter, **ROM BASIC**. **Y1/OS** is the YACC1's disk operating system.

## 2. The card at a glance

<table>
<thead><tr><th>Colour</th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td><b>Clock and step counter</b></td><td>QG1 (1 MHz oscillator); IC38 (AND gates); IC33, IC34 (4-bit counters); IC35 (buffer)</td>
<td>Makes the clock, lets it through only while the machine runs, and counts the steps of each instruction (section 4).</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>Instruction register</b></td><td>IC1, IC2 (buffers); IC8, IC9 (4-bit registers); IC15 (buffer)</td>
<td>Holds the opcode. The opcode picks the record to play.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>Pipeline</b></td><td>IC7, IC12, IC14, IC16, IC17, IC19, IC20, IC28 (8-bit registers)</td>
<td>Holds the current step's 64-bit control word and drives it onto the bus and into this card's own logic (section 4).</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ecfccb;border:3px solid #4d7c0f;border-radius:3px"></span></td>
<td><b>Operand and register selects</b></td><td>IC6 (8-bit register); IC4, IC5, IC18, IC11 (buffers)</td>
<td>Puts the register numbers on the bus, taking them from the control word or from the instruction's second byte (section 5).</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>Branch and interrupt registers</b></td><td>IC13, IC21 (branch); IC3, IC10 (interrupt): 8-bit registers</td>
<td>Collect a 16-bit address one byte at a time, then put it on the data bus for the program counter.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td><b>Front panel</b></td><td>three toggles, HALT and CONT buttons, the OUT and PWR LEDs, SS-SEL, JP4; R1-R4, R6-R11 (LED and pull resistors)</td>
<td>Run and reset, single step, halt and continue (section 8).</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Latches and gates</b></td><td>IC22-IC27, IC29-IC32, IC36, IC37 (NOR, inverter, AND and OR gates, flip-flops); JP2, JP3, -INT-PULLUP, R5</td>
<td>The branch latch and the PC-load gate (section 6), the halt and interrupt latches (sections 8, 9), the switch latches, reset, and the bus enable.</td></tr>
</tbody>
</table>

The chips are 74HC parts. The types named on this page:

| Part | What it is |
|---|---|
| 74HC08, 74HC32, 74HC02, 74HC04 | four AND gates, four OR gates, four NOR gates, six inverters |
| 74HC74 | two D flip-flops, each with a set and a clear input |
| 74HC193 | a 4-bit binary counter |
| 74HC175 | four D flip-flops: a 4-bit register |
| 74HC374 | eight D flip-flops: an 8-bit register that takes its inputs when its clock rises, with outputs that can be switched off |
| 74HC244 | eight buffers: they pass signals through unchanged and drive them harder; their outputs can be switched off, so that another chip can drive the lines |

**R** is a resistor and **QG1** the oscillator, a small metal can that makes the clock.

## 3. What the sequencer reads: the control word

[![The control-store address and the 64-bit control word](images/sequencer-logic-control-word.svg)](images/sequencer-logic-control-word.svg "Open full size")

The microcode memory is called the **control store**. The sequencer memory card holds 256 records, one for each
opcode. A record has room for 64 steps. Each step is one **control word** of 8 bytes. To read a word, this card sends
the sequencer memory card a 14-bit **control-store address** on the lines CADDR0-13:

- **CADDR6-13 is the opcode**, from the instruction register. It picks the record.
- **CADDR0-5 is the step number**, from the step counter. It picks the word within that record.

The 64 bits of the word come back over SV1, SV2 and JP1. Each bit is one control line for that step. Thirty-one of
them go straight to the bus (red in the picture). The other 33 go into this card's own logic. Some of those still
reach the bus in a changed form: the twelve register-number bits (section 5), the two register load strobes
(section 6) and the OUT line. The others never leave the card: they load the instruction register, end the
instruction, load the branch register, test a branch, and so on.

You do not need all 64 names. The ones this page uses: `-MEM-RD` (read memory); `-REG-FUNC-RD` and `-REG-FUNC-LD`
(the register named by the register number is read or counted, or is loaded); `-REG-UP` and `-REG-DN` (count it up
or down); `REG-LD-LO` and `REG-LD-HI` (load its low and high byte); `-VMA` (the address is valid, so memory may
answer: the microcode holds it low in every step); `LD-INS-REG`, `UCODE-COUNT-RESET`, `BR-TEST`, and the branch and
interrupt bits. The [Microcode](../system/MICROCODE.md) page describes them all.

A record ends at the step whose word has the `UCODE-COUNT-RESET` bit set: the counter goes back to 0 and the next
instruction begins. If a record never ends, the step number reaches 64: the counter's top bit, `COUNT-FAULT`, then
stops the clock. That happens only if the microcode is faulty.

## 4. One step is two clock periods

[![The step counter and the pipeline over three steps](images/sequencer-logic-step-timing.svg)](images/sequencer-logic-step-timing.svg "Open full size")

The step counter (IC33 and IC34, two 4-bit counters chained together to make 8 bits) counts clock periods, not steps.
Its lowest bit, `CNT-CLK`, changes every clock period; the six bits above it are the step number, CADDR0-5; the top
bit is `COUNT-FAULT`. So the step number changes every two clock periods, and a step is two clock periods long.

Each half of a step has its own job:

1. **When the step number changes**, the sequencer memory card starts to look up that step's word. The card has one
   clock period, 1 µs, to find it; its RAM chips need only about 55 ns.
2. **When `CNT-CLK` rises**, one clock period later, the eight 74HC374s of the **pipeline** take the word, and their
   outputs change the control lines on the bus. That moment is the start of the step as the rest of the machine sees
   it.

So each step number appears twice: first on CADDR, as the address being looked up, and one clock period later on the
bus, as the step being carried out. The pipeline exists so that the control lines hold still for the whole step
while the sequencer memory card's outputs are changing to the next word. It is called a pipeline because the next
word is already being looked up while the current one is on the bus.

The last step of each instruction lasts only one clock period: `UCODE-COUNT-RESET` clears the counter half-way
through it.

## 5. Inside the card

[![Block diagram of the sequencer logic card v2.1](images/sequencer-logic-block-diagram.svg)](images/sequencer-logic-block-diagram.svg "Open full size")

The picture has the bus connector on the left and the sequencer memory card on the right. Blue is an address (here
the control-store address CADDR), green is data, red is control. The boxes use the area colours of section 2.

**The clock and the step counter.** QG1 is a 1 MHz oscillator. IC38's AND gates let its clock through only while the
RUN-RESET toggle is set to RUN, the machine is not halted (the halt latch, section 8), and the step number has not
reached 64. In single-step mode the STEP-CLK toggle, or an external clock on JP4, takes the oscillator's place. IC35
puts the six step-number bits on CADDR0-5.

**The instruction register.** IC8 and IC9 (74HC175, four bits each) take the opcode from DATA0-7 when the control
word's `LD-INS-REG` bit rises. The byte reaches them through IC2, a buffer. When an interrupt is waiting (`DO-INT`,
from the interrupt latches), IC2 is switched off and IC1 is switched on instead: IC1's inputs are all tied high, so
the instruction register takes $FF, and record $FF is the record that starts an interrupt (section 9). IC15 puts the
opcode on CADDR6-13.

**The pipeline and `-BUS-EN`.** The eight 74HC374s take the control word at each rise of `CNT-CLK`. Their outputs can
be switched off, and `-BUS-EN` high does exactly that, for them and for the two CADDR buffers IC35 and IC15. `-BUS-EN`
is made by IC36, an inverter, from the sequencer memory card's READY line. While the loader copies the microcode,
READY is low, so `-BUS-EN` is high: the pipeline lets go of the bus, and the CADDR buffers let go of the address lines
the loader is using. When the copy is checked, READY rises and the pipeline drives the bus. `-BUS-EN` is also a bus
line (pin C28): other cards, the ALU, main memory and index register cards among them, use it to keep their own
drivers off the bus until then.

**The operand byte and the register selects.** Many instructions name registers. The control word can name three
registers at once, each with a 4-bit number on its own group of bus lines:

- `REG-RD-ID0-3`: the register that is read (drives the data bus) or counted;
- `REG-LD-ID0-3`: the register that is loaded from the data bus;
- `ADDR-REG-ID0-3`: the register that drives the address bus.

Some instructions carry the register numbers in their second byte instead, the **operand byte** (for example MOVRR,
which copies one register into another: its operand byte holds the destination in the high four bits and the source
in the low four). IC6 takes that byte from the data bus when the word's `OPERAND-CLK` bit rises. Normally IC4 puts the
control word's own two fields on `REG-RD-ID` and `REG-LD-ID`. While the word's `-2-BYTE-OPERAND-SEL` bit is low (the
steps that use the operand byte), IC4 is switched off and IC5 puts the operand byte's two halves there instead: the
low half on `REG-RD-ID`, the high half on `REG-LD-ID`. `ADDR-REG-ID` comes from the control word, through IC18. IC18's
other half and IC11 could put the operand byte's halves on `ADDR-REG-ID` (the word's `-SRC-ADDR` and `-DEST-ADDR`
bits), but no instruction uses that path.

**The branch and interrupt registers.** A branch instruction carries its target address in the two bytes after the
opcode. Memory uses only the low eight data lines, so the address arrives one byte at a time. IC13 takes the high byte
when `BRANCH-LD-HI` strobes, and IC21 the low byte when `BRANCH-LD-LO` strobes. When `-BRANCH-RD` is low, the two
together drive the whole 16-bit address onto DATA0-15, and the index register cards load it into R0. IC3 and IC10 do
the same for the interrupt address: the IADDR instruction (set the interrupt address) loads them, and the interrupt
record puts them on the bus with `-INT-JMP`.

## 6. Branches: the latch and the PC-load gate

[![The branch latch and the PC-load gate](images/sequencer-logic-branch-gate.svg)](images/sequencer-logic-branch-gate.svg "Open full size")

A conditional branch, such as BRZ (branch if the accumulator is zero), either jumps or does not, depending on a test.
The YACC1 decides this in an unusual way: **a branch record runs the same steps whether the branch is taken or not.**
The only difference is whether its load of R0 reaches the index register cards.

- **The test.** The record puts the code for the question on the ALU's function lines. The ALU card answers on
  `BR-COND`: 1 means yes. In the next step the record sets its `BR-TEST` bit.
- **The branch latch**, a set/reset latch built from gates in IC26, IC27, IC30 and IC37. If `BR-TEST` and `BR-COND`
  are both 1 at the same moment, the latch is set, and it stays set until the record ends: `UCODE-COUNT-RESET` clears
  it.
- **The PC-load gate.** The register load strobes do not go straight from the pipeline to the bus. In the control
  word they are `REG-LD-LO` and `REG-LD-HI`, active high; the gate passes them on as the bus strobes `-REG-LD-LO` and
  `-REG-LD-HI`, active low. Gates in IC24, IC25, IC27, IC30, IC31 and IC37 look at `REG-LD-ID0-3`. If the register
  being loaded is not R0, the strobes pass. If it is R0, they pass only while the branch latch is set.

So when a branch is not taken, its load of R0 is blocked, and the program carries on after the branch instruction.
Unconditional jumps (BR, JSR, RET) use the same path with ALU code 0, whose answer is always 1. It follows that an
instruction that tries to load R0 without first passing a branch test has no effect on R0: a program changes the PC
only with a jump. The [full page](sequencer-logic.md) (section 3.4) lists the instructions this affects.

## 7. Following an instruction

### The fetch: steps 0-2 of every record

[![One fetch, followed across the machine](images/sequencer-logic-fetch.svg)](images/sequencer-logic-fetch.svg "Open full size")

Every record begins with the same three steps, which read the opcode:

- **Step 0.** R0 puts the PC on the address lines; `-MEM-RD` low makes the main memory card put the byte there on
  DATA0-7.
- **Step 1.** `LD-INS-REG` rises at the start of the step and the instruction register takes the byte. `-MEM-RD`
  stays low through this step, so the byte is still on the bus while it is taken.
- **Step 2.** `-REG-FUNC-RD` and `-REG-UP` with register number 0: R0 counts up to the next byte's address.

The instruction register changes at the start of step 1, but the sequencer memory card looked up step 1's word one
clock period earlier (section 4), with the old opcode. So steps 0 and 1 come from the previous instruction's record,
and the new record takes over at step 2. The microcode is written so that steps 0-2 are the same in every record: it
does not matter which record they come from.

**The shortest instruction**, ON ($01, light the OUT LED), is these three steps and two more: steps 3 and 4 set the
word's `OUT-ON` bit, and step 4 also ends the record. Five steps, the last one short: 9 µs.

### BRZ, a branch

[![BRZ through the sequencer in six panels](images/sequencer-logic-brz-example.svg)](images/sequencer-logic-brz-example.svg "Open full size")

BRZ $1234 is three bytes in memory: the opcode $A1, then $12 and $34. In the microcode the machine runs, its record is
18 steps long:

1. **Fetch (steps 0-2)**, as above.
2. **High byte (steps 3-5).** Memory is read at the PC, `BRANCH-LD-HI` loads $12 into IC13, and the PC counts up: the
   same three steps as the fetch.
3. **Low byte (steps 6-9).** The same for $34 into IC21. The branch register now holds $1234, and the PC points past
   the instruction. Step 9 reads memory once more and nothing uses the byte: a harmless leftover in this version of
   the microcode.
4. **The test (steps 10-12).** The accumulator drives the data bus (`-AC-RD`) and the ALU gets function code 4: "is the
   byte on the bus zero?". `BR-TEST` is set in step 11. If the accumulator is zero, `BR-COND` is 1 and the branch
   latch is set.
5. **The jump (steps 13-16).** `-BRANCH-RD` puts $1234 on DATA0-15. In step 15 the two load strobes, with
   `-REG-FUNC-LD` and register number 0, load it into R0. The PC-load gate lets them through only if the latch is
   set.
6. **The end (step 17).** `UCODE-COUNT-RESET` sends the counter back to step 0 and clears the latch. The next fetch
   starts at $1234 if the branch was taken; if not, at the instruction after the BRZ.

## 8. Starting the machine, and the front panel

[![Starting the machine, from power-on to the monitor](images/sequencer-logic-startup.svg)](images/sequencer-logic-startup.svg "Open full size")

To start the machine:

1. Switch on. The loader on the sequencer memory card copies the microcode into its RAM and checks it. Meanwhile
   READY is low and this card keeps off the bus.
2. Wait for the READY LED on the sequencer memory card, about 54 s after power-on.
3. Set SS/WAIT-FREERUN to FREERUN.
4. Move RUN-RESET to RESET, then to RUN. Nothing resets the machine by itself at power-on, so this is always needed.
5. The monitor prints its banner on the console.

What happens at step 4: with the toggle on RESET, the whole machine is held still. The step counter and the
instruction register are cleared, and the bus line `-RESET` (pin C30) is low. That clears the index registers and the
ALU's carry, and makes the main memory card show its ROM at every address. Moving the toggle to RUN lets the clock
through, and also clocks the pipeline once, so the first word of record $00, START, is on the bus at once. START
fetches from address $0000, where the main memory card presents its ROM; the first instruction there jumps into the
monitor, high in memory, after which RAM appears at the low addresses again.

[![The front panel and the jumpers](images/sequencer-logic-front-panel.svg)](images/sequencer-logic-front-panel.svg "Open full size")

Each toggle feeds a set/reset latch made of two gates, so that the bouncing of the switch contacts gives one clean
change and not a burst of them.

- **RUN-RESET**: as above.
- **SS/WAIT-FREERUN and STEP-CLK.** On FREERUN the oscillator is the clock. On SS/WAIT (single step: the clock waits
  for you) the clock comes from the STEP-CLK toggle, or from an external clock on JP4 if the SS-SEL jumper is on EXT.
  Each flip of STEP-CLK makes one clock edge, so flipping it over and back is one clock period, and four flips make
  one step. JP4 also brings out `UCODE-COUNT-RESET` (its pin is lettered CLK-RESET), so an external stepper can stop
  at the end of an instruction.
- **The HALT and CONT buttons.** The HALT button stops the clock at the end of the current instruction. The HALT
  instruction ($03) stops it at once, through the control word's `SOFT-HALT` bit. Both set the **halt latch**,
  IC23B. CONT clears it and starts the clock again.
- **OUT.** The OUT LED shows the bus line `OUT` (pin C27), a one-bit output that a program can switch: the ON
  instruction lights it and OFF puts it out. START also puts it out after a reset.
- **PWR** shows that the card has power.
- **JP2 must stay open.** It joins a spare control-word bit, `SPARE3`, to the reset of the sequencer memory card's
  microcontroller. Every record holds `SPARE3` at 0, so, fitted, it would reset the loader as soon as the pipeline
  drove the bus at READY; the loader would start its copy again, over and over, and the machine could never run.

## 9. Interrupts

[![An interrupt through the sequencer: record $FF](images/sequencer-logic-interrupt.svg)](images/sequencer-logic-interrupt.svg "Open full size")

An **interrupt** lets a device stop the running program, run a routine, and return. The bus line `-INT` (pin C13)
asks for one; as the machine is built, only the I/O card's UART could drive it. Six bits of the control word serve
interrupts: `INT-EN` and `INT-START`, `INT-LD-HI` and `INT-LD-LO`, `-INT-JMP`, and `-INTA`, which no record uses.

- **The request.** IC23A, a flip-flop, remembers the request. JP3 sets how `-INT` is sensed: by its **level** (the
  request stands for as long as the line is low) or by its **edge** (the request is taken at the moment the line
  goes high again).
- **The enable.** IC22 holds the enable, a set/reset latch: the INTE instruction sets it (`INT-EN`); the INTD
  instruction and the interrupt record clear it (`INT-START`).
- **The fetch.** When a request is waiting and interrupts are enabled, the next opcode fetch loads $FF instead of the
  byte from memory (section 5).
- **Record $FF** (26 steps). Step 3 clears the request and the enable, so no second interrupt can come until the
  routine ends. Steps 5-6 count the PC back down: the fetch had counted past the byte it did not take, and that byte
  must be fetched again after the interrupt. Steps 7-19 write the PC on the stack, high byte first, at the address in
  R1, counting R1 down after each byte. Steps 21-25 put the interrupt address (set earlier by IADDR) on DATA0-15 with
  `-INT-JMP` and load it into R0, through the PC-load gate with ALU code 0.
- **The return.** The routine ends with IRET, which takes the PC back from the stack and enables interrupts again.

The monitor sets the interrupt address and enables interrupts at start-up; its interrupt routine blinks the OUT LED.
But in normal use nothing asks for an interrupt: the monitor switches the UART's own interrupts off. Section 12 says
what is not known about this path.

## 10. The bus signals the card uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>What the card does with it</th></tr></thead>
<tbody>
<tr><td style="border-left:5px solid #2563eb"><b>Address</b></td>
<td>ADDR0-15</td><td>A3-A18</td><td>not connected: the index register cards drive the address</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #15803d"><b>Data</b></td>
<td>DATA0-7</td><td>A19-A26</td><td>In: the opcode, the operand byte, the branch and interrupt address bytes. Out: the low byte of the branch or interrupt address</td></tr>
<tr><td>DATA8-15</td><td>A27-A30, B3-B6</td><td>Out: the high byte of the branch or interrupt address</td></tr>
<tr><td rowspan="7" style="border-left:5px solid #dc2626"><b>Control, out</b></td>
<td>31 lines from the pipeline</td><td>see the full page, section 2</td><td><code>-MEM-RD</code>, <code>-MEM-WR</code>, <code>-IO-RD</code>, <code>-IO-WR</code>, the TMP0/TMP1 strobes, the I/O port number, <code>-VMA</code>, the ALU function, the accumulator strobes, the register read and count strobes</td></tr>
<tr><td><code>REG-RD-ID0-3</code>, <code>REG-LD-ID0-3</code></td><td>B9-B16</td><td>through IC4 or IC5: from the control word or the operand byte</td></tr>
<tr><td><code>ADDR-REG-ID0-3</code></td><td>C3-C6</td><td>through IC18, from the control word</td></tr>
<tr><td><code>-REG-LD-LO</code>, <code>-REG-LD-HI</code></td><td>B18, B20</td><td>through the PC-load gate (section 6)</td></tr>
<tr><td><code>OUT</code></td><td>C27</td><td>from the OUT latch (set by ON, cleared by OFF); lights the OUT LED</td></tr>
<tr><td><code>-BUS-EN</code></td><td>C28</td><td>the inverse of the sequencer memory card's READY</td></tr>
<tr><td><code>-RESET</code></td><td>C30</td><td>from the RUN-RESET toggle</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #dc2626"><b>Control, in</b></td>
<td><code>BR-COND</code></td><td>C24</td><td>the ALU card's answer, into the branch latch</td></tr>
<tr><td><code>-INT</code></td><td>C13</td><td>the interrupt request, through JP3</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>VCC, +5 V</td><td>A2, B2, C2, A31, B31, C31</td><td>power for every chip, and the PWR LED</td></tr>
<tr><td>GND</td><td>A1, B1, C1, A32, B32, C32</td><td>ground</td></tr>
</tbody>
</table>

So the control lines go to the cards like this: the register numbers and register strobes to the index register
cards; `-MEM-RD`, `-MEM-WR`, `-VMA` and the TMP0/TMP1 strobes to the main memory card (and to the video card, which
answers in memory space); the ALU function and the accumulator strobes to the ALU card; `-IO-RD`, `-IO-WR` and the
port number to the I/O card and the CompactFlash interface. [The bus](../system/BUS.md) describes every line.

## 11. Testing

The card works: the machine has run the monitor, BASIC, Y1/OS and the bench tests with it. The bench tests are 15
small programs loaded into the machine through the monitor, each checked against its expected output; all 15 passed
on 2026-11-09. The interrupt path is the part with no test (section 12). The [full page](sequencer-logic.md)
(section 6) lists what to measure if the card misbehaves.

## 12. What is not yet confirmed

- **The chip types.** The types on this page (74HC) were read from a photo of the card. The board's design files and
  parts list give 74LS and 74ALS types, and a 74LS192 for the counters. A 192 counts in decimal and could not make
  the binary step number; the photo shows 74HC193s, the binary part. The design files are to be corrected.
- **The toggles' positions.** The card's lettering names the two sides of each toggle; which way the lever points for
  each has not been recorded.
- **STEP-CLK.** By the schematic each flip makes one clock edge, so over and back is one clock period. The full page
  says one clock period per flip; this has not been checked on the card.
- **Interrupts.** Whether the machine has ever taken an interrupt, and how JP3 and the `-INT-PULLUP` header are set,
  is not recorded.
- **A [bus tester](bus-tester-how-it-works.md) with this card fitted.** `-BUS-EN` releases only the pipeline's lines. This card goes on driving 17
  other lines (the register numbers, the gated load strobes, `-RESET`, `OUT` and `-BUS-EN` itself), so a bus tester
  cannot drive those lines while this card is in the bus. The [full page](sequencer-logic.md) (section 4) has the
  list.
- **The microcode on other pages.** The step numbers on this page are read from the microcode the machine runs. A
  newer version, not yet loaded, does BRZ in 15 steps; the step tables elsewhere in the documentation show that newer
  version.
