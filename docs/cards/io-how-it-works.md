# I/O card: how it works

The I/O card is the YACC1's console and its panel of lights and switches. It holds the **serial port** (a 16550
UART with a DB9 connector: the line to the terminal on the Mac, at 38400 baud), eight **switches**, eight **LEDs**,
two **TIL311** hex digits, a 16 x 2 character **LCD**, the **IN** switch that the branch instructions can test, and
the **OUT** LED that two instructions switch on and off. (The run, step and halt switches are on the sequencer logic
card.) The card in the machine is **V1.1** (2020). V1.2, designed in 2026 and ordered, adds a data buffer and a
real-time clock: section 12.

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1. The full theory of operation, with every net, gate and design-review finding, is on the
[I/O card](io.md) page.

Every picture on this page is a link: click it to open it full size.

[![The I/O card V1.1 from the machine, photographed](images/io-v1.1-photo.jpg){ width="400" }](images/io-v1.1-photo.jpg "Open full size")
[![The I/O card V1.1 with its areas coloured](images/io-v1.1-render-tinted.png){ width="400" }](images/io-v1.1-render-tinted.png "Open full size")

*Left: the V1.1 card from the machine. Right: the same board as a KiCad render, each colour marking the parts that
share one job; the block diagram, the port picture and the table in section 2 use the same colours. Both stand as
the card does in the machine, with the bus connector at the bottom. The render has no model for the DB9 socket or
the oscillator, so those show as bare pads. The board was laid out in 2020 and carries the project's earlier web
address, onepagecomputer.com. Its own lettering names the LEDs UNK0-7 (LEDs 0-7 here) and is not all upright with the
card standing; the white tags give the names this page uses.*

The photo is the record of the card as built: the chip types, the LCD module (a 1602A) and the jumper positions are
read from it.

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit computer made of 74-series logic. There is one machine. Its CPU is spread over
several cards that plug into one **bus**: a [backplane](backplane-how-it-works.md) of 96-pin DIN 41612 connectors. Each connector has three rows
of 32 pins, called A, B and C, so a pin is named by its row and number: pin B25 is pin 25 of row B.

