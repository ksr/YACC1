# software — host-side toolchain (runs on the Mac)

| Folder | What | Status |
|---|---|---|
| `assembler/` | RC/asm v2.2 (Michael H. Riley), YACC1 port: `asm.c asmcmds.c support.c mstrings.*`, `yacc1.def` (the ISA table), `rcasm.rc`, manual `asm.txt/asm.doc`; the unmodified upstream kept privately (`upstream/README.md`). Not in the public copy: `software/assembler/` is left out of it (`tools/public/README.md`, choice `rcasm`) | `make`; `make check` reproduces the burned firmware |
| `opcodes.h` | the opcode table shared by the emulator, the disassembler and the microcode generator | 2024-06-19; BRUR $AD added 2026-09-22 |
| `emulator/` | the C emulator, reference model of the ISA (`-m/-f` options added 2026-06) | `make`; double-click runs the burned ROM |
| `disassembler/disasm2/` | microcode disassembler for the 64-step Generator2 format | `make`; `./disasm2 [opcode…]`, finds the image relative to itself |
| `ubasic-c/` | the C uBASIC (Adam Dunkels) the assembly BASIC was ported from; `ubasic-master-orig/` = upstream | `make`; `./ubasic [FILE]`, interactive without a file |
| `cfmodel.h` | the CompactFlash interface model both emulators share (ports P8 select / P9 data, 8-bit True IDE, `-c disk.img`) | 2026-09-22 |
| `ucemu/` | **y1ucemu** (2026-09-22), the microcode-level emulator: steps the control store the sequencer holds through a model of every card (like P8X's p8xemu); bus-fight detection; its README lists what it found (H-1, H-2 real; two compiler bugs) | `make`; `python3 tests/ucemu/run.py` (14/14) |
| `gatemodel/` | **gatemodel** (2026-10-11): cards at gate level from their KiCad netlists, the bench reworks as netlist edits; generates `ucemu/videogate.h`, the video card V1.0's bus path for `y1ucemu -G` (`docs/cards/video.md` section 9) | `python3 software/gatemodel --describe`; `python3 tests/video/gate.py` |
| `y1dbg/` | **y1dbg** (2026-10-11), the debugger for y1ucemu: `y1ucemu -D` serves a line protocol, this Python front end (curses UI with the live video screen, registers, code, the UART console; the same commands in scripts) drives it | `python3 software/y1dbg`; `python3 tests/y1dbg/run.py` |
| `compiler/` | **y1cc** (2026-09-22), a C cross-compiler (Python): p8cc's C subset → YACC1 assembly for `assembler/`; `lib/y1lib.c`; its README explains the code model | `python3 y1cc.py prog.c`; `make cc-test` runs `tests/compiler/` on the emulator (12/12) |

Every tool has a plain `Makefile` (2026-09-20; they include `mk/sdk.mk`, which falls back to an older macOS SDK when the default one no longer links, as macOS 27's did with Xcode 17 on 2026-09-22; the NetBeans-generated one is kept as `Makefile.netbeans`, `nbproject/` too) and
the top-level `Makefile` builds them all (`make`) and runs every proof (`make check`). All six binaries can be started by a
Finder double-click: they locate their inputs/outputs relative to the executable, not the working directory.
They still use the relative include paths of the old `Software/` tree; `tools/layout_links.py` creates three symlinks
(`firmware/opcodes.h`, `software/disassembler/yaccsignaldefine.h`, `software/disassembler/ucode-Generator2`) so they
build UNCHANGED here. Verified 2026-09-20 (`make check`): all six compile; the assembler reproduces the burned ROM and ucode-generator2 regenerates
`test.hex` byte-identical. Deliberate source edits are listed in `tools/patched_files.txt`.

Firmware sources (monitor, BASIC, ROM images, microcode) live under `firmware/`, not here. The 2021 16-bit
experiment (Assembler-16, emulator-16) was deleted 2026-09-20.

---
*Public copy: `software/assembler/` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
