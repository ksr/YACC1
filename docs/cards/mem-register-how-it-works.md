# Mem Register card: how it works

The Mem Register card is sixteen bytes of RAM made without a memory chip: each byte is a 74LS374, a chip of eight
flip-flops. It answers at addresses $0010-$001F, just above the sixteen bytes of program on the
[Mem Switch card](mem-switch-how-it-works.md), and gives the CPU somewhere to keep variables and a stack.

The two cards were built as a pair so that the CPU could be tested before the memory card was working. This page
describes the **Mem Register card V1.0** (2021); there is no other version. The card is used only while the CPU is
being tested, and is removed once the memory card is fitted.

The design calls for 74LS374 latches and 74LS138 decoders, and this page names those. The built card mostly carries
74HC parts instead (section 7).

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full technical description, with the design review notes and the card's history, is on the
[Mem Register card reference page](mem-register.md).

Every picture on this page is a link: click it to open it full size.

[![The Mem Register card V1.0, photographed](images/mem-register-v1.0-photo.jpg){ width="400" }](images/mem-register-v1.0-photo.jpg "Open full size")
[![The Mem Register card V1.0, a KiCad render with its areas tinted](images/mem-register-v1.0-render-tinted.png){ width="400" }](images/mem-register-v1.0-render-tinted.png "Open full size")

*The photo of the card as built, and the same board drawn in KiCad. The sixteen latches sit in four rows. Above each
latch are a green LED (read) and a red LED (written), and between them the byte's number in binary. Byte 0 is at
the bottom left and byte 15 at the top right. The KiCad drawing tints the card's five areas: the address match
(teal), the read select (violet), the write select (pink), the sixteen bytes (orange) and the LEDs (yellow). Both
pictures show the card as it stands in the backplane, with its bus connector at the bottom.*

**Conventions on this page.**

- A name that starts with a minus sign is **active low**: the line does its job when it is at 0 V. `-MEM-WR` low
  means "memory, take the byte on the data lines". A name without the minus sign is **active high**.
- `$0013` is a hexadecimal number. The four-digit numbers printed beside each byte on the board, such as `0011`, are
  the byte's number in binary.
- **Byte 3** is the byte at $0013: the card's bytes are numbered 0 to 15, from $0010.
- A **page** is 256 bytes ($0000-$00FF is page 0); a **block** here is 16 bytes ($0010-$001F is one block).
- A **three-state** output can drive its line high, drive it low, or be switched off (the third state): then it is
  as if the chip were disconnected from the line.
- A **rising edge** is the moment a line goes from low to high.
- **Latch** is this page's word for a 74LS374, as in the card's notes. Strictly a '374 is an edge-triggered register:
  it stores on a rising edge, not for as long as a line is held.
- **Bring-up** is getting a new CPU to work for the first time, one card at a time.
- The machine carries out each instruction as a short series of **steps**, set by its **microcode**: a table of
  control bits in the sequencer memory card. One step is two periods of the CPU clock.
- The decoder output signals are named from 0 (`-RD0` to `-RD15`, `-WR0` to `-WR15`), but the LED labels on the board
  start at 1: byte 0's LEDs are labelled RD1 and WR1, byte 3's RD4 and WR4, byte 15's RD16 and WR16.

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic. Its CPU is spread over several cards that plug into
one bus on the [backplane](backplane-how-it-works.md). Each card has a 96-pin connector, and every card sees every
bus line.

- the [sequencer logic](sequencer-logic-how-it-works.md) and [sequencer memory](sequencer-memory-how-it-works.md)
  cards are the control unit: they run each instruction as a series of steps;
- the [ALU](alu-how-it-works.md) does the arithmetic and holds the accumulator, the 8-bit register most instructions
  work on;
- the [index register](register-how-it-works.md) cards hold the 16-bit registers R0-R7: R0 is the program counter
  and R1 the stack pointer. Card 0 holds R0-R3 and card 1 holds R4-R7;
- the [I/O card](io-how-it-works.md) connects the serial console and has a row of LEDs;
- in the running machine the [memory card](memory-how-it-works.md) holds all the RAM and the ROM.

**Who drives what.** The control lines come from the sequencer. The address lines, ADDR0-15, come from whichever
register the sequencer has picked. The data lines are shared both ways, one driver at a time. There are sixteen of
them because the registers are 16 bits wide, but memory uses only the low eight, **DATA0-7**: the accumulator drives
them for a write, and the memory (here, this card) for a read. Four control lines matter to this card:

| Line | Low means |
|---|---|
| `-VMA` | the address on ADDR0-15 is a valid memory address |
| `-BUS-EN` | the bus is enabled. The sequencer holds it high until its microcode is loaded and checked, so that no card acts on the bus before then |
| `-MEM-RD` | the CPU is reading memory |
| `-MEM-WR` | the CPU is writing memory |

**During bring-up the memory card is taken out.** The [Mem Switch card](mem-switch-how-it-works.md) then holds the program at $0000-$000F, where
the CPU starts after a reset, and this card holds the data at $0010-$001F. Only index register card 0 was fitted for
bring-up, so R0-R3 are the registers a bring-up program has. The clock comes from a bench function generator, run
slowly enough to watch the LEDs.

