# Mem Switch card: how it works

The Mem Switch card is sixteen bytes of memory that the CPU can read but never write: each byte is a row of eight
DIP switches, set by hand. It answers at addresses $0000-$000F, where the CPU starts after a reset, so the bytes set on
it are the first program the CPU runs.

It was built, together with the [Mem Register card](mem-register-how-it-works.md), to get the CPU working before the
memory card did, and it is still how the CPU is tested when the memory card is removed. This page describes the
**Mem Switch card V1.1** (2021). The card is not fitted in the finished machine; it is used only for testing.

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full technical description, with the design review notes and the card's history, is on the
[Mem Switch card reference page](mem-switch.md).

Every picture on this page is a link: click it to open it full size.

[![The Mem Switch card V1.1, photographed](images/mem-switch-v1.1-photo.jpg){ width="400" }](images/mem-switch-v1.1-photo.jpg "Open full size")
[![The Mem Switch card V1.1, a KiCad render with its areas tinted](images/mem-switch-v1.1-render-tinted.png){ width="400" }](images/mem-switch-v1.1-render-tinted.png "Open full size")

*The photo of the card as built, and the same board drawn in KiCad. The sixteen 8-way red DIP switch blocks sit in
four rows, each with its buffer chip above it and a green LED below; byte 0 is at the bottom left, byte 15 at the top
right. The bottom row of chips and the upright chip at the far left are the address and select logic, and the small
4-way switch at the bottom right is SW1, which sets the card's address. The KiCad drawing tints the four areas: the
address match (teal), the byte select (violet), the sixteen bytes (orange) and the LEDs (yellow). In the drawing each
block is named `UNK0000` to `UNK1111`, the name the KiCad conversion gave it; the board prints only the binary number.
Both pictures show the card as it stands in the backplane, with its bus connector at the bottom.*

**Conventions on this page.**

- A name that starts with a minus sign is **active low**: the line does its job when it is at 0 V. `-MEM-RD` low
  means "memory, put your byte on the data lines". A name without the minus sign is **active high**.
- `$0005` is a hexadecimal number. The label `0101` printed on the board is the number 5 in binary.
- **Byte 5** is the byte at $0005: the card's bytes are numbered 0 to 15, by their address.
- A **page** is 256 bytes that share the top eight address bits: page 0 is $0000-$00FF. A **block** here is 16 bytes.
- A DIP switch block is a row of small slide switches in a chip-sized package. **ON** is the position marked ON on
  the block: the switch is closed.
- An **enable** is an input that lets a chip work; a **decoder** turns a binary number into one active output line.
- A **three-state** output can drive its line high, drive it low, or be switched off: then it is as if the chip were
  disconnected from the line.
- **Bring-up** is getting a new CPU to work for the first time, one card at a time.
- The card's sixteen **select lines** are written `-SEL0` to `-SEL15` on this page. The board's schematic calls them
  SW0-SW15; this page keeps "SW1" for the address switch only.

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic. Its CPU is spread over several cards that plug into
one bus on the [backplane](backplane-how-it-works.md); every card sees every bus line.

- the [sequencer logic](sequencer-logic-how-it-works.md) and [sequencer memory](sequencer-memory-how-it-works.md)
  cards are the control unit. The sequencer memory holds the microcode: the table of steps for each instruction;
- the [ALU](alu-how-it-works.md) does the arithmetic and holds the accumulator, the 8-bit register most instructions
  work on;
- the [index register](register-how-it-works.md) cards hold the 16-bit registers R0-R7: R0 is the program counter
  and R1 the stack pointer. Card 0 holds R0-R3 and card 1 R4-R7; only card 0 was fitted for bring-up.

Beside the CPU, the [I/O card](io-how-it-works.md) connects the serial console and has a row of LEDs, and in the
normal machine the [memory card](memory-how-it-works.md) holds all the RAM and the ROM.

**The bus and who drives it.** There are sixteen address lines, ADDR0-15, driven by whichever register the sequencer
picks; during an instruction fetch that is R0. There are sixteen data lines, because a register read puts all 16 bits
on them, but memory uses only the low eight, **DATA0-7**. The control lines come from the sequencer. Four matter here:

| Line | Low means | How it behaves |
|---|---|---|
| `-VMA` | the address on ADDR0-15 is a valid memory address | the microcode holds it low in every step |
| `-BUS-EN` | the bus is enabled | held high until the sequencer's microcode is loaded and checked, then low while the machine runs |
| `-MEM-RD` | the CPU is reading memory | low only in the steps that read memory |
| `-MEM-WR` | the CPU is writing memory | this card ignores it |

