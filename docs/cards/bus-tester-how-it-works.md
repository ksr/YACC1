# Bus tester: how it works

The bus tester is the YACC1's test instrument. It stands in a backplane socket and plays the part of the CPU's
control unit: from a serial cable, one command at a time, it sets any control line of the bus high or low, puts an
address on the address lines, and reads back what a card puts on the data lines. With it, the memory card, the ROM,
the video RAM and the I/O card can each be checked without a working CPU. The card in use is the **Bus Test Card
V1.1** (board dated 2018-03-15).

**Which program is in it.** The tester is an Arduino-style microcontroller, and what it does depends on the program
(the *sketch*) loaded into it. Between test sessions it holds **bus-monitor**, which only listens, so the card can
stay in the machine while the CPU runs. For a test session it is loaded with **bus-driver**, the sketch that drives
the bus and the one most of this page is about. Section 9 lists all of them.

**When to use it.** When a card is new or suspect and the CPU cannot be trusted to test it: a new memory card, a ROM
just burned, the video RAM, an I/O chip's registers. When the CPU runs, the ROM monitor over the console is the
simpler way to read and write memory.

This page explains the tester with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation, with the review findings, the test results and the history, is on
the [Bus Test Card](bus-tester.md) page.

Every picture on this page is a link: click it to open it full size.

[![The bus tester V1.1, photographed](images/bus-tester-v1.1-photo.jpg){ width="400" }](images/bus-tester-v1.1-photo.jpg "Open full size")
[![The bus tester V1.1, a KiCad render with its areas tinted](images/bus-tester-v1.1-render-tinted.png){ width="400" }](images/bus-tester-v1.1-render-tinted.png "Open full size")

*Left: the bus tester V1.1 as built. Right: the same board drawn in KiCad, with its five areas tinted: the
microcontroller and its controls (teal), the six port expanders (violet), the pull-ups on the address and data lines
(yellow), the local switches and LEDs (orange) and the EEPROM (pink). The bus connector is at the bottom, as the card
stands in the backplane.*

## 1. Where the tester sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic. Its CPU is spread over several cards that share
one bus on the [backplane](backplane-how-it-works.md). The [sequencer logic](sequencer-logic-how-it-works.md) card,
with the [sequencer memory](sequencer-memory-how-it-works.md) card plugged onto it, is the control unit: it decides,
step by step, which card drives the bus and which one listens. The [ALU](alu-how-it-works.md), the two
[index register](register-how-it-works.md) cards, the [memory card](memory-how-it-works.md) with its
[CompactFlash interface](cf-how-it-works.md), the [I/O card](io-how-it-works.md) and the
[video card](video-how-it-works.md) all act only when a control line tells them to.

The tester takes the control unit's place. The sequencer logic card comes out of its socket; the tester goes into any
free one, and the Mac, through the tester, becomes the control unit: it sets the control lines itself, one command at
a time.

[![Where the bus tester sits: in place of the control unit](images/bus-tester-in-the-machine.svg)](images/bus-tester-in-the-machine.svg "Open full size")

**What comes out and what stays in.**

| Card | During a bus-driver session |
|---|---|
| sequencer logic (with the sequencer memory on it) | **out**: it drives 17 bus lines all the time, the same lines the tester drives (section 8) |
| memory, CompactFlash, I/O, video | in: these are the cards under test |
| ALU, the two register cards | may stay in: nothing tells them to act unless the tester does. The tester names register 8 as the address register, a number no register card answers to, so that none of them puts an address on the bus |
| the bus tester | in, in any free socket |

**Conventions on this page.**

- A name that starts with a minus sign is **active low**: the line does its job when it is at 0 V. `-MEM-RD` low
  means "memory, put your byte on the data lines".
- To **assert** a line is to put it in its active state (low for a `-` name). The tester's commands use 1 for
  asserted and 0 for released, whatever the voltage: `-MEM-RD:1#` pulls `-MEM-RD` low.
- `$F000` is a hexadecimal number. The tester's commands take **decimal** numbers: `$F000` is sent as `61440`.
- A pin name such as `B23` is a pin of the 96-pin bus connector: row B, pin 23.

## 2. The board at a glance