[![The YACC1 during CPU bring-up, with the two bring-up cards](images/mem-register-in-the-machine.svg)](images/mem-register-in-the-machine.svg "Open full size")

**Never fit this card together with the memory card.** Both versions of the memory card (v1.3 and v2.0) have RAM
starting at $0000 that cannot be switched off, and for the first instructions after a reset their ROM answers there
too. With both cards in, two chips would drive the data lines at once. Take the memory card out first.

Sixteen bytes are enough for a few variables and a short stack. A push stores the byte at the address in the stack
pointer and then counts the stack pointer down. So if a program sets the stack pointer to $001F, its first push
lands in byte 15 ($001F), the next in byte 14, and so on down. A subroutine call saves a 16-bit return address: two
bytes.

## 2. The board at a glance

| Area | Parts | What it does |
|---|---|---|
| The address match (teal) | V1 4078, IC4 74LS85, SW1, RN1 (SW1's pull-down resistors), the BRD-SEL test pin | decides whether the address on the bus is one of this card's sixteen addresses |
| The read select (violet) | IC1 74ALS27, IC2 and IC3 74LS138 | during a read, turns on the outputs of exactly one byte |
| The write select (pink) | IC7 74ALS27, IC5 and IC6 74LS138 | during a write, sends the store pulse to exactly one byte |
| The sixteen bytes (orange) | IC8-IC23 74LS374 | each holds one byte |
| The LEDs (yellow) | RD1-RD16 (green), WR1-WR16 (red), RN2-RN5 (their resistors); the power LED PWR with its resistor R1 | each byte's LEDs light while it is read or written; PWR lights while the card has power |

V1 is the board's reference for the 4078, a 4000-series CMOS chip: the 8-input NOR gate the match needs.

## 3. Inside the card

[![Block diagram of the Mem Register card V1.0](images/mem-register-block-diagram.svg)](images/mem-register-block-diagram.svg "Open full size")

**The address match.** V1, a 4078 8-input NOR gate, is high only when ADDR8-ADDR15 are all 0: page 0,
$0000-$00FF. IC4, a 74LS85 comparator, checks whether ADDR4-ADDR7 equal the four switches of SW1. A 74LS85 has a
"cascade" input, meant for chaining comparators: its "equal" output is high only when its own four bits are equal
*and* the cascade input is high. V1's output goes to that input, so IC4's "equal" output, the **match**, is high only
when the address is in page 0 and in this card's block. The match is also brought out to a test pin, BRD-SEL, for
checking with a probe.

**SW1** sets the block. Switch 1 is ADDR4, switch 2 ADDR5, switch 3 ADDR6 and switch 4 ADDR7. A switch that is ON
connects its comparator input to +5 V: a 1. A switch that is off leaves it pulled to 0 V by RN1: a 0. For $0010 the
setting is 0001 (ADDR7 to ADDR4): switch 1 ON, switches 2-4 off.

**Two select circuits: one for reads, one for writes.**

- For a read, one gate of IC1, a 74ALS27 3-input NOR, goes high when `-VMA`, `-BUS-EN` and `-MEM-RD` are all low. A
  second gate of IC1, with its three inputs tied together, inverts that, giving a signal that is low when a read of
  some memory is under way. (The 74ALS27 has only NOR gates, so an inverted NOR stands in for an OR.) IC2 and IC3,
  74LS138 3-to-8 decoders, then pull one of the sixteen read lines `-RD0` to `-RD15` low. ADDR0-ADDR2 pick one of the
  eight outputs, and ADDR3 picks the decoder: IC2 for bytes 0-7, IC3 for bytes 8-15.
- For a write, IC7, IC5 and IC6 do the same with `-MEM-WR` in place of `-MEM-RD`, and pull one of the sixteen write
  lines `-WR0` to `-WR15` low.

A 74LS138 works only while all three of its enable inputs are on: G1 high, `-G2A` low and `-G2B` low. On this card:

| Decoder | G1 (high) | `-G2A` (low) | `-G2B` (low) | Bytes |
|---|---|---|---|---|
| IC2 (read) | the match | the read signal from IC1 | ADDR3 | 0-7 |
| IC3 (read) | the match | the read signal from IC1 | ADDR3 inverted, by IC1's third gate | 8-15 |
| IC5 (write) | the match | the write signal from IC7 | ADDR3 | 0-7 |
| IC6 (write) | the match | the write signal from IC7 | ADDR3 inverted, by IC7's third gate | 8-15 |

So the card ignores every address but its own sixteen, and acts only while the CPU is reading or writing memory.

**The bytes.** Each byte is a 74LS374: eight D flip-flops with one clock input, CLK, and three-state outputs that are
on only while `-OC` (output control) is low. Byte n's `-OC` pin is driven by `-RDn` and its CLK pin by `-WRn`. The
LEDs are wired from +5 V, through a resistor, to the same two lines: the green LED lights while `-RDn` is low, the
red one while `-WRn` is low.

## 4. One byte: inputs and outputs on the same lines

[![One byte: a latch whose inputs and outputs share the data lines](images/mem-register-one-byte.svg)](images/mem-register-one-byte.svg "Open full size")

A 74LS374 has separate inputs (D0-D7) and outputs (Q0-Q7). On this card both are wired to the same data lines,
DATA0-DATA7. That works because the two never act at the same time:

- **The inputs only listen.** They never drive the lines. They matter only at a rising edge on CLK: each flip-flop
  then stores the level on its D input and keeps it.
- **The outputs are off unless the byte is read.** While `-OC` is high, Q0-Q7 are switched off (the third state).
  Only when `-RDn` goes low do they drive DATA0-DATA7 with the stored byte.

So a **write** is a rising edge on CLK while the CPU drives the data lines, and a **read** is `-OC` low while no other
card drives them. During a read the byte on the lines also reaches the latch's own inputs, but CLK stays high, so the
stored byte does not change.

## 5. Following a write and a read

**A write: `STAVR R3`** stores the accumulator at the address held in register R3. With R3 = $0013 and the
accumulator = $42, it writes $42 into byte 3. The steps are those of the microcode image built by
`make keephold` (the image the machine's sequencer loads); steps 0-2 fetch the instruction.

[![A write: STAVR R3, with R3 = $0013 and the accumulator = $42](images/mem-register-write-timing.svg)](images/mem-register-write-timing.svg "Open full size")

| Step | What the CPU does | What the card does |
|---|---|---|
| 3 | the program counter is on the address lines | nothing: the address is not one of its sixteen addresses |
| 4 | R3 puts $0013 on the address lines; the accumulator drives $42 onto the data lines | the match goes high (page 0, block 0001) |
| 5 | the sequencer pulls `-MEM-WR` low | a moment later (through two gates of IC7, then IC5) `-WR3` goes low, and byte 3's red LED (labelled WR4) lights |
| 6 | `-MEM-WR` goes high again; the accumulator still drives $42 | `-WR3` goes high: IC11, the latch of byte 3, stores $42 |
| 7-8 | the accumulator stopped driving the data lines at the end of step 6; the instruction ends | byte 3 holds $42 |

**The latch stores the byte at the end of the write pulse, not the start.** A 74LS374 stores on the rising edge of
CLK, and `-WR3` rises when `-MEM-WR` goes back high. That is why the accumulator keeps driving the data lines for one
step after `-MEM-WR` goes high again (step 6): the byte is still steady when the latch stores it.

**A read: `LDAVR R3`** loads the accumulator from the address held in R3. With R3 = $0013 and byte 3 holding $42:

[![A read: LDAVR R3, with R3 = $0013 and byte 3 holding $42](images/mem-register-read-timing.svg)](images/mem-register-read-timing.svg "Open full size")

| Step | What the CPU does | What the card does |
|---|---|---|
| 2 | the program counter is on the address lines and counts up; in a count step index register card 0 drives $FF onto the data lines | nothing |
| 3 | R3 puts $0013 on the address lines; the sequencer pulls `-MEM-RD` low | the match goes high; a moment later (two gates of IC1, then IC2) `-RD3` goes low, IC11's outputs turn on and drive $42 onto DATA0-7, and byte 3's green LED (labelled RD4) lights |
| 4 | | byte 3 keeps driving $42 |
| 5 | the sequencer pulls `-AC-LD` low: the accumulator takes $42 | byte 3 keeps driving $42 |
| 6-7 | `-MEM-RD` stays low; the instruction ends | `-RD3` goes high when `-MEM-RD` does, and the outputs switch off; byte 3 still holds $42 |

## 6. Things to know

- **The bytes start random.** The card has no reset input: at power-up each latch holds whatever its flip-flops
  settled to. A program must write a byte before it reads it.
- **Only DATA0-7.** The card stores and drives the low eight data lines only. The upper eight, DATA8-15, carry the
  high half of a 16-bit register when one is read onto the bus; memory never uses them.
- **SW1 chooses the card's address:** any 16-byte block in page 0. Keep it at 0001 ($0010). The bring-up programs and
  their stack pointer value expect the RAM at $0010-$001F, and at 0000 the card would answer at the same addresses
  as the Mem Switch card.
- **The LEDs show the traffic.** With a slow clock, the green and red LEDs show each byte as the program reads and
  writes it. A stack shows as red LEDs lighting from byte 15 ($001F, top right on the board) towards the
  lower-numbered bytes: along the top row to the left, then down a row, because the stack grows down in memory.

## 7. What is not yet confirmed

- **The chips fitted.** The design files name 74LS374 latches and 74LS138 decoders. The photo shows two SN74LS374N
  chips (bytes 0 and 1) and fourteen SN74HC374N chips, and the decoders whose marking can be read are SN74HC138N.
  Whether the HC parts were chosen on purpose, and whether the mix matters, is not known: a question for Ken.
- **SW1's setting.** The card's notes give 0001 ($0010); the photo does not show the switches clearly enough to
  confirm it. Is SW1 still set to switch 1 ON, switches 2-4 off?
