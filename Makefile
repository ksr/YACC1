# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

# YACC1-D top level — builds every C tool and runs every proof.
#   make            build emulator, assembler, the C twin of the C compiler (software/compiler/c), microcode generator,
#                   disassembler, uBASIC, vector generator
#   make check      audit the tree + rebuild firmware/microcode/sketches and diff against the committed images,
#                   then run the C compiler's test programs on the emulator (tests/compiler/run.py), compare
#                   y1cc.py with its C twin and with the multi-pass compiler over the whole corpus (tests/compiler/
#                   twin.py, also --16, --chain, --chain16), and size the passes against Y1/OS (tests/compiler/passes.py);
#                   the Y1/OS sessions, the native assembler against the host one and under Y1/OS (tests/asm/run.py --target),
#                   the disassembler /BIN/DISASM reassembled byte for byte over the same corpus, the programs and the ROM
#                   (tests/disasm/run.py),
#                   C compiled, assembled and run under Y1/OS by the native compiler and assembler (tests/native/run.py),
#                   the toolchain rebuilding itself natively, twice, byte-identical (tests/native/selfhost.py)
#                   the ROM's video unit and Y1/OS's video command on both emulators' card model (tests/video/emu.py),
#                   the video card V1.4's PS/2 keyboard as the ROM's console input, and no read of its ports on the
#                   cards without it, on both emulators (tests/video/kbd.py),
#                   the video card at gate level (y1ucemu -G) against that model and without each bench rework (tests/video/gate.py),
#                   the proposed graphics overlay's model in vidsim (tests/video/overlay_check.py),
#                   the microcode's memory and I/O strobes as the video card's timing check assumes them (tests/video/bus_records.py),
#                   the video card V4's netlist: every pin accounted for, the text-only build (hardware/cards/video/kicad/v4.0/v40_netlist.py),
#                   and run as a circuit with the parts' data-sheet delays at eight corners (tests/video/v40_netsim.py),
#                   the same for the V4.1, the V4 with the second card's headers, and a model of a second card at them
#                   (hardware/cards/video/kicad/v4.1/v41_netlist.py, tests/video/v41_netsim.py),
#                   both again from every power-up state, with the PS/2 section's flags (tests/video/v4_powerup.py),
#                   the video card V1.4's bus side as a circuit at four corners: the ports PD / PE, FULL, BUSY, -INT,
#                   the ATmega's reset and the V1.3 window's selects, with 30 wiring faults (tests/video/v14_netsim.py),
#                   the I/O card V1.2's circuit: its own checks, and every connection it keeps from the built V1.1 card's
#                   board file (hardware/cards/io/kicad/v1.2/io12_netlist.py),
#                   that card's clock chip in both emulators: the model on its own, and from a YACC1 program
#                   (tests/io/rtc/run.py),
#                   the I/O card's front panel on the microcode emulator - the LEDs, the TIL311s, the switches and the
#                   HD44780 LCD: the model on its own, and from a YACC1 program (tests/io/panel/run.py),
#                   that card run as a circuit from its board file, the tests checked with 149 wiring faults, and the ROM and
#                   YACC1 programs on the microcode emulator with the circuit as their I/O card (tests/io/gate/run.py),
#                   Kermit transfers between /BIN/KERMIT and tools/y1kermit.py over a pty on both emulators (tests/kermit/run.py)
#                   the debugger: y1ucemu's debug server and software/y1dbg, scripted and its UI in a pty (tests/y1dbg/run.py)
#   make cc-test    just the compiler tests (on both emulators) and the twin comparisons (y1cc.c, the passes)
#   make os-test    Y1/OS sessions on both emulators (tests/os/run.py)
#   make disasm-test  /BIN/DISASM's round trip: disassemble, reassemble with RC/asm, compare (tests/disasm/run.py, ~20 s)
#   make native-test  the native compiler under Y1/OS on both emulators (tests/native/run.py; --all-uc: ~20 min)
#   make selfhost   the full native self-host (also in check): under Y1/OS on the instruction-level emulator the nine
#                   passes, /BIN/ASM and /BIN/CC compiled and assembled natively, byte-identical to the host builds,
#                   then again with the natively built tools - the fixed point (tests/native/selfhost.py, ~30 s)
#   make srcmake    the disk's /SRC built by /BIN/MAKE under Y1/OS (cd /SRC, make, make install), every program
#                   byte-identical to the host build (tests/native/srcmake.py, ~20 s; also in check)
#   make mkdisk     Y1/OS rebuilds itself onto a new disk on drive 1 (make, make install, make clean, mkdisk) and boots
#                   from it; every file against os/disk.img (tests/native/mkdisk.py; also in check)
#   make speed      where the time goes in `make` in the disk's /src/os/commands, in clocks (tools/speed.py, docs/system/SPEED.md)
#   make asm-test   the native assembler /BIN/ASM against the host assembler over the tree's sources, then under Y1/OS on
#                   both emulators (tests/asm/run.py --target)
#   make bom        regenerate docs/bom/ (bills of material per card + consolidated) from the active Eagle schematics (tools/gen_bom.py)
#   make clean
TOOLS = software/emulator software/ucemu software/assembler software/compiler/c firmware/microcode/ucode-generator2 software/disassembler/disasm2 \
        software/ubasic-c/ubasic-master "tests/bus-tester-scripts/Gen Test Vectors/gen test vectors"
