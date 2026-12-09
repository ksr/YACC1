# Memory card: how it works

The memory card holds the YACC1's memory: two 32K RAM chips and one 8K ROM, which fill most of the 64K address space.
It also carries a block of jumpers that decides what each 4K block of the upper half is, and a circuit that lets the
machine start from the ROM. Because there was room, it carries two 16-bit work registers for the CPU and the
CompactFlash disk interface too. The card now fitted in the machine (since 2026-11-09) is **v2.0**.

This page explains the card with pictures. It is written for a reader who knows some logic and electronics but has
never seen the YACC1, and it starts with the machine around the card. The full theory of operation, with every
signal, pin and design-review finding, is on two other pages: [Memory card v1.3](memory.md) for the memory circuit,
and [Memory card v2.0](memory-v2.md) for what v2.0 added. The schematic is the PDF
`hardware/cards/memory/kicad/v2.0/memory-v2.0-schematic.pdf` in the repository.

Every picture on this page is a link: click it to open it full size.

[![The memory card v2.0 with its areas coloured](images/memory-v2.0-render-tinted.png){ width="560" }](images/memory-v2.0-render-tinted.png "Open full size")

*The v2.0 board (a KiCad render), standing as it does in the machine, with the bus connector at the bottom. Each
colour marks the parts that share one job; every picture on this page uses the same colours. The board was laid out
in 2026-09, before the YACC1 cards' lettering was turned to read upright with the card standing. That is why much of
the lettering here reads sideways or upside down. The board also carries the project's earlier web address,
onepagecomputer.com; later cards carry cottageworker.com.*

## 1. Where the card sits in the machine

The YACC1 is a hand-built 8-bit CPU made of 74-series logic. There is one machine. Its CPU is not one chip: it is
spread over several cards, and every card plugs into one **bus**. The bus is a [backplane](backplane-how-it-works.md) of 96-pin DIN 41612
connectors. Each connector has three rows of 32 pins, called A, B and C, so a pin is named by its row and number:
pin A18 is pin 18 of row A. Every card sees every bus line and acts on the lines it needs.

