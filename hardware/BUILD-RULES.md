# Build rules for YACC1 boards

<!-- Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026 -->

The rules the YACC1 cards follow, gathered in one place from the documents and board files that state them, with
every known exception. Nothing here is new: each rule names its source, and where two files disagree both are
listed at the end. When a rule changes, change its source and this page together.

The video card V2.0 and V3 designs were removed on 2026-11-18 (commit `4f9950f`; neither will be built). Where a
source below is a video V2.0 README or review, it is in the git history before that commit.

## Scope

- **Rules for new boards** (section 1) are for future work only. They do not apply to any card already built or
  ordered: everything in [`docs/system/MACHINE.md`](../docs/system/MACHINE.md), the memory card v2.0 (ordered
  2026-10-09), and the I/O card V1.2 and the video card V1.4 (both ordered 2026-12-02, JLCPCB Y67-2000765A and
  Y65-2000765A). The video card V4.0 (held, not ordered, Ken 2026-12-02) follows them from the start, silk at angle 270
  included (2026-11-18), and so do the V4.1 (2026-11-24, not ordered, stopped 2026-11-29), the V1.4 (2026-11-30) and
  the I/O V1.2 (2026-11-18), which were drawn to them before their order.
- **Always ask Ken before changing a card that might be built, ordered or in production**, for any change at all.
- The other sections describe how the existing cards were built.

Source: [`CLAUDE.md`](../CLAUDE.md) (board-layout rules, 2026-10-24).

## 1. Rules for new boards (2026-10-24, all of Ken's systems)

- Switches, buttons, LEDs and the connectors for outside cables (video, D-subs, USB, network) go on the **front
  edge**, the edge farthest from the bus connector.
- Cable connectors point outwards: a right-angle part with its mating face at the board edge, so a cable plugs
  straight in.
- Jumper blocks and cable headers (ribbons, probes, ICSP) go near a board edge, never in the middle of the board.
- A plug-in module (Pico, Tang Nano, ...) goes at an edge other than the bus connector's, where possible, with its
  USB port facing that edge.
- Every reference (U12, R3, ...) stays readable with the parts fitted: printed outside the part, never under a chip,
  socket or module. ICs get their type (74LS374, ...) printed beside it.
- Every part's type or value is on the silk beside its reference (2026-11-02, starting with the next memory
  revision): `IC30 74LS138`, `R10 10k`, `RN9 10k x8`, `C25 100n`, `C30 10u`, crystals their frequency. Never
  obscured by any fitted part (chip, socket, module, standoff, adapter, cable): the card can be stuffed from the
  silk alone.
- All silk text reads upright, left to right, with the card standing in the backplane connector down (2026-11-18,
  all boards on all systems). YACC1 cards are drawn with the DIN 96 on the left, so every text is at KiCad angle
  270 (0 reads up the card, 90 upside down). The board's name, revision and `cottageworker.com` may also run up a
  side edge (angle 0 along the top or bottom edge as drawn).
- Every switch, button and LED is labelled with its function (RESET, STEP, RUN, ...), and each switch position with
  what it selects.
- Placement drawings (PDF) show the outline and the parts in one orientation, on a sheet shaped like the board.
- `cottageworker.com` on the silkscreen, beside the board's name and revision (2026-10-26). It replaces the old
  `onepagecomputer.com`, which stays on the boards already built or ordered and on the never-ordered designs (blank
  card V3.2, CF v1.0, bus tester V3.1) until one of them is next revised.

Silk sizes, first used on the video card V2.0 (never built, removed) and kept on the V4.0: text 1.0 mm high, 0.15 mm strokes,
card name 1.5 mm; 0.15 mm from other silk, 0.2 mm from pads, 0.4 mm from the board edge
([video V4.0 README](cards/video/kicad/v4.0/README.md)).

## 2. Size and mounting

| Rule | Source |
|---|---|
| Standard card 178 × 114 mm (177.78 mm in the board files) | [`BUS.md`](../docs/system/BUS.md), protocard and blank-card READMEs |
| Backplane V2.0: 304.8 mm square, 8 radial slots | `BUS.md` |
| The bus connector X1 sits in the same place on every card, with copper keep-outs round its two screws (4 mm on the CF card) | video V2.0 and CF v1.0 READMEs |