all:
	@python3 tools/layout_links.py
	@for d in $(TOOLS); do echo "== $$d"; $(MAKE) -s -C "$$d" all || exit 1; done
check:
	python3 tools/audit_tree.py
	python3 tools/author_headers.py --check
	python3 tools/verify_firmware.py
	python3 tools/verify_embedded.py
	python3 tools/verify_processing.py
	$(MAKE) -s -C software/assembler check
	$(MAKE) -s -C firmware/microcode/ucode-generator2 check
	python3 tests/compiler/run.py
	python3 tests/compiler/twin.py
	python3 tests/compiler/twin.py --16
	python3 tests/compiler/twin.py --chain
	python3 tests/compiler/twin.py --chain16
	python3 tests/compiler/passes.py
	python3 tests/ucemu/run.py
	python3 tests/ucemu/undefined.py
	python3 tests/ucemu/prologue.py
	python3 tests/ucemu/idle.py
	python3 tests/ucemu/hold.py
	python3 tests/y1dbg/run.py
	python3 tests/os/run.py
	python3 tests/asm/run.py --target
	python3 tests/ybasic/run.py
	python3 tests/disasm/run.py
	python3 tests/native/run.py
	python3 tests/native/selfhost.py
	python3 tests/native/srcmake.py
	python3 tests/native/mkdisk.py
	python3 tests/native/clocks.py
	python3 tests/native/errors.py
	python3 tests/monload/run.py
	python3 tests/y1term/run.py
	python3 tests/kermit/run.py
	python3 tests/bench/run.py
	python3 tests/cfcard/run.py
	python3 tests/io/rtc/run.py
	python3 tests/io/panel/run.py
	python3 tests/video/emu.py
	python3 tests/video/kbd.py
	python3 tests/video/asm/run.py
	python3 tests/video/gate.py
	python3 tests/video/overlay_check.py
	python3 tests/video/bus_records.py
	python3 hardware/cards/video/kicad/v4.0/v40_netlist.py
	python3 tests/video/v40_netsim.py
	python3 hardware/cards/video/kicad/v4.1/v41_netlist.py
	python3 tests/video/v41_netsim.py
	python3 tests/video/v14_netsim.py
	python3 tests/video/v4_powerup.py v4.0
	python3 tests/video/v4_powerup.py v4.1
	python3 hardware/cards/io/kicad/v1.2/io12_netlist.py
	python3 tests/io/gate/run.py
	python3 tests/sequencer/run.py
	python3 tests/assembler/romcount/run.py
	python3 tests/assembler/romdiag/run.py
cc-test:
	python3 tests/compiler/run.py
	python3 tests/compiler/twin.py
	python3 tests/compiler/twin.py --chain
	python3 tests/ucemu/run.py
	python3 tests/ucemu/undefined.py
	python3 tests/ucemu/prologue.py
	python3 tests/ucemu/idle.py
	python3 tests/ucemu/hold.py
os-test:
	python3 tests/os/run.py
asm-test:
	python3 tests/asm/run.py --target
disasm-test:
	python3 tests/disasm/run.py
native-test:
	python3 tests/native/run.py
selfhost:
	python3 tests/native/selfhost.py
srcmake:
	python3 tests/native/srcmake.py
mkdisk:
	python3 tests/native/mkdisk.py
speed:
	python3 tools/speed.py
clean:
	@for d in $(TOOLS); do $(MAKE) -s -C "$$d" clean; done
kicad:
	python3 tools/eagle_to_kicad_all.py
isa:
	python3 tools/ucode_wavedrom.py --all
bom:
	python3 tools/gen_bom.py
.PHONY: all check clean kicad isa bom cc-test os-test asm-test disasm-test native-test selfhost srcmake mkdisk speed
