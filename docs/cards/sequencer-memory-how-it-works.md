# Sequencer memory card: how it works

The sequencer memory card holds the YACC1's **microcode**: the lists of small steps that carry out the machine's
instructions. In every step the sequencer logic card, the other half of the CPU's control unit, sends this card an
address, and this card answers with the 64 bits that say what the machine does in that step. The card keeps the
microcode in RAM, which forgets everything when the power goes off. So a small computer on the card, an ATmega328P
microcontroller, copies the microcode in from an EEPROM after every reset, and checks the copy before the machine is
allowed to start. The same microcontroller takes new microcode from a Mac (the computer the microcode is built on)
over a serial cable and stores it in the EEPROM. The card fitted in the machine is version 2.1 (2020).

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation, with every pin, the firmware's routines and the findings of the
design review, is on the [Sequencer memory](sequencer-memory.md) page. What the control words actually say is
described on the [Microcode](../system/MICROCODE.md) page.

Every picture on this page is a link: click it to open it full size.

[![The sequencer memory card plugged onto the sequencer logic card](images/sequencer-memory-on-the-logic-card-photo.jpg){ width="440" }](images/sequencer-memory-on-the-logic-card-photo.jpg "Open full size")

*The two sequencer cards, plugged together. The sequencer memory card is in front, its components facing out; behind
it is the sequencer logic card, whose bus connector is at the bottom and whose switches show along the top. The pair
stands in the machine this way up.*

## 1. Where the card sits in the machine

The YACC1 is a computer built from 74-series logic chips: an 8-bit CPU with 16-bit registers. Only one has been built.
Its CPU is spread over several cards, and six of them plug into one **bus**: a [backplane](backplane-how-it-works.md), a board of 96-pin connectors
wired pin to pin. The bus carries three groups of lines: 16 address lines, ADDR0-15; 16 data lines, DATA0-15; and the
control lines that say what happens when. Memory and the I/O ports use only the low eight data lines; the high eight
carry the upper byte when 16 bits move in one step.