A CPU cannot be tested without something to fetch instructions from, and a memory card cannot easily be tested
without a CPU. The Mem Switch card breaks that circle. To test the CPU, take the memory card out and fit the Mem
Switch card and the [Mem Register card](mem-register-how-it-works.md) instead (never the memory card with them: section 7):

[![The YACC1 during CPU bring-up, with the two bring-up cards](images/mem-switch-in-the-machine.svg)](images/mem-switch-in-the-machine.svg "Open full size")

At reset every index register is cleared to 0, so R0, the program counter, points at $0000 and the CPU fetches its
first instruction from the Mem Switch card. The card responds only to reads; a program that needs a variable or a
stack uses the sixteen bytes of RAM on the Mem Register card at $0010-$001F. The machine's clock is normally 1 MHz;
for bring-up a bench function generator takes the place of the clock oscillator and runs it slowly, so the LEDs can
be watched.

## 2. The board at a glance

| Area | Parts | What it does |
|---|---|---|
| The address match (teal) | V1 4078, IC4 74LS85, SW1 with RN1 (its pull-down resistors), the BRD-SEL test pin | decides whether the address on the bus is one of this card's sixteen addresses |
| The byte select (violet) | IC1 74ALS27, IC2 and IC3 74LS138 | during a read, turns on exactly one of the sixteen bytes |
| The sixteen bytes (orange) | IC5-IC20 74LS244, sixteen 8-way DIP switch blocks marked 0000 to 1111, RN2-RN17 (their pull-up resistors) | each byte is eight switches and a buffer that puts their settings on the data lines |
| The LEDs (yellow) | RD0-RD15 with R1-R16 (their resistors); the power LED PWR with R17 | one LED per byte, lit while that byte is read; PWR lights while the card has power |

V1 is the board's reference for the 4078, the 8-input NOR gate; the board file names the part 744078N.

The card has no clock, no memory chip and no write path: nothing on it stores or counts. It responds within a few
gate delays, well within the time the CPU allows for a read.

## 3. Inside the card

[![Block diagram of the Mem Switch card V1.1](images/mem-switch-block-diagram.svg)](images/mem-switch-block-diagram.svg "Open full size")

A byte is put on the bus only when the address is in this card's 16-byte block (the page check and the block check)
and the CPU is reading memory; the low four address bits then choose which byte.

**The page: ADDR8-15 must all be 0.** V1 is a 4078, an 8-input NOR gate: its output is high only when all eight of
its inputs are low. Its inputs are the address lines ADDR8-ADDR15, so a high output means "the address is in page
0", that is, between $0000 and $00FF.

**The block: ADDR4-7 must equal SW1.** IC4 is a 74LS85, a 4-bit comparator: it compares two 4-bit numbers, A and B,
and has an output for "A equals B". A is ADDR4-ADDR7. B comes from the four switches of SW1: resistor network RN1
holds each bit at 0, and turning a switch ON makes that bit 1, **the opposite of the byte switches**. With all four
switches OFF, B is 0000, and the card's block is $0000-$000F.

A 74LS85 also has three "cascade" inputs, meant for chaining comparators into a longer one: they take the result
from the comparator of the bits *below*. Here the "A equals B" cascade input takes V1's output, and the other two are
held at 0 V. So IC4's "equal" output goes high only when ADDR4-7 equal SW1 *and* V1's output is high: the comparator
does the job of an AND gate too. Its output, called the **match**, is high only when the address is one of this
card's sixteen. The match is also wired to a test pin, BRD-SEL, for a meter or a scope probe.

**The read: `-VMA`, `-BUS-EN` and `-MEM-RD` must all be low.** IC1 is a 74ALS27, three 3-input NOR gates. Its first
gate takes the three control lines, and its output goes high only when all three are low. A second gate of IC1, with
its three inputs tied together, works as an inverter and turns that into an active-low enable for the two decoders.

**The byte: ADDR0-3 pick one of sixteen.** IC2 and IC3 are 74LS138s, 3-to-8 decoders: when enabled, a 138 pulls
exactly one of its eight outputs low, the one whose number is on its three inputs A, B and C (C = ADDR2 is the most
significant, A = ADDR0 the least). Both take ADDR0-ADDR2 on those inputs. Each 138 has three enable inputs, one
active high and two active low, and all three must be active:

| Decoder | G1 (high) | `-G2A` (low) | `-G2B` (low) | Bytes |
|---|---|---|---|---|
| IC2 | the match | the read enable from IC1 | ADDR3 | 0-7 |
| IC3 | the match | the read enable from IC1 | ADDR3 inverted, by IC1's third gate | 8-15 |

Their sixteen outputs are the select lines `-SEL0` to `-SEL15`.

**The bytes.** Each select line turns on one 74LS244, an 8-bit buffer: while its enable is low, it copies its eight
inputs onto its eight outputs; while the enable is high, its outputs are off (three-state). All sixteen buffers'
outputs share DATA0-DATA7, so only one may be on at a time, and the decoders make sure of that. Byte n's buffer takes
its inputs from the switch block labelled with n in binary (byte 5: the block marked 0101). The select line also
pulls down the cathode of that byte's LED, RDn, so the LED lights while the byte is read.

**Only DATA0-7.** The card drives the low eight data lines only. That is all the CPU needs from memory: every byte it
fetches or reads comes in on DATA0-DATA7. The card leaves DATA8-15 alone.

## 4. One bit: a switch and a pull-up

[![One bit of a Mem Switch byte](images/mem-switch-one-bit.svg)](images/mem-switch-one-bit.svg "Open full size")

Each buffer input has a pull-up resistor to +5 V (the networks RN2-RN17, one per byte), and a switch from the input
to 0 V. With the switch OFF (open), nothing pulls the input down, the pull-up holds it high, and the bit reads 1.
With the switch ON (closed), the input is tied to 0 V and the bit reads 0. **ON is 0, OFF is 1**, so every byte is
set with its bits inverted. This holds if IC5-IC20 are 74LS244s, as drawn; section 8 has the open question, and the
test in section 6 settles it.

## 5. Following one read: the byte at $0005

[![Following one address: $0005](images/mem-switch-address-walk.svg)](images/mem-switch-address-walk.svg "Open full size")

| The address bits | The chip that checks them | The result for $0005 |
|---|---|---|
| ADDR8-15 = 0000 0000 | V1 | high: page 0 |
| ADDR4-7 = 0000 | IC4, against SW1 (all OFF: 0000) | equal: the match is high |
| ADDR3 = 0 | IC2's `-G2B` (IC3 gets ADDR3 inverted) | IC2 answers, IC3 stays off |
| ADDR0-2 = 101 (C = 1, B = 0, A = 1) | IC2's inputs | output 5 goes low: `-SEL5` |

With `-VMA`, `-BUS-EN` and `-MEM-RD` all low, `-SEL5` turns on IC10, the 74LS244 of byte 5. The settings of the eight
switches in the block marked 0101 appear on DATA0-DATA7, and RD5 lights. The other fifteen select lines stay high, so
their buffers stay off the bus. In the example program of section 6, byte 5 holds `B0`, the instruction `ADDI 1`.

The order in time:

[![One read, in the order things happen](images/mem-switch-read-timing.svg)](images/mem-switch-read-timing.svg "Open full size")

1. The CPU puts the address on the bus. V1 and IC4 settle, and the match goes high: nothing is driven yet.
2. The sequencer pulls `-MEM-RD` low (`-VMA` and `-BUS-EN` are already low). Three gate delays later (IC1 twice,
   then IC2), `-SEL5` goes low.
3. IC10 turns on, and a buffer delay later the byte is valid on DATA0-DATA7. It stays there as long as `-MEM-RD` is
   low; the CPU takes it in during that time.
4. The sequencer takes `-MEM-RD` high again. `-SEL5` goes high, IC10 turns off, and no card drives the data lines.

Each of those delays is well under a microsecond, far shorter than one step of the CPU: 2 µs at the normal 1 MHz
clock, and much longer on the slow bring-up clock. The [memory card](memory-how-it-works.md) page describes the
timing of the CPU's read cycle.

## 6. Entering a program

Each byte of the program is set on its own switch block, byte 0 on the block marked 0000. For each byte:

1. Write the byte in binary, bit 7 first. `$0E`, the first byte of the LED counter below, is `0000 1110`.
2. For each bit that is 1, set its switch OFF; for each bit that is 0, set its switch ON. For `$0E`: bits 1, 2 and 3
   OFF, the other five ON.
3. Before running the program, check the bit order and the buffers once with the test below.

**Which switch is which bit.** The board wires pin 1 of each block to the buffer input that drives DATA0, and pin 8 to
the one that drives DATA7. On a standard DIP switch block, switch 1 is the one between pins 1 and 16, so **switch 1
is bit 0 and switch 8 is bit 7**, whichever way round the block sits. The blocks in the photo have switch 1 on the
left, so a byte reads backwards on them: bit 7, the first digit as written, is the switch at the right. This is from
the board file and has not been checked on the card (section 8).

