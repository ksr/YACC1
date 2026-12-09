# Video card: how it works

The video card gives the YACC1 a screen: **80 columns by 24 rows** of characters on a monitor that takes a
television-type signal. To the CPU the screen is ordinary memory. A program writes a character into a 2K block at
**$D000**, and the card shows it. The card holds that memory, a **6845 CRT controller** that reads it out 60 times a
second, and a chain of chips that turns each character into dots.

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The complete description, signal by signal, is on the [Video card](video.md) page.

Every picture on this page is a link: click it to open it full size.

[![The video card V1.0 from the machine, photographed](images/video-v1.0-photo.jpg){ width="400" }](images/video-v1.0-photo.jpg "Open full size")
[![The video card V1.0 with its areas coloured](images/video-v1.0-render-tinted.png){ width="400" }](images/video-v1.0-render-tinted.png "Open full size")

*Left: the V1.0 card taken out of the machine (the photo was added on 2026-11-29). The red wires, one bent-out pin and
the added resistors are changes made by hand (section 10). Right: the same board drawn by the design program, each
colour marking the parts that share one job; the block diagram and the table in section 2 use the same colours. Both
are shown the way the card stands in the machine: bus connector at the bottom.*

The card in the machine is revision **V1.0**, with seven changes made by hand on the bench (section 10). A new
revision, **V1.4**, has them built in and adds a socket for a PS/2 keyboard; it is ordered but not yet built
(section 13).

