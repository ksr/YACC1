# Video card V4.1 - the V4.0 with two headers for a second card

**A design (2026-11-24), not ordered, not built; stopped 2026-11-29: the V4.0 is back on the next order in its place (and the V4.0 itself held, not ordered, 2026-12-02).** The V4.0 (`../v4.0/`, untouched) with what a second card needs to draw
in its graphics RAM in the slots the CPU leaves: J5 and J6 (2x20 sockets), IC47 and IC48, R24-R28, three-state
multiplexers, the RAM's other 64K as control 2 bit 4 (BANK), and a hole under J6 and one at the front for standoffs.
The 6845 is an HD68B45SP (Hitachi only) and is only written: R/W on ground, E from the write strobe alone (the V4.0's
review, V4-8).
48 ICs, 260 x 113.97 mm. `docs/cards/video-v4.md` section 14 is the interface, with the headers' pins and how a second
card takes a slot; the rest of that note is this card's too.

`v41_netlist.py` is the circuit (its own checks in `make check`); `gen_v41.py` and `build.sh` draw the schematic and make
the board from it, as the V4.0's (`../v4.0/README.md` explains each step and file: read v41 for v40).
`tests/video/v41_netsim.py` (in `make check`) runs the V4.0's 51 runs on this netlist and 13 with a model of a second card.

What differs on the board from the V4.0's: the headers' column between the graphics RAM and its multiplexers (10 mm);
IC47 and IC48 under IC38 and IC40, where the card's name was; the name along the bottom edge; C48 at the oscillator's
output end (12.6 mm from the half-size can's supply pad); R3-R7's labels each on its resistor's height (the V4.0's run
together).

## Designing a second card

Read `docs/cards/video-v4.md` section 14, "The second card's timing rules", first: XWR's limit, its address on GA no
sooner than about 12 ns after XADIS rises (worked out, not simulated), and the check with its slowest parts. The V4.1's
circuit does not change for it (decided 2026-11-25).

## Size and the sockets

260 mm long, 10 mm more than the V4.0, and the two second-card sockets in the middle of the card: both confirmed
2026-11-25. J5 and J6 are a stacking pair, not cable headers: the second card stands on them, so the two take two places
in the cage. The length is to be checked against the cage.

## Six layers (2026-11-26)

F.Cu signal, In1.Cu GND plane, In2.Cu and In3.Cu signal, In4.Cu VCC plane, B.Cu signal (`STACKUP` in `gen_v41.py`):
a plane beside each outer layer, through vias only, the V4.0's rules (track 0.25 mm, clearance 0.2 mm, via 0.8/0.4 mm).
On four layers the placement did not route: the J5/J6 stack is a fence across the card (about 116 lines must cross
it, between its pins there is room for about 92), and neither the sockets at an end nor 270-290 mm with them split
brought a trial under about 30 open connections (`BACKLOG.md`, "Video V4.1"). The circuit, the 260 mm and the sockets
mid-board are as confirmed 2026-11-25. Freerouting gets the four signal layers (`gen_v41.py dsn`: the two plane layers
marked power); pcb-check runs with `--layers 6`.

## State

The schematic equals the netlist (268 nets), the 6845's change of 2026-11-24 included (all committed together, `54cb0e78`). **Routed 2026-11-26 on six
layers** (`build.sh`, four orders, optimised; order 1 kept): every connection made, 259 vias, 28.2 m of track, no copper
DRC error, `build.sh: ALL CHECKS PASS`; pcb-check `--layers 6`: no failures, 1 warning (`BACKLOG.md`, "Video V4.1").
The board, the drawn files, `reports/`, `gerbers/` and the zip are committed. Not ordered.
