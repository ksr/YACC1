# Protocard: how it works

The protocard is a bus card with almost nothing on it: the 96-pin bus connector, a power LED, and three rows of
header holes, one hole wired to each of the connector's 96 pins. Use it to build and test a new circuit in the
running machine, before that circuit gets a card of its own. There is only one version, the **Protocard V1.0** of
2016; its silkscreen reads `YACC1 PROTOTYPE CARD V1.0`.

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation and the history are on the [Protocard](protocard.md) page; the bus
itself is explained on the [backplane](backplane-how-it-works.md) page.

Every picture on this page is a link: click it to open it full size.

[![The Protocard V1.0, a KiCad render with its parts tinted](images/protocard-v1.0-render-tinted.png){ width="400" }](images/protocard-v1.0-render-tinted.png "Open full size")

*The Protocard V1.0 drawn in KiCad, standing as it does in the backplane, with the bus connector at the bottom. Just
above the connector are the three rows of header holes, six headers in all (teal); on the right, the power LED and
its resistor (tinted yellow). The rest of the board is left free for the circuit.*

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic, spread over several cards that share one bus on
the [backplane](backplane-how-it-works.md):

- the [sequencer logic](sequencer-logic-how-it-works.md) and [sequencer memory](sequencer-memory-how-it-works.md)
  cards are the control unit: step by step, they drive the control lines that tell every other card what to do;
- the [ALU](alu-how-it-works.md) does the arithmetic and holds the accumulator, the 8-bit register most
  instructions work on;
- the two [index register](register-how-it-works.md) cards hold the 16-bit registers R0-R7 (R0 is the program
  counter) and put the memory address on the address lines;
- the [memory card](memory-how-it-works.md) holds the RAM, the ROM and the [CompactFlash interface](cf-how-it-works.md);
- the [I/O card](io-how-it-works.md) connects the serial console and has the front-panel switches and LEDs;
- the [video card](video-how-it-works.md) drives the screen.

**Who drives what.** The control lines come from the sequencer. The address lines come from whichever register card
holds the address the sequencer has picked. The data lines are shared both ways, one driver at a time: the memory
and I/O cards drive them only when they are read. There are sixteen data lines because the registers are 16 bits
wide: a register read puts all sixteen bits on DATA0-15. Memory and I/O devices use only the low eight, **DATA0-7**.

The protocard goes into any free socket of the backplane. It has no chip of its own: every bus line is wired to a
header hole, and the circuit built on the card connects to the lines it needs.

[![Where the protocard sits: in any free socket](images/protocard-in-the-machine.svg)](images/protocard-in-the-machine.svg "Open full size")

**Conventions on this page.**

- A name that starts with a minus sign is **active low**: the line does its job when it is at 0 V. `-IO-WR` low means
  "the CPU is writing to an I/O port now". A name without the minus sign is **active high**.
- `$6A` is a hexadecimal number. `1010` is a number in binary. **PA** is I/O port 10 ($A).
- A pin of the bus connector is named by its row and number: **C7** is pin 7 of row C. Rows A, B and C each have 32
  pins.
- The signal names are those of the current bus standard, **Bus V3.2**.
- The machine carries out each instruction as a short series of **steps**, set by its microcode. One step is two
  periods of the 1 MHz clock, 2 µs.

## 2. The board at a glance

| Area | Parts | What it does |
|---|---|---|
| The header holes (teal) | SV1, SV2, SV3 (20 holes each, connector pins 1-20 of rows A, B, C); SV4, SV5, SV6 (12 holes each, pins 21-32 of rows A, B, C) | one hole for each of the connector's 96 pins |
| The power LED (yellow) | PWR with R1 (330 ohms) | lights when +5 V is present |
| The connector | X1, DIN 41612, 96 pins | the same plug as every other card |
| The free area | none | plain board above the headers, left empty for the circuit |

The board is 178 x 114 mm, the size of the other cards, with two copper layers. **The free area has no holes or
pads.** A circuit is built on something fixed there, such as a solderless breadboard or a piece of stripboard, and
wired to the header holes with jumper leads; the header holes take 0.1-inch pin headers or sockets.

## 3. The header rows

[![What is on each header hole (Bus V3.2 names)](images/protocard-header-map.svg)](images/protocard-header-map.svg "Open full size")