| Area | Parts | What it does |
|---|---|---|
| The microcontroller (teal) | IC10 ATmega328, crystal Q1 (16 MHz), JP1 the FTDI cable header, the CPU-RESET and BUS-RESET buttons, switches S-A and S-B, LED1-LED5 | runs the sketch; talks to the Mac over the cable at 19200 baud |
| The port expanders (violet) | IC1-IC6 MCP23017 | 96 lines the ATmega can set or read over a two-wire link; 84 of them are bus pins |
| The pull-ups (yellow) | RN1-RN4 | hold the address and data lines high when nothing drives them; in the photo only RN3 and RN4 (the address lines) are fitted |
| The local byte (orange) | IC8 '374 latch, IC9 '244 buffer, toggles S0-S7 and IN, LEDs L0-L7 and OUT | eight switches and eight lights on the card itself, for testing the tester |
| The EEPROM (pink) | IC7, jumper JP2 | a small memory on the two-wire link; the sketches do not use it |

The silkscreen reads **YACC1 TEST BOARD V1.1** and onepagecomputer.com. The chip types fitted differ in places from
the design files (section 13).

## 3. Inside the tester

[![Block diagram of the bus tester V1.1](images/bus-tester-block-diagram.svg)](images/bus-tester-block-diagram.svg "Open full size")

**The microcontroller.** IC10 is an ATmega328, the chip of an Arduino Uno, and it runs an Arduino sketch. It talks to
the Mac through an FTDI USB-serial cable plugged into JP1. It has nowhere near 96 pins, so it reaches the bus through
port expanders.

**The port expanders.** An MCP23017 has 16 pins that can each be an input or an output, and a two-wire **I2C** link
(a clock, SCL, and a data line, SDA) over which a controller tells it what to do: "make pin 3 an output, set it low",
or "tell me what your 16 pins read". Each of the six expanders has its own address on the link, set by three of its
pins tied high or low: IC1 is 0x20, IC2 0x21, and so on to IC6 at 0x25. R10 and R12 pull the two wires up.

The expanders are wired **straight to the bus connector**, pin for pin, with no buffer between them. The lines each
one carries, by the names the commands use:

| Expander | Bus pins | Lines |
|---|---|---|
| IC1 | A3-A18 | `ADDR0-15`, the address (whole-bus commands only) |
| IC2 | A19-A30, B3-B6 | `DATA0-15`, the data (whole-bus commands only; the YACC1 uses `DATA0-7`) |
| IC3 | B7-B22 | `-REG-FUNC-RD`, `-REG-FUNC-LD`, `REG-RD-ID0-3`, `REG-LD-ID0-3`, `-REG-RD-LO`, `-REG-LD-LO`, `-REG-RD-HI`, `-REG-LD-HI`, `-REG-DN`, `-REG-UP` |
| IC4 | B23-B30, C3-C10 | `-MEM-RD`, `-MEM-WR`, `-IO-RD`, `-IO-WR`, `-TMP-REG-RD0`, `-TMP-REG-LD0`, `-TMP-REG-RD1`, `-TMP-REG-LD1`, `ADDR-REG-ID0-3`, `IOADDR0-3` |
| IC5 | C11-C26 | `-IO-ADDR-LD`, `-VMA`, `-INT`, `-INTA`, `-ALU-FUNC`, `ALU0-3`, `-AC-LD-INV`, `-AC-RD`, `-AC-LD`, `-SR-LD`, `BR-COND`, `-HL-SWAP`, `IN` |
| IC6 | C27-C30 | `OUT`, `-BUS-EN`, `-RUN`, `-RESET`; its other twelve pins are the local byte (`OUT-LED`, `IN-SWITCH`, `LEDS-LD`, `SWITCHES-RD`, `BIT0-7`), not the bus |

The board's drawing names these nets only by connector pin (A3, B23, C30 ...); the signal names come from the
sketch's table, which gives each name its expander, port and pin (section 12).

**When bus-driver starts**, it makes every line in that table an **output** at its released level (high for a `-`
name, low otherwise), except three it reads: `BR-COND`, `-INT` and `IN`. From then on the tester drives every other
control line of the bus, all the time. That is why the sequencer logic card must come out (section 8).

**The pull-ups.** RN1-RN4 are resistor networks to +5 V, so that a line nobody drives reads 1 rather than
floating: RN3 and RN4 on the address lines, RN1 and RN2 on the data lines. In the photo RN1 and RN2 are empty socket
strips, so on that card the data lines are held up only by whatever cards are in the machine. RN4 is 10k; the
design files give no value, and RN3 has not been measured.