## 3. Bus and connector

| Rule | Source |
|---|---|
| 96-pin DIN 41612, rows a/b/c × 32: FABC96R on cards, FABC96S on the backplane; mounting holes ±44.46 mm on its centre line | `BUS.md`, [backplane README](bus/backplane/README.md) |
| GND on A1/A32/B1/B32/C1/C32, VCC on A2/A31/B2/B31/C2/C31 | `BUS.md` pinout, blank card V3.2 netlist |
| Signal names are Bus V3.2 (C3–C6 = ADDR-REG-ID0..3); start new cards from Blank V3.2 | [bus-template](bus/bus-template/README.md), [blank-card](bus/blank-card/README.md) READMEs |
| No pull-ups, terminators or series resistors on the backplane | `BUS.md` |

## 4. Layers and copper

| Rule | Source |
|---|---|
| 4-layer KiCad masters (memory v2.0, video v1.3, V1.4 and V4.0; V2.0 before them): F.Cu signals, In1 solid GND, In2 solid VCC, B.Cu signals; GND and VCC never routed as tracks | memory v2.0 `gen_relayout.py`, video v1.3, V1.4 and V2.0 READMEs |
| 6-layer KiCad master (video V4.1, 2026-11-26): F.Cu signal, In1.Cu GND plane, In2.Cu and In3.Cu signal, In4.Cu VCC plane, B.Cu signal; a plane beside each outer layer, through vias only, the V4.0's track, clearance and via sizes; pcb-check with `--layers 6` | video V4.1 README (`STACKUP` in `gen_v41.py`) |
| Signal tracks 0.25 mm, clearance 0.2 mm, vias 0.8/0.4 mm, copper 0.5 mm from the edge, antipads 0.3 mm, thermals 0.4 mm gap / 0.5 mm spokes | the same; the `.kicad_pro` files agree |
| Through-hole parts and through vias only | memory v2.0 JLCPCB order, video V2.0 README |
| Boards converted from Eagle are checked against OSH Park's rules (6 mil track, 5 mil clearance, 10 mil drill, 4 mil annular ring) | `tools/eagle_to_kicad_all.py` |

## 5. Power, decoupling, sockets and LEDs

| Rule | Source |
|---|---|
| Single 5 V rail, TTL / LS parts | [`BRING-UP.md`](../docs/procedures/BRING-UP.md) |
| One 100 nF per IC, beside its VCC pin | `BUS.md`, memory v2.0 and video V2.0 design reviews |
| Every IC in a socket. The socket check leaves room for the widest stamped sockets: pin rows +1.3 mm at the sides, end pins +1.9 mm at the ends; KiCad's courtyards (about 1 mm) are not enough | memory v2.0 and video V2.0 r2 design reviews, video V2.0 README |
| The EEPROM in its own machined socket | memory v1.2 Build Notes |
| Every card has a PWR LED | `BRING-UP.md` |
| Backplane: an electrolytic per slot, bulk C7/C8, a PWR LED through 330 Ω | `BUS.md` |

## 6. Folders, versions and checks

| Rule | Source |
|---|---|
| `hardware/cards/<card>/{eagle,kicad}/<version>/`; deprecated versions under `deprecated/`, never edited | `CLAUDE.md` |
| KiCad is current; Eagle is kept but deprecated | [`hardware/README.md`](README.md) |
| A `MASTER` file marks a hand-maintained KiCad design: the converter never writes there | [`KICAD.md`](KICAD.md) |
| A `FABRICATED` file marks a fabricated or in-machine version | [`FABRICATED.md`](FABRICATED.md) |
| A generated card's `build.sh` passes only with DRC 0 errors and 0 unconnected, schematic parity 0, ERC clean and the netlist proof; routing with Freerouting 1.9, KiCad 10 | CF v1.0 README, `CLAUDE.md` |
| JLCPCB orders: FR-4, 4 layers (6 for the video V4.1, whose order parameters are not written yet), 1.6 mm, 1 oz outer / 0.5 oz inner, green mask, white silk, leaded HASL, plugged vias; separate PTH and NPTH drill files | memory v2.0 order and README, video V2.0 README |