[![The I/O card among the YACC1's cards on the bus](images/io-in-the-machine.svg)](images/io-in-the-machine.svg "Open full size")

The bus is a set of shared wires. Every card sees every line, but only one card may drive the data lines at a time;
the others listen. The sequencer decides, step by step, which card that is.

- **The sequencer** (two cards: the [sequencer logic](sequencer-logic-how-it-works.md) and the
  [sequencer memory](sequencer-memory-how-it-works.md)) is the CPU's control unit. For an I/O instruction it puts
  the **port number** on four lines, IO-ADDR0-3, and sends a read or write strobe, `-IO-RD` or `-IO-WR`.
- **The [ALU card](alu-how-it-works.md)** holds the accumulator. A byte read from a port goes into the accumulator;
  a byte written to a port usually comes from it. The ALU card also tests the IN line for the branch instructions.
- **The [index registers](register-how-it-works.md)** and **the [main memory card](memory-how-it-works.md)** hold
  the registers and the memory. The memory card also holds the [CompactFlash interface](cf-how-it-works.md), on
  ports P8 and P9. **The [video card](video-how-it-works.md)** has the screen.

**Ports.** The YACC1 has sixteen I/O ports, P0 to PF (PF is port 15), separate from memory. Three instructions use
them: `OUTI Pn,b` writes the byte b to port n, `OUTA Pn` writes the accumulator, and `INP Pn` reads port n into the
accumulator. This card decodes eight port numbers, P0-P7, and uses two of them, **P0 and P1**; a read or write of P2
to P7 does nothing on it. It never looks at the address lines, and it uses only the low eight data lines, DATA0-7:
the high eight are there for 16-bit register moves, and this card leaves them alone.

**One read, across the cards.** `INP P1` reads the selected device into the accumulator. The sequencer puts 1 on
IO-ADDR0-3 and drives `-IO-RD` low. This card sees P1 and the strobe, and the device chosen earlier (section 4) puts
its byte on DATA0-7. A step later the sequencer sends `-AC-LD`, and the ALU card loads the byte into the
accumulator. No other card answers: memory is not being read, and nothing else decodes P1.

**The software.** The **monitor** is the program in the ROM, at $F000, that runs when the machine is reset: it talks
to the terminal through this card's UART, loads programs and starts them. **Y1/OS** is the machine's disk operating
system, which runs from the CompactFlash card and uses the same UART. The **terminal** is a program on the Mac,
joined to the DB9 by a USB serial adapter: what is typed there arrives in the UART, and what the YACC1 sends appears
there.

**Microcode.** Each machine instruction is carried out as a short list of small **steps**. The list for one
instruction is its **record**, and all the records together are the **microcode**, stored on the sequencer memory
card. A step is two clock periods, 2 µs at the YACC1's 1 MHz clock.

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-IO-WR` low means "write to the port". A name without the "-" is **active high**. A number starting with "$"
is hexadecimal. A **strobe** is a line that goes active for a short time to make something happen. Its **leading
edge** is where it starts and its **trailing edge** where it ends: for an active-low strobe, the falling and the
rising edge.

## 2. The card at a glance

<table>
<thead><tr><th></th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Port decode and strobes</b></td><td>IC5 74HC138; IC8 7416; IC6, IC11 74LS10; IC7 74LS00; RN2; the IO-ADDR, DATA-ADDR and IO-ADDR-HL headers</td>
<td>Recognise the card's ports, and make one clock or enable for each device.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>Control latch</b></td><td>IC10 74LS273</td>
<td>Remember which device port P1 talks to.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td><b>Serial port</b></td><td>IC1 TL16C550 (UART); Y1, the UART's oscillator; IC2 232 with C1-C4; JP1; J1 DB9</td>
<td>The console: bytes to and from the Mac.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td><b>LEDs and hex displays</b></td><td>IC4, IC9 74LS273; LEDs 0-7 with R3-R10; HI, LO TIL311</td>
<td>Show a byte in binary, and a byte in hex.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>Switches</b></td><td>IC3 74HC244; S0-S7</td>
<td>Eight toggle switches, read as one byte.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>LCD</b></td><td>X2 HD44780 16 x 2 module; TM1 contrast</td>
<td>Two lines of sixteen characters.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#eedfd0;border:3px solid #78350f;border-radius:3px"></span></td>
<td><b>IN, OUT and INT</b></td><td>IN switch and the INPUT header; OUT LED with R1; the INT header</td>
<td>Three single bus lines: a switch the CPU can test, a light it can set, and the UART's interrupt.</td></tr>
</tbody>
</table>

The board also has a PWR LED, lit while the card has power.

**The chips.**

- A **decoder** (the 74HC138) turns a 3-bit number into one of eight outputs, which goes low, and only while it is
  enabled.
- A **latch** (here the 74LS273, eight flip-flops) takes the byte on its inputs when its clock input rises, and
  holds it. Its clear input sets all eight bits to 0.
- A **buffer** (the 74HC244) passes eight signals through when enabled, and lets go of the lines when not.
- A **NAND gate** (the 74LS10 has three of three inputs each, the 74LS00 four of two) gives 0 only when all its
  inputs are 1. A NAND with its inputs joined is an inverter.
- A **UART** (universal asynchronous receiver-transmitter) turns a byte into a serial stream of bits on one wire,
  and back. The **16550** is the classic PC serial chip; it has eight registers. The **232** chip turns the UART's
  5-volt logic levels into RS-232 levels for the cable.
- An **open-collector** output (the 7416) can only pull a line low; a pull-up resistor (RN2) brings it high.
- The **HD44780** is the controller of almost every character LCD module. A **TIL311** is a hex digit with its own
  decoder: give it four bits and it shows 0-F.

The chip types on this page are the ones the photo shows on the card; where the board's design files name another
type, section 13 lists both.

## 3. Inside the card

[![Block diagram of the I/O card V1.1](images/io-block-diagram.svg)](images/io-block-diagram.svg "Open full size")

The picture has the bus on the left. Green is data and red is control.

**No data buffer.** Six chips connect straight to the bus's data lines, DATA0-7: the UART, the switch buffer, the
three latches (the control latch, the LEDs' and the hex digits') and the LCD. Only one of them drives the lines at a
time, because each is switched on by its own gate, below. (V1.2 puts a buffer in between: section 12.)

**Port decode.** **IC5** looks at IO-ADDR0-2 and pulls one of its eight outputs low: "port 0 is addressed", "port
1 is addressed", and so on. Its enable inputs come from a small header, IO-ADDR-HL. With its two jumpers in one
position, IC5 works only while the fourth address line, IO-ADDR3, is low, so the card answers to P0-P7; in the
other position only while IO-ADDR3 is high, P8-P15 (section 9). Two more headers, IO-ADDR and DATA-ADDR, each take
one jumper that picks which of IC5's eight outputs is the **control port** and which the **data port**. In the
machine those are P0 and P1.

**From "addressed" to a gate.** IC5's outputs are low when active, and the gates below need a high. So the two
chosen outputs are inverted: the control-port select by a NAND of IC7 used as an inverter, the data-port select by
one of IC8's inverters (its output pulled high by RN2). **IC8** also inverts the bus's `-IO-RD`, `-IO-WR` and
`-RESET` into active-high versions for the card.

**One gate per device.** Each device has a NAND gate that combines the strobe, "P1 is addressed" and the device's
bit in the control latch (section 4). Its output goes low only while all three hold:

| Gate | Inputs | Drives |
|---|---|---|
| IC6B | IO-RD, P1, SWITCH-LED | the enable of IC3, the switch buffer |
| IC6A | IO-WR, P1, SWITCH-LED | the clock of IC4, the LEDs' latch |
| IC11A | IO-WR, P1, TIL311 | the clock of IC9, the hex digits' latch |
| IC6C, then IC7A | IO-WR, P1, LCD-ENABLE | the LCD's E input, inverted by IC7A so that it is high during the strobe |
| IC7B | IO-WR, P0 | the clock of IC10, the control latch |

The UART needs no gate: its chip select is "P1 is addressed" and the latch's UART-CS bit together, and it takes the
read and write strobes on inputs of its own.

**At reset** `-RESET` clears the three latches and resets the UART. So the LEDs are off, the hex digits show 00, no
device is chosen, and the UART waits for the monitor to set its speed.

**The bus lines IN, OUT and -INT** have nothing to do with the ports. The IN switch drives the bus line IN, which
the ALU card tests for `BRINH` and `BRINL`. The bus line OUT, from a latch on the sequencer logic card set by the
instructions `ON` and `OFF`, lights the OUT LED. The UART's interrupt output can reach the bus line `-INT` through
the INT header and an inverter in IC8.

## 4. Two ports: choose, then transfer

[![The control latch's bits and what P1 reaches](images/io-ports.svg)](images/io-ports.svg "Open full size")

Five devices share one data port, P1: the switches, the LEDs, the hex digits, the LCD and the UART. A program first
writes the control port, P0, to **choose** the device, then reads or writes P1 to **transfer** the byte.

| P0 bit | Name (in the pictures) | With this bit set, P1... |
|---|---|---|
| 0 | SWITCH-LED (SW-LED) | reads the switches, or writes the LEDs |
| 1 | LCD-ENABLE (LCD-EN) | writes a byte to the LCD |
| 2 | LCD-REGISTER (LCD-RS) | (with bit 1) picks the LCD's command register (0) or its character register (1) |
| 3-5 | UART-A0-2 | (with bit 6) the number of the UART register, 0-7 |
| 6 | UART-CS | reads or writes the UART |
| 7 | TIL311 | writes the two hex digits: high four bits on HI, low four on LO |

The choice persists: the byte stays in the latch until P0 is written again, so a program that writes the LEDs over
and over needs only one `OUTI P0,$01` before them all. The bits are flags, not a number: nothing stops a program from
setting two device bits at once, and with SWITCH-LED and UART-CS both set a read of P1 would have two chips driving
the bus. The monitor and Y1/OS always set exactly one.

The same "choose on one port, transfer on the next" pattern is used by every later YACC1 device: the CompactFlash
on P8 and P9, and the video card V4's registers.

## 5. Following two instructions: lighting the LEDs

`OUTI P0,$01` then `OUTA P1` puts the accumulator on the LEDs. In the microcode loaded in the machine the first is
10 steps and the second 9. "low" means the line is active in that step.

<table>
<thead><tr><th>Instruction</th><th>Step</th><th><code>-MEM-RD</code></th><th><code>-AC-RD</code></th><th><code>-IO-WR</code></th><th>Port</th><th>DATA0-7</th><th>What happens</th></tr></thead>
<tbody>
<tr><td rowspan="5">OUTI P0,$01</td><td>0-2</td><td>low</td><td></td><td></td><td></td><td>$70</td><td>fetch: memory gives the opcode, the PC counts up</td></tr>
<tr><td>3-5</td><td>low</td><td></td><td></td><td>P0</td><td>$01</td><td>memory puts the operand on the bus; the sequencer sets the port number</td></tr>
<tr><td>6</td><td>low</td><td></td><td>low</td><td>P0</td><td>$01</td><td>the write strobe; IC7B's output goes low</td></tr>
<tr><td>7</td><td>low</td><td></td><td></td><td>P0</td><td>$01</td><td>hold. At the start of this step the strobe ended and IC10 took $01: SWITCH-LED on, every other bit off</td></tr>
<tr><td>8-9</td><td></td><td></td><td></td><td></td><td></td><td>the PC counts past the operand; the record ends</td></tr>
<tr><td rowspan="4">OUTA P1</td><td>0-2</td><td>low</td><td></td><td></td><td></td><td>$61</td><td>fetch</td></tr>
<tr><td>3-5</td><td></td><td>low</td><td></td><td>P1</td><td>AC</td><td>the ALU card puts the accumulator on the bus</td></tr>
<tr><td>6</td><td></td><td>low</td><td>low</td><td>P1</td><td>AC</td><td>the write strobe; IC6A's output goes low</td></tr>
<tr><td>7-8</td><td></td><td>low</td><td></td><td>P1</td><td>AC</td><td>at the start of step 7 IC4 takes the byte; the accumulator stays on the bus to the end of the record</td></tr>
</tbody>
</table>

LED n now shows bit n of the accumulator, until the next write. A three-line program that copies the switches to
the LEDs, over and over:

```
        OUTI P0,$01     ; choose the switches and LEDs
loop:   INP  P1         ; the switches into the accumulator
        OUTA P1         ; the accumulator onto the LEDs
        BR   loop
```

## 6. Writes and reads

[![The timing of a write](images/io-write-timing.svg)](images/io-write-timing.svg "Open full size")

**A write** is taken at the **trailing** edge of `-IO-WR`: the device's gate output goes low with the strobe and
rises when the strobe ends, and the 74LS273 latches clock on that rise. So the microcode holds the byte on the bus at
least one step longer than the strobe: set-up, strobe, hold. The LCD works the same way: IC7A makes its E input high
while the strobe lasts, and the HD44780 takes the byte as E falls.

[![The timing of a read](images/io-read-timing.svg)](images/io-read-timing.svg "Open full size")

**A read** is the other way round. `INP P1` is 9 steps. `-IO-RD` goes low in step 5 and stays low to the end of the
record, step 8. The selected device (here the switch buffer) puts its byte on the bus, and the accumulator takes it
at the start of step 6, when the ALU card's `-AC-LD` falls. So the card has one step, 2 µs, from the strobe to the
accumulator's edge: far more than the switch buffer or the UART need.

The strobes pass through IC8's open-collector outputs. These pull low fast, but rise only as fast as the pull-up RN2
lets them, which makes the turn-on of each device's enable slow. It does not matter at 1 MHz.

## 7. The serial port

[![The UART's registers, the send and receive loops and the line to the Mac](images/io-uart.svg)](images/io-uart.svg "Open full size")

The 16550 has eight registers. Bits 3-5 of P0 give the register number, bit 6 (UART-CS) selects the chip, and then
P1 reads or writes that register. The two that matter most:

- **Register 0**: write a byte here to send it; read here for a byte that has arrived.
- **Register 5**, the line status: bit 0 says "a byte has arrived", bit 6 says "the transmitter is empty".

**Sending a byte.** The monitor's `uartout` first saves the byte (PUSH), because reading the status uses the
accumulator. It writes $68 to P0 (register 5), reads P1 and tests bit 6. While it is 0 the UART is still sending the
last byte, and the loop asks again. When it is 1, the routine takes the byte back (POP), writes $40 to P0 (register
0) and the byte to P1.

**Receiving a byte.** `uartin` waits the same way on bit 0 of the line status, then writes $40 to P0 and reads P1:
the byte typed on the Mac is in the accumulator.

**Speed.** At start-up the monitor sets the UART's divisor to 3 and the format to 8 data bits, no parity, one stop
bit. The UART divides its oscillator by 16 and by the divisor, so 38400 baud needs a 1.8432 MHz oscillator; the
console runs at 38400, so that is the oscillator's frequency.

**The line.** The UART's TX and RX go through IC2 to RS-232 levels, then through JP1 to pins 2 and 3 of the DB9,
J1 (pin 5 is ground). JP1 sets which way round: section 9.

**The FIFO.** The 16550 can buffer 16 bytes each way. The ROM does not turn this on, so the UART behaves like the
older 16450, with one byte of receive buffer. Y1/OS's `kermit` turns it on for a file transfer and off afterwards.

## 8. The switches, the lights and the LCD

- **The switches.** Each switch connects its line hard to 5 V or to ground: no pull-up is needed. IC3 puts the eight
  on the bus during a read of P1 with SWITCH-LED set. S0 is bit 0; a switch on its 5 V side reads 1.
- **The LEDs.** IC4 holds the last byte written to P1 with SWITCH-LED set. LED n shows bit n.
- **The hex digits.** IC9 holds the last byte written to P1 with TIL311 set: HI shows the high four bits, LO the
  low four. The TIL311s' own latches are wired open, so they always show what IC9 holds.
- **The LCD.** A write of P1 with LCD-ENABLE set sends a byte to the module; LCD-REGISTER chooses a command (clear
  the screen, move the cursor) or a character. The module's R/W pin is grounded: the CPU can never read its "busy"
  flag, so a program must wait long enough after each byte (37 µs; 1.52 ms after a clear). A 1602A module is fitted.
  No program in the ROM uses it; `tests/io/panel/panel.asm` drives it on the microcode emulator.
- **IN and OUT.** `BRINH addr` branches while the IN switch is on its 5 V side (IN high), `BRINL` while it is on
  ground. At start-up the monitor reads IN: high, it goes to its command loop; low, it runs its built-in tests.
  `ON` and `OFF` light and clear the OUT LED.

## 9. Jumpers

[![The headers and jumpers of the I/O card](images/io-jumpers.svg)](images/io-jumpers.svg "Open full size")

- **IO-ADDR and DATA-ADDR** (2 x 8) each take one jumper: the port the card decodes as the control port, and as the
  data port. The card has them on P0 and P1, which the software assumes.
- **IO-ADDR-HL** (2 x 3) chooses whether the card decodes P0-P7 (jumpers 3-5 and 4-6) or P8-P15 (1-3 and 2-4). The
  machine uses the low half: P8 and P9 belong to the CompactFlash.
- **JP1** (2 x 3) is the null-modem block: jumpers 1-3 and 2-4 put the card's transmit on DB9 pin 2 ("straight"),
  3-5 and 4-6 put it on pin 3 ("crossed"). Which one the cable to the Mac needs depends on that cable.
- **INPUT** (1 x 2) joins the IN switch to the bus line IN. It is fitted: `BRINH` and `BRINL` work.
- **INT** (1 x 2) joins the UART's interrupt output to the gate that drives `-INT`. The photo shows it open.

## 10. The bus signals the card uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>On the card</th></tr></thead>
<tbody>
<tr><td style="border-left:5px solid #15803d"><b>Data</b></td>
<td>DATA0-7</td><td>A19-A26</td><td>to and from six chips, with no buffer</td></tr>
<tr><td rowspan="5" style="border-left:5px solid #dc2626"><b>Control, in</b></td>
<td><code>IO-ADDR0-2</code></td><td>C7-C9</td><td>the port number, to IC5</td></tr>
<tr><td><code>IO-ADDR3</code></td><td>C10</td><td>to the IO-ADDR-HL strap: the low or high half</td></tr>
<tr><td><code>-IO-RD</code>, <code>-IO-WR</code></td><td>B25, B26</td><td>read and write a port</td></tr>
<tr><td><code>OUT</code></td><td>C27</td><td>lights the OUT LED</td></tr>
<tr><td><code>-RESET</code></td><td>C30</td><td>resets the UART and clears the three latches</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #dc2626"><b>Control, out</b></td>
<td><code>IN</code></td><td>C26</td><td>the IN switch</td></tr>
<tr><td><code>-INT</code></td><td>C13</td><td>the UART's interrupt, through the INT header (open collector)</td></tr>
<tr><td style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>VCC, GND</td><td>A2, B2, C2, A31, B31, C31 / A1, B1, C1, A32, B32, C32</td><td>power for every chip, and the PWR LED</td></tr>
</tbody>
</table>

The card does not use the address bus, DATA8-15, `-VMA` or `-BUS-EN`. A pin such as B25 is a connector pin, row B,
pin 25; it is not an address line. The [full page](io.md) (section 2) lists every pin, and
[The bus](../system/BUS.md) describes every line.

## 11. Things to know

- **One device bit at a time.** The gates keep the devices apart only if software sets one device bit: with two set,
  two chips can drive the bus at once (section 4).
- **The INT header and `-INT`.** On V1.1 the INT header sits before IC8's inverter. With the header open, as on the
  card, the inverter's input floats, which a TTL input reads as high, so its open-collector output pulls the bus line
  `-INT` low. No program uses interrupts, and the machine runs, so the sequencer does not act on the line (its
  interrupt input is set by JP3 on the [sequencer logic card](sequencer-logic-how-it-works.md), section 9). V1.2
  moves the jumper after the inverter.
- **The LCD cannot be read**, so software must time it (section 8).

*Testing.* The card has carried the console of every program the machine has run. In 2020 a
bus-tester script set up the UART without a CPU; in 2026-09 `ledcount`, `romcount` and `romdiag` exercised the
switches, LEDs, TIL311s, IN and OUT. The [full page](io.md) (section 7) lists what to measure if it misbehaves.

## 12. The next revision: V1.2

[![What V1.2 changes](images/io-v12.svg)](images/io-v12.svg "Open full size")

V1.2 was designed on 2026-11-18 and ordered on 2026-12-02; it is not built yet, and V1.1 stays in the machine until
it is. **To software it is the V1.1 card:** the control latch's bits, P0, P1 and the UART are the same, pin for pin,
so the ROM runs on it unchanged. What it changes:

- **A data buffer.** IC12, a 74LS245, sits between the bus's DATA0-7 and the card's own data lines, ID0-7. It is on
  only while one of the card's ports is addressed. Each bus data line then sees one chip, the buffer, instead of six.
- **A real-time clock.** IC15, a DS12885 with a 32.768 kHz crystal and a CR2032 cell, answers on ports P6 and P7. It
  keeps the date and time with the machine switched off. Its interrupt can reach `-INT` through JP8. The
  [real-time clock](rtc.md) page has the details.
- **The INT jumper after the gate.** Open, the card leaves `-INT` alone, so the line is free for the clock and the
  video card V4's keyboard.
- **JP10** chooses whether the port decoder works always (as on V1.1) or only while `-BUS-EN` says the CPU has the
  bus.
- **The panel at the front edge.** The DB9 faces out from the edge opposite the bus connector, beside the LEDs, with
  the switches, LCD and hex digits below. The board is 218 mm long and has four layers; V1.1 is shorter and has two.

[![I/O card V1.2, top](images/io-v1.2-render-top.png){ width="560" }](images/io-v1.2-render-top.png "Open full size")

*V1.2 as drawn, standing as it will in the machine: the bus connector at the bottom, the front edge with the DB9 at
the top.*

**V1.1 names on V1.2.** The references changed with the new drawing: IO-ADDR-HL is JP3 (HALF), IO-ADDR is JP4 (CTL
PORT), DATA-ADDR is JP5 (DATA PORT), INPUT is JP6 (IN-EN), INT is JP7 (UART INT); the UART's oscillator Y1 is OSC1
(on V1.2, Y1 is the clock's crystal); HI and LO are DS1 and DS2, the LCD X2 is DS3, the IN switch S8, RN2 is RN1.

The [full page](io.md) (section 8) lists every V1.2 change and its pre-order checks.

## 13. What is not yet confirmed

- **The chip types.** The board's design files name a 74LS06 (IC8), an XR16C550 (IC1), a 74LS244 (IC3), a 74LS138
  (IC5) and a MAX232 (IC2). The photo of the card shows a 7416 (the same open-collector inverter, rated for 15 V on
  its outputs instead of 30: no matter at 5 V), a TI TL16C550CN, an ST232, a 74HC244 and a 74HC138. IC7's marking
  cannot be read in the photo; the files give a 74LS00.
- **The UART's oscillator.** Its marking cannot be read in the photo. 1.8432 MHz is what the 38400 baud console
  implies (section 7).
- **JP1.** Two jumpers are fitted; whether straight or crossed cannot be read from the photo, and it is not recorded.
- **The switches.** Which way each lever points for the 5 V side (a 1) is not recorded.
- **The LCD.** A 1602A module is fitted; whether it has shown anything on this card is not recorded.
- **`-INT`.** That the open INT header holds the bus line low follows from the drawing (section 11); the line has
  not been measured. How the sequencer's JP3 is set is not recorded.