**The local byte.** Eight toggle switches (S0-S7) and eight LEDs (L0-L7) share an 8-bit local bus on IC6. IC9, a
'244 buffer, puts the switches on it when the sketch asks (`READ-SWITCHES`); IC8, a '374 latch, catches a byte from
it and shows it on the LEDs (`SET-LEDS`). The IN toggle and the OUT LED are the card's own, on IC6's local pins: they
copy the I/O card's front-panel pair in shape, but they are not the bus lines `IN` and `OUT`. None of this touches the
bus: it is there to check the tester itself (the led-switch-test sketch reads the switches, adds one and shows the
result on the LEDs).

**The buttons and lights.** CPU-RESET resets the ATmega and the six expanders, on this card only; it does not reach
the bus's `-RESET` line, which is IC6's to drive (`-RESET:1#`). BUS-RESET, S-A and S-B are wired to ATmega inputs,
but no sketch reads them. LED1-LED5 report errors: after a bad command (an unknown name, or a write to a bus set to
read) bus-driver prints `Error: ...` and then blinks one of them forever, until the card is reset.

**The EEPROM.** IC7 is a small memory on the same I2C link (address 0x57), with JP2 as its write-protect jumper.
None of the sketches in the tree uses it.

## 4. The commands

The Mac sends one command at a time and waits for the answer. A command is a name, a colon, a decimal number and a
`#`:

```
-MEM-RD:1#        assert -MEM-RD (pull it low)
-MEM-RD:0#        release it
WR-ADDRBUS:61440# put $F000 on the address lines
RD-DATABUS-L:0#   read DATA0-7
```

- **A line command** is the name of any control line in the table of section 3: `-VMA:1#`, `IOADDR0:1#`,
  `-RESET:0#`. The tester sets the line and answers with the prompt `>>`.
- **A bus command** works on a whole bus: `WR-ADDRBUS`, `RD-ADDRBUS`, `WR-DATABUS`, `RD-DATABUS` (16 bits),
  `RD-DATABUS-L` and `RD-DATABUS-H` (8 bits). It answers `Data: n` (the value, in decimal), then `Complete`, then
  `>>`. For a read the number after the colon is ignored; `0` is the custom.
- **A mode command** turns all 16 pins of a bus into outputs or inputs at once: `ADDRBUS-WR-MODE`, `ADDRBUS-RD-MODE`,
  `DATABUS-WR-MODE`, `DATABUS-RD-MODE`. A write to a bus in read mode is an error (section 3: the card stops until
  reset).

**Block commands.** Reading one byte takes four commands, and each command costs about 40 ms, most of it the USB
cable's latency; a 64K memory test byte by byte would take about 10 hours. Block commands do the whole sequence for
many bytes in one round trip:

| Command | What it does | Answer |
|---|---|---|
| `RDBLK:addr,count#` | reads `count` bytes (1-64) from `addr` upward, each with a `-MEM-RD` pulse | `Data: hh hh ...`, one two-digit hex number per byte, then `Complete` |
| `WRBLK:addr,count,hhhh...#` | writes `count` bytes (1-32), given as two hex digits each with no spaces, each with a `-MEM-WR` pulse | `Data: count`, then `Complete` |
| `IORBK:port,count#` | reads `count` bytes from I/O port `port` (0-15), each an `-IO-RD` pulse | as `RDBLK` |
| `IOWBK:port,count,hhhh...#` | writes `count` bytes to I/O port `port`, each an `-IO-WR` pulse; the address lines are not touched | as `WRBLK` |

`addr`, `port` and `count` are decimal like every other number; only the data bytes are hex. With them the full
memory test takes about 16 minutes. A mistake in a block command (a count out of range, bad hex) answers
`Error: ...` and does not stop the card.

The sketch prints a banner before its first prompt, `bus-driver blocks-2 2026-11-03`; the Mac's program reads it to
know whether the block commands are there.

## 5. Following one memory read

Reading the byte at `$F000` (the first byte of the monitor in ROM) takes four commands. Before them the Mac sets the
stage once:

- `ADDR-REG-ID3:1#`: the address register is number 8, which no register card holds, so no register drives the
  address lines;
- `-BUS-EN:1#`: the cards may act;
- `-VMA:1#`: the address on the bus is valid;
- `ADDRBUS-WR-MODE:1#`: the tester drives the address;
- `DATABUS-RD-MODE:1#`: the tester listens on the data lines.

[![A memory read, one command at a time](images/bus-tester-read-example.svg)](images/bus-tester-read-example.svg "Open full size")

| Command | What the tester does | What the bus does |
|---|---|---|
| `WR-ADDRBUS:61440#` | IC1's pins become `$F000` | the memory card decodes the address: ROM |
| `-MEM-RD:1#` | IC4 pulls `-MEM-RD` low | the memory card turns on its data buffer; within a few hundred nanoseconds the ROM's byte is on `DATA0-7` |
| `RD-DATABUS-L:0#` | IC2 reads its low eight pins; the answer is `Data: n` | nothing changes: the byte stays as long as `-MEM-RD` is low |
| `-MEM-RD:0#` | IC4 releases `-MEM-RD` | the memory card lets go of the data lines |

A write is the same with `DATABUS-WR-MODE:1#`, `WR-DATABUS:v#`, then `-MEM-WR:1#` and `-MEM-WR:0#`: the memory
stores the byte as `-MEM-WR` goes back high.

The tester has **no clock**. Each command sets a level and leaves it until the next one, milliseconds later. The CPU
does the same read in a few cycles of its 1 MHz clock, a few microseconds, with every line changing on a clock edge.
So the tester proves **which** card answers and **what** it answers, never **how fast**.

## 6. A first session

1. Switch the YACC1 off. Take the sequencer logic card (with the sequencer memory on it) out, and put the tester in a
   free socket. Check that nothing bridges the FTDI-VCC header (section 10).
2. Plug the FTDI cable into JP1, the black wire (GND, on a standard FTDI cable) to the end marked GND, and switch the YACC1 on.
3. If the chip holds bus-monitor, load bus-driver (section 12 has the command). Opening the port resets the card and
   the banner `bus-driver blocks-2 ...` appears, followed by `>>`.
4. Set the stage: `ADDR-REG-ID3:1#`, `-BUS-EN:1#`, `-VMA:1#`, `ADDRBUS-WR-MODE:1#`, `DATABUS-RD-MODE:1#`.
5. Read the ROM's first monitor byte: `RDBLK:61440,16#`. The answer should match the first 16 bytes of the burned
   image from offset `$1000`.
6. When done, load bus-monitor again so the card can stay in the machine, switch off, and put the sequencer logic
   card back.

The Mac's program does steps 3-5 itself (section 12), and the tests are built on it.

## 7. What the tester can and cannot show

It shows:

- the address decoding of every card (which card answers at which address or port);
- what is stored: the ROM's contents against the file burned into it, every RAM byte, the video RAM;
- the data paths: a byte written comes back on the data lines;
- the registers of a chip on the bus, one at a time (the I/O card's UART can be set up byte by byte).

It cannot show:

- **anything about timing.** A fault that depends on the order of two edges a few nanoseconds apart passes the tester
  and fails with the CPU. The memory card's FORCE-ROM race (M1 on the [memory card](memory.md) page, fixed on the
  memory card v2.0) was one: the tester sets the address milliseconds before it asserts `-VMA` and keeps it long
  after, so the race never showed.
