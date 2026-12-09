# CompactFlash interface: how it works

The YACC1 keeps its disk on a **CompactFlash card**, the kind of memory card once used in cameras. The card holds the
Y1/OS operating system and its files, divided into 512-byte **sectors**, the blocks a disk is read and written in. The
**CompactFlash interface** connects that card to the machine. It is not a card of its own: it is five chips in one
corner of the **memory card v2.0**, the board that also holds the machine's RAM and ROM. The CompactFlash card itself
sits in a small adapter mounted above those chips.

**What uses it.** The **monitor** is the program in the ROM that runs when the machine is reset. Its `O` command boots
Y1/OS from the CompactFlash card: it reads sector 0, which says how many sectors the operating system takes, loads
those sectors (1 to 32 on the present disk) into memory from address $1000, and jumps there. The ROM also holds three
disk routines, which Y1/OS calls: `cfinit` prepares the card, `cfread` reads a sector and `cfwrite` writes one.
**Y1/OS** is the machine's disk operating system.

**When.** The interface was built on 2026-11-03, when Y1/OS first booted from it, and the whole memory card v2.0 has
been in the machine since 2026-11-09. The circuit was first drawn as a separate board, which was never made
(section 12).

This page explains the interface with pictures. It is written for a reader who knows some logic and electronics but
has never seen the YACC1. The memory card v2.0 has a page of its own,
[Memory card: how it works](memory-how-it-works.md). The full theory of operation, with every gate, pin and timing
figure, is on the [CompactFlash interface](cf.md) page.

Every picture on this page is a link: click it to open it full size.