The six headers sit in three rows just above the connector, and **each hole is straight above the connector pin it is
wired to**: same row, same pin number. Connector row A, the row nearest the bottom edge, is wired to the lowest row of
holes, row B to the middle row and row C to the top row. Pin 1 is on the right, pin 32 on the left, as the card
stands.

Each row is made of two headers: a 20-hole one for pins 1-20 (SV1 for row A, SV2 for row B, SV3 for row C) and a
12-hole one for pins 21-32 (SV4, SV5, SV6). A header's own pin numbers start again at 1, so SV4's pin 1 is connector
pin A21 and its pin 12 is A32. The silkscreen prints only the header names and a few pin numbers, not the signal
names: use the map above.

**Use the Bus V3.2 names on this map, not the names in the card's own schematic.** The schematic was drawn in 2016 for
the first version of the bus, and its labels are out of date (INT-ACK on A3, where Bus V3.2 has ADDR0). The copper
is the same either way: every hole is wired to its connector pin.

**Power is in every row.** Pins 1 and 32 of each row are ground and pins 2 and 31 are +5 V: on SV1-SV3 their pins 1
(ground) and 2 (+5 V), on SV4-SV6 their pins 11 (+5 V) and 12 (ground). A circuit can take its power from whichever
row is nearest. The power LED lights when +5 V is present.

**The lines a circuit uses.** Of the bus's 84 signal lines, a new device needs only a few:

| Lines | What they mean |
|---|---|
| `ADDR0-15` | the memory address (row A, pins 3-18) |
| `DATA0-7` | the byte being read or written (row A, pins 19-26) |
| `-VMA` | the address on ADDR0-15 is valid (C12) |
| `-MEM-RD`, `-MEM-WR` | a memory read or write is happening now (B23, B24) |
| `IO-ADDR0-3` | the I/O port number, 0 to 15 (C7-C10) |
| `-IO-RD`, `-IO-WR` | an I/O read or write is happening now (B25, B26) |
| `-RESET` | the machine is being reset (C30) |
| `IN`, `OUT` | the input switch line the branch instructions test, and the line the `ON` and `OFF` instructions set (C26, C27) |

The other red lines on the map are the control unit's orders to its own cards (which register to read, what the ALU
does, and so on). **Never drive them from a protocard.**

## 4. Building a circuit on it

1. Draw the circuit with the Bus V3.2 names, and find each line's hole on the map (section 3).
2. Choose an I/O port that no other card responds to. The ports **PA to PF** are free in the machine today: the I/O
   card answers P0-P7 and the CompactFlash interface P8 and P9. (The video card in the machine uses memory
   addresses, not ports; the next video card, the V4, will take PA-PF, and the ordered V1.4 PD and PE.) No memory
   block is free: RAM, ROM and the video card fill all sixteen 4K blocks, so a new device goes on a port.
3. Make the circuit respond only when the CPU is addressing it: an I/O device when `-IO-RD` or `-IO-WR` is low and
   its port number is on IO-ADDR0-3; a memory device when `-MEM-RD` or `-MEM-WR` is low, `-VMA` is low and the
   address lines hold one of its addresses.
4. Drive the data lines only while your device is being read. At any other time its outputs must be off
   (three-state), or it will clash with the card that is driving them: both chips push against each other, which
   gives wrong data and can damage them.
5. Wire the card out of the machine. Then switch the machine off, plug the card in, and switch on. The PWR LED should
   light.

## 5. An example: eight LEDs on port PA

A first circuit to try: eight LEDs that show the last byte written to port PA. It needs two chips; the instruction
`OUTA PA` (the accumulator to port PA, opcode $6A: $60 for OUTA plus the port number $A) lights the LEDs. It is only
an example; it is not one of the machine's cards.

[![An example: eight LEDs on port PA, with two chips](images/protocard-example-circuit.svg)](images/protocard-example-circuit.svg "Open full size")

**The decoder.** A 74LS138 is a 3-to-8 decoder: while its three enables are all on (G1 high, `-G2A` and `-G2B` low),
it pulls one of its eight outputs low, the one whose number is given by inputs C, B, A (A is the lowest bit). Here
G1 is wired to IO-ADDR3, `-G2A` to `-IO-WR`, `-G2B` to ground, and A, B, C to IO-ADDR0-2. So the enables are all on
during a write to any port P8-PF. Port PA is 1010 in binary: IO-ADDR0-2 are 010, so the output is **`-Y2`**, and
`-Y2` goes low only during a write to PA.