**The test.** Set switch 1 of byte 1 OFF and its other seven switches ON, then read $0001 with the
[bus tester](bus-tester-how-it-works.md), the test card that plays the part of the CPU's control unit, one command at
a time from a serial cable. Remove the memory card and the sequencer logic card first: the sequencer logic card
drives the address and control lines itself. The value read answers two open questions at once:

| Value read | Meaning |
|---|---|
| `01` (one 1 bit, bit 0) | the buffers are 74LS244s (ON = 0), and switch 1 is bit 0, as above |
| `80` (one 1 bit, bit 7) | the buffers are 74LS244s, but switch 1 is bit 7: set each byte the other way round |
| `FE` or `7F` (seven 1 bits) | the buffers are 74LS240s, which invert: ON = 1, OFF = 0, and the 0 shows where switch 1 is |

**An example: count on the I/O card's LEDs.** This ten-byte program loads 0 into the accumulator, then forever sends
it to the I/O card's LEDs and adds one. P0 and P1 are I/O ports 0 and 1, the I/O card's control latch and data port.
A jump address is stored high byte first.

| Address | Byte | Bits 7-0 | Instruction |
|---|---|---|---|
| $0000 | 0E | 0000 1110 | `LDAI 0` (load the accumulator with the next byte) |
| $0001 | 00 | 0000 0000 | (operand: 0) |
| $0002 | 70 | 0111 0000 | `OUTI P0,1` (write 1 to port 0: select the LEDs on the I/O card) |
| $0003 | 01 | 0000 0001 | (operand: 1) |
| $0004 | 61 | 0110 0001 | `OUTA P1` (the accumulator to port 1: the LEDs) |
| $0005 | B0 | 1011 0000 | `ADDI 1` (add one) |
| $0006 | 01 | 0000 0001 | (operand: 1) |
| $0007 | A0 | 1010 0000 | `BR $0002` (jump back) |
| $0008 | 00 | 0000 0000 | (address, high byte) |
| $0009 | 02 | 0000 0010 | (address, low byte) |
| $000A-$000F | 00 | 0000 0000 | unused |

The Bits column is the value the CPU should read; remember that each 1 is set as a switch OFF. With a slow clock, the
RD LEDs show each byte as it is fetched, and the I/O card's LEDs count 00, 01, 02 ... one count every four
instructions. The program's source is `tests/assembler/ledcount` in the repository.

## 7. Things to know

- **Never fit this card together with the memory card.** Neither version of the memory card (v1.3 or v2.0) can share
  the machine with it: both have RAM from $0000 up that cannot be switched off, and for the first instructions after a
  reset their ROM answers there too. With the memory card and the Mem Switch card both fitted, two or three chips would
  drive the data lines at once, giving wrong data and possibly damaging them. Take the memory card out first.
- **Read only.** A write to $0000-$000F does nothing on this card; the card does not look at `-MEM-WR`.
- **SW1 chooses the card's address:** any 16-byte block of page 0 ($0000, $0010, ... $00F0). Switch 1 is ADDR4,
  switch 2 ADDR5, switch 3 ADDR6 and switch 4 ADDR7, and ON is 1. For $0010, for example, switch 1 would be ON and the
  others OFF. Leave all four switches OFF: the CPU starts at $0000, and the Mem Register card is set for $0010. The
  photo shows all four OFF.
- **The byte LEDs show where a fault is.** With a slow clock, if the LED of a byte that reads wrong lights, the
  decoding is right and the fault is in that byte's buffer, switch block or pull-up; if it stays dark, look at SW1,
  V1, IC4, IC1 or the two decoders.

## 8. What is not yet confirmed

These are questions for Ken; the test in section 6 answers the first two.

- **Which switch is which bit.** The board file gives switch 1 = bit 0 (section 6), assuming standard DIP switch
  blocks; it has not been checked on the card.
- **74LS244 or 74LS240.** The V1.1 design notes say "change to 74240 (inverted output)", while the schematic and the
  board file have the 74LS244. With 74LS240s every bit would read inverted, and ON would be 1. The chip markings on
  IC5-IC20 cannot be read in the photo and have not yet been checked on the card.
- **V1's family.** The board file names it 744078N; which 4078 is fitted (a 74HC4078 or a CD4078B) is not readable
  in the photo.
- **The settings in the photo** do not match the LED counter program; what they hold is not recorded.