- **an undecoded address.** Reading an address no card answers returns whatever the data lines last held (on the
  card in the photo nothing pulls them up, and the lines' capacitance keeps the old value for a while), so "it reads
  back what I wrote" proves something only after a read of some other value in between. The video RAM test is
  written in that order.

## 8. The rules for using it

- **Take the sequencer logic card out first.** The sequencer logic card drives 17 bus lines (the register selects,
  `-REG-LD-LO` and `-REG-LD-HI`, `-RESET`, `OUT`, `-BUS-EN` itself) whatever `-BUS-EN` says, and bus-driver drives
  the same lines from the moment it starts. Two outputs fighting on one line can destroy an expander pin.
- **The tester asserts `-BUS-EN` itself.** Several cards use `-BUS-EN` to gate their bus drivers (the memory card's
  decoder and FORCE-ROM clock, the register cards' address buffers, the ALU's transceivers). With the sequencer logic
  card out, nothing else drives it.
- **Leave the FTDI-VCC header open.** A jumper there would power the card from the USB cable; on the bus it would put
  the cable's 5 V in parallel with the machine's supply.
- **Opening the serial port resets the card.** The cable's DTR line, through the DTR-RESET jumper and C10, pulses the
  ATmega's reset when the port opens. That is what lets the Mac load a new sketch without a button press; it also
  means the stage has to be set again after every open (`-BUS-EN`, `-VMA`, the mode commands). To hold an address on
  the bus while a meter probes it, keep the port open.

## 9. The sketches

The ATmega holds one sketch at a time; the others are loaded when needed.

| Sketch | What it does | With the CPU in? |
|---|---|---|
| bus-monitor | makes every expander pin an input and reports each change on the bus to the Mac | yes: it only listens. It is the sketch the chip holds between test sessions |
| bus-driver | the commands of section 4 | no: take the sequencer logic card out |
| bus-stepper | every expander pin an input except IC6's OUT-LED pin, which becomes a single-step clock: a jumper wire takes it to the sequencer logic card's external single-step input. After each clock edge it reads the whole bus. 115200 baud | yes: the CPU runs, one edge at a time, from the tester |
| bus-test | checks the bus lines for shorts | no |
| led-switch-test | reads S0-S7, adds one, shows the sum on L0-L7 | the bus is not used |

## 10. Controls and jumpers

| Item | What it is | Setting |
|---|---|---|
| JP1 | the FTDI cable header, in order GND, CTS, VCC, RXI, TXO, DTR | the Mac's cable |
| FTDI-VCC | two-pin header: a jumper there feeds the cable's 5 V to the card | **open** with the card on the bus |
| DTR-RESET | two-pin header: a jumper there lets the cable's DTR reset the ATmega | fitted: the Mac depends on it to load sketches |
| JP2 | three-pin header: IC7's write protect between GND and VCC | unknown (section 13) |
| CPU-RESET | button: resets this card | |
| BUS-RESET | button, to an ATmega input | not read |
| S-A, S-B | switches, to ATmega inputs | not read |
| LED1-LED5, PWR | error codes, power | |

## 11. The V3.1, never ordered

A 2020 redesign, the V3.1, puts eleven 74LS373 latches between the expanders and the bus, with one enable line,
`-BUF-EN`, from the ATmega: one pin could take the whole card off the bus. It was routed but never ordered.

## 12. Where the files are

| What | Where |
|---|---|
| the sketches | `embedded/bus-tester/` (one folder each); the signal table in `embedded/libraries/YACC/YACC_Common_header.h` |
| the Mac's side | `tools/busdrv.py` (sets the stage, reads the banner, uses the block commands); `tools/busstep.py` for bus-stepper |
| loading a sketch | `arduino-cli compile --fqbn arduino:avr:uno --libraries embedded/libraries -u -p PORT embedded/bus-tester/SKETCH` (uploads at 115200 through the FTDI cable) |
| the serial port | `/dev/cu.usbserial-AB6WZCQX` |
| holding an address for a meter | `tests/video/hold_address.py` |
| the board | `hardware/cards/bus-tester/` |

## 13. What is not yet confirmed

- **The chips fitted.** The design files say 74LS374 and 74LS244 (IC8, IC9), ATmega328P (IC10) and a 24AA01 EEPROM
  (IC7). The photo shows 74HC374 and 74HC244, an ATmega328 marked without the P, and an Atmel 24C64 at IC7. The
  photo's date is not recorded, so whether it shows the card as it is today is not known. A 24C64 at IC7 would also
  not match the wiring drawn for a 24AA01 (it has address pins and takes two address bytes), so the 0x57 address
  holds for the drawing, not necessarily for the chip in the photo.
- **S-A and S-B.** The drawing gives them a slide-switch footprint; the photo shows toggles. What they, and
  BUS-RESET, were meant to do is not recorded.
- **JP2.** The photo shows no jumper on it; which setting the EEPROM is meant to have is not recorded.
- **RN1-RN3.** RN1 and RN2 are empty in the photo; whether they are fitted today is not recorded. RN3's value has
  not been measured (RN4 is 10k).
- **R2-R7.** Empty in the photo; the build notes say they need not be fitted.
