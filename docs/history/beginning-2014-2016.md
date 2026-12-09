# The beginning, 2014-2016

*How YACC1 started: the first notes, guesses and decisions, June 2014 to May 2016. The machine described in the rest of
this site grew from them; much changed on the way (the 16-bit registers, the 64K memory map, the microcoded sequencer
as built).*

## Why build a CPU (12 June 2014)

I have been thinking about a custom CPU project for a very very very long time, something like the past 40 years to be
exact. The idea started when I first started dabbling with TTL chips. Back then I had no idea how to proceed, i knew
some sort of instruction decoder, sequencer, ALU were needed but not long after first dreaming about the idea of
building a CPU the RCA 1802 showed up and that stole all my attention. I will leave out the details but I have never
stopped thinking about a custom CPU project and every once in a while when a new website pops up dedicated to a new
custom CPU ( I have [a small list here](https://cottageworker.com/custom-cpu-projects/) ) I once again would get the
bug. Time to take another run at it.

### The criteria

- This is an MVP (Yes I am dreaming about future projects but lets see how this goes)
- Open, all designs will be available for anyone to use
- Simple, Simple, Simple, therefore 8 bits for data and addressing (yep only 256 x 8 memory)
- Must fit on one PCB, all through hole.
- Minimal magic, basic TTL chips, no FPGAs and possibly even nothing as fancy as a ALU chip (although single PCB
  trumps this requirement)
- Does not need to to be compatible with anything past, present, or future
- Function is more important than optimization
- Test ideas but avoid 'kitchen sink' phenomenon

## First guesses (June 2014)

### Basic architecture (12 June)

Here is a first guess at the architecture of the YACC 1

- Four general purpose 8-bit registers R0-R3
- 8-bit Accumulator
- 8-bit Program Counter
- 256 bytes x 8 bits memory
- 256 I/O locations
- All Instructions are either 8 bits long with immediate and direct addressing modes requiring a 2nd 8-bits

![The first block diagram, June 2014](images/2014-cpu-002.png)

### Instruction set (12 June)

This is a total guess

**Bit 7 = 1**

These are the 8 two register instructions where:<br>
Bit[6:4] are instruction code<br>
Bit[3:2] are destination register, Bit[1:0] are source register

```
MOV Rx Ry    1000 xx yy  Cop
ADD Rx Ry    1001 xx yy
SUB Rx Ry    1010 xx yy
             1011 xx yy
             1100 xx yy
             1101 xx yy
             1110 xx yy
             1111 xx yy
```

**Bit 7 = 0, Bit 6 = 1**

These are the 16 one register operations where:<br>
Bits[5:2] are the the instruction code<br>
Bits[1:0]are the register

**Bit 7 = 0, Bit 6 = 0**

These are the 64 no register operations where:<br>
Bits[5:0] are the instruction code

\*\*\*\* This might be further divided into one and two byte instructions

| Instruction | Hex | Description | Operands | Implemented |
|---|---|---|---|---|
| MOV Rd Rs | 1000 XX YY | Copy contents of Rs (source) to Rd (destination) | XX,YY = Register Number: 00 - Register 0, 01 - Register 1, 10 - Register 2, 11 - Register 3 | No |
| Add Rd Rs | 1001 XX YY | Add contents of Rs to Rd | | no |
| Sub Rd Rs | 1010 XX YY | | | no |
| AND Rd Rs | 1011 | | | no |
| OR Rd Rs | 1100 | | | no |
| XOR Rd Rs | 1101 | | | no |
| NAND Rd Rs | 1110 | | | no |
| NOR Rd Rs | 1111 | | | no |

### Possible parts (13 June)

- All registers should be edge triggered and tri state output (or buffered with a tri-state buffer)
- 8-bit Registers R0-R3 and Accumulator 74374
- Program Counter 74163
- Memory 6116 (2k x 8) - Add a page register?
- Microcode memory? (How wide)
- Microcode Sequencer?

### Sequencer control signals (13-17 June)

A list of control signals the sequencer needs to drive (work in progress).

For each general purpose register

- Load Register
- Enable Register Output

X  4 general purpose registers = 8 signals

Program Counter

- Output Address - Connect PC to address bus
- Increment PC - Increment the current value of the PC by 1
- Load PC - Load the current value on the data bus into the program counter (jump instruction)

= 3 signals

Index Register (used for Register based memory access)

Memory Control

I/O Control

ALU Control

Control signals for each of the 4 general purpose registers:

![Control signals for each of the 4 general purpose registers](images/2014-cpu-003.png)

Signals required to control program counter:

![Signals required to control program counter](images/2014-cpu-004.png)

Signals to read and write RAM & I/O:

![Signals to read and write RAM & I/O](images/2014-cpu-006.png)

### Addressing modes (17 June)

- Opcode
- Opcode Rx
- Opcode Value
- Opcode [Rx] register points to memory location with data
- Opcode [M] Memory location points to memory location with data

## A new block diagram (19 April 2015)

Added

1) stack pointer to support call/return and interrupts
2) branch register for conditional branching

![The 2015 block diagram: PC and branch register, stack pointer](images/2015-cpu-v1-002.png)

## YACC1 in Logisim (19 April 2015)

This is a working but not fully tested working model of YACC1 in Logisim

![The 2015 Logisim model of YACC1](images/2015-logisim.png)

## The bus connector (1 May 2016)

Yacc1 will be a multi-board system requiring a motherboard, really more of a basic bus-board, for cards to plug into.
For my previous 1802 projects single row breakaway headers with a simple bus-board made of either Veroboard or a simple
PCB had all the pins, a grand total of 3X, required. This custom cpu project will require far more interconnects so I
ended up selecting DIN 41612 3 x 32 connectors. They physically strong and will withstand the repeated insertions and
removals while at the same time quite cost effective.

The bus as built: [the backplane](../cards/backplane.md).

## Files

- The 2014 slides: `archive/gen1-2015-2018/YACC1A1/Doc/YACC/CPU.key`, `CPU/CPU.001-004.jpg`, `CPU.005-007.jpg`.
- The 2015 slides: `archive/gen1-2015-2018/YACC1A1/Doc/YACC/CPU-v1.key`, `CPU-v1/CPU-v1.001-009.jpg`.
- The opcode sheet of 2015: `archive/gen1-2015-2018/YACC1A1/Simulation/z-old/Opcodes Yacc1 - Sheet1.pdf`.
- The 7400-series Logisim libraries: `archive/gen1-2015-2018/YACC1A1/Simulation/Libraries/`.