[![The sequencer memory card among the YACC1's cards](images/sequencer-memory-in-the-machine.svg)](images/sequencer-memory-in-the-machine.svg "Open full size")

- **This card and the [sequencer logic card](sequencer-logic-how-it-works.md)** together are the **sequencer**, the
  CPU's control unit. This card has no bus connector of its own. It plugs onto the logic card through two 40-pin
  headers, SV1 and SV2, and a small 4-pin one, JP1, as the photo above shows. Everything passes through those
  headers: its power, the address it is asked for, and a reset line come in; the control words, and a signal that
  says the microcode is ready, go back.
- **The sequencer logic card** holds the machine's only clock, the front-panel switches and the step counter. In
  every step it reads one control word from this card and drives the bus from it.
- **The [index register cards](register-how-it-works.md)** (two cards) hold the 16-bit registers R0-R7; R0 is the
  program counter. **The [ALU card](alu-how-it-works.md)** holds the accumulator and does the arithmetic. **The
  [main memory card](memory-how-it-works.md)** holds the RAM and ROM that programs run from; on this page it is always
  "the main memory card", to keep it apart from this one. **The [I/O card](io-how-it-works.md)** has the serial
  console, switches and lights, and **the [video card](video-how-it-works.md)** drives the screen.

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. In one step, for example, a
register drives the address lines, memory is read, and a register takes the byte. The list for one instruction is its
**record**, and all the records together are the **microcode**. What a step tells the machine to do is written in its
**control word**: 64 bits, each one driving a control line on the bus or inside the logic card (a few groups of bits
together make a number, such as the code that picks the ALU's function, and one bit is spare). The logic card plays
the records; this card stores them. A **step** is two clock periods, 2 µs at the YACC1's 1 MHz clock (section 4 says
why two).

**How an instruction begins and ends.** The first byte of an instruction, its **opcode**, picks the record. Every
record starts with the same three steps, which read the next opcode from memory into the logic card's instruction
register, and ends with a step whose control word sends the step counter back to 0. The
[sequencer logic page](sequencer-logic-how-it-works.md) (sections 3 and 7) follows that from the logic card's side.

[![One microcode step followed round the machine](images/sequencer-memory-one-step.svg)](images/sequencer-memory-one-step.svg "Open full size")

**One step, round the machine.** The picture follows step 11 of BRZ ("branch if the accumulator is zero"):

1. The logic card's instruction register holds the opcode, $A1, and its step counter holds 11. Together they make the
   address of the control word, $284B, which goes up to this card on the lines CADDR0-13.
2. The eight RAM chips on this card answer with the eight bytes of the word at that address. The 64 bits go back down
   to the logic card.
3. The logic card's **pipeline**, a register of 64 bits, takes the word and drives the control lines from it for the
   whole step.
4. One of those lines is `-AC-RD`. It is low in this word, so the ALU card puts the accumulator on the data bus. Four
   more lines carry the ALU code 4: the ALU card answers "is that byte zero?" on the line BR-COND, which goes back to
   the logic card.

**How to read the names.** A signal whose name starts with "-" is **active low**: the signal does its job when the
line is at 0 volts. `-AC-RD` low means "accumulator, drive the data bus". A name without the "-" is **active high**.
A number starting with "$" is hexadecimal. A **strobe** is a line that goes active for a short time to make something
happen, such as a write. **RAM** here is static RAM (the 62256): fast, but it forgets when the power goes off.
An **EEPROM** keeps its contents without power and can be rewritten without taking the chip out, but it is slow to
read and much slower to write. A **header** is a row of pins; a **jumper** is a small plug that joins two pins of a
header. **R** is a resistor, **C** a capacitor, **IC** a chip, **Q** a crystal, **SV** and **JP** headers.

## 2. The card at a glance

[![The sequencer memory card V2.1, photographed](images/sequencer-memory-v2.1-photo.jpg){ width="440" }](images/sequencer-memory-v2.1-photo.jpg "Open full size")

*The card in the machine: switches and LEDs along the top, the five port expanders below them, the two rows of
header pins across the middle, the eight RAM chips below. The small brown board at the left is the EEPROM adaptor
(section 5).*

[![The sequencer memory card V2.1 with its areas coloured](images/sequencer-memory-v2.1-render-tinted.png){ width="560" }](images/sequencer-memory-v2.1-render-tinted.png "Open full size")

*The same board as a KiCad render, with each area coloured. The render shows a single 8-pin EEPROM in the socket
IC9, where the card in the machine has the adaptor. It prints some names with a trailing 0 (UCODE0); the board reads
UCODE. The orange blobs beside the chips are bypass capacitors, which steady each chip's supply. The board carries
the project's earlier web address, onepagecomputer.com.*

<table>
<thead><tr><th>Colour</th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>The microcode RAM</b></td><td>IC1-IC8: 62256 static RAM, 32,768 bytes each (the chips fitted are AS6C62256-55, 55 ns)</td>
<td>Holds the microcode while the machine runs. Each chip holds one byte of every control word.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ecfccb;border:3px solid #4d7c0f;border-radius:3px"></span></td>
<td><b>The loader</b></td><td>IC15 ATmega328P, Q1 16 MHz crystal</td>
<td>Copies the microcode from the EEPROM into the RAM after each reset, checks it, then signals that it is ready. Takes new microcode from the Mac.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>Port expanders</b></td><td>IC10-IC14: MCP23017; R2, R3 (pull-up resistors for the I2C wires)</td>
<td>Give the loader a pin on every address and data line of the RAM. It drives them while copying and releases them afterwards.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>EEPROM socket</b></td><td>IC9, with the EEPROM adaptor: two 24LC512 (64 KB each); JP2</td>
<td>Keeps the microcode, 128 KB, with the power off.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td><b>Switches, LEDs, serial</b></td><td>UCODE toggle, START and LOCAL-CPU-RESET buttons, LOADING, READY, FAULT and PWR LEDs, JP3 (the serial header), DTR-RESET, FTDI-VCC; their resistors</td>
<td>Choose between running the machine and taking in new microcode, show what the loader is doing, and connect the Mac (section 7).</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Headers to the logic card</b></td><td>SV1, SV2 (2 x 20 pins each), JP1 (2 x 2); the CADDR14 jumper and R5</td>
<td>Carry the address in, the 64 control bits out, the power, the ready signal and the reset.</td></tr>
</tbody>
</table>

## 3. Where a control word lives

[![The address of a control word and its eight bytes](images/sequencer-memory-store-layout.svg)](images/sequencer-memory-store-layout.svg "Open full size")

The logic card asks for a word by putting a 14-bit address on the lines **CADDR0-13** (the C is for "control": it
is the microcode's address, not one on the machine's address bus). The address is made of two numbers side by side:

- **CADDR6-13**, the top eight bits, are the **opcode**, which the logic card holds in its instruction register.
  There are 256 opcodes, so 256 records.
- **CADDR0-5**, the low six bits, are the **step number** from the logic card's step counter, 0 to 63. So a record
  can be up to 64 steps long.

The record of opcode *n* starts at address *n* x 64, and its step *s* is at *n* x 64 + *s*. In the picture, step 11
of BRZ (opcode $A1) is at $A1 x 64 + 11 = $284B.

The word at that address is eight bytes, and each byte lives in its own RAM chip, in the order the picture shows (byte
0 in IC4, byte 1 in IC3, byte 4 in IC8). All eight chips share the same address lines, so one address picks the same
place in all eight, and the eight bytes come out together as one 64-bit word. Each byte holds a group of control lines
that belong together; the picture names them, and the [Microcode](../system/MICROCODE.md) page lists every bit.

**Size.** The microcode is 256 records x 64 steps = 16,384 words of 8 bytes, 131,072 bytes in all. Each 62256 holds
32,768 bytes, so the chips have room for 32,768 words: twice what is needed. The RAM's fifteenth address pin, A14, is
not driven by the logic card: the CADDR14 jumper holds it low when fitted, and when the jumper is left off, the
resistor R5 pulls it high. So the jumper picks which half of the RAM is used, for copying and running alike. On the
card in the machine the jumper is fitted, which picks the lower half. The other half is not used: the EEPROM holds
one set of microcode, which fills one half.

## 4. Running: one word for each step

[![The timing of a control word read while the machine runs](images/sequencer-memory-run-timing.svg)](images/sequencer-memory-run-timing.svg "Open full size")

While the machine runs, this card does nothing clever: its RAM simply answers. The logic card sets the pace.

Its step counter counts clock periods, not steps. The counter's lowest bit, `CNT-CLK`, changes every clock period;
the six bits above it are the step number, CADDR0-5. So the step number changes every two clock periods.

- **When the step number changes**, CADDR0-13 carry a new address, and at most 55 ns later the RAM's data pins carry
  the new word.
- **One clock period (1 µs) after the address changed**, `CNT-CLK` rises and the logic card's **pipeline** takes the
  word: eight 74HC374 chips of eight flip-flops each, 64 bits in all. Their outputs drive the control lines.

The pipeline is there so that the control lines hold steady for the whole step while this card is already looking up
the next word. That is why a step is two clock periods: the first gives the RAM time to answer, and at the second the
word goes onto the bus. The RAM has a whole clock period and needs a small part of it. The
[sequencer logic page](sequencer-logic-how-it-works.md) (section 4) shows the same moment from the logic card's side.

## 5. Inside the card

### Why RAM and a loader

The machine needs all 64 bits of a word at once, within a microsecond of asking. Eight fast RAM chips side by side
give that. An EEPROM of the kind on this card gives one byte at a time over two wires, far too slowly to run from; but
it keeps the microcode when the power is off, and it can be rewritten from the Mac without taking any chip out. So
the card keeps the microcode in the EEPROM, runs from the RAM, and has the loader copy one into the other after every
reset.

**Some words for this section.**

- A **microcontroller** is a small computer on one chip, with its own program memory, RAM and pins that its program
  can set or read. This card's is an **ATmega328P**, the chip of the Arduino Uno; its program is called the
  **firmware** (here, **Sequencer4**). A **bootloader** is a small program in the chip that, just after a reset,
  listens for new firmware on the serial port before starting the real one.
- **I2C** is a two-wire serial bus (SDA for data, SCL for the clock) that a microcontroller uses to talk to other
  chips. Each chip on it answers to its own I2C address (a third meaning of "address" on this page, after the
  machine's address bus and CADDR).
- A **port expander** (here the MCP23017) is a chip on the I2C bus with sixteen pins of its own, in two groups of
  eight called GPA and GPB. The microcontroller tells it, in I2C messages, to drive each pin high or low, or to release
  the pin (make it an input) and report what is on it.
- A **buffer** passes signals through and drives them harder; its outputs can be switched off, so that another chip
  can drive the same lines.

[![Block diagram of the sequencer memory card V2.1](images/sequencer-memory-block-diagram.svg)](images/sequencer-memory-block-diagram.svg "Open full size")

In the picture, the headers to the logic card are on the left. The boxes use the area colours of section 2.

**The RAM.** Eight 62256 chips with all their address pins joined: A0-A13 to CADDR0-13 from SV1, A14 to the CADDR14
jumper. Each chip's eight data pins go out through SV1 and SV2 as eight of the 64 control bits (three of the 64 go
through JP1 instead: SV1 and SV2's 80 pins are all in use). The chips' three control pins are joined too, and all
three come from the loader, not from the logic card: `-CS` (chip select: "you are being addressed"), `-OE` (output
enable: "drive your data pins") and `-WE` (write enable: "store what is on your data pins"). While the machine runs,
the loader simply holds `-CS` and `-OE` low, so the chips always answer the address on their pins.

**The port expanders.** The RAM's address and data lines are also wired to the five MCP23017 port expanders. IC10 is
wired to the fourteen address lines; IC14, IC13, IC11 and IC12 (in that order, as the board is wired) to the 64 data
lines, two bytes each, one byte on GPA and the next on GPB. Five chips of sixteen pins make 80 pins; 78 are used, and
two of IC10's are spare. That is how the loader reaches the RAM: it cannot drive 78 lines from its own 23 pins, but
it can tell five expanders, over two I2C wires, what to put on theirs.

**The EEPROM.** The socket IC9 takes an 8-pin I2C EEPROM. The microcode is 128 KB, and the 24LC512 that the firmware
is written for holds 64 KB, so the socket holds an **adaptor**: a small board with two 24LC512 EEPROMs on it, which
plugs into the socket and shares its pins. The first EEPROM holds the records of opcodes 0-127, the second those of
128-255. JP2 is the EEPROM's write protect: one position allows the EEPROM to be written, the other prevents it.

**The loader.** The ATmega328P runs from a 16 MHz crystal. Its two I2C pins drive the bus that joins the five
expanders and the EEPROMs. Three of its pins drive the RAM's `-CS`, `-OE` and `-WE`. One pin drives **BUS-READY**,
which goes to the logic card through SV1 (the logic card's drawings call it READY; it is not the same thing as the
READY LED, though both come on together). Its serial pins go to JP3, a 6-pin header for a USB-to-serial cable to the
Mac (an FTDI cable, named after the maker of its chip). It also reads the UCODE switch and the START button and
lights the LEDs.

**Reset.** The "CPU" in the names `-MEM-CPU-RESET` and LOCAL-CPU-RESET is this card's microcontroller, not the YACC1's
CPU. The line `-MEM-CPU-RESET` resets the ATmega and the five expanders together. The resistor R4 holds it high.
Three things can pull it low: the LOCAL-CPU-RESET button; the Mac, through the DTR-RESET jumper (section 10); and the
logic card, through JP1, but only if the logic card's own JP2 is fitted, which it must not be (section 12). The power
coming on also starts the ATmega from the beginning. Every reset starts the loader again.

## 6. Taking turns on the RAM's pins

[![Who drives the RAM's pins while copying and while running](images/sequencer-memory-two-modes.svg)](images/sequencer-memory-two-modes.svg "Open full size")

If two chips drove one line at once, one high and one low, they would fight, and the line would carry neither value.
The RAM's pins are wired to more than one driver, so the drivers take turns, and BUS-READY says whose turn it is.

- **The address pins** can be driven by the logic card's address buffers or by IC10.
- **The data pins** can be driven by the RAM's own outputs or by the four data expanders. The logic card never drives
  them: it only reads them.

**Copying** (BUS-READY low). An inverter on the logic card turns BUS-READY into `-BUS-EN`: BUS-READY low makes
`-BUS-EN` high. `-BUS-EN` high switches off the logic card's address buffers, so IC10 has the address pins to itself.
It also switches off the pipeline's outputs, so the words being copied never reach the bus as control lines. While
the loader writes, it holds `-OE` high, so the RAM's outputs are off and only the expanders drive the data pins.
When it reads the copy back, it does the opposite: the data expanders become inputs and `-OE` goes low.

**Running** (BUS-READY high). When the copy is complete and has been checked, the loader makes all 80 expander pins
inputs, holds `-CS` and `-OE` low, and raises BUS-READY. `-BUS-EN` goes low, the logic card drives CADDR0-13, and the
RAM answers each address with its word.

`-BUS-EN` is also a bus line, pin C28: the ALU card and the main memory card use it too, to keep their drivers off the
bus until the microcode is ready. While BUS-READY is low, the machine cannot run.

**Before the firmware starts.** For about a second after a reset, the ATmega is in its bootloader and its pins are
inputs: nothing drives BUS-READY, `-CS`, `-OE` or `-WE`, and the card has no resistors to hold them. The copy that
follows rewrites everything, so this does no harm to the microcode; it is one more reason not to run the machine
before READY.

**What once went wrong.** This only works if nothing else pulls `-BUS-EN` low while the card is copying. Once,
something did: the **[bus tester](bus-tester-how-it-works.md)**, a card that drives and reads every bus line from the Mac to test the other cards,
was left plugged in and held `-BUS-EN` low. The logic card's address buffers then fought IC10, and the copy went
wrong. The check that now follows every copy (section 8) catches that.

## 7. Switches, LEDs and jumpers

[![The switches, LEDs and jumpers of the sequencer memory card](images/sequencer-memory-panel.svg)](images/sequencer-memory-panel.svg "Open full size")

- **UCODE**, a toggle marked DOWN LOAD (left) and WRITE MEM (right). The firmware reads it once, at reset. WRITE MEM
  is the normal position: copy the microcode and run. DOWN LOAD waits for new microcode from the Mac.
- **START** starts a download (section 10). **LOCAL-CPU-RESET** resets the loader and the expanders; on WRITE MEM
  that starts a new copy.
- **LOADING** (yellow), **READY** (green) and **FAULT** (red) show what the loader is doing (sections 8 and 10);
  **PWR** (red) shows that the card has power. FAULT blinks a code: a number of blinks, then a pause, repeated. 6
  means the check after the copy failed; 7 means a downloaded record failed its checksum; 5 means the card got a
  character it did not expect during a download. (The firmware has two more codes, for faults in its own program.)
  Code 7, and 5 for a bad hex digit, come with the loader of 2026-12-08 (section 10), not yet flashed.
- **JP3** is the serial header for the Mac's cable; the end marked BLK takes the black wire (GND, on a standard FTDI
  cable). **DTR-RESET** lets the Mac reset the card; it is fitted on the card in the machine. **FTDI-VCC** would power
  the card from the USB cable; it is open, because the card gets its power from the bus, through the logic card.
- **CADDR14** picks which half of the RAM is used (section 3); it is fitted. **JP2** is the EEPROM's write protect:
  pins 1-2 allow the EEPROM to be written (needed for a download), 2-3 protect it. The adaptor hides it in the photo,
  and its position has not been written down; since downloads work, it must be on 1-2.

This card's JP2 is not the logic card's JP2 (section 12).

## 8. From reset to READY

[![What the card does after a reset, as a timeline](images/sequencer-memory-boot-timeline.svg)](images/sequencer-memory-boot-timeline.svg "Open full size")

With the UCODE switch on WRITE MEM, every reset of the card (the power coming on, the LOCAL-CPU-RESET button, or the
Mac opening the card's serial port) runs the same sequence:

1. **Start-up** (about 1 s). The bootloader waits for new firmware, then the Sequencer4 firmware starts. It sets up
   the expanders and the I2C bus, holds BUS-READY low, and flashes FAULT, READY and LOADING once each, one after the
   other.
2. **Copy** (16 s). For each of the 256 records: read its 512 bytes from the EEPROM, then write its 64 words into the
   RAM (section 9).
3. **Check** (29 s). For each record: read the 64 words back from the RAM through the expanders, and compare them
   with the EEPROM, 32 bytes at a time. The check takes longer than the copy because it reads both memories, the RAM
   one word at a time through the expanders and the EEPROM again. The LOADING LED switches on or off at every record
   through the copy and the check, so it flickers.
4. **Sample print-out.** The loader prints five records from the RAM and from the EEPROM to the serial port, so that
   the Mac can compare them with its own file (section 10).
5. **READY.** About 54 s after the reset, the loader makes the expanders inputs, holds `-CS` and `-OE` low, puts out
   LOADING, lights the READY LED and raises BUS-READY. The machine can run.

If the check finds even one byte that differs, the loader stops: FAULT blinks six times, pauses, and repeats, for
ever, and BUS-READY never rises. The machine cannot start on a bad copy of the EEPROM.

After READY, the loader keeps watching. Once a second it reads the address on CADDR0-13 through IC10 (an input now),
and when the opcode or the step has changed, it prints the address and the word on the serial port. When the machine
is single-stepped from the logic card's front panel, this print-out shows each microcode step as it happens.

**At power-on**, the person at the machine:

1. Switches on, and waits for the READY LED on this card, about 54 s.
2. On the logic card, sets SS/WAIT-FREERUN to FREERUN, then moves RUN-RESET to RESET and back to RUN. Nothing resets
   the YACC1's CPU by itself at power-on, so this is always needed.

**A reset of this card while a program runs** stops the machine: BUS-READY goes low, the pipeline lets go of the
control lines, and the machine does nothing useful until READY, about 54 s later. The program it was running cannot be
trusted afterwards: reset the machine with RUN-RESET. Opening the card's serial port on the Mac is such a reset.

## 9. Copying one word

[![The loader writing one control word into the RAM](images/sequencer-memory-copy-one-word.svg)](images/sequencer-memory-copy-one-word.svg "Open full size")

Here is the loader writing the example word from section 3, step 11 of BRZ:

- **Message 1, the address.** An I2C message to IC10 sets its GPA pins to $4B and its GPB pins to $28: the address
  $284B is now on CADDR0-13, and so on the address pins of all eight RAM chips.
- **Messages 2-5, the data.** One message to each of the four data expanders sets two bytes: $03 and $D4 from IC14,
  $FF and $00 from IC13, $A1 and $1E from IC11, $03 and $D1 from IC12. Each byte is now on the data pins of its RAM
  chip. The RAM's `-OE` is high, so its own outputs are off.
- **Action 6, the strobe.** The ATmega takes its own `-WE` pin low and then high again. The 62256 stores the byte on
  its data pins at the **rising edge** of `-WE`, the moment it goes high again. The address and all eight bytes were
  set by messages 1 to 5 and have not changed since, so all eight chips store the right byte at the right place.

`-CS` stays low for all 64 words of a record. The loader repeats this for every step of every record: 16,384 words in
about 16 seconds. The check works the other way round: the data expanders are inputs, `-OE` is low, and for each
address the loader reads back the eight bytes the RAM drives.

The bytes of this example are from the microcode in the machine. A newer version of the microcode exists in the
project's files but is not yet in the machine; in it, BRZ's steps are numbered differently.

## 10. Downloading new microcode

[![The exchange between the Mac and the card during a download](images/sequencer-memory-download.svg)](images/sequencer-memory-download.svg "Open full size")

New microcode goes into the EEPROM, never straight into the RAM: the next copy, at reset, brings it into the RAM.
The microcode is built on the Mac as a text file, `test.hex` (the name is historical: it is the real microcode). It
has one line per record: a `%` sign, then a two-digit checksum, the two-digit record number, and the record's 512
bytes written as 1024 hex digits. The program `tools/ucode_send.py` sends it.

What to do, at the machine:

1. Put the UCODE switch on **DOWN LOAD**.
2. Start `python3 tools/ucode_send.py --all` on the Mac. Opening the serial port resets the card through the
   DTR-RESET jumper (DTR is a line of the serial cable that the Mac drives). The card starts in download mode: LOADING
   lights, and the card waits.
3. Press **START** on the card. The card prints the prompt `>>`; the Mac sends one record; the card writes it into
   the EEPROM at the place given by the record number, and prompts again.
4. After the last record the Mac sends `!`, and the card stops: LOADING goes out.
5. Put UCODE back on **WRITE MEM** and press **LOCAL-CPU-RESET**. The card copies and checks the new microcode
   (section 8). `python3 tools/ucode_send.py --boot-check` records what the card prints as it starts and compares the
   five sample records with the file.

A record takes about 2.5 s, so all 256 take about 11 minutes. Without `--all`, `ucode_send.py` sends only the records
that changed since the last download; to know which those are, it keeps a copy of what it last sent. The machine is
stopped during a download: the card never raises BUS-READY in download mode.

**What catches a bad download.** The checksum is the sum of the record's 512 bytes, keeping only the low eight bits
(the record number is not in it); the microcode generator writes it into `test.hex`.

- Before sending, `ucode_send.py` checks the file: 256 records, each of the right length, carrying its own record
  number, and adding up to its own checksum. A file damaged on the Mac is refused before the port is opened.
- If a character is lost on the way, the card waits for the rest of the record and never prompts again; the Mac stops
  with an error after two minutes. If a character arrives where a record should start and it is not `%` or `!`, the
  card stops with FAULT blinking 5.
- If a character arrives changed, the card's loader (Sequencer4 of 2026-12-08) catches it: it adds up the record as
  it arrives and compares the sum with the checksum before writing anything. A record that does not add up is never
  written: the card stops with FAULT blinking 7, and sends no more prompts. A character that is not a hex digit
  stops it with FAULT blinking 5. `ucode_send.py` counts a record as on the card only when the next prompt comes, so
  after a fault it names the record the card refused and keeps it, and every record after it, listed as not sent:
  reset the card, press START and run it again, and it carries on from that record.
- What the checksum cannot see: two changes that cancel out in the sum, and a changed record number (that record
  would be written in the wrong place). Nothing reads the EEPROM back after a download, and the copy at the next
  reset compares the RAM with the EEPROM, not with the file. The one check against the file is `--boot-check`, and
  it covers the five sample records (opcodes 0, 1, 7, 124 and 255).
- The card's loader before 2026-12-08 read the checksum and ignored it, and took any character as a hex digit. A card
  still running that loader loads the same records, unchecked. The new loader goes on the card with the Arduino IDE
  (or `arduino-cli`, board Arduino Uno) through the same serial cable; the EEPROM's microcode is not touched by it.

## 11. The signals to the logic card

Everything goes through SV1, SV2 and JP1 to the logic card. The [sequencer logic page](sequencer-logic-how-it-works.md)
(section 10) lists the bus pins.

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Direction</th><th>Header pins</th><th>What it is</th></tr></thead>
<tbody>
<tr><td style="border-left:5px solid #2563eb"><b>Address</b></td>
<td>CADDR0-13</td><td>in</td><td>SV1 pins 2, 14, 16, ... 38</td><td>the opcode and the step, from the logic card; driven by IC10 while copying</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #15803d"><b>Data</b></td>
<td>61 control bits</td><td>out</td><td>the other pins of SV1 and SV2 (the full page, section 2)</td><td>the RAM's data pins, to the logic card's pipeline</td></tr>
<tr><td>SPARE3, <code>-SRC-ADDR</code>, <code>-DEST-ADDR</code></td><td>out</td><td>JP1 pins 1, 3, 4</td><td>the other three bits of the word: the spare bit, and two that no instruction uses (the sequencer logic page, section 5)</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #dc2626"><b>Control</b></td>
<td>BUS-READY</td><td>out</td><td>SV1 pin 12</td><td>high when the microcode is in and checked; the logic card makes <code>-BUS-EN</code> from it</td></tr>
<tr><td><code>-MEM-CPU-RESET</code></td><td>in</td><td>JP1 pin 2</td><td>resets the loader and the expanders</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>GND</td><td>in</td><td>SV1 pin 39, SV2 pin 1</td><td>ground</td></tr>
<tr><td>VCC, +5 V</td><td>in</td><td>SV1 pin 40, SV2 pin 2</td><td>the card's only power supply</td></tr>
</tbody>
</table>

## 12. Things to know

- **Nothing may hold `-BUS-EN` low before READY lights.** The logic card's address buffers would fight the
  expanders, and the copy would fail its check (FAULT blinks 6). While the card starts, the bus tester must be
  unplugged or must not be driving the bus.
- **The logic card's JP2 must stay open.** It joins the spare bit SPARE3, as the logic card's pipeline holds it, to
  `-MEM-CPU-RESET` through JP1. Every record of the microcode has SPARE3 at 0. The pipeline drives it only from READY
  on, so with JP2 fitted the loader would copy and check the microcode, raise READY, and at once be reset by the
  pipeline: BUS-READY would fall and the copy would start again, over and over. The machine could never run. See the
  [sequencer logic page](sequencer-logic-how-it-works.md) (section 8).
- **Which microcode is in the card** is recorded in [What is in the machine](../system/MACHINE.md). At the time of
  writing the machine holds the version before the newest one in the project's files.

*Testing.* The card has been proven by the loader's own check, the start-up logs kept in the project, and every
program the machine has run since. The [full page](sequencer-memory.md) (section 6) lists what to look at if the card
misbehaves.