[![The memory card v2.0 with the CompactFlash interface's parts tinted](images/cf-v2.0-render-tinted.png){ width="480" }](images/cf-v2.0-render-tinted.png "Open full size")

*The memory card v2.0, a computer rendering of its design files, shown upright as it stands in the machine, bus
connector at the bottom. Only the CompactFlash interface's parts are tinted, in the colours of the block diagram in
section 4. The five chips IC30-IC34; J2, the IDE header the adapter's cable plugs into; J3, the adapter's power; the
pull-up resistors RN9 and R10-R13; JP2; and the ACT LED with its resistor R14. IC31-IC34, RN9 and R10-R13 sit inside
the outline marked "CF ADAPTER ON 15 mm STANDOFFS", where the adapter is fixed at the holes H1 and H2. IC30 and J3 are
outside it, on the left, and J2 is just below it. The adapter is not drawn (section 8).*

## 1. Where the interface sits in the machine

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-IO-RD` low means "read a port". A name without the "-" is **active high**. A number starting with "$" is
hexadecimal. A **strobe** is a line that goes active for a short time to make something happen. Its **leading edge**
is where it starts and its **trailing edge** where it ends; for an active-low strobe the leading edge is the falling
edge and the trailing edge is the rising edge.

The YACC1 is a hand-built 8-bit computer made of 74-series logic. Its cards plug into a
[backplane](backplane-how-it-works.md) whose wiring joins the same pin of every connector: that wiring is the
**bus**. Each connector has 96 pins in three rows of 32, called A, B and C, so a pin is named by its row and number.
Do not confuse a pin name with a signal: pin A19 is pin 19 of row A, not address line 19.

[![The memory card, which holds the CompactFlash interface, among the YACC1's cards](images/cf-in-the-machine.svg)](images/cf-in-the-machine.svg "Open full size")

The bus is a set of shared wires. Every card sees every line, but only one card may drive the data lines at a time;
the others listen. There is no clock on the bus: the only clock is on the sequencer logic card, and the other cards act
when a control line changes. That is why this page says so much about the edges of strobes.

- **The sequencer** (two cards: the [sequencer logic](sequencer-logic-how-it-works.md) and the
  [sequencer memory](sequencer-memory-how-it-works.md)) is the CPU's control unit. For an I/O instruction it puts
  the **port number** on four lines, IO-ADDR0-3, and sends a read or write strobe, `-IO-RD` or `-IO-WR`.
- **The [ALU card](alu-how-it-works.md)** holds the **accumulator**, the CPU's working register: a byte read from
  the disk goes into it, and a byte written to the disk comes from it. **The [index registers](register-how-it-works.md)**
  hold the address in memory where the program stores each byte of a sector.
- **The memory card v2.0** ([its page](memory-how-it-works.md)) carries this interface beside its RAM and ROM. The
  interface and the memory share only the bus connector and the power supply.
- **The [I/O card](io-how-it-works.md)** answers to ports P0-P7 (it uses P0 and P1 of them) and holds the serial port
  for the terminal; this interface answers to **P8 and P9**. **The [video card](video-how-it-works.md)** is reached
  through memory addresses, not ports, and has nothing to do with the interface.

**Ports.** The YACC1 has sixteen I/O ports, P0 to PF (PF is port 15), separate from memory. A port is nothing more
than a number on the four IO-ADDR lines together with a read or write strobe. Three instructions use them:
`OUTI Pn,b` writes the byte b to port n, `OUTA Pn` writes the accumulator, and `INP Pn` reads port n into the
accumulator.

**What the interface uses.** IO-ADDR0-3, `-IO-RD`, `-IO-WR`, the reset line `-RESET` and the eight data lines
DATA0-7: fifteen lines, nothing else. It does not use the memory address lines ADDR0-15, and of the sixteen data lines
only the low eight.

**One read, across the cards.** `INP P9` reads one byte from the CompactFlash card. The sequencer puts 9 on
IO-ADDR0-3 and drives `-IO-RD` low. The interface recognises port 9 and the read strobe, and lets the CompactFlash
card's byte through onto DATA0-7. The sequencer then sends `-AC-LD` ("load the accumulator"), and the ALU card takes
the byte. Section 5 follows it step by step.

## 2. A CompactFlash card is an IDE disk

A CompactFlash card can behave exactly like an old IDE hard disk; the CompactFlash standard calls this "True IDE
mode". A card enters it when one of its pins is held low as it powers up, and CF-to-IDE adapters such as the one used
here are wired that way. In that mode the card shows the computer **eight registers**, numbered 0 to 7, which the IDE
(ATA) standard calls the **task file**:

- register 0 carries the data;
- register 1 reports errors when read and takes a feature number when written;
- registers 2 to 6 hold the number of sectors to move, the sector's number (its **LBA**, logical block address: the
  sectors are simply numbered from 0) and the drive;
- register 7 takes commands when written and reports status when read.

A program talks to the disk only through these eight registers.

Only the data register is 16 bits wide; the other seven are always 8 bits. So an 8-bit computer can send the command
that narrows the data register too: the ROM writes 1 into register 1 and then the command SET FEATURES ($EF) into
register 7, and from then on every transfer is one byte, which is exactly what one `INP` or `OUTA` moves.

Two more things an IDE disk has. An IDE cable can carry two drives, so each drive is set as **master** or **slave**;
the ROM talks to the master. And a drive has two **chip-select** inputs: one picks the eight registers above, the
other a second small block of registers this interface does not use (section 6).

So the interface needs very little: a way to choose which of the eight registers the next read or write goes to, a
buffer between the bus's data lines and the card's, and read and write strobes that reach the card only when the CPU
uses the interface's data port.

## 3. Two ports: choose a register, then use it

[![The P8 latch and the eight registers it chooses between](images/cf-ports.svg)](images/cf-ports.svg "Open full size")

- **P8** is write-only. The low three bits of the byte written are the **register number**, DA0-2 (the IDE's names
  for the three lines); bit 3 is the **reset bit**, SRST. The value stays in the latch until P8 is written again.
  Reading P8 does nothing: no gate combines P8 with a read strobe, so nothing drives the data lines.
- **P9** reads or writes the register P8 chose.

The advantage appears when a sector is read: the program chooses register 0 once and then reads P9 512 times, one
`INP` per byte. After each read of the data register the card steps to the next byte of the sector it is holding.

**The reset bit.** While bit 3 is 1, the CompactFlash card is held in reset. It lets a program reset the card without
resetting the machine, to recover a card that stops answering. The ROM never sets it: it only writes 0 to 7 to P8.

## 4. Inside the interface

**The chips.**

- A **decoder** (the 74LS138) has eight outputs. While it is enabled, it pulls low the one output whose number is on
  its three inputs.
- A **latch** (here the 74LS175, four flip-flops) takes the bits on its inputs when its clock input rises, and holds
  them. Each flip-flop has a normal output and an inverted one. Its clear input sets them all to 0.
- A **buffer** (the 74LS245) passes eight signals through when enabled, in the direction its DIR input sets, and
  disconnects from the lines on both sides when it is not enabled.
- A **pull-up** resistor holds a line high while nothing drives it.

**Gates for active-low signals.** The selects and strobes here are all active low. An OR gate gives 0 only when both
its inputs are 0, so for active-low signals it works as an AND: "P9 is addressed **and** `-IO-RD` is low" comes out
as a low `-IOR`. In the same way an AND gate gives 0 when either input is 0, which for active-low signals is an OR:
"a read **or** a write of P9" switches the buffer on.

**Two pairs of strobes.** The bus's strobes are `-IO-RD` and `-IO-WR`, for any port. The CompactFlash card's are
`-IOR` and `-IOW`, made from them by the interface, for port 9 only. The names are close; the difference matters.

[![The five chips of the CompactFlash interface](images/cf-block-diagram.svg)](images/cf-block-diagram.svg "Open full size")

In the picture the bus is on the left. Green is data, red is control, and blue is the register number, which the
latch holds and passes to the CompactFlash card. The coloured squares in the table are the boxes' colours.

<table>
<thead><tr><th>Colour</th><th>Part</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td>IC30 74LS138</td><td>The port decoder. It is enabled while IO-ADDR3 is high, that is for ports 8 to 15.
IO-ADDR0-2 then choose one of its eight outputs, and that output goes low: output Y0, <code>-P8SEL</code>, for P8;
output Y1, <code>-P9SEL</code>, for P9. Outputs Y2-Y7 (ports 10 to 15) are not connected. Ports P0-P7 have IO-ADDR3
low and belong to the I/O card.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td>IC31 74LS32</td><td>The strobe gates: three OR gates, each combining one port select with one strobe.
"P8 and write" gives the latch's clock; "P9 and read" gives the CompactFlash card's read strobe, <code>-IOR</code>;
"P9 and write" gives its write strobe, <code>-IOW</code>. Both go straight to J2. The fourth gate is unused.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td>IC32 74LS175</td><td>The register latch: four flip-flops that take DATA0-3 at the end of a write to P8. Three of
them give the register number, DA0-2; the fourth holds the reset bit, and its <b>inverted</b> output,
<code>-SRST</code>, goes to IC33. The bus <code>-RESET</code> clears all four.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td>IC33 74LS08</td><td>Three AND gates. The first makes the buffer's enable, <code>-CFOE</code>, low during any read
or write of P9 (from <code>-IOR</code> and <code>-IOW</code>). The second makes the CompactFlash card's reset,
<code>-CFRESET</code>, low while the bus's <code>-RESET</code> is low or the reset bit is set. The third repeats the
enable to drive the ACT LED, which lights while its line is low. The fourth gate is unused.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td>IC34 74LS245</td><td>The data buffer between the bus's DATA0-7 and the CompactFlash card's data lines, D0-7. It is
switched on only during a read or write of P9, and points towards the bus only during a read.</td></tr>
<tr><td rowspan="5"><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td>J2</td><td>The 40-pin IDE header; a ribbon cable joins it to the adapter.</td></tr>
<tr><td>RN9, R10-R13</td><td>10k pull-up resistors. RN9 holds the CompactFlash card's eight data lines high when nothing
drives them; R10-R13 hold four of the card's other lines high (IORDY, <code>-PDIAG</code> and <code>-DASP</code>,
signals the card may drive, and <code>-DMACK</code>, an input the interface never uses).</td></tr>
<tr><td>J3</td><td>The adapter's power: +5 V and ground, by a short cable.</td></tr>
<tr><td>JP2</td><td>A jumper that feeds +5 V to IDE pin 20, for adapters powered that way; left open here.</td></tr>
<tr><td>ACT LED, R14</td><td>The light that flickers on every access to P9, and its 1k resistor.</td></tr>
</tbody>
</table>

**The buffer's direction.** The buffer's DIR input is `-IOR` itself: while `-IOR` is low, the buffer points from the
CompactFlash card to the bus; the rest of the time it points from the bus to the card. So the interface drives the
bus's data lines only while the CPU reads P9.

**The reset path.** The CompactFlash card's reset, `-CFRESET` on IDE pin 1, comes from an AND gate fed by the bus's
`-RESET` and by the latch's inverted output for bit 3. A 1 in bit 3 makes that inverted output 0, so the gate's output
goes low and the card is reset. The bus's `-RESET` does both jobs at once: it resets the card directly, and it clears
the latch, so that afterwards the register number is 0 and the reset bit is off.

## 5. Following one read: INP P9

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. The list for one
instruction is its **record**, and all the records together are the **microcode**, stored on the sequencer memory
card. A step is two clock periods, 2 µs at the YACC1's 1 MHz clock. The step numbers on this page are those of the
microcode the machine runs; a newer version, not yet loaded, numbers some records differently.

[![The timing of INP P9](images/cf-read-timing.svg)](images/cf-read-timing.svg "Open full size")

`INP P9` (opcode $99) takes 9 steps. Earlier, an `OUTI P8,n` has put the register number in the latch, so the
CompactFlash card already knows which register is meant. In the table, "low" means the line is active in that step;
an empty cell means it is not.

<table>
<thead><tr><th>Step</th><th>IO-ADDR0-3</th><th><code>-IO-RD</code></th><th><code>-AC-LD</code></th><th>DATA0-7</th><th>What happens</th></tr></thead>
<tbody>
<tr><td>0-2</td><td>0</td><td></td><td></td><td>memory drives $99 (steps 0-1)</td><td>the fetch: memory gives the opcode; the program counter counts up</td></tr>
<tr><td>3-4</td><td>9</td><td></td><td></td><td>nobody drives them</td><td>IC30 recognises port 9 and pulls <code>-P9SEL</code> low. There is no strobe yet, so nothing else happens: two steps in which the decoder's output settles before any strobe</td></tr>
<tr><td>5</td><td>9</td><td>low</td><td></td><td>the CompactFlash card, through IC34</td><td>IC31 makes <code>-IOR</code>; IC33 switches the buffer on, pointing at the bus; the card's byte passes through it onto the bus</td></tr>
<tr><td>6</td><td>9</td><td>low</td><td>low</td><td>the CompactFlash card</td><td>the accumulator takes the byte at the start of the step, as <code>-AC-LD</code> falls</td></tr>
<tr><td>7-8</td><td>9</td><td>low</td><td></td><td>the CompactFlash card</td><td>the byte stays on the bus until the end of the instruction</td></tr>
<tr><td>end</td><td>0</td><td></td><td></td><td>nobody</td><td>the port number and <code>-IO-RD</code> end together; <code>-IOR</code> rises exactly once, and that edge makes the card step to its next byte</td></tr>
</tbody>
</table>

**Why "exactly once" matters.** On the data register, every rising edge of `-IOR` steps the CompactFlash card to the
next byte of the sector. A second, false edge (a glitch) would skip a byte. At the end of `INP` the port number and
`-IO-RD` change at the same moment, and `-IOR` is an OR of the two: it goes high when the first of them does and stays
high, so there is one edge.

**The accumulator takes the byte early.** Most things on this page take their data at the trailing edge of a strobe.
The accumulator takes it on the leading edge of `-AC-LD`, as it falls at the start of step 6. That is safe here,
because the byte has been on the bus for the whole of step 5, 2 µs, by then; it stays two more steps only because the
record ends there.

Between I/O instructions the port lines carry 0, so P8 and P9 are not selected. Even if they were, nothing would
happen: the interface acts only on a strobe.

**The writes.** A write works the same way in the other direction, but its strobe lasts one step, and the byte is
taken at the strobe's trailing edge:

<table>
<thead><tr><th>Instruction</th><th>Steps</th><th>Who drives DATA0-7</th><th><code>-IO-WR</code> low</th><th>The byte is taken</th></tr></thead>
<tbody>
<tr><td><code>OUTA P9</code></td><td>9</td><td>the ALU card, the accumulator's byte, steps 3-8</td><td>step 6</td><td>by the CompactFlash card, as <code>-IOW</code> rises at the end of step 6</td></tr>
<tr><td><code>OUTI P8,n</code></td><td>11</td><td>memory, the byte n, steps 3-8</td><td>step 7</td><td>by the latch IC32, DATA0-3, as its clock rises at the end of step 7</td></tr>
</tbody>
</table>

In both, the byte is on the bus before the strobe starts and stays after it ends.

**Plenty of time.** The CompactFlash card's strobes and set-up times in its slowest mode are measured in tens to
hundreds of nanoseconds. Every step here is 2000 ns long, and a read strobe lasts four steps.

## 6. Why the chip selects are tied

An IDE drive has two chip-select inputs, `-CS0` and `-CS1`. Here they are wired permanently: `-CS0` to ground, so the
eight registers are always selected, and `-CS1` to +5 V, so the second block is never used. The CompactFlash card
therefore treats every strobe it receives as meant for it. That is safe, because the strobes themselves reach the card
only for port 9.

It is also the simplest way to meet one of the card's rules. At the end of a read, the card needs its chip select to
stay active until a little after `-IOR` has ended, and that rising edge of `-IOR` is the one that steps it to the next
byte. A chip select made from the decoder's `-P9SEL` would end within a few nanoseconds of `-IOR`, sooner or later
depending on the two chips' delays. Tied to ground, the chip select never ends, and the question does not arise.

## 7. Following the ROM: reading one sector

[![The five stages of reading a sector](images/cf-sector-read.svg)](images/cf-sector-read.svg "Open full size")

The ROM's `cfread` routine reads a sector in five stages. Each "write x into register n" is two instructions: `OUTI
P8,n` to choose the register, then a write to P9.

1. **Wait** until the card is not busy: choose register 7 and read the status until bit 7, BSY, is 0. The wait has a
   limit: after 65,536 tries the routine gives up, so a missing card cannot hang the machine.
2. **The address**: write the sector number, a 24-bit LBA, into registers 3, 4 and 5, then $E0 into register 6 (LBA
   mode, master drive) and 1 into register 2 (one sector).
3. **The command**: write $20, READ SECTORS, into register 7. The card reads the sector into its own memory.
4. **Wait for the data**: read the status until bit 3, DRQ ("data request"), is 1. This wait has the same limit.
5. **The data**: choose register 0 and read P9 512 times. After each read, store the byte at the address held in an
   index register, and add one to that register.

**How long a wait can take.** One try of the wait loop is seven instructions (`OUTI`, `INP`, `ANDI`, `BRZ`, `DECR`,
`MVRLA`, `BRNZ`), 81 steps of 2 µs, about 160 µs. 65,536 tries take about 10 seconds. With no card fitted, `O` waits twice in
`cfinit` before it prints `CF ERROR`, so about 20 seconds. These figures are worked out from the step counts; the
wait has not been timed on the machine.

**Writing and the error bit.** `cfwrite` writes a sector in the same way, with the command WRITE SECTORS ($30) and,
in place of the reads, 512 times: fetch a byte from memory and write it with `OUTA P9`. It then waits until the card is
no longer busy. `cfinit` and `cfwrite` end by reading bit 0 of the status, ERR, and report an error if it is set;
`cfread` reports an error if DRQ never comes.

## 8. How the adapter is mounted

[![How the CF-to-IDE adapter is mounted](images/cf-mounting.svg)](images/cf-mounting.svg "Open full size")

The CompactFlash card does not plug into the memory card directly. It sits in a small **CF-to-IDE adapter** (an
HX-2118P, 60 x 44 mm), which brings the contacts of its CompactFlash socket out to a 40-pin IDE header. The adapter is
fixed parallel to the memory card on **two 15 mm M3 standoffs**, above the interface's chips, with its slot at the top
edge of the memory card, so the CompactFlash card can be changed while the machine is assembled. A short 40-wire ribbon
cable, wired one to one (pin 1 to pin 1), joins the adapter to the memory card's IDE header, **J2**. A short cable from
**J3** brings +5 V to the power pads on the adapter. The adapter, its plug and the ribbon stand 35 to 44 mm out from
the memory card, so the next backplane slot on that side stays empty.

## 9. The bus signals the interface uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>In the interface</th></tr></thead>
<tbody>
<tr><td style="border-left:5px solid #15803d"><b>Data, both ways</b></td>
<td><code>DATA0-7</code></td><td>A19-A26</td><td>the buffer IC34; DATA0-3 also into the latch IC32</td></tr>
<tr><td rowspan="3" style="border-left:5px solid #dc2626"><b>Control, in</b></td>
<td><code>IO-ADDR0-3</code></td><td>C7-C10</td><td>the port decoder IC30</td></tr>
<tr><td><code>-IO-RD</code>, <code>-IO-WR</code></td><td>B25, B26</td><td>the strobe gates IC31</td></tr>
<tr><td><code>-RESET</code></td><td>C30</td><td>clears the latch IC32 and resets the CompactFlash card through IC33</td></tr>
</tbody>
</table>

The pin names are connector pins: A19 is row A, pin 19, not address line 19. The power pins (+5 V and ground, rows A
to C at pins 1, 2, 31 and 32) are left out. The memory address lines, the memory strobes and DATA8-15 are not used: the
interface is reached only through ports, never through memory addresses. The pin numbers are from
[The bus](../system/BUS.md).

## 10. Things to know

- **With no CompactFlash card fitted, every register reads $FF.** Nothing drives the data lines on the card's side of
  the buffer, and RN9 pulls them high. $FF has the BSY bit set, so the ROM's limited wait gives up and `O` prints
  `CF ERROR` and stops.
- **The adapter must be set to master.** The ROM addresses the master drive ($E0 in register 6). Set to slave, every
  register reads $FF, as if no card were fitted.
- **The I/O card must be set to the low half of the ports.** Jumpers on that card choose P0-P7 or P8-PF. Set to the
  high half, it would answer on P8 and P9 as well, and two cards would drive the bus on a read.
- **JP2 stays open.** Closed, it puts +5 V on IDE pin 20, for adapters that take their power from that pin. The
  HX-2118P has no pin 20 and takes its power from J3.
- **The ACT LED** flickers during every access to P9: a sector transfer is seen as a short flash. If it stays dark
  during `O`, no strobes reach the CompactFlash card.

## 11. Preparing a CompactFlash card

The CompactFlash card holds a disk image built on a desktop computer (here a Mac).
[Preparing a CompactFlash card](../procedures/CF-CARD.md) gives the commands.

1. Build the Y1/OS disk image on the Mac.
2. Write the image to the CompactFlash card. There are two ways.
   - **In the machine.** Set the adapter's jumper to master and put the CompactFlash card in its slot. Take out the
     CPU's cards and plug in the [bus tester](bus-tester-how-it-works.md), a card that lets the Mac drive the bus,
     and write the sectors through the interface itself. This is how the card in the machine was written; it takes
     hours.
   - **In a USB reader on the Mac.** Faster, but not yet tried: the program for it has been tested only on a file
     that takes the place of a card, and has not yet written a real one. Then set the adapter's jumper to master and
     put the CompactFlash card in its slot.
3. Reset the YACC1 and type `O` at the monitor. Y1/OS starts and prints its prompt.

## 12. The v1.0 board

[![The CF card v1.0, top](images/cf-v1.0-render-top.png){ width="360" }](images/cf-v1.0-render-top.png "Open full size")

*A computer rendering of the CF card v1.0. The design was finished and checked, but the board was never made.*

Before the interface went onto the memory card, it was drawn as a board of its own, named **CF card v1.0** in the
design files: a circuit board, not a CompactFlash card. It had the same five chips, numbered U1 to U5 there, an IDE
header J1, a four-pin power header of the kind used for floppy drives, and three LEDs: PWR, ACT, and DASP, a light
driven by the CompactFlash card itself while it is busy. Its four 10k resistors R1-R4 are the pull-ups R10-R13 of the
memory card. The circuit went onto the memory card v2.0 instead, still on P8 and P9, so the ROM's routines, written
for the v1.0 design, did not change. The memory card keeps the ACT LED; it has a PWR LED of its own, and no DASP LED.

The full CompactFlash page still uses the v1.0 board's part numbers:

<table>
<thead><tr><th>Memory card v2.0</th><th>IC30</th><th>IC31</th><th>IC32</th><th>IC33</th><th>IC34</th><th>J2</th><th>RN9</th><th>J3</th><th>JP2</th><th>ACT LED</th></tr></thead>
<tbody>
<tr><td>CF card v1.0</td><td>U1</td><td>U2</td><td>U3</td><td>U4</td><td>U5</td><td>J1</td><td>RN1</td><td>J2</td><td>JP1</td><td>LED2</td></tr>
</tbody>
</table>

Note that J2 is the IDE header on the memory card but the power header on the v1.0 board.

## 13. What is not yet confirmed

- **The chips fitted.** No photo of the built memory card v2.0 is in the tree, so the chip types on this page are
  taken from the design files, not read off the board.
- **The CompactFlash card's timing.** Section 5 relies on the standard figures for the slowest mode; the data sheet
  of the card in use is not in the tree.
- **The end of a read.** For about one gate delay, roughly 10 ns, after `-IOR` rises, the buffer has already turned
  to face the CompactFlash card but has not yet switched off (its enable comes one AND gate later), and the card may
  still be driving its data lines. The CPU took its byte three steps earlier, so no data can be lost; nobody has yet
  checked with an oscilloscope whether this brief overlap can be seen on the card's data lines. The
  [full page](cf.md) (section 4) explains it.
- **The time a missing card takes to report.** Section 7's 10 and 20 seconds are worked out, not timed.