## 1. Where the card sits in the machine

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-MEM-WR` low means "write memory". A name without the "-" is **active high**. A number starting with "$" is
hexadecimal. A **strobe** is a line that goes active for a short time to make something happen. For an active-low
strobe the **leading edge** is the fall to 0 volts and the **trailing edge** the rise back to 5 volts. A **jumper**
is a small plug that joins two pins of a header; an **open** pair has none. Address lines are always written ADDR0 to
ADDR15, data lines DATA0 to DATA7.

The display words this page uses:

- The picture is drawn as **scan lines**, left to right, top to bottom. A **frame** is one whole picture, top to
  bottom; this card makes 60 a second.
- **Sync** pulses tell the monitor where to start: **horizontal sync** (HS) a new scan line, **vertical sync** (VS) a
  new frame.
- **Blanking** keeps the beam dark outside the text, and **display enable** (DE) is the 6845's signal that the beam is
  inside the text.
- A **television-type monitor** (also called composite) takes 15.75 thousand scan lines a second and 60 frames, with
  the picture and the sync on one wire. An old TV-style monitor or a small CCTV monitor does.

The YACC1 is a hand-built 8-bit computer made of 74-series logic. Its CPU is spread over several cards on one
**bus**: a [backplane](backplane-how-it-works.md) of 96-pin DIN 41612 connectors. Each connector has three rows of 32
pins, called A, B and C, so a pin is named by its row and number: pin B24 is pin 24 of row B. Do not confuse a pin
name with an address line: bus pin A14 carries ADDR11 (section 11).

[![The video card among the YACC1's cards on the bus](images/video-in-the-machine.svg)](images/video-in-the-machine.svg "Open full size")

The bus is a set of shared wires. Every card sees every line, but only one card may drive the data lines at a time;
the others listen. The sequencer decides, step by step, which card that is.

- **The sequencer** (two cards: the [sequencer logic](sequencer-logic-how-it-works.md) and the
  [sequencer memory](sequencer-memory-how-it-works.md)) is the CPU's control unit. It drives `-MEM-RD` and
  `-MEM-WR`, the memory read and write strobes this card answers, and `-VMA`, which is low while the address on the
  bus is valid.
- **The [index registers](register-how-it-works.md)** (two cards) put the address on the bus. While the CPU fetches
  an instruction, the address comes from R0, the program counter (PC). While it reads or writes data, it comes from
  one of the other registers.
- **The [ALU card](alu-how-it-works.md)** holds the accumulator, the register whose contents a program stores into
  the screen memory.
- **The [memory card](memory-how-it-works.md)** holds the RAM and the system ROM. Its block jumpers leave the 4K
  block $D000-$DFFF unanswered, so that this card can answer there.
- **The [I/O card](io-how-it-works.md)** carries the serial port for the console; the
  [CompactFlash interface](cf-how-it-works.md) connects the disk.

**One write, across the cards.** `STA $D000` stores the accumulator at $D000. An index register drives $D000 onto
the address lines, the ALU card drives the accumulator onto the data lines, and the sequencer pulses `-MEM-WR`. The
video card recognises the address as its own, and its RAM stores the byte. The memory card has no memory at that
address, and does nothing. Section 5 follows it step by step.

**The software.** The machine is normally used from a terminal program on another computer, through the I/O card's
serial port: that is the **console**. The video card adds a screen to it. The system ROM does four things for the
card:

1. At reset it tests whether a card answers at $D000, and prints `VIDEO CARD FOUND` on the console after its
   greeting line.
2. It holds a table of the 6845's register settings, which set the screen's size and timing (section 7).
3. Its **screen driver** writes characters into the screen memory and keeps the cursor.
4. Its **monitor program** (the program that runs at reset) has a `V` command for the card.

**The screen is off until a command turns it on.** In the monitor program, `VI` loads the 6845's registers and
clears the screen, and `VM1` makes everything sent to the console appear on the screen as well. In Y1/OS, the disk
operating system, `video init` does the first and `video on` the second.

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. The list for one
instruction is its **record**, and all the records together are the **microcode**, stored on the sequencer memory
card. A step is two clock periods, 2 µs at the YACC1's 1 MHz clock. The step numbers on this page are from the
microcode loaded in the machine.

## 2. The card at a glance

**The chips.**

- A **dual-port RAM** (IC15, an IDT7134, 4K x 8) is a memory chip with two complete sets of address, data and
  control pins, so two circuits can use it at the same moment.
- A **CRT controller** (IC17, a 6845) is a chip of counters made for this job: it counts characters into scan lines
  and scan lines into a frame, gives the memory address of the next character, and makes the sync pulses. It has 18
  registers; 16 of them set the screen's size, timing and cursor.
- A **character EPROM** (IC25, a 2732, 4K x 8) holds the shape of every character as lines of dots. It is not the
  system ROM, which is on the memory card.
- A **shift register** (IC24, a 74LS166) takes eight bits at once and sends them out one at a time, one per clock.
- A **comparator** (IC18, a 74LS85) compares two 4-bit numbers.
- **Flip-flops**: IC23 (a 74LS174) holds six bits, the six bits of a character code; IC22 (a 74LS175) holds four.
- **Exclusive-OR gates** (IC26, a 74LS86): an XOR passes a bit through, or inverts it when its other input is 1. That
  is the whole of inverse video.
- A **latch** (IC2, a 74HC373) passes eight inputs to its outputs. Its outputs can also be switched off, so that they
  do not drive the lines at all (three-state outputs). Here it is the way the CPU reads a byte of jumper settings.
- An **open-collector** output (IC27, a 7416) can only pull a line low; a **pull-up** resistor brings it high.

<table>
<thead><tr><th>Colour</th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Board select and gates</b></td><td>IC18 74LS85; SV3 and RN2 (its pull-ups); IC1 74ALS08, IC19* 74LS00, IC26* 74LS86, IC27* 7416</td>
<td>Recognises an address in $D000-$DFFF and selects the RAM, the 6845 or the latch.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>Dual-port RAM</b></td><td>IC15 IDT7134</td>
<td>Holds the screen. It has two ports: one for the CPU, one for the display.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td><b>CRT controller and latch</b></td><td>IC17 6845; IC2 74HC373 and JP1</td>
<td>The 6845 steps through the screen memory and makes the sync pulses. The latch lets the CPU read the card's revision.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>Dot and character clock</b></td><td>Q2 11.0592 MHz crystal; IC20 74LS04, IC21 74LS90, IC28 74LS163; SV4; R8-R10</td>
<td>Makes the dot clock and the character clock (every sixth dot).</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>Character to dots</b></td><td>IC23 74LS174; IC25 2732 EPROM; IC24 74LS166; IC22 74LS175</td>
<td>Turns each character code into its line of dots, one dot at a time.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#eedfd0;border:3px solid #78350f;border-radius:3px"></span></td>
<td><b>Video and sync out</b></td><td>the RCA jack; R11, R12 (the DB9, X2, is not fitted)</td>
<td>Sends the video and the sync pulses to the monitor on one wire.</td></tr>
</tbody>
</table>

\* Three of the gate chips do two jobs. Some gates of IC19 and IC26 help select the card and others blank and invert
the video; IC27 also drives the video and the sync to the jack. The table counts all three as gates; the block
diagram shows them a second time, in the display half. The board also has a PWR LED, lit while the card has power,
and C16, a 10 µF capacitor across the supply.

## 3. Inside the card

[![Block diagram of the video card V1.0](images/video-block-diagram.svg)](images/video-block-diagram.svg "Open full size")

The picture has the bus on the left. Blue is address, green is data, red is control, and a dashed red line is a
clock. The card has two halves, which meet only in the RAM chip.

**The CPU's half.** IC18 compares the top four address lines, ADDR12-15, with the setting of the four jumper pairs
of SV3 (section 9). The result counts only while `-VMA` is low, that is, while the address on the bus is valid. When
they match, the signal BOARDSEL goes high: "this card is addressed". The gates then look at ADDR11 and ADDR0:

- If ADDR11 is low, the address is in $D000-$D7FF. The gates enable the RAM's CPU port, whose chip enable is `-CE`,
  and it reads on `-MEM-RD` or writes on `-MEM-WR` like any memory chip.
- If ADDR11 is high, the address is in $D800-$DFFF. An even address selects the 6845, by its chip select `-CS`; an
  odd address selects the latch, IC2, by its output enable `-OE`.

The 6845 needs two more inputs from the bus. **RS** (register select), on ADDR1, chooses which of its two registers
the CPU reaches. **E** (enable) is the pulse in which the 6845 acts; it is made from both strobes, so it is high
during every memory read and write in the machine, and the 6845 acts only when its `-CS` is low as well. `-RESET`
resets it.

**The display's half.** The 6845 runs all the time from the card's own clock, whatever the CPU is doing; nothing on
the bus clocks it. Its address outputs, MA0-11, drive the address pins of the RAM's display port, which is
permanently set to read: its write line is tied high and its enables low. The byte that comes out is a character
code. The character EPROM, the shift register and the clock turn it into dots, and IC27 sends the dots, with the
6845's sync, to the RCA jack (section 6).

**4K in the chip, 2K for the CPU.** The IDT7134 holds 4K. The display port uses all twelve of its address pins; the
CPU port's top pin, A11, is tied low, so the CPU reaches only the lower 2K, at $D000-$D7FF. The 6845 is set to read
from the same lower 2K.

**Neither half waits for the other.** No circuit on the card makes the CPU and the display take turns. The chip has
no arbitration of its own: its data sheet leaves it to the designer to keep the two ports from using one location at
the same moment. On this card only the CPU port ever writes. If the display reads the very byte the CPU is writing,
it may get the old byte, the new one, or a byte still changing; the data sheet's write-to-read timing says how soon
the new byte reaches the display port. The display reads each byte again on the next scan line, so the worst case is
one wrong character cell, for one scan line, in one frame: a fleck of **snow**. A test program that keeps rewriting
every screen position, while the display is running, showed no snow.

## 4. The block at $D000

[![The card's 4K block and the screen layout](images/video-address-map.svg)](images/video-address-map.svg "Open full size")

| Address | What is there |
|---|---|
| $D000-$D7FF | the screen RAM: text row r, column c is at $D000 + 80 x r + c. 80 x 24 = 1,920 bytes are shown; the last 128 ($D780-$D7FF) are not |
| $D800 | the 6845's address register: write here the number of the 6845 register you want |
| $D801 (and every odd address above) | the latch: read the card's revision byte |
| $D802 | the 6845's data register: read or write the register named at $D800 |
| $D804, $D806, ... $DFFE | the same two 6845 registers again: RS is ADDR1, so they repeat every four bytes |

**The characters.** A byte in the screen RAM is one character. The character set has 64 shapes, and bits 0-5 of the
byte choose one. The shapes are stored so that an ASCII code with its top two bits dropped lands on the right shape:
`A` is $41, and shape $01 is an A. That works for capitals, digits and punctuation. Lower case would not ($61, `a`,
would land on shape $21, `!`), so the screen driver stores lower case as upper case. Bit 7 set shows the character in
inverse (dark on light); bit 6 is not used.

**The latch.** The byte the CPU reads at $D801 is the setting of JP1's jumpers: a jumper from pin 3 (5 V) to an input
makes that bit a 1, and an open input normally reads 1 too. On the card in the machine a jumper on 3-4 holds bit 2
at 1, which tells the system ROM this is a V1.0-V1.2 card, so it loads the 80 x 24 table (section 9). Newer ROMs
also read bit 3: at 1, as here, the card has no keyboard. **Never write to an odd address from $D801 to $DFFF:** the
latch drives the data bus whenever it is addressed, even during a write, and would fight the CPU.

## 5. Following one instruction: STA $D000

[![The timing of STA $D000 on the video card](images/video-write-timing.svg)](images/video-write-timing.svg "Open full size")

`STA $D000` with $48 (`H`) in the accumulator puts an H in the top left corner. With the microcode now in the
machine, STA takes 19 steps (0 to 18), 38 µs. The two bytes of the address follow the opcode, $E5, in the program;
the microcode reads them into R2, an index register reserved for its own use.

In the table, "low" means the strobe is active in those steps; an empty cell means it is not. "Nobody" means no card
drives the data lines. `-VMA` is low in all 19 steps.

<table>
<thead><tr><th>Step</th><th>Address</th><th><code>-MEM-RD</code></th><th><code>-MEM-WR</code></th><th>DATA0-7</th><th>What happens</th></tr></thead>
<tbody>
<tr><td>0-2</td><td>the PC</td><td>low in 0-1</td><td></td><td>$E5</td><td>fetch: memory gives the opcode; the PC counts up in step 2. The address is not in $D000-$DFFF, so the video card is not selected</td></tr>
<tr><td>3-7</td><td>the PC</td><td>low in 3-6</td><td></td><td>$D0</td><td>the address's high byte goes into R2; the PC counts up in step 7</td></tr>
<tr><td>8-12</td><td>the PC</td><td>low in 8-11</td><td></td><td>$00</td><td>the low byte goes into R2; the PC counts up in step 12</td></tr>
<tr><td>13</td><td>the PC</td><td></td><td></td><td>nobody</td><td>an idle step: nothing is read or written</td></tr>
<tr><td>14</td><td>$D000</td><td></td><td></td><td>$48</td><td>R2 drives $D000; IC18 matches ADDR15-12 with SV3, and ADDR11 = 0 enables the RAM's CPU port. The ALU card puts the accumulator on the bus</td></tr>
<tr><td>15</td><td>$D000</td><td></td><td>low</td><td>$48</td><td>the write strobe</td></tr>
<tr><td>16</td><td>$D000</td><td></td><td></td><td>$48</td><td>at the start of the step the strobe ends and the RAM stores $48 in its location 0. The byte stays on the bus for one more step</td></tr>
<tr><td>17-18</td><td>$D000</td><td></td><td></td><td>nobody</td><td>the address stays on the bus until the instruction ends, at step 18</td></tr>
</tbody>
</table>

**On the screen.** The next time the 6845 reaches row 0, column 0, at most a frame later (16.6 ms), the display port
reads $48, and the H appears.

A read of the screen, `LDA $D000`, is the same with `-MEM-RD` in place of `-MEM-WR`: the RAM's CPU port puts the
byte on the bus, and the ALU card loads it.

## 6. From a byte to dots

[![The letter H from the character EPROM](images/video-char-to-dots.svg)](images/video-char-to-dots.svg "Open full size")

Each character is 6 dots wide and 8 scan lines high. On every scan line, for each of the 80 characters:

1. **The address.** The 6845's outputs MA0-11 give the address of the byte in the RAM: 80 x text row + column (the
   CPU sees the same byte at $D000 plus that). Its outputs RA0-2 give the number, 0 to 7, of the scan line within the
   character.
2. **The code.** The RAM's display port gives the byte, and **IC23** holds its six code bits for one character time.
   It has to: the RAM's output changes as soon as the 6845 moves on to the next character, while the EPROM and the
   shift register still need this one.
3. **The shape.** **IC25**, the character EPROM, receives the code on its address inputs A3-A8 and the line number on
   its address inputs A0-A2. Its data outputs D7 to D3 give the five dots of that line; D7 is the leftmost. A 1 is a
   lit dot. The picture shows the H, code $08, at $040-$047 in the chip: line 1 is $88, 1000 1000, a dot at each
   side. The 64 shapes fill the lowest 512 bytes of the chip; its inputs A9-A11 are tied low and the rest is unused.
4. **The dots.** **IC24** loads them on the character clock and shifts one out on every dot clock. The sixth dot is
   always dark: it is the gap between letters. Line 0 of every shape is blank: the gap between text rows.
5. **Delay.** The dots leave IC24 two character times after the 6845 named the byte. Two signals must arrive with
   them: bit 7 of the byte (inverse), and display enable. **IC22** passes both through two flip-flops clocked by the
   character clock, so they are late by the same two character times. On the way in, an XOR of IC26 combines bit 7
   with the 6845's **cursor** output, so the cursor shows as inverse dots (section 8).
6. **Invert and blank.** A second XOR of IC26 inverts the dot when that delayed bit is 1. A NAND of IC19 lets it
   through only while the delayed display enable is high; outside the text the output stays dark.
7. **The video signal.** IC27, an open-collector inverter, turns a lit dot into "let go" and a dark dot into "pull
   low". Its output is joined to the jack through R11 (33 Ω), and the jack is pulled up to 5 V through R12 (270 Ω).
   Two more gates of IC27 pull the jack itself low during HS or VS. So the one wire carries three levels:

    | Level | When | At a 75 Ω monitor input (calculated, not measured) |
    |---|---|---|
    | sync | IC27 pulls the jack low during HS or VS | about 0 V |
    | black | IC27 pulls the video low through R11 | about 0.4 V |
    | white | IC27 lets go; R12 pulls the jack up | about 1.1 V |

The character EPROM holds a character set made for this card, with the 64 shapes stored in the order of the card's
six code bits.

## 7. Clocks and timing

[![The clock chain and one frame to scale](images/video-frame.svg)](images/video-frame.svg "Open full size")

- **The dot clock.** Q2, an 11.0592 MHz crystal, runs in an oscillator made of two inverters of IC20; a third
  inverter buffers it. IC21, a 74LS90 counter, divides it by two. SV4 chooses which one is the dot clock: with the
  jumper on 1-2, as in the machine, it is the crystal itself. One dot lasts 90 ns.
- **The character clock.** IC28, a 74LS163 counter, counts the dots, 0 to 5, and starts again. Its output is the
  character clock: 1.8432 MHz, one character every 543 ns. It loads the shift register, clocks IC22 and IC23, and
  clocks the 6845.
- **A line** lasts 117 character times: 63.5 µs, or 15.75 kHz, the line rate of television. The first 80 character
  times are text (43.4 µs). Horizontal sync starts at character time 94 and lasts 9 character times.
- **A frame** is 262 scan lines: 32 text rows of 8 lines, and 6 more. 24 rows are text (192 lines); vertical sync
  starts at row 27. That is 16.6 ms, 60.1 frames a second.

These numbers come from the table in the system ROM, which the screen driver copies into the 6845's registers (the
table in the picture). Some registers hold the count minus one (R0 holds 116 for 117 character times; R4 holds 31
for 32 rows; R9 holds 7 for 8 lines a row) and others the count itself (R1, 80 shown; R6, 24 rows shown). Nothing
about the screen format is fixed in the 6845: a different table gives a different format.

**Why the text is in the corner of the drawing.** The monitor starts each scan line just after horizontal sync and
each frame just after vertical sync. So the grey to the right of HS is really the left margin, and the grey below VS
the top margin. Left and right come out even: 14 character times between the end of the text and HS, and 14 between
the end of HS and the next line's text.

## 8. The cursor

The 6845 has a cursor output: it is high at one character position, on the scan lines that registers R10 and R11
name. The table sets line 7 to line 7, blinking: an underline under the character. Registers R14 and R15 hold its
position; the screen driver keeps them at the text cursor once `VI` has run. Through the XOR of step 5 in section 6,
the cursor line shows inverted.

## 9. Jumpers

[![The jumpers of the video card](images/video-jumpers.svg)](images/video-jumpers.svg "Open full size")

- **SV3** (2 x 4) sets the block. Each pair sets one address bit, ADDR15 on pins 1-2 down to ADDR12 on pins 7-8: 0
  with a jumper, 1 without. Only pins 5-6 have a jumper, which gives 1101, or $D: the card answers at $D000-$DFFF.
- **SV4** (1 x 3) chooses the dot clock: a jumper on 1-2 gives the crystal frequency, on 2-3 half of it. In the
  machine it is on 1-2.
- **JP1** (2 x 7) sets the byte that the CPU reads at $D801. Here a jumper makes a 1: on 3-4 it holds bit 2 at 1.
  The system ROMs built since 2026-10-22 read this bit to choose which table to load into the 6845: with bit 2 at 1,
  the 80 x 24 table of this card; with bit 2 at 0, the tables of a V1.3 or V1.4 card, which uses bit 0 for its DOTS
  jumper (section 13). The ROM in the machine today is older and always loads the 80 x 24 table.

## 10. Changes made on the bench

[![The card's seven changes, marked](images/video-reworks.svg)](images/video-reworks.svg "Open full size")

The V1.0 card was built in 2020 and first made to work in 2026. Seven changes were made on the bench: five cure
faults of the board as drawn, and two fit parts the design left open. Revision V1.2 and later have them built into
the board.

1. **The 6845's register select.** The board connected RS to ADDR0. But the 6845 is selected only at even addresses,
   where ADDR0 is 0, so its data register could never be reached. A red wire now takes pin 24 to ADDR1.
2. **The E pulse.** The board made E with a resistor-capacitor timing circuit (a one-shot), whose capacitor had
   almost no path to recharge: at the machine's speed E never rose, and the 6845's registers could not be written.
   IC1 pin 2 is bent out of its socket and tied to 5 V (the short red loop), so E comes straight from the strobes.
3. **Two pull-ups.** Two open-collector lines had no pull-up resistor; each now has one of 4.7k. One is the latch's
   enable: without it the latch drove the data bus during every memory read anywhere in the machine. The other, IC27
   pin 8, is one term of the 6845's chip select; it read high only because it floated.
4. **The character counter.** The board has a 74HC160 at IC28. Its clear acts at once (asynchronously), so the count
   never stayed at 5: it divided by five, and the character clock was a pulse a few tens of nanoseconds wide, too
   short to load the shift register reliably. A 74LS163 clears on the next clock edge (synchronously): it counts 0 to
   5, divides by six, and the character clock is one dot wide.
5. **The supply.** The drawing had two 5 V nets, and only one reached the bus connector. Half the card had no supply
   connection and ran on current leaking in through its chips' inputs; one result was that writes to other addresses
   also changed the screen RAM. A thin wire from C16's place to the bus connector joins the two.
6. **The crystal (fitted).** The design gave Q2 no value. An 11.0592 MHz crystal gives 80 x 24 with even margins (a
   9 MHz one, tried first, fitted only 64 columns on the monitor).
7. **The revision jumper (fitted).** A jumper on JP1 3-4, so that the system ROM picks the 80 x 24 table (section 9).

Also: the 6845's light-pen input is tied to ground. The [full page](video.md) (section 4) tells how each fault was
found.

## 11. The bus signals the card uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>On the card</th></tr></thead>
<tbody>
<tr><td rowspan="3" style="border-left:5px solid #2563eb"><b>Address, in</b></td>
<td>ADDR0-10</td><td>A3-A13</td><td>the RAM's CPU port; ADDR0 also selects the 6845 or the latch, ADDR1 the 6845's register</td></tr>
<tr><td>ADDR11</td><td>A14</td><td>the RAM half (0) or the upper half (1)</td></tr>
<tr><td>ADDR12-15</td><td>A15-A18</td><td>compared with SV3: the block</td></tr>
<tr><td style="border-left:5px solid #15803d"><b>Data, both ways</b></td>
<td>DATA0-7</td><td>A19-A26</td><td>to and from the RAM, the 6845 and the latch, straight from their pins: the card has no data buffer</td></tr>
<tr><td rowspan="4" style="border-left:5px solid #dc2626"><b>Control, in</b></td>
<td><code>-MEM-RD</code></td><td>B23</td><td>read strobe: enables the RAM's outputs; one of the two strobes that make the 6845's E</td></tr>
<tr><td><code>-MEM-WR</code></td><td>B24</td><td>write strobe: the RAM's write and the 6845's read/write line; the other strobe of E</td></tr>
<tr><td><code>-VMA</code></td><td>C12</td><td>address valid: the card is selected only while this is low</td></tr>
<tr><td><code>-RESET</code></td><td>C30</td><td>resets the 6845</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>VCC</td><td>A2, B2, C2, A31, B31, C31</td><td>5 V for every chip, and the PWR LED</td></tr>
<tr><td>GND</td><td>A1, B1, C1, A32, B32, C32</td><td>ground</td></tr>
</tbody>
</table>

The card does not use DATA8-15 or the I/O-port lines (the separate strobes the CPU uses for its input and output
ports). The [full page](video.md) (section 2) lists every pin, and [The bus](../system/BUS.md) describes every line.

## 12. Things to know

- **The screen is off until a command turns it on** (section 1): `VI` in the monitor program, `video init` in Y1/OS.
- **The 6845.** The photo shows a Synertek SY6545-1 at IC17, Synertek's version of the 6845; the record of the card
  says an MC6845 was fitted on 2026-10-21 (section 14).
- **The picture is on the RCA jack only.** It carries video and sync together (section 6, step 7). The DB9 socket the
  board was drawn with is not fitted.

*Testing.* The RAM, the 6845's registers and the picture have been checked from the
[bus tester](bus-tester-how-it-works.md) (a card that drives the bus from a computer, with the CPU cards out) and
from the CPU with the video test programs. The [full page](video.md) (section 6) has the test results and a list of
what to measure if the card misbehaves.

## 13. The next revision: V1.4

[![Video card V1.4, top](images/video-v1.4-render-top.png){ width="560" }](images/video-v1.4-render-top.png "Open full size")

*V1.4 as drawn by the design program, with the bus connector at the bottom.*

V1.4 was designed in November 2026 and ordered in December; it is not built yet. It is a new board, laid out again on four
layers, with the V1.0 circuit and these changes:

- **The bench changes built in**: RS on ADDR1, E from the strobes, the pull-ups, the light-pen input grounded, one
  5 V net; and the latch now drives the bus only during a read. The character counter is a 74F163, a faster part.
- **6 or 8 dots a character.** A jumper, DOTS (JP2), chooses characters 6 or 8 dots wide. With a 12 MHz crystal that
  gives 80 x 24 characters at 6 dots, or 64 x 24 at 8. The EPROM holds both character sets. The latch's inputs are
  wired on the board instead of on jumpers, so there is no JP1: bit 2 reads 0 (a newer card), bit 3 reads 0 (a
  keyboard is fitted), and bit 0 is the DOTS jumper.
- **A PS/2 keyboard.** An ATmega328P microcontroller, with its own 16 MHz crystal, turns the keyboard's signals into
  ASCII codes. The CPU reads them through two of its I/O ports, PD (status) and PE (data). The board adds the
  keyboard socket J2 with a fuse, F1, for the keyboard's supply; a six-pin header, J4, for an FTDI serial cable from
  a computer (to load the microcontroller's program, and as a debug console); and JP3 (INT-EN), which lets the card
  drive the bus's interrupt line. With it the machine has a console of its own: this screen and a keyboard.

The chip types printed on the V1.4 board (74S85, 74LS373, HD68B45SP) are the ones intended for it; the faster B grade
of 6845 is for the 6-dot mode, which clocks it at 2 MHz. The [video card V4](video-v4.md) is a different design, a
VGA card also answering at $D000; V1.4 and V4 use the same block and the same ports, so only one of them is ever in
the machine.

## 14. What is not yet confirmed

- **Chip markings against the records.** The photo (added 2026-11-29; the day it was taken is not recorded) shows an
  SY6545-1 at IC17, an MM74HC373N at IC2, and HC parts at IC22 and IC24 (SN74HC175N, SN74HC166N). The card's record
  says an MC6845 and a 74LS373 were fitted on 2026-10-21, and the design files name a 74LS175 and a 74LS166. The
  types of IC1, IC18, IC19, IC20 and IC26 cannot be read in the photo; this page gives them from the record.
- **The jumpers in the photo.** The record has a jumper on JP1 3-4 since 2026-10-22 and SV4 on 1-2. In the photo no
  jumper can be seen on JP1, and the SV4 jumper appears to sit on 2-3.
- **The output levels** in section 6 are calculated from R11, R12 and a 75 Ω input, not measured.
