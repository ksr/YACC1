# tests/video — video card tests

`emu.py` (2026-09-25, in `make check`): the ROM's video unit (probe, the `V` command, mirroring with a scroll, the absent
card) and Y1/OS's `video` command on both emulators, whose card model (`software/videomodel.h`) prints the screen with `-V`;
the screen is compared with a Python model of the driver. The bench scripts below drive the real card.

**Video bring-up (2026-10-10)**: `docs/procedures/VIDEO-BRINGUP.md` is the plan. `crtc_regs.py` (the 6845's register
path through the tester), `crtc_picture.py` (a picture with the CPU out), `asm/` (the CPU programs `vram`, `crtcreg`,
`testcard`, `vstress`, `estrobe` as `.asm` and ready-built `.img`; `asm/run.py` checks them on the microcode emulator, in
`make check`); `tools/vidsim.py` draws what the card shows.

`gate.py` (2026-10-11, in `make check`): the card at gate level, `y1ucemu -G REV` (`docs/cards/video.md` section 9).
`software/ucemu/videogate.h` is current; with the card as fitted (`v1.0`) the monitor's video unit, Y1/OS's `video` and
the programs in `asm/` give the same console output, screen, CRTC registers, step counts and disk as the behavioural
card, with 0 bus events (`crtcreg`'s two latch reads aside: floating inputs); without the RS fix (`v1.0-no-rs`) and with
the socket empty (`v1.0-no6845`) `crtcreg` fails as the fix document predicts; without the +5V wire (`v1.0-no-5v`) a
write to $9010 lands at $D010, the 2026-09-18 fault; the wrong fix (`v1.0-a0fix`) is a fight at $D801. About 50 s.


`v4_powerup.py [v4.0|v4.1]` (2026-11-25, in `make check`, about a minute each): the V4's netlists with every flip-flop
starting at 0, at 1 and unknown and the dot counter at 0 and 15, through -RESET, and then the runs of the two below; an
unknown clock, clear, preset or enable after -RESET is a failure. The PS/2 section's latches and FULL and BUSY are in
it, the ATmega's program is not. `--faults`: 12 wiring faults that some start must show.

`v40_netsim.py` (2026-11-12, in `make check`, about two minutes): the video card V4's netlist
(`hardware/cards/video/kicad/v4.0/v40_netlist.py`) run as a circuit, gate for gate, with the parts' data-sheet delays
at eight corners; the 6845 a model that steps a script of counts, the bus a model of the microcode's strobes started at
every phase of the dot counter. Its simulator and part models are `netsim.py` (first written for the V3 design's check, removed with that design on 2026-11-18); `bus_records.py` checks that the microcode's strobes are as its bus model assumes. Since 2026-11-13
(the card's design review) it also runs the window at 160 phases of a count, reads whose address was counted in the
step before (a stack or a vector table in the window), takes a delay for each clock's series resistor, and prints the
least hold margin of each kind beside the set-up margins. `--limits` searches the shortest microcode step the graphics
window works at, in both modes and for the three kinds of address (about ten minutes); `--faults` breaks the netlist
in memory, one wiring fault at a time, to see that the runs notice. `docs/cards/video-v4.md` sections 5 and 7 have
the results.

`video_ram_test.py [port] [--quick]` drives the Bus Test Card (`tools/busdrv.py`, FTDI 19200) and exercises the video
card's 1K display RAM at $D000–$D3FF: address-derived and inverted patterns over every cell, one-cell neighbour isolation
(address-line shorts), the 2026-09-18 write-through check (writes to $0010, $9010, $0011, $1010 must not reach $D010) and a
read-stability pass with memory-card traffic in between ($D000 is undecoded on the memory card, so a floating bus can fake
a good read). `--quick` = first 64 cells (~1 min); full run ~14 min.

Results: 2026-09-21, after the card's +5V and VCC rails were joined — 8/8 PASS (quick and full). Before the join the
write-through fault reproduced (see `hardware/cards/video/README.md`).
Same day, RN2 restored to the design's 10k (from 1k): quick test 8/8 again.