**The register.** A 74HCT374 holds eight bits. It takes the levels on its D inputs at the instant its clock input
rises, and keeps them. Its outputs are three-state, switched on by `-OC`; here `-OC` is tied to ground, so the outputs
are always on. `-Y2` is wired to the 374's clock input: it falls with `-IO-WR` and rises again when `-IO-WR` ends, and
on that rising edge the 374 takes the byte on DATA0-7. Each output drives one LED to ground through a 1k resistor, so
a lit LED is a 1 bit. (The HCT type takes the bus's TTL levels on its inputs and drives an LED brightly; a 74LS374
would light the LEDs only dimly.)

**The wiring.**

| From | Header hole | To |
|---|---|---|
| IO-ADDR0, IO-ADDR1, IO-ADDR2 (C7, C8, C9) | SV3, pins 7, 8, 9 | 74LS138 A, B, C (pins 1, 2, 3) |
| IO-ADDR3 (C10) | SV3, pin 10 | 74LS138 G1 (pin 6) |
| `-IO-WR` (B26) | SV5, pin 6 | 74LS138 `-G2A` (pin 4) |
| ground | SV1-SV3 pin 1 | 74LS138 `-G2B` (pin 5) and GND (pin 8); 74HCT374 `-OC` (pin 1) and GND (pin 10); the LEDs' cathodes |
| +5 V | SV1-SV3 pin 2 | 74LS138 VCC (pin 16); 74HCT374 VCC (pin 20) |
| — | — | 74LS138 `-Y2` (pin 13) to 74HCT374 CLK (pin 11) |
| DATA0, DATA1 (A19, A20) | SV1, pins 19, 20 | 74HCT374 D1, D2 (pins 3, 4) |
| DATA2-DATA7 (A21-A26) | SV4, pins 1-6 | 74HCT374 D3-D8 (pins 7, 8, 13, 14, 17, 18) |
| — | — | 74HCT374 Q1-Q8 (pins 2, 5, 6, 9, 12, 15, 16, 19), each through 1k to an LED's anode |

[![The pins the example uses](images/protocard-example-pins.svg)](images/protocard-example-pins.svg "Open full size")

**Running it.** In the monitor (the ROM program on the console), `E 5000` and the bytes `0E 55 6A 05` store a
three-instruction program at $5000: `LDAI $55` (load $55 into the accumulator), `OUTA PA`, `RET`. Then `G 5000` runs it:
the LEDs show 01010101.

**On the bus.** The picture shows steps 3 to 8 of `OUTA PA` as the machine runs it, with the microcode loaded in the
machine (steps 0-2 fetch the instruction from memory).

[![OUTA PA: what the example circuit sees](images/protocard-example-timing.svg)](images/protocard-example-timing.svg "Open full size")

| Step | On the bus | In the example circuit |
|---|---|---|
| 3 | port 1010 on IO-ADDR0-3; the accumulator on DATA0-7 | the 138's inputs are 010 and G1 (IO-ADDR3) is high; `-IO-WR` is high, so no output is low |
| 4-5 | the same | nothing changes |
| 6 | `-IO-WR` is low for this one step | a few nanoseconds later (one gate delay), `-Y2` goes low |
| end of step 6 | `-IO-WR` goes high | `-Y2` rises: the 374 stores the accumulator, and the LEDs show it |
| 7-8 | the port number and the data are still on the bus; then the next instruction is fetched | the LEDs keep the byte until the next `OUTA PA` |

The port number and the data arrive in step 3, well before `-IO-WR` falls, and stay until step 8, well after it rises,
so the byte is steady when the 374 takes it. No other card answers PA, and the example never drives the bus, so it
cannot clash with anything.

## 6. Things to know

- **A line nobody drives floats.** Nothing on the backplane pulls the lines high or low. A circuit that reads a bus
  line when no card drives it gets whatever the line drifted to.
- **Every bus line is shared.** A wire from a header hole to an output on the card drives that line for the whole
  machine. Wire an output only to a line your circuit is meant to drive, and switch that output on only while it
  should drive the line.
- **`-INT` is not free.** The I/O card is the only source of the interrupt line, and with its INT header open, as on
  the card in the machine, it holds `-INT` low. A protocard circuit cannot use interrupts without changing that.

## 7. What is not yet confirmed

- **How a circuit was meant to be mounted.** The free area has no holes or pads, and the card's files do not say
  what was to be fixed there; section 2 gives the ways it can be done.
- **No photo** of a built protocard exists in the project's files.