Seen on every board but not written down as a rule: the silk title reads `YACC1 <CARD> V<x.y>`; the Eagle boards use
an OSH Park design-rule set. Every board built or ordered so far carries `onepagecomputer.com` (section 1: new
boards carry `cottageworker.com`).

## 7. Exceptions

| Board | How it differs | Source |
|---|---|---|
| Sequencer-logic V2.1l | 218 × 114 mm (lengthened) | `FABRICATED.md` |
| Sequencer-memory | 114 × 152 mm, no bus connector | `BUS.md` |
| Video V4.0 | 250 × 113.97 mm (held, not ordered, 2026-12-02) | video V4.0 JLCPCB order parameters |
| Video V1.4 | 220 × 113.97 mm (ordered 2026-12-02, Y65-2000765A) | video V1.4 README, `pcb-check.ini` |
| I/O V1.2 | 218 × 113.97 mm (ordered 2026-12-02, Y67-2000765A) | I/O V1.2 README, `pcb-check.ini` |
| Video V4.1 | 260 × 113.97 mm, six layers (the J5/J6 stack did not route on four); two 2x20 sockets mid-board for a second card | video V4.1 README |
| Bus tester v3.1 | 114 × 178 mm, never built | `BUS.md` |
| Bus jumpers (horizontal v3.0 / v3.2, vertical) | 231 × 70, 231 × 115 and 76 × 114 mm; obsolete, not fitted | `FABRICATED.md` |
| CF v1.0 | 2-layer: 0.3 mm signal / 0.6 mm power tracks, GND pours | CF v1.0 README |
| I/O v1.1, mem-switch, mem-register, video v1.0–1.2, bus tester v1.1, protocard | 2-layer | their KiCad READMEs |
| Memory v2.0 | Two 3.2 mm standoff holes with 7 mm keep-outs; silk 0.5 mm from the edge; the PWR0 reference on F.Fab, not the silk | memory v2.0 README |
| Blank V3.1 and the cards drawn on it (video v1.0, mem-switch, mem-register) | Old C3–C6 signal names | blank-card README |
| Video v1.0 / v1.1 | Two unjoined 5 V nets (VCC and +5V), fixed with a wire | [video README](cards/video/README.md) |
| EEPROM adaptor | No power pins, no decoupling, no PWR LED | `hardware/cards/sequencer-memory/reviews/eeprom-adaptor-mechanical-2026-09-21.md` |
| Mem-switch v1.0 | Bypass caps missing (fixed in v1.1) | mem-switch v1.1 Notes |
| ALU v3.0 | 2-layer with no VCC or GND planes, scrapped | ALU v3.0 Notes |
| ALU v3.1 | Buried vias, removed in the resubmit | ALU v3.1 resubmit Notes |
| Silk versions | Blank V3.1 reads "Blank V1.0"; the original-size sequencer-logic boards read V2.0; register v1.1 has no title | the `.brd` files |

## 8. Where the files disagree (to sort out)

1. **Memory v2.0 order status:** settled 2026-12-01: ordered 2026-10-09 and in the machine since 2026-11-09;
   `KICAD.md`, `cards/memory/README.md` and the v2.0 README say so now, as `FABRICATED.md` does.
2. **Fab output folder:** settled 2026-12-01: the files are in `eagle/<rev>/fab/` (a KiCad board's order zip beside
   the board), and `FABRICATED.md` says so now (it named `hardware/fab/<card>/<rev>/`, which never existed).
3. **Power pins:** `BUS.md` says "three outermost pins of each row are GND, next three VCC"; the pinout and the
   netlist have one GND and one VCC at each end of each row (12 pins in all).
4. **Signal count:** `BUS.md` says 84 signals in one place and 86 signal pins in another; the mechanical pass (`hardware/reviews/mechanical-2026-09-21.md`) counts 86.
5. **Card height:** the READMEs say 114 mm; the Eagle outline spans 164 mm (flagged "To verify" in `BUS.md`).
6. **The record:** `hardware/README.md` says KiCad is current; `KICAD.md` says the Eagle files remain the record of
   what was built.
7. **Fab house:** `FABRICATED.md` presumes OSH Park for boards with no fab output; memory v1.3 / v2.0 and register
   v1.0 went to JLCPCB.

---
*Public copy: `CLAUDE.md` named in this document is kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