[![The memory card among the YACC1's cards on the bus](images/memory-in-the-machine.svg)](images/memory-in-the-machine.svg "Open full size")

Who does what:

- **The sequencer** (two cards) is the CPU's control unit. Each machine instruction is carried out as a short list
  of small steps, and that list is the instruction's **microcode**. The
  [sequencer memory card](sequencer-memory-how-it-works.md) holds the microcode; the
  [sequencer logic card](sequencer-logic-how-it-works.md) runs it. One **microcode step** is two clock periods: 2 µs at the YACC1's 1 MHz clock. In
  each step the sequencer logic sets the control lines: the memory read and write lines, the register loads, and so
  on. There is no clock on the bus; the only clock is on the sequencer logic card.
- **The [index registers](register-how-it-works.md)** (two cards) hold the sixteen-bit registers R0-R7. R0 is the program counter. In each step
  the microcode picks one register to put its value on the address lines ADDR0-15. So the address on the bus always
  comes from one of these registers.
- **The [ALU card](alu-how-it-works.md)** holds the accumulator and the arithmetic and logic unit.
- **The [I/O card](io-how-it-works.md)** holds the serial console (a UART), switches, LEDs and two hex displays. I/O is a separate space
  from memory: sixteen **ports**, P0-PF, chosen by four I/O address lines and their own read and write lines.
- **The [video card](video-how-it-works.md)** has its own screen RAM and its 6845 display chip. It **answers** in the block $D000-$DFFF of
  memory. A card "answers" at an address when it is the one that reads or writes the data there.
- **The memory card** answers everywhere else in memory.

When the CPU reads memory, an index register drives the address, the sequencer drives `-MEM-RD` low, the memory
card puts the byte on the data lines, and a register on another card takes it. A write is the same, with `-MEM-WR`
and the data coming from a register.

Two more lines matter to this card:

- **`-VMA`** ("valid memory address") says that the address on the bus is valid. The sequencer drives it.
- **`-BUS-EN`** says that the sequencer is ready. After power-on the sequencer copies its microcode into fast RAM,
  which takes about a minute. Until it is done, `-BUS-EN` is high and the sequencer leaves its bus lines alone.

**How to read the names.** A signal whose name starts with "-" is **active low**: it does its job when it is at 0
volts. `-MEM-RD` low means "read memory now". A number starting with "$" is hexadecimal: $8000 is 32768. The board's
lettering writes the same number as 0X8000.

**The programs.** The ROM holds **the monitor**: the program that runs at start-up and talks to the console, with
routines that other programs call. It also holds **ROM BASIC**. **Y1/OS** is the YACC1's disk operating system; it
loads into RAM from the CompactFlash card, through the card's [CompactFlash interface](cf-how-it-works.md). The **[bus tester](bus-tester-how-it-works.md)** is a card used while building the machine: it can drive
and read any bus line from a Mac, with the CPU cards taken out.

## 2. The card at a glance

<table>
<thead><tr><th></th><th>Area</th><th>Parts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ccfbf1;border:3px solid #0f766e;border-radius:3px"></span></td>
<td><b>RAM</b></td><td>IC1, IC2: 62256 (32K x 8 static RAM)</td>
<td>IC1 fills the whole lower half, $0000-$7FFF. IC2 answers in the 4K blocks of the upper half that are jumpered to RAM.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fef08a;border:3px solid #a16207;border-radius:3px"></span></td>
<td><b>ROM</b></td><td>IC13: 28C64 (8K x 8 EEPROM; an Atmel AT28C64B is fitted); JP3</td>
<td>The monitor and ROM BASIC, at $E000-$FFFF. JP3 protects it from writes.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ede9fe;border:3px solid #6d28d9;border-radius:3px"></span></td>
<td><b>Block map</b></td><td>IC7 74LS138; U$1, a block of 3 x 8 jumper pins; IC18, IC4 74ALS30; RN7, RN8; JP1</td>
<td>Splits the upper half into eight 4K blocks. A jumper gives each one to the RAM, to the ROM, or to neither.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#ffedd5;border:3px solid #c2410c;border-radius:3px"></span></td>
<td><b>Boot remap</b></td><td>IC12 74LS74; IC11 74LS157; IC3 74LS32 and three gates of IC10 74ALS00; R15</td>
<td>After a reset, makes every address read the top 4K of the ROM, until the program first uses an address of $8000 or higher.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#fce7f3;border:3px solid #be185d;border-radius:3px"></span></td>
<td><b>TMP registers</b></td><td>IC26-IC29: 74LS374 x 4</td>
<td>Two 16-bit work registers for the microcode. Not part of the memory.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#f3f4f6;border:3px solid #4b5563;border-radius:3px"></span></td>
<td><b>Buffers and glue</b></td><td>IC8, IC9 74LS244; IC5 74LS245; IC6, IC14 74LS04; one gate of IC10; IC15 74ALS11; RN5, RN6</td>
<td>Buffer the address lines, pass data between the bus and the chips, pass on the read and write lines, and select the low RAM.</td></tr>
<tr><td><span style="display:inline-block;width:1.2em;height:1.2em;background:#eedfd0;border:3px solid #78350f;border-radius:3px"></span></td>
<td><b>CompactFlash</b></td><td>IC30-IC34, J2, J3, JP2, RN9, R10-R14, the ACT LED (v2.0 only)</td>
<td>The disk interface on I/O ports P8 and P9 (section 10).</td></tr>
</tbody>
</table>

Some words used in the table and below:

- **RN** is a resistor network: several resistors in one package. RN7 holds eight resistors, one per pin it serves.
- **U$1** is simply the jumper block's reference on the board, the name the design program gave it.
- A **buffer** is a chip that passes signals through unchanged and drives them more strongly, so that the bus sees
  one load instead of several. **Glue** is the small logic between the main chips.
- One chip can hold several separate gates: IC10 has four NAND gates, three in the boot remap and one in the low-RAM
  select.

The chip types are those printed on the board. The board's parts list names most chips by function only (74*138 and
so on), so the chip fitted may be from another logic family (LS, ALS, HCT) with the same function.

## 3. The memory map

The YACC1's addresses are 16 bits wide, which gives 64K of address space. The card cuts it in two:

- **The lower half, $0000-$7FFF, is always RAM.** One 62256 (IC1) answers whenever address bit 15 is 0. There is no
  jumper for it.
- **The upper half, $8000-$FFFF, is eight 4K blocks.** A jumper per block says what each one is: the second 62256
  (IC2), the ROM (IC13), or nothing on this card. Leaving a block empty is how another card gets room in the map:
  the video card answers at $D000 because that block has no jumper here.

[![The 64K memory map, with the jumpers as set in the machine](images/memory-map.svg)](images/memory-map.svg "Open full size")

Two results of the wiring are worth knowing:

- **The ROM sees only address bits 0-12**, because it is 8K. A block jumpered to ROM therefore reads one half of the
  chip, and address bit 12 decides which. Bit 12 is 0 everywhere in $E000-$EFFF and 1 everywhere in $F000-$FFFF. So
  $E000 gets the chip's first 4K (BASIC) and $F000 its second 4K (the monitor). That is why the ROM's contents are
  assembled to start at $E000.
- **The high RAM sees address bits 0-14**, so the $8000 block is its first 4K and the $C000 block its fifth. Its last
  three 4K blocks (its own bytes $5000-$7FFF) would answer at $D000-$FFFF. They are never used, because those
  addresses belong to the video card and the ROM.

The [Memory map](../programming/MEMORY-MAP.md) page shows how the software uses the RAM: the monitor's stack at
$0C00-$0EFF and its variables from $0F00, Y1/OS from $1000, and programs from $5000.

## 4. Following an address

The card must turn each address into one **chip select**. A chip select is the input that tells a memory chip "this
access is for you". Here all of them are active low: a chip takes part only while its select is at 0.

One more line takes part: `-VMA`. The card selects a chip only while `-VMA` is low, so no chip is selected while the
address is not valid. At present the microcode holds `-VMA` low in every step (section 7 says why), so in practice it
is always low.

Here are three addresses, followed through the card's address decoding:

[![Three addresses followed through the decode](images/memory-address-walk.svg)](images/memory-address-walk.svg "Open full size")

- **Address bit 15 picks the half.** If it is 0, the low RAM is selected, and the block logic plays no part.
- **In the upper half, bits 14-12 pick the block.** A decoder turns the three bits into eight separate outputs, one
  per 4K block. Exactly one output is low: the one for the block the address is in.
- **The jumper passes that output on to the RAM side or the ROM side.** Each block's output goes to its own jumper
  position. A jumper joins it to the ROM's select or to the high RAM's select.
- **No jumper, no select.** A block without a jumper selects neither chip. The card then stays off the data lines, so
  another card can answer there.

The chips that do this are in section 6.

## 5. The jumpers

[![The jumpers as set in the machine](images/memory-jumpers.svg)](images/memory-jumpers.svg "Open full size")

**U$1** is a block of 3 x 8 pins. On the card standing in the bus, it is at the left edge beside the ROM. Its eight
rows are the eight blocks, with $F000 at the top and $8000 at the bottom. Its three **columns** are:

- in the middle, the decoder's eight outputs, one per row;
- on the left, the ROM column: eight pins that lead to the ROM's select;
- on the right, the RAM column: eight pins that lead to the high RAM's select.

A jumper joins a middle pin to its left or right neighbour. In the machine seven jumpers are fitted (checked with the
bus tester on 2026-11-09):

| Block | Jumper | Result |
|---|---|---|
| $8000, $9000, $A000, $B000, $C000 | to RAM | 20K of high RAM (IC2) |
| $D000 | none | free for the video card |
| $E000, $F000 | to ROM | BASIC and the monitor (IC13) |

**JP1** chooses what drives the decoder's third enable input. On 1-2 the upper half is decoded only while `-BUS-EN` is
low, that is, once the sequencer is ready. On 2-3 it is decoded always. With JP1 left open, nothing from $8000 up is
ever selected: the open input reads as 1, which switches the decoder off. In practice the two positions differ only
in the minute after power-on, while the sequencer loads its microcode: on 1-2 the upper half stays quiet then. Once
the machine runs, both behave the same. A jumper is fitted in the machine, but its position has not been noted.

**JP3** decides whether the ROM can be written. On 2-3 (PROTECT, fitted) the ROM's write input is held high, so the
ROM can only be read. On 1-2 (WRITE) the ROM gets the same buffered write signal as the RAMs, as on the earlier v1.3
card. Nothing in the machine writes to the ROM (it is programmed in a separate programmer), so the jumper stays on
PROTECT.

**JP2** belongs to the CompactFlash section (section 10). It is left open.

## 6. Inside the card

[![Block diagram of the memory card v2.0](images/memory-block-diagram.svg)](images/memory-block-diagram.svg "Open full size")

The picture follows the signals from the bus connector on the left to the memory chips on the right. Blue is
address, green is data, red is control and the chip selects. The coloured boxes use the area colours of section 2.

**The address path.** IC8 and IC9 (74LS244), which are always enabled, buffer ADDR0-15. The buffered copies are
called BADDR0-15 ("B" for buffered). Bits 0-11 go straight to the chips. Bits 12-15 go through IC11, a 74LS157. That
chip is a **multiplexer** (mux): a switch with two inputs per bit and one select line that picks which input reaches
the output. Normally it lets the address bits through unchanged. While the boot remap is active it puts out 1111
instead (section 7). From here on, bits 12-15 after the mux are the **mapped** address, and the same bits before it
are the **raw** address. The mapped BADDR12-14 go to the chips and to IC7; the mapped BADDR15 goes to IC7 and to the
low-RAM select.

**The block decode.** IC7 is a 74LS138, a 3-to-8 decoder: the three mapped bits 14-12 make one of its eight outputs,
Y0-Y7, go low ($8000 = Y0 ... $F000 = Y7). It has three enable inputs, and all three must agree: G1 is the mapped
BADDR15 (high in the upper half), G2A is `-VMA` (low), and G2B comes from JP1 (low). Each output goes to the middle
column of U$1.

The ROM column and the RAM column each have eight pins. Each pin is **pulled up**: a resistor in RN7 (ROM column) or
RN8 (RAM column) holds it at 1 unless something pulls it to 0. Each pin also goes to its own input of an 8-input NAND
gate: IC18 for the ROM column, IC4 for the RAM column. Follow the $F000 block:

1. The address is in $F000-$FFFF, so IC7's Y7 goes to 0.
2. The jumper joins Y7 to the ROM column's top pin, which goes to 0.
3. One input of IC18 is now 0, so the NAND's output goes to 1.
4. An inverter in IC6 turns that 1 into 0: `-ROM-CS`, the ROM's chip select, is low.

**The chip selects.** There are three, and at most one is low at any time:

| Select | Chip | Made by | Low when |
|---|---|---|---|
| `-LO-RAM` | IC1 | IC14 inverts BADDR15, IC14 inverts `-VMA`, then NAND gate A of IC10 | BADDR15 = 0 and `-VMA` low |
| `-HI-RAM` | IC2 | IC7, a jumper to the RAM column, IC4, an inverter in IC6 | BADDR15 = 1, `-VMA` low, JP1 enables IC7, and the block is jumpered to RAM |
| `-ROM-CS` | IC13 | IC7, a jumper to the ROM column, IC18, an inverter in IC6 | BADDR15 = 1, `-VMA` low, JP1 enables IC7, and the block is jumpered to ROM |

The chip selects are made on this card and stay on it; they are not bus signals.

**The data path.** The memory chips are 8 bits wide. They sit on the low byte of the 16-bit data bus, DATA0-7;
DATA8-15 never reach them. One 74LS245, IC5, sits between the bus and the chips' data pins (BDATA0-7):

- Its direction pin is `-MEM-RD`. When it is low (a read), IC5 drives the bus; when it is high, IC5 drives the chips.
- Its enable comes from IC15, a 3-input AND of the three chip selects. The selects are active low, so the AND output
  is low, which switches the 245 on, only while one of this card's chips is selected. In a block with no jumper the
  245 stays off and leaves the data bus free for whichever card answers there.

**16-bit values in 8-bit memory.** A 16-bit word takes two bytes, at two addresses one after the other. The YACC1
stores the high byte first: a store of $1234 at $5000 writes $12 to $5000 and $34 to $5001. The microcode moves the
two bytes over DATA0-7 one at a time.

**The read and write lines.** IC6 passes `-MEM-RD` through two inverters to every chip's output enable (`-OE`), and
`-MEM-WR` the same way to the write enable (`-WE`) of IC1 and IC2. This only strengthens the signals; it makes no
decision. Which chip responds is decided by the chip selects alone. The ROM's `-WE` comes from the same buffered
write signal, through JP3 (section 5).

## 7. Starting up: the boot remap

When the YACC1 is reset, its program counter starts at $0000. But $0000 is RAM, which holds nothing useful at
power-on, and the monitor ROM is at $F000. The card solves this with a flip-flop and a mux: during the first
instruction after reset, every address reads the ROM.

[![The memory map just after reset and after the first access at $8000 or above](images/memory-boot-remap.svg)](images/memory-boot-remap.svg "Open full size")

- **IC12A** (one half of a 74LS74) is the FORCE-ROM flip-flop. The bus `-RESET` line drives its **preset** input,
  the input that forces the flip-flop to 1. So a reset forces FORCE-ROM to 1. Its D input is tied to 0, so the first
  clock edge clears it, and it stays clear until the next reset.
- **IC11** (74LS157) is the mux on address bits 12-15. While FORCE-ROM is set it puts out 1111, so every address
  lands in the $F000 block, which is jumpered to ROM. Low RAM is not selected, because its select uses the mapped
  bit 15, which is now forced to 1.
- **The clock for IC12** is made by IC3 and IC10. It rises when the raw address bit 15 is 1 while `-VMA` and
  `-BUS-EN` are both low. In plain words: the first **bus cycle** (one memory access) that uses an address of $8000
  or above clears FORCE-ROM. It has to be the raw bit: the mapped bit is forced to 1 while FORCE-ROM is set, so the
  flip-flop would clear itself at once.

The monitor is written with this in mind. Its first instruction, at $F000 in the ROM, is `BR $F003`: a branch to the
next instruction, three bytes on. After the reset, the CPU believes it is at $0000, but the bytes it fetches come
from the ROM's $F000. The branch sends it to $F003. That is the first address with bit 15 set, so FORCE-ROM clears.
From then on the CPU's own address agrees with where it is really running.

[![The start-up sequence in five steps](images/memory-boot-sequence.svg)](images/memory-boot-sequence.svg "Open full size")

The elegant part is step 4: when FORCE-ROM clears, nothing visible changes, because $F003 is in the ROM in both maps.

**R15, the pull-down on ADDR15.** R15 (470 Ω from ADDR15 to ground) holds the line low whenever nothing drives it,
so only a real 1 on ADDR15 can clear FORCE-ROM. v2.0 is the first version to have it. The microcode still holds
`-VMA` low in every step, which keeps a register driving the address lines all the time. That is an older safeguard
against the same problem, and it is still in place. The full story is in section 4.1 of [the v1.3 page](memory.md).

## 8. A read and a write

The memory needs about 150-250 ns from address and read signal to data (the ROM is the slowest part). A microcode
step is 2 µs, so there is time to spare. What matters is the moment at which the receiving register captures the
data.

Two words for that moment. Each register has a **load strobe**: a line that goes low for a short time to say "take
the data now". The **leading edge** of an active-low strobe is its falling edge, where it goes low. The **trailing
edge** is its rising edge, where it goes high again.

[![A memory read cycle](images/memory-read-cycle.svg)](images/memory-read-cycle.svg "Open full size")

**A read.** The address is on the bus, and the chip select follows it. The sequencer drives `-MEM-RD` low. IC6 passes
it to every chip's `-OE`, IC5 switches to drive the bus, and the selected chip's byte appears on DATA0-7 within the
step. Most registers that are loaded from memory (the instruction register, TMP, the accumulator) are built from
74LS374 flip-flops. They capture what is on the bus at the leading (falling) edge of their load strobe. So the
microcode loads the register in the step after the read step, and it keeps `-MEM-RD` low through that step and the
one after it. At the register's edge `-MEM-RD` is still low, so the byte is still on the bus. The picture is drawn from
one instruction, LDTI, in the microcode loaded in the machine (the tree's newer microcode, not yet loaded, ends the
read one step earlier).

[![A memory write cycle](images/memory-write-cycle.svg)](images/memory-write-cycle.svg "Open full size")

**A write** takes three steps. In the set-up step the address and the data (from a register or the accumulator) are
put on the bus, and the card makes the chip select. In the strobe step `-MEM-WR` is low. In the hold step the address
and data are kept unchanged. A 62256 takes the byte at the rising edge of its `-WE`, at the end of the strobe step,
with the address and data steady both before and after that edge. Because `-MEM-RD` stays high throughout, IC5
passes the bus to the chips.

## 9. The TMP registers

Two 16-bit registers, **TMP0** (IC26 low byte, IC27 high byte) and **TMP1** (IC28, IC29), built from four 74LS374
octal flip-flops connected to all sixteen data lines. They have nothing to do with the memory decode: they are here
because the card had the room. The microcode uses them as work space: the second number in the ALU's arithmetic, the
return address during a subroutine call, and temporary storage for the PUSHR and POPR instructions (which save a
register on the stack and restore it).

Each bit's input and output are tied to the same data line, the usual way to connect a register to a bus. Two
strobes control each register:

| Strobe | What it does |
|---|---|
| `-TMP-REG-LD0`, `-TMP-REG-LD1` | IC14 inverts it to clock the 374s. The register takes DATA0-15 at the leading (falling) edge of the strobe. |
| `-TMP-REG-RD0`, `-TMP-REG-RD1` | The 374s' output enable. The register drives all sixteen data lines while it is low. |

Because they load at the leading edge, the value must already be on the bus when the load strobe falls. This is the
same rule as for a read.

## 10. The CompactFlash section

v2.0 also carries the disk interface that was first designed as a separate CompactFlash card (never ordered). Five chips (IC30-IC34)
form two I/O ports: P8, a latch that selects one of the disk's registers, and P9, which carries the data. They have
their own 74LS245 to DATA0-7. Their signals go to a 40-pin header, J2. A short ribbon cable runs from there to a
CF-to-IDE adapter, mounted on two 15 mm standoffs above the top right corner of the card. J3 feeds the adapter its
power. JP2 would put +5 V on pin 20 of the IDE header, which some adapters need; it is left open. The ACT LED
flickers during every access to port P9.

The memory side and the disk side share nothing but the bus connector and the power. The Y1/OS operating system boots
from this disk. It is explained with pictures in [CompactFlash interface: how it works](cf-how-it-works.md); the full description is on the [CompactFlash](cf.md) page.

## 11. The bus signals the card uses

<table>
<thead><tr><th>Group</th><th>Signal</th><th>Bus pins (row and number)</th><th>On the card</th></tr></thead>
<tbody>
<tr><td rowspan="2" style="border-left:5px solid #2563eb"><b>Address</b></td>
<td>ADDR0-15</td><td>A3-A18</td><td>buffered by IC8 and IC9; bits 12-15 through the boot mux IC11</td></tr>
<tr><td>ADDR15, raw</td><td>A18</td><td>also helps make the FORCE-ROM clock; R15 pulls it down</td></tr>
<tr><td rowspan="2" style="border-left:5px solid #15803d"><b>Data</b></td>
<td>DATA0-7</td><td>A19-A26</td><td>the memory chips through IC5; the low byte of TMP0 and TMP1; the CompactFlash section</td></tr>
<tr><td>DATA8-15</td><td>A27-A30, B3-B6</td><td>the high byte of TMP0 and TMP1 only</td></tr>
<tr><td rowspan="6" style="border-left:5px solid #dc2626"><b>Control</b></td>
<td><code>-MEM-RD</code></td><td>B23</td><td>every chip's output enable (through IC6); IC5's direction</td></tr>
<tr><td><code>-MEM-WR</code></td><td>B24</td><td>the RAMs' write enable (through IC6), and the ROM's write enable through JP3</td></tr>
<tr><td><code>-VMA</code></td><td>C12</td><td>enables IC7 and the low-RAM select; one of the signals that make the FORCE-ROM clock</td></tr>
<tr><td><code>-BUS-EN</code></td><td>C28</td><td>one of the signals that make the FORCE-ROM clock; IC7's third enable when JP1 is on 1-2</td></tr>
<tr><td><code>-RESET</code></td><td>C30</td><td>sets FORCE-ROM</td></tr>
<tr><td><code>-TMP-REG-LD0/1</code>, <code>-TMP-REG-RD0/1</code></td><td>B27-B30</td><td>load and read TMP0 and TMP1</td></tr>
<tr><td style="border-left:5px solid #78350f"><b>I/O</b></td>
<td>IO-ADDR0-3, <code>-IO-RD</code>, <code>-IO-WR</code></td><td>C7-C10, B25, B26</td><td>the CompactFlash section only (ports P8 and P9)</td></tr>
<tr><td style="border-left:5px solid #6b7280"><b>Power</b></td>
<td>VCC, GND</td><td>A2, B2, C2, A31, B31, C31 / A1, B1, C1, A32, B32, C32</td><td>power for every chip, through a VCC plane and a GND plane inside the 4-layer board</td></tr>
</tbody>
</table>

A pin such as A18 is a connector pin, row A, pin 18; it is not an address line. The pin numbers are from section 2 of
the v1.3 page and from [The bus](../system/BUS.md), which describes every line.

## 12. Testing

On 2026-11-09 the card passed the bus tester's checks of the boot remap, the ROM, the block map, the TMP registers and
all of the RAM. With the CPU cards back in, the machine passed its 15 bench tests. The details and the logs are on
the [machine's state](../system/MACHINE.md) page.
