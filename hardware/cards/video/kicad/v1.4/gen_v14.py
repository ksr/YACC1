#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""gen_v14.py - the YACC1 video card V1.4 (the V1.3 card with a PS/2 keyboard on ports PD / PE; 2026-11-30): the
schematic, the project rules and the 4-layer board with its placement, all from v14_netlist.py (the circuit). Design
note: README.md beside this file (section 6: what was decided).

Made from the V4.0 card's generator (../v4.0/gen_v40.py, read here and not changed): its sheet writer's use, local
libraries, silkscreen placer, socket and placement checks, planes, verify and fab are its own, with the V2.0 design's
DB9 and RCA symbols (removed 2026-11-18, in the git history); the sheets, the placement and the key connections are
this card's.

THE BOARD IS PLACED AND ROUTED (2026-11-30: placed, then routed by build.sh with Freerouting, 0 unrouted, 86 vias). The 24 ICs stand in eight columns, three of them of 600-mil sockets, a
capacitor beside every chip's VCC pin; left to right: the text RAM and the block select by the bus connector; the code
latch, the bus gates and the $D801 latch; the 6845; the character generator, the shifter and the dot counter; the
oscillator and its divider; the port decode and the PS/2 gates; the PS/2 latches; the 7416 and the ATmega. The front
edge (the right-hand edge, X1 on the left) has the RCA socket (J3, COMPOSITE) at the top (the DB9, X2, stood above it
until 2026-12-01), the keyboard jack below it,
the power LED at the bottom corner. build.sh PLACE=1 stops there; build.sh without it routes with Freerouting.

The schematic is a root sheet and one sheet per functional block (SHEETS), each drawn by tools/kicad/sch_wire.py: ELK
places the parts and the nets between them are wires; the bus signals, power and one-pin nets keep a stub to a label or
a power symbol (the CF card's sheet writer gen_cf.py underneath). Parts KiCad has no symbol for (the IDT7134, the
2732, the DB9 with its shell tags, the RCA jack, the Mini-DIN with its shield) are drawn into the local library
video-v1.4-local; its footprints are the V1.3 card's DB9 (F09HP) and RCA, and the Mini-DIN drawn from the Same Sky
MD-60SM data sheet (minidin_footprint(), the V4.0's).
The board: the blank V3.2 card's X1 and outline (V1.3's height and X1 place), lengthened (LENGTH), 4 layers (In1.Cu
GND plane, In2.Cu VCC plane, as V1.3 and V4.0), every part placed here, every pad on its schematic net, keepouts round
X1's two screws.

Run with KiCad's bundled Python (pcbnew), from this folder:
  gen_v14.py sch                          -> local libraries + video-v1.4.kicad_sch (the root) and its sheets
                                             video-v1.4-<block>.kicad_sch (needs node + elkjs: tools/kicad)
  gen_v14.py checknet <netlist>           -> the netlist KiCad exports from the schematic against v14_netlist.py
  gen_v14.py project                      -> video-v1.4.kicad_pro + .kicad_dru (signals 0.25 mm / 0.2 mm, vias 0.8/0.4;
                                             class Power = GND, VCC: planes, never routed)
  gen_v14.py board <netlist> <out.pcb>    -> the unrouted board, its silkscreen placed
  gen_v14.py place <pcb>                  -> the placement check: courtyards apart, everything inside the outline, the
                                             DIP sockets' outlines clear of each other and of the other parts
  gen_v14.py drawing <pcb> [out.pdf]      -> the placement drawing, video-v1.4-placement.pdf, on a landscape sheet
  gen_v14.py silk <pcb> [out] [REF...]    -> the silkscreen texts placed clear (board() does it on every new board);
                                             with references, those parts' labels and the changed legends alone
  gen_v14.py planes <pcb>                 -> each plane one piece (on the routed board)
  gen_v14.py dsn|shuffle|ses|stats ...    -> as gen_v13.py (Specctra export/import, Freerouting seeds, route stats)
  gen_v14.py link <netlist> <pcb>         -> the footprints' schematic links (path) set from the netlist, nothing else
  gen_v14.py verify <netlist> <pcb>       -> the key connections pin by pin (schematic and board), layers, planes
  gen_v14.py bom                          -> BOM.md: the bill of materials from v14_netlist.PARTS (plain Python)
  gen_v14.py fab <pcb>                    -> the order's files: gerbers/ and video-v1.4-gerbers.zip (nothing is ordered)
"""
import os, sys, re, json, uuid, shutil, subprocess, collections, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
CFDIR = os.path.join(ROOT, "hardware", "cards", "cf", "kicad", "v1.0")
V13DIR = os.path.join(HERE, "..", "v1.3")
sys.path.insert(0, HERE)
sys.path.insert(0, CFDIR)
sys.path.insert(0, os.path.join(ROOT, "tools", "kicad"))
import v14_netlist as N                                    # noqa: E402
import gen_cf                                              # noqa: E402  (the CF card's sheet writer, reused read-only)


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


G13 = _load(os.path.join(V13DIR, "gen_v13.py"), "gen_v13")   # dsn / shuffle / ses / stats / refill / plane
P = "video-v1.4"
CLI = gen_cf.CLI
KFP = gen_cf.KFP
LOCAL = N.LOCAL
G = 2.54
LENGTH = 220.0                                             # mm: the card from the bus connector's edge to the front (V1.3: 177.8)
X0, Y0, Y1B = 17.747, 10.025, 123.995                      # the blank card's left, top and bottom edges (V1.3's 114.0 mm)
X1R = X0 + LENGTH                                          # the front edge
gen_cf.N = N
gen_cf.NETOF = {(r, p): n for n, conns in N.NETS.items() for r, p in conns}
gen_cf.NC = {(r, p) for r, ps in N.NO_CONNECT.items() for p in ps}
gen_cf.PROJ = P
gen_cf.ROOT_UUID = gen_cf.U("video-v1.4", "root")


# ---------------------------------------------------------------------------------------------------------------------
# 1. local libraries
def pin_line(num, name, etype, x, y, ang, length=2.54):
    eff = "(effects (font (size 1.27 1.27)))"
    return ('\t\t\t(pin %s line (at %s %s %d) (length %s) (name %s %s) (number %s %s))'
            % (etype, gen_cf.f(x), gen_cf.f(y), ang, gen_cf.f(length), gen_cf.q(name), eff, gen_cf.q(num), eff))


def box_symbol(name, ref, desc, left=(), right=(), top=(), bottom=(), width=None):
    """a rectangle with pins on its sides; each side a list of (number, name, type)"""
    L = 2.54
    rows = max(len(left), len(right), 1)
    h = rows * G + G
    w = width or max(15.24, 2.54 * (max(len(top), len(bottom), 1) + 1))
    w = round(w / G) * G
    eff = "(effects (font (size 1.27 1.27)))"
    hid = "(effects (font (size 1.27 1.27)) (hide yes))"
    out = ['\t(symbol "%s"' % name, '\t\t(pin_names (offset 0.762))', '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)',
           '\t\t(property "Reference" "%s" (at 0 %s 0) %s)' % (ref, gen_cf.f(h / 2 + L + 2.54), eff),
           '\t\t(property "Value" "%s" (at 0 %s 0) %s)' % (name, gen_cf.f(-(h / 2 + L + 2.54)), eff),
           '\t\t(property "Footprint" "" (at 0 0 0) %s)' % hid,
           '\t\t(property "Datasheet" "" (at 0 0 0) %s)' % hid,
           '\t\t(property "Description" %s (at 0 0 0) %s)' % (gen_cf.q(desc), hid),
           '\t\t(symbol "%s_0_1"' % name,
           '\t\t\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background)))'
           % (gen_cf.f(-w / 2), gen_cf.f(h / 2), gen_cf.f(w / 2), gen_cf.f(-h / 2)), '\t\t)',
           '\t\t(symbol "%s_1_1"' % name]
    y0 = h / 2 - G
    for i, (num, pn, et) in enumerate(left):
        out.append(pin_line(num, pn, et, -w / 2 - L, y0 - i * G, 0))
    for i, (num, pn, et) in enumerate(right):
        out.append(pin_line(num, pn, et, w / 2 + L, y0 - i * G, 180))
    for i, pin in enumerate(top):                       # (None: a place left empty, to stand two power pins apart)
        if pin:
            out.append(pin_line(pin[0], pin[1], pin[2], -w / 2 + G + i * G, h / 2 + L, 270))
    for i, pin in enumerate(bottom):
        if pin:
            out.append(pin_line(pin[0], pin[1], pin[2], -w / 2 + G + i * G, -h / 2 - L, 90))
    out += ['\t\t)', '\t\t(embedded_fonts no)', '\t)']
    return "\n".join(out)



# the 2732 EPROM (24 pins): A0-A11, O0-O7, -CE, -OE/VPP
EPROM2732 = {1: "A7", 2: "A6", 3: "A5", 4: "A4", 5: "A3", 6: "A2", 7: "A1", 8: "A0", 9: "O0", 10: "O1", 11: "O2",
             12: "GND", 13: "O3", 14: "O4", 15: "O5", 16: "O6", 17: "O7", 18: "~{CE}", 19: "A10", 20: "~{OE}/VPP",
             21: "A11", 22: "A9", 23: "A8", 24: "VCC"}


def local_symbols():
    io, inp, pas, pw, tri = "bidirectional", "input", "passive", "power_in", "tri_state"
    # the IDT7134 (the V2.0 and V4.0 cards' symbol): the left port the display's, the right port the CPU's
    s7134 = box_symbol(
        "IDT7134", "IC", "IDT7134 4K x 8 dual-port static RAM, DIL48",
        left=[(str(p), "A%dL" % i, inp) for i, p in enumerate((6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 4, 3))] +
             [(str(16 + i), "I/O%dL" % i, io) for i in range(8)] +
             [("1", "~{CEL}", inp), ("2", "R/~{WL}", inp), ("5", "~{OEL}", inp)],
        right=[(str(p), "A%dR" % i, inp) for i, p in enumerate((42, 41, 40, 39, 38, 37, 36, 35, 34, 33, 44, 45))] +
              [(str(25 + i), "I/O%dR" % i, io) for i in range(8)] +
              [("47", "~{CER}", inp), ("46", "R/~{WR}", inp), ("43", "~{OER}", inp)],
        top=[("48", "VCC", pw)], bottom=[("24", "GND", pw)], width=22.86)
    adr = [8, 7, 6, 5, 4, 3, 2, 1, 23, 22, 19, 21]
    eprom = box_symbol(
        "EPROM_2732", "IC", "2732 4K x 8 EPROM, DIP-24 600 mil",
        left=[(str(p), EPROM2732[p], inp) for p in adr + [18, 20]],
        right=[(str(p), EPROM2732[p], tri) for p in (9, 10, 11, 13, 14, 15, 16, 17)],
        top=[("24", "VCC", pw)], bottom=[("12", "GND", pw)], width=17.78)
    # the V1.x card's RCA jack and DB9 (the V2.0 design's symbols, 2026-10-22)
    rca = box_symbol("RCA", "J", "RCA (phono) jack: C1 centre, S1-S3 the shell's three tags",
                     left=[("C1", "C", pas)], right=[("S1", "S", pas), ("S2", "S", pas), ("S3", "S", pas)], width=10.16)
    de9 = box_symbol("DE9_SHIELD", "X", "DE-9 female, right angle, with its two shell (mounting) tags G1/G2",
                     left=[(str(i), str(i), pas) for i in range(1, 10)], right=[("G1", "SHELL", pas), ("G2", "SHELL", pas)],
                     width=12.7)
    mdin = box_symbol("MINIDIN6", "J", "Mini-DIN-6 female (PS/2): 1 data, 3 GND, 4 +5V, 5 clock, 2/6 unused; S = shell",
                      left=[(str(i), ("DATA", "nc", "GND", "+5V", "CLK", "nc")[i - 1], pas) for i in range(1, 7)],
                      right=[("S", "SHELL", pas)], width=12.7)
    text = "\n".join(['(kicad_symbol_lib', '\t(version 20251024)', '\t(generator "gen_v14")', '\t(generator_version "1.0")',
                      s7134, eprom, rca, de9, mdin, ')', ''])
    path = os.path.join(HERE, LOCAL + ".kicad_sym")
    open(path, "w").write(text)
    gen_cf.kicad_cli("sym", "upgrade", "--force", path)


# The Mini-DIN-6 jack J2 / J3: Same Sky (formerly CUI Devices) MD-60SM, drawn 2026-10-22 from its data sheet "SERIES:
# MD-SM", rev 1.09 of 2024-09-12, page 3, "Recommended PCB Layout, Top View (Date Codes after 03/03/2022)" (the layout
# of the current production; the earlier date codes had another pattern). Datum: the mating face (the front of the
# housing), which this footprint puts at x = 0 with the opening towards +x; the drawing's dimensions are from it:
#   signal pins 6 x dia 0.9 +0.1/-0: pins 4, 2, 1, 3 in a row 8.5 behind the face at 6.8 / 2.6 mm spacing
#   (+-3.4, +-1.3 about the centre line), pins 6, 5 11.0 behind it at +-3.4;
#   the earth terminal: a 2.2 x 0.7 (+0.1/-0) slot, centre 4.7 behind the face, on the centre line;
#   the shield's two side legs: slots 13.5 apart, centres 5.5 behind the face (drawn like the earth slot, 0.7 x 2.2,
#   long side front-to-back; the legs are 0.54 thick);
#   body 14.0 wide, 13.0 deep, 12.8 high.
# The drawing is a top (component-side) view, as this footprint: looking into the jack, pins 6 / 4 / 2 are on the left,
# which is +y here - the PS/2 face numbering (1 data, 3 GND, 4 +5 V, 5 clock). Drills 1.0, the earth slot 0.8 x 2.3 mm
# and the side-leg slots 1.2 x 2.6 mm (R2-1), plated: the shell and the earth terminal are on GND (pad S).
MINIDIN_PADS = [("1", -8.5, -1.3), ("2", -8.5, 1.3), ("3", -8.5, -3.4), ("4", -8.5, 3.4), ("5", -11.0, -3.4),
                ("6", -11.0, 3.4)]
# R2-1 (2026-10-23): the side-leg slots 2.6 x 1.2 (pads 3.3 x 1.9) for the data sheet's 0.54 mm legs 13.2 mm apart
# (0.8 mm left 0.01 mm at the outer face); centres unchanged. The earth slot stays 0.8 x 2.3.
MINIDIN_SLOTS = [(-4.7, 0.0, 0.8, 2.3), (-5.5, -6.75, 2.6, 1.2), (-5.5, 6.75, 2.6, 1.2)]   # (x, y, drill x, drill y)


def minidin_footprint():
    """Same Sky MD-60SM, a right-angle PCB Mini-DIN-6 (PS/2) jack: the mating face at x = 0, the opening towards +x"""
    L = ['(footprint "MiniDIN6_MD-60SM"', '\t(version 20241229)', '\t(generator "gen_v14")', '\t(layer "F.Cu")',
         '\t(descr "Mini-DIN-6 (PS/2) right-angle PCB jack Same Sky (CUI) MD-60SM, data sheet MD-SM rev 1.09 '
         '2024-09-12, PCB layout for date codes after 03/03/2022; mating face at x = 0, opening towards +x '
         '(YACC1 video V2.0, V4.0 and V1.4)")', '\t(attr through_hole)',
         '\t(property "Reference" "REF**" (at -6.5 -8.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         '\t(property "Value" "MD-60SM" (at -6.5 8.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
         '\t(fp_rect (start -13.25 -7.25) (end 0.25 7.25) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
         '\t(fp_rect (start -13.0 -7.0) (end 0 7.0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))',
         '\t(fp_line (start 0 -4.0) (end 0 4.0) (stroke (width 0.3) (type solid)) (layer "F.Fab"))']
    # the body outline on the silk (R2-9): the back and the two sides, broken round the side-leg pads (they stand across
    # the body's sides) and stopped 0.5 mm short of the mating face, which lies on the board edge
    lx, ly, ldx, ldy = MINIDIN_SLOTS[1]                     # a side-leg slot; its pad is ldx + 0.7 long
    g0, g1 = lx - (ldx + 0.7) / 2 - 0.25, lx + (ldx + 0.7) / 2 + 0.25
    segs = [((-13.0, -7.0), (-13.0, 7.0))]
    for s in (-7.0, 7.0):
        segs += [((-13.0, s), (g0, s)), ((g1, s), (-0.5, s))]
    for (ax, ay), (bx, by) in segs:
        L.append('\t(fp_line (start %s %s) (end %s %s) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))'
                 % (gen_cf.f(ax), gen_cf.f(ay), gen_cf.f(bx), gen_cf.f(by)))
    for num, x, y in MINIDIN_PADS:
        L.append('\t(pad "%s" thru_hole circle (at %s %s) (size 1.6 1.6) (drill 1.0) (layers "*.Cu" "*.Mask"))'
                 % (num, gen_cf.f(x), gen_cf.f(y)))
    for x, y, dx, dy in MINIDIN_SLOTS:
        L.append('\t(pad "S" thru_hole oval (at %s %s) (size %s %s) (drill oval %s %s) (layers "*.Cu" "*.Mask"))'
                 % (gen_cf.f(x), gen_cf.f(y), gen_cf.f(dx + 0.7), gen_cf.f(dy + 0.7), gen_cf.f(dx), gen_cf.f(dy)))
    L += ['\t(embedded_fonts no)', ')', '']
    return "\n".join(L)


def local_libs():
    for ext in (".kicad_sym",):
        shutil.copy(os.path.join(CFDIR, N.BUSLIB + ext), os.path.join(HERE, N.BUSLIB + ext))
    for lib in (N.BUSLIB, LOCAL):
        d = os.path.join(HERE, lib + ".pretty")
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
    shutil.copy(os.path.join(CFDIR, N.BUSLIB + ".pretty", "FABC96R.kicad_mod"), os.path.join(HERE, N.BUSLIB + ".pretty"))
    v13p = os.path.join(V13DIR, "video-v1.3-eagle.pretty")      # the V1.x card's DB9 and RCA, as they are
    for fp in ("F09HP", "RCA"):
        shutil.copy(os.path.join(v13p, fp + ".kicad_mod"), os.path.join(HERE, LOCAL + ".pretty"))
    open(os.path.join(HERE, LOCAL + ".pretty", "MiniDIN6_MD-60SM.kicad_mod"), "w").write(minidin_footprint())
    local_symbols()
    open(os.path.join(HERE, "sym-lib-table"), "w").write(
        '(sym_lib_table\n\t(version 7)\n'
        '\t(lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "YACC1 bus connector, three rows"))\n'
        '\t(lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "IDT7134, 2732, RCA, DB9, Mini-DIN (gen_v14.py)"))\n'
        ')\n' % (N.BUSLIB, N.BUSLIB, LOCAL, LOCAL))
    open(os.path.join(HERE, "fp-lib-table"), "w").write(
        '(fp_lib_table\n\t(version 7)\n'
        '\t(lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.pretty")(options "")(descr "FABC96R from the blank V3.2 card"))\n'
        '\t(lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.pretty")(options "")(descr "F09HP, RCA from the V1.x card; MiniDIN6_MD-60SM (gen_v14.py)"))\n'
        ')\n' % (N.BUSLIB, N.BUSLIB, LOCAL, LOCAL))


_libtext = {}


def std_symbol(libid):
    lib, name = libid.split(":")
    path = os.path.join(HERE, lib + ".kicad_sym") if lib in (N.BUSLIB, LOCAL) else os.path.join(gen_cf.KSYM, lib + ".kicad_sym")
    if path not in _libtext:
        _libtext[path] = open(path).read()
    return gen_cf.LibSym(libid, gen_cf.lib_block(_libtext[path], name))


gen_cf.std_symbol = std_symbol


# ---------------------------------------------------------------------------------------------------------------------
# 2. the schematic (2026-10-24): a hierarchical root and one wired sheet per functional block (tools/kicad/sch_wire.py)
#
# Each block's parts are placed by ELK and its nets drawn as wires; the bus signals (X1), power and the one-pin nets of a
# sheet keep a stub to a label or a power symbol. Every net of a sub-sheet ends in a hierarchical label and every one
# of those is a pin of the sheet's symbol on the root sheet, where a local label of the same name joins them: KiCad
# names each net after that root label, "/NAME", exactly the names the flat sheet gave and the board (and its Gerbers)
# carries. A net that reaches several sheets is wired on each to a label of its own (left: driven on another sheet;
# right: driven here).
import sch_wire as W                                      # noqa: E402

ROOT_UUID = gen_cf.ROOT_UUID
BUS = {n for n, conns in N.NETS.items() if any(r == "X1" for r, p in conns)} - {"VCC", "GND"}


def _u(ref, *units):
    return [(ref, u) for u in units]


def _all(*refs):
    return [(r, 1) for r in refs]


def _g(ref, *pins):
    """the units of a multi-unit part that have these pins (a gate by its output pin), resolved by _units()"""
    return [(ref, "pin:%s" % p) for p in pins]


def _whole(*refs):
    """every unit of each part but its power unit"""
    return [(r, "*") for r in refs]


def _units(S, items):
    """a sheet's items with the units named: (ref, n) as it is, (ref, "*") every unit but the power unit, (ref, "pin:N")
    the unit that has pin N"""
    out = []
    for ref, u in items:
        s = S.lib(gen_cf.SYM_SUB.get(N.PARTS[ref][1], N.PARTS[ref][1]))
        if u == "*":
            out += [(ref, k) for k in (s.units[:-1] if len(s.units) > 1 else s.units)]
        elif isinstance(u, str):
            ks = [k for k in s.units if any(p["num"] == u[4:] for p in s.pins.get(k, []))]
            if len(ks) != 1:
                raise SystemExit("schematic: %s has no single unit with pin %s" % (ref, u[4:]))
            out.append((ref, ks[0]))
        else:
            out.append((ref, u))
    return out


# (key, sheet name, title, items, the units drawn label-style beside the wired ones and where, note)
SHEETS = [
    ("bus", "Bus", "BUS INTERFACE: THE BLOCK SELECT, THE WINDOW'S DECODE, THE $D801 LATCH",
     _whole("IC18", "SV3", "RN2", "IC1") + _g("IC19", 3, 6) + _g("IC20", 10, 12) + _g("IC26", 8) +
     _g("IC27", 8, 10, 12) + _whole("IC2", "R13", "R14"),
     (_u("X1", 1, 2, 3), "left"),
     "X1: the YACC1 V3.2 bus (DIN 41612). IC18 compares ADDR15-12 with SV3 (5-6 fitted: the $D000 block). The block's\n"
     "lower half is the text RAM (-CER, IC19/B), its upper half the 6845 at even addresses (-CS, IC19/A; RS = ADDR1)\n"
     "and the latch IC2 at odd ones (IC27/E, R13: N$16; the latch's -OC = N$16 OR -MEM-RD, IC30/D on sheet PS2: it\n"
     "drives DATA in a read only). E = -MEM-RD XOR -MEM-WR (IC26/C). The latch's inputs:\n"
     "bit 0 DOTS, bit 2 = 0 (a V1.3 or later), bit 3 = 0 (a keyboard on PD / PE), the rest = 1 (VCC; V1.3's JP1 is gone).\n"
     "The V1.3 circuit."),
    ("crtc", "CRTC and RAM", "THE 6845 AND THE TEXT RAM",
     _whole("IC17", "IC15"), None,
     "IC15, the IDT7134: the CPU's port on the right (ADDR10-0, DATA, -CER), the 6845's on the left (MA11-0 as\n"
     "VADDR, the code out on VDATA). IC17, the 6845 (an HD68B45SP): its clock CRTCCLOCK from the dot counter, RS =\n"
     "ADDR1, R/-W = -MEM-WR, LPSTB low. The V1.3 circuit."),
    ("clock", "Clock", "THE CRYSTAL OSCILLATOR, THE DIVIDER, THE DOT COUNTER, CHARCLOCK, THE DOTS JUMPER",
     _whole("Q2", "R8", "R9") + _g("IC20", 2, 4, 6, 8) + _whole("IC21", "SV4", "IC28", "R10", "JP2", "R15") + _g("IC19", 8),
     None,
     "Q2 (12 MHz) and IC20/A-C oscillate; IC21 halves it; SV4 picks DOTCLOCK (1-2: the crystal). IC28 counts dots and\n"
     "loads 8 or 10 on its carry: 8 or 6 dots a character, by the DOTS jumper JP2 (fitted: 8). CHARCLOCK = NOT RCO\n"
     "(IC19/C); CRTCCLOCK = QC. The V1.3 circuit."),
    ("text", "Text", "THE CODE LATCH, THE CHARACTER GENERATOR, THE SHIFTER, THE CURSOR AND DE DELAYS",
     _whole("IC23", "IC25", "IC24", "IC22") + _g("IC26", 3, 6, 11) + _g("IC19", 11), None,
     "IC23 takes the code (VDATA5-0) on CHARCLOCK; IC25, the 2732, gives its dots for RA2-0, the font by DOTS (A10);\n"
     "IC24 shifts them out on DOTCLOCK. VDATA7 inverts a character (IC26/A with the cursor), IC22 delays the cursor\n"
     "and DE to the shifted dots; IC19/D gates the dot with DE. The V1.3 circuit."),
    ("video", "Video out", "THE VIDEO AND SYNC OUTPUT, THE RCA",
     _g("IC27", 2, 4, 6) + _whole("R11", "R12", "J3"), None,
     "IC27 (7416, open collector): the two syncs together on the sync node (R12) and the dot through R11 with them on\n"
     "the RCA, video and sync combined. The V1.3 circuit without its DB9 (X2, the TTL output, removed 2026-12-01)."),
    ("ps2", "PS2", "PS/2: THE PORT DECODE (PD, PE), ATMEGA328P, LATCHES, STATUS, FTDI, -INT, RESET",
     _whole("IC29", "IC30", "IC31", "Y1", "C41", "C42", "R16", "C43", "J4", "R17", "IC36", "IC37", "IC32", "IC33",
            "IC34", "IC35", "JP3", "F1", "R18", "R19", "R20", "R21", "R22", "R23", "R24", "J2"), None,
     "IC29 decodes IO-ADDR3-0: PD = 1101, PE = 1110; IC30 gates them with the strobes (IC30/D: the $D801 latch's\n"
     "-OC, N$16 OR -MEM-RD). IC31 runs embedded/video-ps2.\n"
     "OUT PD loads a command into IC33 (BUSY set), IN PE reads a byte from IC32 (FULL cleared), IN PD the status\n"
     "IC34: FULL, SRC, BUSY. -INT = INTREQ AND FULL (IC36/B) through IC37/D and JP3 (INT-EN, left off: polled).\n"
     "The bus -RESET reaches MRST through IC36/C, IC37/E and IC37/F (open collector, R17). One keyboard jack, J2;\n"
     "the mouse lines keep their pull-ups R23 / R24. The V4.0 card's section, its nets unchanged."),
    ("power", "Power", "POWER UNITS, DECOUPLING, POWER LED",
     _whole("R2", "LED1"), (None, "top"),
     "One 100 nF per IC beside its VCC pin (C40 at the ATmega's AVCC), C16 47 uF bulk. The bus supplies VCC and GND\n"
     "(X1, six pins each): the PWR_FLAGs. Spare: one AND of IC36, one XOR of IC26, three\n"
     "inverters of IC37 (inputs low); IC27/F's output open (V1.3)."),
]


def _power_units(S):
    out = []
    for ref in sorted(N.PARTS, key=lambda r: (len(r), r)):
        s = S.lib(gen_cf.SYM_SUB.get(N.PARTS[ref][1], N.PARTS[ref][1]))
        if ref.startswith("IC") and len(s.units) > 1:
            out.append((ref, s.units[-1]))
    return out + [(c, 1) for c in sorted(N.DECOUPLE, key=lambda r: int(r[1:]))] + \
        [("C16", 1)]


def sheet_uuid(key):
    return gen_cf.U("video-v1.4", "sheet", key, "instance")


def sheet_items(S):
    """[(key, name, title, wired items, label-style items, where, note)]"""
    out = []
    for key, name, title, items, fixed, note in SHEETS:
        fx, where = (fixed or ([], None))
        if key == "power":
            fx = _power_units(S)
        out.append((key, name, title, _units(S, items), _units(S, fx or []), where, note))
    return out


def pin_shape(D, sheet, net):
    """a hierarchical label's / sheet pin's shape: output where this sheet drives the net, input where it only reads it"""
    kinds = {D.pin_etype[k] for k in D.sheet_pins[sheet][net]}
    if kinds & {"output", "tri_state", "open_collector"}:
        return "output"
    if "bidirectional" in kinds:
        return "bidirectional"
    if kinds <= {"input"}:
        return "input"
    return "passive"


class SubSheet(W.WSheet):
    def write(self, path, file_uuid, title, paper, page):
        head = ['(kicad_sch', '\t(version 20260306)', '\t(generator "gen_v14")', '\t(generator_version "1.0")',
                '\t(uuid "%s")' % file_uuid, '\t(paper "%s")' % paper,
                '\t(title_block (title "YACC1 video card V1.4: %s") (date "%s") (rev "%s") (company "YACC1")'
                % (title, N.DATE, N.REV),
                '\t\t(comment 1 "Sheet %s of the video card V1.4 schematic (root: video-v1.4.kicad_sch)")' % page,
                '\t\t(comment 2 "Circuit source: v14_netlist.py; this sheet is generated by gen_v14.py")',
                '\t\t(comment 3 "Design note: hardware/cards/video/kicad/v1.4/README.md"))',
                '\t(lib_symbols']
        for libid in sorted(self.syms):
            head.append(self.syms[libid].text)
        head.append('\t)')
        open(path, "w").write("\n".join(head + self.out + ['\t(embedded_fonts no)', ')', '']))


def build_schematic():
    lib = Sheet0()
    specs = sheet_items(lib)
    D = W.Design(N, BUS, [(name, items + fx) for key, name, title, items, fx, where, note in specs], lib.lib, hier=True)
    placed = collections.defaultdict(set)
    for key, name, title, items, fx, where, note in specs:
        for ref, unit in items + fx:
            if unit in placed[ref]:
                raise SystemExit("schematic: %s unit %d on two sheets" % (ref, unit))
            placed[ref].add(unit)
    for ref in N.PARTS:
        if placed[ref] != set(lib.lib(gen_cf.SYM_SUB.get(N.PARTS[ref][1], N.PARTS[ref][1])).units):
            raise SystemExit("schematic: %s units placed %s" % (ref, sorted(placed[ref])))
    blocks, pwr, flg, stats = [], 0, 0, []
    pinhits = set()
    for page, (key, name, title, items, fx, where, note) in enumerate(specs, 2):
        su = sheet_uuid(key)
        gen_cf.ROOT_UUID = ROOT_UUID + "/" + su
        S = SubSheet("video-v1.4/" + key, lambda net: "hier", shape=lambda net, n=name: pin_shape(D, n, net))
        S.pwr, S.flg = pwr, flg
        ox, oy = 15.24, 30.48
        ext = None
        if fx:                                            # the label-style units: a row at the left or the top
            rows = W.label_style_rows(D, fx, S.label_kind, width=150.0 if where == "left" else 380.0)
            if where == "left":
                rows = []
                x = 0
                for ref, unit in fx:
                    n = W.Node(D, None, ref, unit, set(), S.label_kind)
                    rows.append((n, x - n.box.x0, -n.box.y0))
                    x += n.box.x1 - n.box.x0 + 2
            ext = W.draw_rows(S, rows, ox, oy)
        def measure(L, ext=ext, where=where):
            dry = SubSheet("dry", lambda net: "hier")
            e0, _ = W.draw(dry, D, L, items, 0, 0, hier=True)
            w, h = e0.x1 - e0.x0, e0.y1 - e0.y0
            if ext is not None:
                fw, fh = ext.x1 - ext.x0, ext.y1 - ext.y0
                w, h = (fw + 7.62 + w, max(fh, h)) if where == "left" else (max(fw, w), fh + 10.16 + h)
            return w + 5, h + (oy - 12.7) + 5, dry.nwires
        L, layering = W.best_layout(D, name, items, S.label_kind, measure) if items else (None, None)
        unclear = []
        if items and L is not None:
            lx, ly = (ext.x1 + 7.62, oy) if (ext and where == "left") else (ox, (ext.y1 + 10.16) if ext else oy)
            dry = SubSheet("dry", lambda net: "hier")          # a dry run finds the drawing's extent (name labels too)
            e0, _ = W.draw(dry, D, L, items, 0, 0, hier=True)
            lx = round((lx - e0.x0) / G) * G
            ly = round((ly - e0.y0) / G) * G
            e2, unclear = W.draw(S, D, L, items, lx, ly, hier=True)
            ext = e2 if ext is None else ext | e2
        elif items:
            rows = W.label_style_rows(D, items, S.label_kind, width=560.0)
            e2 = W.draw_rows(S, rows, ox, (ext.y1 + 10.16) if ext else oy)
            ext = e2 if ext is None else ext | e2
        if key == "power":
            y = round((ext.y1 + 10.16) / G) * G
            for k, kind in enumerate(("VCC", "GND")):
                x = ox + 5.08 + 15.24 * k
                S.wire(x, y, x + 7.62, y)
                S.power(kind, x, y, "U" if kind == "VCC" else "D")
                S.power(kind, x + 7.62, y, "U", flag=True)
            S.text(ox + 40.64, y - 1.27, "PWR_FLAGs: the bus supplies VCC and GND (X1, six pins each).", size=1.5)
            ext = ext | W.Box(ox, y - 6, ox + 140, y + 6)
        S.text(ox, 12.7, title, size=2.5, bold=True)
        S.text(ox, 17.78, note, size=1.5)
        name_w = max(len(l) for l in note.split("\n")) * 1.5 * 0.8
        w, h = max(ext.x1, ox + name_w) - ox + 5, ext.y1 - 12.7 + 5
        paper, pw, ph = W.paper_for(w, h)
        fname = "%s-%s.kicad_sch" % (P, key)
        S.write(os.path.join(HERE, fname), gen_cf.U("video-v1.4", "sheet", key, "file"), name, paper, page)
        pwr, flg = S.pwr, S.flg
        pinhits |= S.pinhits
        nets = sorted({n for n in D.sheet_pins[name] if n not in ("VCC", "GND")})
        blocks.append((key, name, title, fname, su, page, [(n, pin_shape(D, name, n)) for n in nets]))
        stats.append((name, paper, len(items) + len(fx), S.nwired, S.nwires - S.nstubs, S.nstubs, S.nlabels, S.njunctions,
                      ("wired, ELK layering " + layering) if L is not None else "LABEL STYLE", unclear))
    gen_cf.ROOT_UUID = ROOT_UUID
    # a package's pin that its symbol does not draw (pins 3 and 11 of a 74x21: no connection inside) is left open
    drawn = lambda r: {q["num"] for ps in lib.lib(gen_cf.SYM_SUB.get(N.PARTS[r][1], N.PARTS[r][1])).pins.values() for q in ps}
    nopin = {(r, p) for r, p in gen_cf.NC if p not in drawn(r)}
    missing = [k for k in list(gen_cf.NETOF) + list(gen_cf.NC) if k not in pinhits and k not in nopin]
    if missing:
        raise SystemExit("schematic: pins not drawn: %s" % missing)
    write_root(blocks)
    return stats, lib


class Sheet0(gen_cf.Sheet):
    """only a symbol cache (the sub-sheets share it)"""


def write_root(blocks):
    """the root sheet: one sheet symbol per block, a pin for every net of the block and at each pin a local label: the
    net's name (/NAME). Nets that reach other sheets: inputs on the left, outputs on the right. A net drawn on this
    sheet only has a pin on both sides, below them (the same name twice): KiCad's ERC takes a root label for
    connected only when another label of its name stands on the root sheet (a pin's sheet does not count)"""
    out, nl = [], 0
    eff = "(effects (font (size 1.27 1.27))"
    X, Y = 25.4, 76.2
    rowh = 0
    nblocks = collections.Counter(n for b in blocks for n, s in b[6])
    for key, name, title, fname, su, page, pins in blocks:
        left = [(n, s) for n, s in pins if nblocks[n] > 1 and s in ("input", "passive")]
        right = [(n, s) for n, s in pins if nblocks[n] > 1 and s not in ("input", "passive")]
        local = [(n, s) for n, s in pins if nblocks[n] == 1]
        lw = max([len(n) for n, s in left + local] + [4]) * 1.0 + 9
        rw = max([len(n) for n, s in right + local] + [4]) * 1.0 + 9
        w = round((max([len(n) for n, s in pins] + [10]) * 2 * 1.0 + 12.7) / G) * G
        top = max(len(left), len(right))
        rows = top + (1 + len(local) if local else 0)
        h = (rows + 1) * G
        x = round((X + lw) / G) * G
        if x + w + rw > 820:
            X, Y, rowh = 25.4, Y + rowh + 20.32, 0
            x = round((X + lw) / G) * G
        y = Y
        L = ['\t(sheet (at %s %s) (size %s %s) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
             '(fields_autoplaced yes)' % (gen_cf.f(x), gen_cf.f(y), gen_cf.f(w), gen_cf.f(h)),
             '\t\t(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid "%s")' % su,
             '\t\t(property "Sheetname" %s (at %s %s 0) %s (justify left bottom)))'
             % (gen_cf.q(name), gen_cf.f(x), gen_cf.f(y - 0.7), eff),
             '\t\t(property "Sheetfile" %s (at %s %s 0) %s (justify left top)))'
             % (gen_cf.q(fname), gen_cf.f(x), gen_cf.f(y + h + 0.6), eff)]
        placed = [("L", i, n, s, "") for i, (n, s) in enumerate(left)] + \
                 [("R", i, n, s, "") for i, (n, s) in enumerate(right)]
        for i, (n, s) in enumerate(local):
            placed += [("L", top + 1 + i, n, s, ""), ("R", top + 1 + i, n, s, "2")]
        if local:
            out.append('\t(polyline (pts (xy %s %s) (xy %s %s)) (stroke (width 0.1524) (type dash)) (uuid "%s"))'
                       % (gen_cf.f(x), gen_cf.f(y + (top + 1) * G), gen_cf.f(x + w), gen_cf.f(y + (top + 1) * G),
                          gen_cf.U("video-v1.4", "rline", key)))
        for side, i, n, s, k in placed:
            py = y + (i + 1) * G
            px = x if side == "L" else x + w
            L.append('\t\t(pin %s %s (at %s %s %d) %s (justify %s)) (uuid "%s"))'
                     % (gen_cf.q(n), s, gen_cf.f(px), gen_cf.f(py), 180 if side == "L" else 0, eff,
                        "left" if side == "L" else "right", gen_cf.U("video-v1.4", "spin", key, n + k)))
            ex = px - 2 * G if side == "L" else px + 2 * G
            out.append('\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'
                       % (gen_cf.f(px), gen_cf.f(py), gen_cf.f(ex), gen_cf.f(py),
                          gen_cf.U("video-v1.4", "rw", key, n + k)))
            ang, just = (180, "right bottom") if side == "L" else (0, "left bottom")
            out.append('\t(label %s (at %s %s %d) %s (justify %s)) (uuid "%s"))'
                       % (gen_cf.q(n), gen_cf.f(ex), gen_cf.f(py), ang, eff, just,
                          gen_cf.U("video-v1.4", "rl", key, n + k)))
            nl += 1
        L += ['\t\t(instances (project "%s" (path "/%s" (page "%d"))))' % (P, ROOT_UUID, page), '\t)']
        out.append("\n".join(L))
        X = x + w + rw + 10
        rowh = max(rowh, h)
    note = ["The video card V1.4, one sheet per functional block:"]
    note += ["  sheet %d  %-12s %s" % (page, name, title) for key, name, title, fname, su, page, pins in blocks]
    note += ["", "Every net of a sheet is a pin of its sheet symbol here, and the local label at each pin names the net",
             "(/NAME, the names on the board). Above the dashed line: the nets the sheet shares with other sheets (left:",
             "it reads them, right: it drives them). Below it: the nets drawn on that sheet only, a pin on each side",
             "(KiCad's ERC counts a root label as connected only when another label of its name is on the root sheet).",
             "VCC and GND are power symbols on the sheets."]
    out.append('\t(text %s (exclude_from_sim no) (at 25.4 15.24 0) (effects (font (size 1.5 1.5)) (justify left top)) '
               '(uuid "%s"))' % (gen_cf.q("\n".join(note)), gen_cf.U("video-v1.4", "rootnote")))
    paper = W.paper_for(X - 25.4, Y + rowh + 10 - 22.86)[0]
    head = ['(kicad_sch', '\t(version 20260306)', '\t(generator "gen_v14")', '\t(generator_version "1.0")',
            '\t(uuid "%s")' % ROOT_UUID, '\t(paper "%s")' % paper,
            '\t(title_block (title "YACC1 video card V1.4") (date "%s") (rev "%s") (company "YACC1")' % (N.DATE, N.REV),
            '\t\t(comment 1 "The V1.3 card (6845, text RAM at $D000, the DOTS jumper, TV-rate video) with a PS/2 keyboard on ports PD / PE")',
            '\t\t(comment 2 "Circuit source: v14_netlist.py; these sheets are generated by gen_v14.py")',
            '\t\t(comment 3 "Design note: hardware/cards/video/kicad/v1.4/README.md"))',
            '\t(lib_symbols)']
    tail = ['\t(sheet_instances (path "/" (page "1")))', '\t(embedded_fonts no)', ')', '']
    open(os.path.join(HERE, P + ".kicad_sch"), "w").write("\n".join(head + out + tail))
    return nl


def check_schematic_netlist(netfile):
    """the schematic's exported netlist = v14_netlist.NETS (label nets come back as /NAME)"""
    s = open(netfile).read()
    s = s[s.index("(nets"):]
    got = {}
    for blk in re.split(r'\(net\s*\(code', s)[1:]:
        name = re.search(r'\(name "([^"]*)"', blk).group(1)
        if name.startswith("unconnected-"):
            continue
        got[name.lstrip("/")] = set(re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', blk))
    want = {n: set(v) for n, v in N.NETS.items()}
    bad = [n for n in set(got) | set(want) if got.get(n) != want.get(n)]
    for n in sorted(bad)[:20]:
        print("  net %s: schematic %s, v14_netlist %s" % (n, sorted(got.get(n, ()))[:6], sorted(want.get(n, ()))[:6]))
    print("schematic netlist vs v14_netlist.py: %s (%d nets)" % ("MATCH" if not bad else "%d DIFFER" % len(bad), len(want)))
    return not bad


def sch():
    probs = N.check()
    if probs:
        raise SystemExit("v14_netlist.check():\n" + "\n".join(probs))
    why = W.elk_ready()
    if why:
        raise SystemExit("gen_v14.py sch: " + why)
    local_libs()
    stats, lib = build_schematic()
    tot = [0] * 5
    for name, paper, nitems, nnets, nw, ns, nlab, nj, how, unclear in stats:
        print("  sheet %-12s %s  %3d units, %3d nets wired (%4d wires), %4d stubs, %3d labels, %3d junctions  %s%s" % (
            name, paper, nitems, nnets, nw, ns, nlab, nj, how, ("  (name labels not clear: %s)" % ", ".join(unclear))
            if unclear else ""))
        tot = [a + b for a, b in zip(tot, (nnets, nw, ns, nlab, nj))]
    rw, rl, rj = W.count(os.path.join(HERE, P + ".kicad_sch"))
    print("schematic: %s (root: %d sheet pins and labels) + %d sheets: %d nets wired (%d wires), %d stubs, %d labels, "
          "%d junctions" % ((P + ".kicad_sch", rl, len(stats)) + tuple(tot)))


# ---------------------------------------------------------------------------------------------------------------------
# 3. the project rules (as gen_v13.py's) and the board
DRU = G13.DRU.replace("video card v1.3", "video card V1.4").replace("gen_v13.py", "gen_v14.py")


def project():
    pro = json.load(open(os.path.join(ROOT, "tools", "kicad", "project-template.kicad_pro")))
    R = G13.RULES
    ds = pro["board"]["design_settings"]
    ds["rules"].update(min_clearance=R["clearance"], min_track_width=R["track"], min_via_diameter=R["via"],
                       min_through_hole_diameter=R["via_drill"], min_via_annular_width=R["annular"],
                       min_copper_edge_clearance=R["edge"], min_hole_to_hole=R["hole_to_hole"],
                       min_hole_clearance=R["hole_clearance"], min_text_height=0.8, min_text_thickness=0.12)
    ds["rule_severities"]["footprint_symbol_field_mismatch"] = "ignore"
    ds["track_widths"] = [0.0, R["track"]]
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": R["via"], "drill": R["via_drill"]}]
    base = pro["net_settings"]["classes"][0]
    base.update(track_width=R["track"], clearance=R["clearance"], via_diameter=R["via"], via_drill=R["via_drill"])
    power = dict(base, name="Power", priority=0, track_width=0.4)
    pro["net_settings"]["classes"] = [base, power]
    pro["net_settings"]["netclass_patterns"] = [{"netclass": "Power", "pattern": "GND"},
                                                {"netclass": "Power", "pattern": "VCC"}]
    pro["meta"]["filename"] = P + ".kicad_pro"
    pro["sheets"] = [[ROOT_UUID, "Root"]] + [[sheet_uuid(k[0]), k[1]] for k in SHEETS]
    json.dump(pro, open(os.path.join(HERE, P + ".kicad_pro"), "w"), indent=2)
    open(os.path.join(HERE, P + ".kicad_dru"), "w").write(DRU)
    print("project: Default %.2f mm / %.2f mm, vias %.1f / %.1f mm; class Power = GND, VCC (planes)" % (
        R["track"], R["clearance"], R["via"], R["via_drill"]))



# --- placement: (x, y, rotation) of each footprint's origin (pad 1 of every DIP / header / resistor / capacitor) --------
# THE PLACEMENT (2026-11-30), on the 220 mm outline. The ICs stand in columns, pin 1 at the top left (two parts turned
# round, pin 1 at the bottom right: ~), a capacitor beside each VCC pin. The V1.3 card's parts keep their order from the
# bus connector to the front - the text RAM and the block select by X1, the 6845 in the middle, the character generator,
# the shifter and the counter beside it, the oscillator, the 7416 by the DB9 and the RCA at the front's top, the jumpers
# at the bottom edge, the LED at the bottom corner - and the PS/2 section takes the added length, between them and the
# keyboard jack: the decode and the gates, the latches, the ATmega (turned: its PS/2, crystal and serial pins towards
# the front edge, its data pins towards the latches). The text RAM is turned (as on the V4.0): its CPU port towards the
# bus connector, its display port towards the 6845's MA pins. The columns stand 18.5 mm apart (11 mm between two
# 300-mil sockets' pin rows): routing room, as the V4.0's 15.24 mm and the V1.3's own spacing give less.
GAP = 6.3                                                 # between two chips in a column, end pin to end pin
PITCH = 18.5                                              # from one column of 300-mil sockets to the next
PLACE = {}


def ic_size(ref):
    fp = N.PARTS[ref][2]
    n = int(re.search(r"DIP-(\d+)", fp).group(1))
    w = 15.24 if "W15.24" in fp else 7.62
    return n, w


def stack(x, y, *refs):
    """a column of DIPs from y down, the first's top left pin at (x, y); a reference with a leading ~ is turned 180
    degrees (its pin 1 at the bottom right); -> the y after the last"""
    for r in refs:
        turned, r = r.startswith("~"), r.lstrip("~")
        n, w = ic_size(r)
        h = (n // 2 - 1) * G
        PLACE[r] = (x + w, y + h, 180) if turned else (x, y, 0)
        y += h + GAP
    return y


TOP = 15.0
COLUMNS = [("W0", TOP, ("~IC15", "IC18")),                      # the text RAM, the block select (over SV3)
           ("N1", TOP, ("IC23", "IC1", "IC19", "IC2")),         # the code latch, the bus gates, the $D801 latch
           ("W2", TOP, ("IC17", "IC26", "IC22")),               # the 6845, the XORs, the cursor and DE delays
           ("W3", TOP, ("IC25", "IC24", "IC28")),               # the character generator, the shifter, the dot counter
           ("N4", 62.0, ("IC20", "IC21")),                      # the oscillator (its crystal above it), the divider
           ("N5", TOP, ("IC29", "IC30", "IC36", "IC37")),       # the port decode, the strobes, the PS/2 gates
           ("N6", TOP, ("IC32", "IC33", "IC34", "IC35")),       # the PS/2 latches, the status, the flags
           ("N7", TOP, ("IC27",)), ("N7", 50.0, ("~IC31",))]    # the 7416 by the DB9; the ATmega
COLX = {}
_x = 34.0                                                 # (32 + 2: the text RAM's capacitor clear of X1's housing)
for _name, _top, _refs in COLUMNS:
    if _name not in COLX:
        if COLX:
            _x += PITCH + (7.62 if list(COLX)[-1].startswith("W") else 0.0)
        COLX[_name] = _x
    stack(COLX[_name], _top, *_refs)
GAPX = lambda col, w=7.62: COLX[col] + w + 3.2           # the capacitors' line in the gap right of a column


def pin_xy(ref, pin):
    """a DIP's pin on the board (rotation 0 or 180)"""
    x, y, rot = PLACE[ref]
    n, w = ic_size(ref)
    dx, dy = (0.0, (pin - 1) * G) if pin <= n // 2 else (w, (n - pin) * G)
    return (x + dx, y + dy) if rot == 0 else (x - dx, y - dy)


def cap_at(ref, pin, gnd):
    """a decoupling capacitor standing 3.2 mm outside a VCC pin, its other lead towards the GND pin"""
    x, y = pin_xy(ref, pin)
    n, w = ic_size(ref)
    left = min(pin_xy(ref, 1)[0], pin_xy(ref, n)[0])
    out = -3.2 if abs(x - left) < 0.01 else 3.2
    return (x + out, y, 270 if pin_xy(ref, gnd)[1] >= y else 90)


for _cap, _ic in N.DECOUPLE.items():
    PLACE[_cap] = cap_at(_ic, N.POWER_PINS[_ic][0][0], N.POWER_PINS[_ic][1][0])
PLACE["C40"] = cap_at("IC31", 20, 22)                     # the ATmega's AVCC
X1F = X1R                                                 # the front edge
_n4, _n5, _n7 = COLX["N4"], COLX["N5"], COLX["N7"]
_at = PLACE["IC31"][1] - 33.02                            # the ATmega's top (its pin 14 / 15 row)
_fa, _fb = X1F - 22.0, X1F - 18.5                         # two lines of standing resistors left of the jack
PLACE.update({
    # the bus side: the block jumper under the block select, its pull-ups under it, the bulk capacitor
    "SV3": (35.0, 104.5, 0), "RN2": (33.5, 120.6, 0), "C16": (47.0, 106.5, 0),
    # the pull-ups of the latch's -OE (R13) and of IC27 pin 8 (R14) in the gaps beside IC2 and IC1 (the latch's jumper
    # block JP1 stood under the latch at the bottom edge until 2026-11-30, when it was removed)
    "R13": (GAPX("N1") + 3.8, 83.0, 270), "R14": (GAPX("N1") + 3.8, 38.0, 270),
    # the counters' enable pull-up beside the counter; the DOTS jumper and its pull-up under the counter, at the edge
    "R10": (GAPX("W3") + 3.8, 75.0, 270), "JP2": (COLX["W3"] + 1.5, 120.2, 90), "R15": (COLX["W3"] + 9.0, 112.0, 0),
    # the oscillator: the crystal and its two resistors above IC20; the dot clock jumper under IC21, at the edge
    "Q2": (_n4 + 1.4, 52.0, 0), "R8": (_n4, 40.0, 0), "R9": (_n4, 44.5, 0),
    "SV4": (_n4 + 1.2, 120.2, 90),
    # the front edge's top: the RCA (J3 COMPOSITE) as on V1.3 (the same distance from the edge), R11 and R12 left of
    # it; above it stood the DB9 (X2), removed 2026-12-01
    "J3": (X1F - 8.895, 49.065, -90),
    "R11": (X1F - 20.0, 31.0, 90), "R12": (X1F - 20.0, 42.0, 90),
    # the keyboard jack below them (the MD-60SM's mating face on the edge), its pull-ups and the fuse left of it
    "J2": (X1F, 72.0, 0),
    "R21": (_fa, 66.0, 270), "R22": (_fb, 66.0, 270), "F1": (_fa - 0.5, 80.0, 0),
    # the ATmega's crystal right of its pins 9 and 10, its capacitors above it; the mouse lines' pull-ups right of pins 5, 11
    "Y1": (_n7 + 12.5, _at + 10.2, 0), "C41": (_n7 + 12.5, _at + 5.2, 90), "C42": (_n7 + 17.4, _at + 5.2, 90),
    "R23": (_n7 + 12.5, _at + 21.0, 270), "R24": (_n7 + 16.0, _at + 21.0, 270),
    # under the ATmega: its reset pull-up and the DTR capacitor by pin 1, the latches' pull-ups, INTREQ's pull-down
    "R16": (_n7 + 6.4, 88.5, 270), "C43": (_n7 + 10.0, 88.5, 270),
    "R18": (_n7 - 1.0, 88.5, 270), "R19": (_n7 + 2.7, 88.5, 270), "R20": (_n7 + 13.6, 88.5, 270),
    # RESETH's pull-up beside the 7416
    "R17": (GAPX("N5"), 99.0, 270),
    # the FTDI header under the ATmega and the INT-EN jumper under the 7416, along the bottom edge
    "J4": (_n7 - 2.0, 120.2, 90), "JP3": (_n5 + 2.5, 120.2, 90),
    # the power LED at the bottom corner of the front edge, its resistor above it
    "LED1": (X1F - 6.5, 119.5, 0), "R2": (X1F - 4.0, 100.0, 90),
})


def board(netfile, out):
    import pcbnew
    from pcbnew import VECTOR2I
    FM = pcbnew.FromMM
    nodes, comps = read_netlist(netfile)
    # the blank V3.2 card at the text level: its layer set, X1's place and the site text; a new, longer outline
    src = open(os.path.join(ROOT, "hardware", "bus", "blank-card", "kicad", "v3.2", "blank-card-v3.2.kicad_pcb")).read()
    src = src.replace('\t\t(2 "B.Cu" signal)', '\t\t(4 "In1.Cu" signal)\n\t\t(6 "In2.Cu" signal)\n\t\t(2 "B.Cu" signal)', 1)
    keep, x1at = [], None
    for form in G13.top_forms(src):
        kind = re.match(r"\((\w+)", form).group(1)
        if kind == "footprint":
            if '"Reference" "X1"' in form:
                x1at = [float(v) for v in re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+) ?([-\d.]*)\)', form).groups() if v]
            continue
        if kind in ("segment", "via", "arc", "zone") or (kind == "gr_line" and "Edge.Cuts" in form):
            continue
        if kind == "gr_text":
            continue                                   # the card name and the site text are placed below
        keep.append(form)
    pts = [(X0, Y0), (X1R, Y0), (X1R, Y1B), (X0, Y1B)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        keep.append('(gr_line (start %s %s) (end %s %s) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") '
                    '(uuid "%s"))' % (ax, ay, bx, by, uuid.uuid4()))
    keep += [G13.plane("GND", "In1.Cu", pts), G13.plane("VCC", "In2.Cu", pts)]
    open(out, "w").write("(kicad_pcb\n\t" + "\n\t".join(keep) + "\n)\n")
    b = pcbnew.LoadBoard(out)
    nets = {}

    def net(name):
        if name not in nets:
            ni = b.FindNet(name)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, name)
                b.Add(ni)
            nets[name] = ni
        return nets[name]

    fps = {}
    for ref, (value, symid, fpid, note) in N.PARTS.items():
        lib, name = fpid.split(":")
        libdir = os.path.join(HERE, lib + ".pretty") if lib in (N.BUSLIB, LOCAL) else os.path.join(KFP, lib + ".pretty")
        fp = pcbnew.FootprintLoad(libdir, name)
        if fp is None:
            raise SystemExit("board: footprint %s not found" % fpid)
        fp.SetFPIDAsString(fpid)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPath(pcbnew.KIID_PATH(comps[ref]))
        b.Add(fp)
        fps[ref] = fp
        if ref == "X1":
            x, y, rot = x1at[0], x1at[1], (x1at[2] if len(x1at) > 2 else 0)
        else:
            x, y, rot = PLACE[ref]
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(VECTOR2I(FM(x), FM(y)))
    n = 0
    for ref, fp in fps.items():
        for p in fp.Pads():
            key = (ref, p.GetNumber())
            if key in nodes:
                p.SetNet(net(nodes[key])); n += 1
            elif p.GetNumber() and key in UNCONNECTED:
                p.SetNet(net(UNCONNECTED[key]))
            else:
                p.SetNetCode(0)
    import math
    no_rings(b)
    for p in fps["X1"].Pads():                          # copper keepouts round the DIN connector's two screws
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            continue
        cx, cy = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
        z = pcbnew.ZONE(b)
        ls = pcbnew.LSET()
        for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
            ls.AddLayer(layer)
        z.SetLayerSet(ls)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        o = z.Outline(); o.NewOutline()
        for i in range(32):
            a = 2 * math.pi * i / 32
            o.Append(FM(cx + 4.0 * math.cos(a)), FM(cy + 4.0 * math.sin(a)))
        b.Add(z)
    tb = b.GetTitleBlock()
    tb.SetTitle("YACC1 video card V1.4"); tb.SetDate(N.DATE); tb.SetRevision(N.REV); tb.SetCompany("YACC1")
    tb.SetComment(0, "%.0f mm, four layers: gen_v14.py and build.sh from v14_netlist.py" % LENGTH)
    unclear = silk_place(b, silk_texts(b))
    pcbnew.SaveBoard(out, b)
    print("silk: every reference and legend placed clear of other silk, the pads and the edge%s" % (
        "" if not unclear else " except %s" % ", ".join(unclear)))
    G13.refill(out)
    print("board %s: %d footprints placed, %d pads on nets, %.2f x %.2f mm, 4 layers (In1 GND, In2 VCC planes)" % (
        os.path.basename(out), len(fps), n, X1R - X0, Y1B - Y0))



SILK_H, SILK_W = 1.0, 0.15       # every text on the silk: JLCPCB's standard characters (>= 1.0 mm high, >= 0.15 mm strokes)
# UP (2026-11-18, the board-layout rules, every board of every system): every silk text reads upright, left to right,
# with the card standing in the backplane, X1 down. X1 is on the left as drawn, so that is KiCad's angle 270 (0 reads
# up the card, 90 upside down). The one exception: the board's name and cottageworker.com, which may run up a side
# edge (angle 0 as drawn) and do: one line along the top edge as drawn, in the strip between the edge and the sockets'
# tops (2026-11-30): its ink 10.6-12.9 mm, between the edge (y 10.03) and the sockets' end walls (y 13.1)
NAME_X, NAME_Y, NAME_H = 60.0, 11.6, 1.5
UP = 270
# the legends: (text, x, y, size) left-justified at (x, y) at angle 0 (the name only), or (text, x, y, size, angle)
# centred on (x, y), or (text, x, y, size, angle, owner): a legend that belongs to a part and is written again, at
# its place here, whenever that part's labels are (silk_texts(b, only): the other legends stay where they stand)
SILK = [("YACC1 Video Card V1.4  cottageworker.com", NAME_X, NAME_Y, NAME_H),
        ("KEYBOARD (PURPLE)", X1R - 14.6, 72.0, 1.0, UP)]
# J4's six pins run along the bottom edge: each pin's name above it (2.54 mm apart across the standing card); pin 1's
# says the cable's black wire goes there, "GND BLK" (2026-11-30: the two lines "PIN 1 GND: BLACK" and "PIN 3 VCC: NC"
# beside the header removed), its centre moved up so that its end stays as far from the pin as the others'
_j4x, _j4y = PLACE["J4"][:2]
SILK += [(t, _j4x + 2.54 * k, _j4y - (6.2 if k == 0 else 4.2), 1.0, UP)
         for k, t in enumerate(("GND BLK", "CTS", "VCC", "TXD", "RXD", "DTR"))]
# the jumpers' positions (the board-layout rules: every position labelled with what it selects; the function itself
# stands beside the reference, COMPANION). SV3's four rows, top to bottom A15, A14, A13, A12: each row's address line
# by its number at its right, the key in a line beside them
_sv3x, _sv3y = PLACE["SV3"][:2]
SILK += [("%d" % (15 - k), _sv3x + 4.9, _sv3y + 2.54 * k, 1.0, UP) for k in range(4)]
SILK += [("A15-A12, ON=0", _sv3x + 6.6, _sv3y + 3.81, 1.0, UP)]
# SV4: 1-2 the crystal, 2-3 half of it (its pins along the bottom edge, pin 1 at the left)
_sv4x, _sv4y = PLACE["SV4"][:2]
SILK += [("1-2: 12MHz", _sv4x - 3.6, _sv4y - 5.5, 1.0, UP), ("2-3: 6MHz", _sv4x - 2.0, _sv4y - 5.5, 1.0, UP)]
# JP2: "DOTS: ON=8" (its companion) over "OFF=6", as they read with the card standing (2026-11-30): the reference and
# the companion stand where the placer had them (LABEL_AT, "stack"), OFF=6 a line below the companion (1.5 mm), its
# start under ON=8's (ON=8 starts 0.23 mm after the companion's centre at 1 mm; OFF=6 is 5.2 mm long)
_jp2x, _jp2y = PLACE["JP2"][:2]
SILK += [("OFF=6", _jp2x - 3.0, _jp2y - 9.0 + 0.23 + 5.2 / 2, 1.0, UP, "JP2")]
# JP3: fitted, the card may pull -INT (polled: left off)
_jp3x, _jp3y = PLACE["JP3"][:2]
SILK += [("ON: -INT", _jp3x + 1.27, _jp3y - 5.0, 1.0, UP)]
# the text beside a reference (the board-layout rules): each IC's type, the LED's and the jumpers' function, every
# resistor's, network's, capacitor's and crystal's value
TYPE_SHORT = {}
VALUE_SHORT = {"C16": "47u", "F1": "0.5A"}
COMPANION = dict({r: TYPE_SHORT.get(r, v[0]) for r, v in N.PARTS.items() if r.startswith("IC")},
                 **{r: VALUE_SHORT.get(r, v[0]) for r, v in N.PARTS.items() if re.match(r"(RN?|C|Q|Y|F)\d", r)},
                 LED1="PWR", JP2="DOTS: ON=8", JP3="INT-EN", SV3="BLOCK", SV4="DOTCLK",
                 X1="DIN41612 96", J3="COMPOSITE", J4="FTDI")
# the parts whose companion is the footprint's own value field, shown on the silk: their library footprints have no
# courtyard, so a free text cannot be told to belong to them (pcb-check's LABELS), but their own field can
VALUE_FIELD = {"X1", "J3"}
# the BOM names these parts, where their value is the label on the silk (2026-11-30 to 12-01: X2, the DB9, read TTL 5151;
# X2 is gone, and no part needs it now)
BOM_VALUE = {}
# the labels given their place: {reference: (x, y, "line" | "stack")} - where the reference's text stands (its centre)
# and how its companion stands to it. silk_place() puts these before it places the rest
LABEL_AT = {
    # the keyboard jack's reference above its legend, clear of the jack: beside the jack's top (the placer's place) the
    # jack's body covered it in the render with the parts fitted (2026-11-30)
    "J2": (X1R - 14.6, 62.8, "line"),
    # JP2's reference where the placer put it, so that OFF=6 (a legend) stands under its companion's ON=8
    "JP2": (_jp2x, _jp2y - 9.0, "stack"),
}
UNCONNECTED = {}                                         # filled from the schematic's netlist by board()


FRESH = set()                           # silk_texts(b, only): the legends it wrote anew, for silk_place() to place


def silk_texts(b, only=None):
    """the board's own silkscreen texts written afresh: every legend of SILK and one text per COMPANION (placed by
    silk_place()); the old ones removed first, so a finished board takes the current lists. -> {ref: companion text}

    With only, a set of references (2026-11-20): the board's texts stay as they are but for those parts' and for the
    legends that are new, gone or moved. Kept: a legend of SILK that stands within 3.2 mm of its place (silk_place()
    moves a legend by up to 3 mm) and does not belong to one of those parts (its sixth item), every other part's
    companion, a value legend ("C3 C20: 100n") of other parts.
    Taken off: the named parts' companions and value legends, and every other text that SILK no longer has. Written
    anew: the named parts' companions, and the legends of SILK that found no text of theirs (FRESH). The placer run
    over the whole board again moved labels of parts nobody had touched - which of them find no room beside their
    part decides the order of all the others - and beside the VGA socket's resistors it set R6's value next to R5's
    reference. So a change to some parts re-places those parts' labels alone. -> {ref: text} of the named parts"""
    import math
    import pcbnew
    from pcbnew import VECTOR2I
    FM, MM = pcbnew.FromMM, pcbnew.ToMM
    FRESH.clear()
    fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
    old = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS]
    have = {}                                             # a legend's place in SILK -> the board's text that is it
    if only is None:
        for d in old:
            b.Delete(d)
    else:
        only = set(only)
        at = lambda d: (MM(d.GetPosition().x), MM(d.GetPosition().y))
        near = sorted((math.hypot(at(d)[0] - e[1], at(d)[1] - e[2]), k, i) for k, e in enumerate(SILK)
                      for i, d in enumerate(old) if d.GetText() == e[0] and not (len(e) > 5 and e[5] in only))
        mine = set()
        for dist, k, i in near:                           # each legend its nearest text, each text one legend
            if dist <= 3.2 and k not in have and i not in mine:
                have[k] = old[i]; mine.add(i)
        drop = set()
        for ref in sorted(only):                          # a named part's companion: the nearest text with its words
            cands = [i for i, d in enumerate(old) if i not in mine and i not in drop and d.GetText() == COMPANION.get(ref)]
            if cands:
                rx, ry = at(fps[ref].Reference())
                drop.add(min(cands, key=lambda i: math.hypot(at(old[i])[0] - rx, at(old[i])[1] - ry)))
        others = {v for r, v in COMPANION.items() if r not in only}
        for i, d in enumerate(old):
            if i in mine or i in drop:
                continue
            m = re.match(r"((?:[A-Z]+\d+ ?)+): ", d.GetText())
            if m and all(r in N.PARTS for r in m.group(1).split()):      # a value legend: kept if it names none of them
                if any(r in only for r in m.group(1).split()):
                    drop.add(i)
            elif d.GetText() not in others:               # a legend SILK no longer has, or has somewhere else
                drop.add(i)
        for i in drop:
            b.Delete(old[i])

    def text(s, size):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(VECTOR2I(FM(size), FM(size))); t.SetTextThickness(FM(max(SILK_W, size * 0.15)))
        b.Add(t)
        return t

    for k, (s, x, y, size, *ang) in enumerate(SILK):
        if k in have:
            continue
        t = text(s, size)
        if ang:                                           # centred on (x, y), turned by ang[0]
            t.SetTextAngleDegrees(ang[0])
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        else:
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        t.SetPosition(VECTOR2I(FM(x), FM(y)))
        if only is not None:
            FRESH.add(t.m_Uuid.AsString())
    comp = {}
    for ref, s in sorted(COMPANION.items()):
        if only is not None and ref not in only:
            continue
        if ref in VALUE_FIELD:
            t = comp[ref] = fps[ref].Value()
            assert t.GetText() == s, (ref, t.GetText())
            t.SetLayer(pcbnew.F_SilkS); t.SetVisible(True)
            t.SetTextSize(VECTOR2I(FM(SILK_H), FM(SILK_H))); t.SetTextThickness(FM(SILK_W))
        else:
            t = comp[ref] = text(s, SILK_H)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    return comp


def silk_place(b, comp=None, only=None):
    """R2-9 (2026-10-23), the board-layout rules (2026-10-24): the silkscreen texts placed clear of each other, of every
    footprint's silk graphics, of the pads, of the board edge and of every part's body - its own too: a reference stays
    readable with the part fitted. A DIP's body is its socket's outline (socket_check(): the widest stamped sockets),
    a part without a Fab outline (X2, J3) its silk and pads, X1 its whole housing. The legends (SILK) stay where they are
    unless they meet something, then move by up to 3 mm; each reference goes to the free spot nearest its footprint's
    library default (above, below, beside the body, turned if need be; an IC's: above it, else below it, else turned in
    the gap at its right, then at its left), on one line with its companion text (an IC's
    type, a jumper's or the LED's function: "IC30 74LS138", read as one) or, for the non-ICs, with the companion under
    it; a spot beside the part (along its own side) is taken before one that reaches past it. A part's value (R, RN, C,
    Q, Y, F: 2026-11-03) that finds no such spot stands apart from the reference, beside the part or next to the
    reference, else in a legend ("C3 C20: 100n", LEGEND); a passive's texts stand nearer their own part than any other
    non-IC part; the parts that needed this are placed earlier in another round (SPLIT, LEGEND). Geometry by the texts'
    ink and the shapes' bounding boxes (a slanted line as a chain of small boxes), so it is a little stricter than
    KiCad's DRC. X2's library texts "F09" and "2,54" go to the Fab layer; X1's pin numbers "1" and "32" are raised to 0.8 mm /
    0.15 mm (at 1.0 mm "32" meets the housing's outline).
    -> the texts left where they still meet something"""
    import math
    import pcbnew
    from pcbnew import VECTOR2I
    MM, FM = pcbnew.ToMM, pcbnew.FromMM
    CLR_SILK, CLR_PAD, EDGE, CLR_IC = 0.15, 0.2, 0.4, 1.0
    comp = comp or {}

    def bx(bb, g=0.0):
        return (MM(bb.GetLeft()) - g, MM(bb.GetTop()) - g, MM(bb.GetRight()) + g, MM(bb.GetBottom()) + g)

    def ink(t, g=0.0):                                  # a text's strokes, not its (taller) text box
        return bx(t.GetEffectiveTextShape().BBox(), g)

    def hit(a, c):
        return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]

    def apart(a, c):                                    # the distance between two boxes (0 when they meet)
        return math.hypot(max(c[0] - a[2], a[0] - c[2], 0.0), max(c[1] - a[3], a[1] - c[3], 0.0))

    def union(qs):
        return (min(q[0] for q in qs), min(q[1] for q in qs), max(q[2] for q in qs), max(q[3] for q in qs))

    def shape_boxes(s, g):
        w = MM(s.GetWidth()) / 2 + g
        kind = s.GetShapeStr()
        if kind in ("Rect", "Line"):
            pts = [(MM(v.x), MM(v.y)) for v in s.GetRectCorners()] if kind == "Rect" else \
                  [(MM(s.GetStart().x), MM(s.GetStart().y)), (MM(s.GetEnd().x), MM(s.GetEnd().y))]
            edges = list(zip(pts, pts[1:] + pts[:1])) if kind == "Rect" else [tuple(pts)]
            out = []
            for (ax, ay), (cx, cy) in edges:
                n = max(1, int(math.hypot(cx - ax, cy - ay)))
                for i in range(n):
                    x0, y0 = ax + (cx - ax) * i / n, ay + (cy - ay) * i / n
                    x1, y1 = ax + (cx - ax) * (i + 1) / n, ay + (cy - ay) * (i + 1) / n
                    out.append((min(x0, x1) - w, min(y0, y1) - w, max(x0, x1) + w, max(y0, y1) + w))
            return out
        return [bx(s.GetBoundingBox(), g)]

    fixed, placed, unclear = [], [], []
    fps = list(b.GetFootprints())
    for fp in fps:
        ref = fp.GetReference()
        for p in fp.Pads():
            fixed.append(bx(p.GetBoundingBox(), CLR_PAD))
        for it in fp.GraphicalItems():
            if it.GetLayer() != pcbnew.F_SilkS:
                continue
            if it.GetClass() == "PCB_TEXT":
                if ref == "X2" and it.GetText() in ("F09", "2,54"):
                    it.SetLayer(pcbnew.F_Fab)
                    continue
                if it.GetTextHeight() < FM(0.8):
                    it.SetTextSize(VECTOR2I(FM(0.8), FM(0.8)))
                if it.GetTextThickness() < FM(SILK_W):
                    it.SetTextThickness(FM(SILK_W))
                if it.GetTextAngleDegrees() % 360 != UP:       # the library's own texts (X1's row letters a, b, c and
                    it.SetTextAngleDegrees(UP)                 # pin numbers): turned in place to read with the card standing
                it.SetKeepUpright(False)                       # (KiCad's "keep upright" would draw a 270 as a 90)
                fixed.append(ink(it, CLR_SILK))
            else:
                fixed.extend(shape_boxes(it, CLR_SILK))
    bodies, outline = {}, {}                            # no text on any part's body; outline: what a text stands beside
    fabs = {}                                           # the Fab outline alone: no text's box on it (pcb-check's LABELS)
    for fp in fps:
        ref = fp.GetReference()
        fab = [bx(it.GetBoundingBox()) for it in fp.GraphicalItems()
               if it.GetLayer() == pcbnew.F_Fab and it.GetClass() != "PCB_TEXT"]
        silk = [bx(it.GetBoundingBox()) for it in fp.GraphicalItems()
                if it.GetLayer() == pcbnew.F_SilkS and it.GetClass() != "PCB_TEXT"]
        pads = [bx(p.GetBoundingBox()) for p in fp.Pads()]
        body = fab
        if "DIP-" in fp.GetFPIDAsString():              # the socket (socket_check's walls)
            xs = [MM(p.GetPosition().x) for p in fp.Pads()]
            ys = [MM(p.GetPosition().y) for p in fp.Pads()]
            ax, ay = (END_WALL, SIDE_WALL) if max(xs) - min(xs) > max(ys) - min(ys) else (SIDE_WALL, END_WALL)
            ax, ay = ax + 0.2, ay + 0.2                 # (the review's V4-14: a text's strokes stood up to 0.13 mm inside)
            body = fab + [(min(xs) - ax, min(ys) - ay, max(xs) + ax, max(ys) + ay)]
        elif ref in ("X1", "J3", "X2"):                 # the housings: their silk and pads (X1: also 2.5 mm past its
            body = fab + silk + pads                    # ends, the DIN 41612 housing's ends beyond its silk, with room)
            if ref == "X1":
                u = union(body)
                body = [(u[0], u[1] - 2.5, u[2], u[3] + 2.5)]
        if body:
            bodies[ref] = union(body)
        if fab:
            fabs[ref] = union(fab)
        outline[ref] = union(pads + silk + body)

    def free(r, t=None):                                # r: a text's ink; t: the text, whose whole box (KiCad's, taller
        if r[0] < X0 + EDGE or r[1] < Y0 + EDGE or r[2] > X1R - EDGE or r[3] > Y1B - EDGE:   # than the ink) stays off
            return False                                # every body (2026-11-10: pcb-check's LABELS measures that box)
        if any(hit(r, q) for q in bodies.values()):
            return False
        if t is not None and any(hit(bx(t.GetBoundingBox()), q) for q in fabs.values()):
            return False
        return not any(hit(r, q) for q in fixed) and not any(hit(r, q) for q in placed)

    def put(t, x, y, a):
        t.SetTextAngleDegrees(a)
        t.SetPosition(VECTOR2I(FM(x), FM(y)))

    compids = {c.m_Uuid.AsString() for c in comp.values()}
    legends = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS
               and d.m_Uuid.AsString() not in compids]
    if only is not None:                                # only: some parts' labels (silk_texts(b, only)). Every text
        for d in legends:                               # that stays is in the way as it stands, and so is every
            if d.m_Uuid.AsString() not in FRESH:        # other part's reference; the new legends are placed
                placed.append(ink(d, CLR_SILK))
        for fp in fps:
            t = fp.Reference()
            if fp.GetReference() not in only and t.IsVisible() and t.GetLayer() == pcbnew.F_SilkS:
                placed.append(ink(t, CLR_IC if fp.GetReference().startswith("IC") else CLR_SILK))
        legends = [d for d in legends if d.m_Uuid.AsString() in FRESH]
    for d in legends:                                   # 1. the legends, near their own place
        x, y, a = MM(d.GetPosition().x), MM(d.GetPosition().y), d.GetTextAngleDegrees()
        offs = sorted({(i * 0.25, j * 0.25) for i in range(-12, 13) for j in range(-12, 13)},
                      key=lambda o: (abs(o[0]) + abs(o[1]), abs(o[1]), o))
        # then, if nothing within 3 mm is clear (2026-11-18: the legends turned to UP), the nearest clear spot within 15
        offs += sorted({(i * 0.25, j * 0.25) for i in range(-60, 61) for j in range(-60, 61)} - set(offs),
                       key=lambda o: (math.hypot(*o), o))
        for i, j in offs:
            put(d, x + i, y + j, a)
            if free(ink(d), d):
                break
        else:
            put(d, x, y, a)
            unclear.append(d.GetText())
        placed.append(ink(d, CLR_SILK))

    libfp = {}

    def default(fp):                                    # the library footprint's reference, where the board has it
        fpid = fp.GetFPIDAsString()
        if fpid not in libfp:
            lib, name = fpid.split(":")
            d = os.path.join(HERE, lib + ".pretty") if lib in (N.BUSLIB, LOCAL) else os.path.join(KFP, lib + ".pretty")
            libfp[fpid] = pcbnew.FootprintLoad(d, name)
        f = libfp[fpid]
        f.SetOrientation(fp.GetOrientation()); f.SetPosition(fp.GetPosition())
        r = f.Reference()
        return MM(r.GetPosition().x), MM(r.GetPosition().y), r.GetTextAngleDegrees() % 180

    def extent(t, a):                                   # the ink box of t at angle a, centred on (0, 0)
        put(t, 0, 0, a)
        return ink(t)

    # an IC's label runs along the side it is on, and every label is at UP (along the chip's long side, as drawn): at the
    # chip's right as drawn (above it, with the card standing), else at its left
    SIDES = {"right": 0.0, "left": 2.0, "above": 4.0, "below": 6.0}
    del SPLIT[:]                                        # the parts whose value stands apart from the reference
    # 1b. the labels given their place (LABEL_AT): the reference there, its companion on its line or on the next one,
    # before the placer takes the rest. One that is not clear there is named: the place is to be chosen again
    byref = {fp.GetReference(): fp for fp in fps}
    for ref, (x, y, kind) in sorted(LABEL_AT.items()):
        if only is not None and ref not in only:
            continue
        t, c = byref[ref].Reference(), comp.get(ref)
        t.SetVisible(True); t.SetLayer(pcbnew.F_SilkS)
        for u in (t, c):
            if u is not None:
                u.SetTextSize(VECTOR2I(FM(SILK_H), FM(SILK_H))); u.SetTextThickness(FM(SILK_W))
                u.SetKeepUpright(False)
                u.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); u.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        er = extent(t, UP)
        put(t, x, y, UP)
        ok = free(ink(t), t)
        if c is not None:
            ec = extent(c, UP)                          # (the same two arrangements as the placer's "line" and "stack")
            pc = (0.0, er[3] + 0.7 - ec[1]) if kind == "line" else (er[0] - 0.35 - ec[2], 0.0)
            put(c, x + pc[0], y + pc[1], UP)
            ok = ok and free(ink(c), c) and not hit(ink(c), ink(t, CLR_SILK))
        if not ok:
            unclear.append("%s (LABEL_AT)" % ref)
        placed.append(ink(t, CLR_SILK))
        if c is not None:
            placed.append(ink(c, CLR_SILK))
    # 2. the references (ICs, then the others with a companion). A part that found no room beside it (far) is placed
    # earlier in the next round, before the neighbours that took its room; the round with the fewest such parts is kept.
    placed0, unclear0 = list(placed), list(unclear)

    def round_(first):
        order = lambda fp: (not fp.GetReference().startswith("IC"), fp.GetReference() not in first,
                            first.index(fp.GetReference()) if fp.GetReference() in first else 0,
                            fp.GetReference() not in comp, fp.GetReference())
        placed[:], unclear[:], far = list(placed0), list(unclear0), []   # far: not on one line / stacked
        del SPLIT[:]
        LEGEND.clear()
        for fp in sorted(fps, key=order):
            ref = fp.GetReference()
            t = fp.Reference()
            if ref in LABEL_AT or (only is not None and ref not in only):   # placed in 1b, or not to be placed
                continue
            if ref == "J3":                                # the RCA library footprint hides its reference
                t.SetVisible(True); t.SetLayer(pcbnew.F_SilkS)
            if not t.IsVisible() or t.GetLayer() != pcbnew.F_SilkS:
                continue
            t.SetTextSize(VECTOR2I(FM(SILK_H), FM(SILK_H))); t.SetTextThickness(FM(SILK_W))
            t.SetKeepUpright(False)                         # KiCad's "keep upright" would draw UP (270) as 90
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
            t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
            c = comp.get(ref)
            if c is not None:
                c.SetKeepUpright(False)
            o = outline[ref]
            x0, y0, x1, y1 = o
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy, da = default(fp)
            isic = ref.startswith("IC")

            def spots(U, a, pen, pc):                       # the places of a block U (ink box round its anchor text)
                out = []                                    # (cost, angle, (anchor x, y), (companion x, y) or None, beside)
                W, H = U[2] - U[0], U[3] - U[1]
                for gap in (0.2, 0.6, 1.2, 2.0):
                    for k in range(-40, 41):
                        s = k * 0.5
                        for side, bx0, by0 in (("above", cx + s - W / 2, y0 - gap - H), ("below", cx + s - W / 2, y1 + gap),
                                               ("left", x0 - gap - W, cy + s - H / 2), ("right", x1 + gap, cy + s - H / 2)):
                            along = "x" if side in ("above", "below") else "y"
                            if isic and (a % 180 == 0) != (along == "x"):
                                continue                    # an IC's reference and type run along the side they are on
                            # beside the part: the block within the outline's span on that side (1 mm over at most)
                            span, size = (x1 - x0, W) if along == "x" else (y1 - y0, H)
                            over = max(0.0, abs(s) - max(0.0, (span - size) / 2) - 1.0)
                            rx, ry = bx0 - U[0], by0 - U[1]
                            if isic:                        # an IC: above it, else below, else in the gap at its right, left
                                cost = SIDES[side] + 0.2 * abs(s) + gap + pen
                            else:                           # the rest: nearest the library's place
                                cost = math.hypot(bx0 + W / 2 - dx, by0 + H / 2 - dy) + (1.5 if a != da else 0) + pen
                            cost += 10 * min(over, 1.0) + over
                            out.append((cost, a, (rx, ry), (rx + pc[0], ry + pc[1]) if pc else None, over == 0))
                return out

            cands, alone, lone = [], [], []                 # the blocks; the reference alone; the companion alone
            for a in (UP,):
                er = extent(t, a)
                ec = extent(c, a) if c else None
                # an IC's type goes on the reference's line; on a second line beside it (stacked) only where no line
                # fits anywhere round the chip (2026-11-10: IC49, "ATmega328P-P" in the gap at its left)
                arr = [("one", 0.0)] if c is None else [("line", 0.0), ("stack", 100.0 if isic else 0.8)]
                for kind, pen in arr:
                    # the companion's centre relative to the reference's, and the block's ink box around the reference's
                    if kind == "one":
                        pc, U = None, er
                    else:
                        # (a = UP, 270: the text reads down the board as drawn, its top towards the front edge)
                        if kind == "line":                  # "IC30 74LS138": the companion after the reference
                            pc = (0.0, er[3] + 0.7 - ec[1])
                        else:                               # stacked: the companion on the next line, towards X1
                            pc = (er[0] - 0.35 - ec[2], 0.0)
                        U = union([er, (ec[0] + pc[0], ec[1] + pc[1], ec[2] + pc[0], ec[3] + pc[1])])
                    cands += spots(U, a, pen, pc)
                if c is not None and not isic:
                    alone += [q for q in spots(er, a, 0.0, None) if q[4]]
                    lone += spots(ec, a, 0.0, None)
            key = lambda q: (round(q[0], 6), q[1], q[2])
            cands.sort(key=key)
            alone.sort(key=key)

            others = [r for r in outline if r != ref and not r.startswith("IC")]

            passive = re.match(r"(RN?|C|Q|Y|F)\d", ref)

            def owns(q):                                    # a passive's text nearer its own part than any other part's
                g = apart(q, outline[ref])                  # but an IC's (the ICs' gaps hold the capacitors' texts)
                return not passive or all(g <= apart(q, outline[r]) for r in others)

            def block(qs, own=True):                        # the first block of qs clear of everything
                for cost, a, (rx, ry), cp, _ in qs:
                    put(t, rx, ry, a)
                    if not free(ink(t), t) or (own and not owns(ink(t))):
                        continue
                    if c is not None:
                        put(c, cp[0], cp[1], a)
                        if not free(ink(c), c) or hit(ink(c), ink(t, CLR_SILK)):
                            continue
                    return True
                return False

            def split(near):                                # the reference beside its part and the companion beside it too
                cfree = []                                  # (near) or next to the reference (1.5 mm from its ink), as
                for _, a, (x, y), _, beside in lone:        # close to the reference as the room allows
                    if near and not beside:
                        continue
                    put(c, x, y, a)
                    if free(ink(c), c) and (not near or owns(ink(c))):
                        cfree.append((a, (x, y), ink(c)))
                best, n = None, 0
                for cost, a, (rx, ry), _, _ in alone:
                    put(t, rx, ry, a)
                    if not free(ink(t), t) or not owns(ink(t)):
                        continue
                    ri = ink(t, CLR_SILK)
                    for ca, cp, ci in cfree:
                        if hit(ci, ri) or (not near and not hit(ci, ink(t, 1.5))):
                            continue
                        d = math.hypot((ci[0] + ci[2] - ri[0] - ri[2]) / 2, (ci[1] + ci[3] - ri[1] - ri[3]) / 2)
                        if best is None or cost + 2 * d < best[0] - 1e-9:
                            best = (cost + 2 * d, a, (rx, ry), ca, cp)
                    n += 1
                    if n >= 40:
                        break
                if best is None:
                    return False
                _, a, (rx, ry), ca, (x, y) = best
                put(t, rx, ry, a)
                put(c, x, y, ca)
                return True

            def alone_beside():                             # the reference by itself beside its part
                for cost, a, (rx, ry), _, _ in alone:
                    put(t, rx, ry, a)
                    if free(ink(t), t) and owns(ink(t)):
                        return True
                return False

            # an IC's label, a part without a companion: the best clear place; the others' reference and value: on one line
            # or stacked beside the part, else each beside the part, the value nearest the reference, else the reference
            # beside the part and the value next to it, else the reference beside the part and the value in a legend with
            # the others' in the same plight (LEGEND), else the block anywhere clear
            if isic or c is None:
                ok = block(cands)
            else:
                ok = block([q for q in cands if q[4]])
                if not ok:
                    far.append(ref)
                    ok = True
                    if split(True) or split(False):
                        SPLIT.append(ref)
                    elif alone_beside():
                        LEGEND[ref] = c.GetText()
                    else:
                        ok = block(cands) or block(cands, own=False)
            if not ok:
                cost, a, (rx, ry), cp, _ = cands[0]
                put(t, rx, ry, a)
                if c is not None:
                    put(c, cp[0], cp[1], a)
                unclear.append(ref)
            g = CLR_IC if ref.startswith("IC") else CLR_SILK  # an IC's label stands apart from the texts placed after it
            placed.append(ink(t, g))
            if c is not None and ref not in LEGEND:
                placed.append(ink(c, g))
        return (len(unclear), len(far) - len(SPLIT) - len(LEGEND), len(LEGEND), len(SPLIT)), far

    first, best, seen = [], None, set()
    for _ in range(8):
        score, far = round_(first)
        if best is None or score < best[0]:
            best = (score, list(first))
        if not far:
            break
        # the next round: the parts placed anywhere or given a legend first, then the earlier order, then the split ones
        worst = [r for r in far if r not in SPLIT]
        first = worst + [r for r in first if r not in worst] + [r for r in SPLIT if r not in first and r not in worst]
        if tuple(first) in seen:
            break
        seen.add(tuple(first))
    if first != best[1]:
        round_(best[1])
    # 3. the legends: "C3 C20: 100n" for the parts whose value found no room beside them, nearest those parts
    groups = collections.defaultdict(list)
    for ref, v in LEGEND.items():
        groups[v].append(ref)
    num = lambda r: (re.match(r"[A-Z]+", r).group(0), int(re.search(r"\d+", r).group(0)))
    for v, refs in sorted(groups.items()):
        refs.sort(key=num)
        t = comp[refs[0]]
        for r in refs[1:]:
            b.Delete(comp.pop(r))
        t.SetText("%s: %s" % (" ".join(refs), v))
        us = [outline[r] for r in refs]
        gx, gy = sum(u[0] + u[2] for u in us) / 2 / len(us), sum(u[1] + u[3] for u in us) / 2 / len(us)
        offs = sorted(((i * 0.25, j * 0.25) for i in range(-100, 101) for j in range(-100, 101)),
                      key=lambda o: (math.hypot(*o), o))
        for i, j in offs:
            put(t, gx + i, gy + j, UP)
            if free(ink(t), t):
                break
        else:
            unclear.append(t.GetText())
        placed.append(ink(t, CLR_SILK))
    return unclear


SPLIT = []                              # silk_place(): the references whose value had to stand apart from them
LEGEND = {}                             # silk_place(): {ref: value} of the values that went into a legend
SIDE_WALL, END_WALL = 1.3, 1.9          # a DIP socket's walls beyond its pin rows / its end pins (stamped sockets' worst)


def socket_check(b):
    """R2-2 (2026-10-23): every DIP in a socket - the socket's outline (the pin rows + 1.3 mm at the sides, the end pins +
    1.9 mm at the ends) must clear every other socket's outline and every other part's pads and body (each pad, Fab and
    silk shape on its own: a resistor's pad and its body outline are not one box); a courtyard is only ~0.5 mm round the pins. -> (problems, the smallest gaps)"""
    import pcbnew
    MM = pcbnew.ToMM
    socks, bodies = {}, {}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if "DIP-" in fp.GetFPIDAsString():
            xs = [MM(p.GetPosition().x) for p in fp.Pads()]
            ys = [MM(p.GetPosition().y) for p in fp.Pads()]
            ax, ay = (END_WALL, SIDE_WALL) if max(xs) - min(xs) > max(ys) - min(ys) else (SIDE_WALL, END_WALL)
            socks[ref] = (min(xs) - ax, min(ys) - ay, max(xs) + ax, max(ys) + ay)
        elif ref != "X1":                                # each pad, each Fab / silk shape on its own
            bodies[ref] = [(MM(r.GetLeft()), MM(r.GetTop()), MM(r.GetRight()), MM(r.GetBottom())) for r in
                           [p.GetBoundingBox() for p in fp.Pads()] + [it.GetBoundingBox() for it in fp.GraphicalItems()
                            if it.GetLayer() in (pcbnew.F_Fab, pcbnew.F_SilkS) and it.GetClass() != "PCB_TEXT"]]
    gap = lambda A, C: max(C[0] - A[2], A[0] - C[2], C[1] - A[3], A[1] - C[3])
    res = []
    refs = sorted(socks)
    for i, a in enumerate(refs):
        res += [(gap(socks[a], socks[c]), a, c, "socket") for c in refs[i + 1:]]
        res += [(min(gap(socks[a], B) for B in bs), a, c, "body") for c, bs in bodies.items()]
    res.sort()
    probs = ["socket %s meets %s %s (%.2f mm)" % (a, "socket" if k == "socket" else "the body of", c, g)
             for g, a, c, k in res if g < 0]
    return probs, res[:6], len(socks)


def no_rings(b):
    """every unplated hole without copper: its pad made the drill's size (2026-11-30). The library's pads for X1's two
    unplated holes were 0.31 mm wider than the drill (3.10 mm on 2.79 mm), so each left a thin ring on every copper
    layer that joins nothing (pcb-check's INDEPENDENT check); the same as on the video card V4.1 (2026-11-25) and the
    I/O card V1.2 (2026-11-27). -> the pads changed, as 'REF hole' strings"""
    import pcbnew
    done = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH and (p.GetSize().x > p.GetDrillSize().x or
                                                                p.GetSize().y > p.GetDrillSize().y):
                p.SetSize(p.GetDrillSize())
                done.append("%s hole" % fp.GetReference())
    return done


def rings_cmd(pcb, out=None):
    """gen_v14.py rings <pcb> [out]: no_rings() on a finished board - those pads only: no other pad, part, track, via,
    zone or text is touched (board() does the same on every new one)"""
    import pcbnew
    b = pcbnew.LoadBoard(pcb)
    done = no_rings(b)
    pcbnew.SaveBoard(out or pcb, b)
    print("rings: %d unplated pads made their drill's size%s" % (len(done), (": " + ", ".join(sorted(done))) if done else ""))
    return True


def jp1_cmd(pcb, out=None):
    """gen_v14.py jp1 <pcb> [out] (2026-11-30): JP1 taken off a routed board. JP1 (2x7) carried the $D801 latch's free
    inputs, bit 1 and bits 4-7, which nothing reads; v14_netlist.py ties them to VCC (IC2 pins 4, 13, 14, 17, 18).
    The footprint goes, and with it the tracks and vias of the five nets that joined those pins to it (N$7-N$10,
    N$14: each ran from IC2 to JP1 and nowhere else); the five pads go on VCC, which they reach through the In2 plane
    as every VCC pin does (planes() fills it again). No other part, track or via is touched"""
    import pcbnew
    b = pcbnew.LoadBoard(pcb)
    gone = {"N$7", "N$8", "N$9", "N$10", "N$14"}
    fp = b.FindFootprintByReference("JP1")
    if fp is not None:
        b.Remove(fp)
    tracks = [t for t in b.GetTracks() if t.GetNetname().lstrip("/") in gone]   # (the board names them /N$7 ...)
    for t in tracks:
        b.Remove(t)
    vcc = b.FindNet("VCC")
    ic2 = b.FindFootprintByReference("IC2")
    for p in ic2.Pads():
        if p.GetNumber() in ("4", "13", "14", "17", "18"):
            p.SetNet(vcc)
    pcbnew.SaveBoard(out or pcb, b)
    left = sorted({p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname().lstrip("/") in gone})
    print("jp1: JP1 %s; %d tracks and vias of %s removed; IC2 pins 4, 13, 14, 17, 18 on VCC%s"
          % ("removed" if fp is not None else "already gone", len(tracks), " ".join(sorted(gone)),
             ("; still on a pad: " + " ".join(left)) if left else ""))
    return not left


def geom(pcb, out):
    """gen_v14.py geom <pcb> <out.json> (2026-12-01, from the I/O card V1.2's gen_io12.py): what print_1to1.py draws, in board mm, read from the board itself - the
    outline; the front silkscreen as KiCad's own filled outlines, texts included, so the print shows it as the board
    has it; the parts' bodies (the Fab layer's lines) the same way; every pad's outline with its hole; each part's
    place and the box of its body; and the board file's SHA-256, which the print carries: a sheet of paper can be
    matched to the board it was made from"""
    import pcbnew, hashlib
    b = pcbnew.LoadBoard(pcb)
    T = lambda v: round(pcbnew.ToMM(v), 3)
    ring = lambda c: [(T(c.CPoint(k).x), T(c.CPoint(k).y)) for k in range(c.PointCount())]

    def rings(ps):                                         # [[outline, hole, hole...], ...]
        return [[ring(ps.Outline(i))] + [ring(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]
                for i in range(ps.OutlineCount())]

    silk = pcbnew.SHAPE_POLY_SET()                         # the whole layer, texts and all, as it is plotted
    b.ConvertBrdLayerToPolygonalContours(pcbnew.F_SilkS, silk)
    fab = pcbnew.SHAPE_POLY_SET()                          # the bodies' lines alone: the Fab layer's texts (each part's
    for f in b.GetFootprints():                            # reference and value again, turned with the part) left out
        for g in f.GraphicalItems():
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_Fab:
                g.TransformShapeToPolygon(fab, pcbnew.F_Fab, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    fab.Simplify()

    cuts = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    ends = [(T(p.x), T(p.y)) for d in cuts for p in (d.GetStart(), d.GetEnd())]
    edge = (min(x for x, y in ends), min(y for x, y in ends), max(x for x, y in ends), max(y for x, y in ends))
    if len(cuts) != 4 or any(d.GetShape() != pcbnew.SHAPE_T_SEGMENT for d in cuts) or \
            any(x not in (edge[0], edge[2]) or y not in (edge[1], edge[3]) for x, y in ends):
        raise SystemExit("geom: the outline is no longer four straight lines: print_1to1.py draws a rectangle")
    back = [f.GetReference() for f in b.GetFootprints() if f.GetLayer() != pcbnew.F_Cu]
    if back:
        raise SystemExit("geom: parts on the back (%s): print_1to1.py draws the front only" % ", ".join(back))
    fps = []
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        pads, box = [], None
        for p in f.Pads():
            ps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
            size = p.GetSize(pcbnew.F_Cu)
            pads.append(dict(n=p.GetNumber(), x=T(p.GetPosition().x), y=T(p.GetPosition().y), poly=ring(ps.Outline(0)),
                             size=sorted((T(size.x), T(size.y))), drill=(T(p.GetDrillSize().x), T(p.GetDrillSize().y)),
                             plated=p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH, rot=round(p.GetOrientationDegrees(), 3)))
        for g in f.GraphicalItems():                       # the body: what is drawn on the Fab layer, texts apart,
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_Fab:               # to the middle of its lines
                bb, w = g.GetBoundingBox(), pcbnew.ToMM(g.GetWidth()) / 2
                r = (T(bb.GetX()) + w, T(bb.GetY()) + w, T(bb.GetRight()) - w, T(bb.GetBottom()) - w)
                box = r if box is None else (min(box[0], r[0]), min(box[1], r[1]), max(box[2], r[2]), max(box[3], r[3]))
        fps.append(dict(ref=f.GetReference(), value=f.GetValue(), fp=f.GetFPID().GetUniStringLibItemName(),
                        x=T(f.GetPosition().x), y=T(f.GetPosition().y), rot=f.GetOrientationDegrees(), pads=pads, box=box))
    tb = b.GetTitleBlock()
    d = dict(card=N.CARD, rev=N.REV, date=tb.GetDate(), pcb=os.path.basename(pcb),
             sha256=hashlib.sha256(open(pcb, "rb").read()).hexdigest(), edge=edge,
             silk=rings(silk), fab=rings(fab), fps=fps)
    json.dump(d, open(out, "w"))
    print("geom: %d parts, %d pads, %d silkscreen and %d body outlines -> %s"
          % (len(fps), sum(len(f["pads"]) for f in fps), len(d["silk"]), len(d["fab"]), os.path.basename(out)))


def x2_cmd(pcb, out=None):
    """gen_v14.py x2 <pcb> [out] (2026-12-01): X2, the DB9 (the TTL video output), taken off a routed board. Its three
    signal nets stay, for the RCA: N$82 (VSYNC, IC17.40 - IC27.3), N$83 (HSYNC, IC17.39 - IC27.5) and N$86 (video,
    IC27.2 - R11.2); its GND pins (1 and the shell tags G1 / G2) reach the planes, with no track. The footprint goes, and
    with it every track and via that served it alone: from each of its pads, segment by segment, while the far end
    meets nothing else (no other pad, no other track or via), so each stub is cut back to the pad of the part that
    still needs the net. No other part, track or via is touched; planes() fills the planes again"""
    import pcbnew, collections
    b = pcbnew.LoadBoard(pcb)
    fp = b.FindFootprintByReference("X2")
    if fp is None:
        print("x2: X2 already gone")
        return True
    pads = list(fp.Pads())
    key = lambda pt: (round(pt.x / 1e4), round(pt.y / 1e4))                      # a 10 um grid
    cu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
    def ends(t):
        if t.GetClass() == "PCB_VIA":
            return [(l, key(t.GetPosition())) for l in cu]
        return [(t.GetLayer(), key(t.GetStart())), (t.GetLayer(), key(t.GetEnd()))]
    items = list(b.GetTracks())
    at = collections.defaultdict(list)
    for t in items:
        for k in ends(t):
            at[k].append(t)
    others = {(l, key(p.GetPosition())) for f in b.GetFootprints() if f.GetReference() != "X2" for p in f.Pads()
              for l in cu if p.IsOnLayer(l)}
    mine = {(l, key(p.GetPosition())) for p in pads for l in cu}
    uid = lambda t: t.m_Uuid.AsString()
    todo = [t for t in items if any(k in mine for k in ends(t)) or (t.GetClass() != "PCB_VIA" and
            any(p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()) for p in pads))]
    gone = {}
    while todo:
        t = todo.pop()
        if uid(t) in gone:
            continue
        gone[uid(t)] = t
        for k in ends(t):
            if k in mine or k in others:
                continue
            rest = [u for u in at[k] if uid(u) not in gone]
            if len(rest) == 1:                          # the stub goes on through this end, to one item and no more
                todo.append(rest[0])
    nets = sorted({t.GetNetname().lstrip("/") for t in gone.values()})
    for t in gone.values():
        b.Remove(t)
    b.Remove(fp)
    b.BuildConnectivity()
    left = b.GetConnectivity().GetUnconnectedCount(False)
    pcbnew.SaveBoard(out or pcb, b)
    print("x2: X2 removed; %d tracks and %d vias of %s removed; %d unconnected"
          % (sum(1 for t in gone.values() if t.GetClass() != "PCB_VIA"), sum(1 for t in gone.values() if t.GetClass() == "PCB_VIA"),
             " ".join(nets), left))
    return left == 0


def silk_cmd(pcb, *rest):
    """gen_v14.py silk <pcb> [out] [REF...]: the silkscreen texts written afresh (silk_texts()) and placed
    (silk_place()) on a finished board - texts only: no footprint, pad, track, via or zone is touched (board() does
    the same on every new one). With references, those parts' labels and the legends that changed in SILK alone:
    every other text stays where it stands (silk_texts(b, only))"""
    import pcbnew
    out = rest[0] if rest and rest[0].endswith(".kicad_pcb") else None
    only = set(rest[1:] if out else rest) or None
    b = pcbnew.LoadBoard(pcb)
    comp = silk_texts(b, only)
    unclear = silk_place(b, comp, only)
    pcbnew.SaveBoard(out or pcb, b)
    if only:
        own = {c.m_Uuid.AsString() for c in comp.values()} | FRESH
        texts = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS]
        print("silk: written and placed: the labels of %s and the legends %s; the board's %d other texts stay as they stood"
              % (" ".join(sorted(only)), ", ".join(sorted(repr(d.GetText()) for d in texts if d.m_Uuid.AsString() in FRESH)),
                 sum(1 for d in texts if d.m_Uuid.AsString() not in own)))
    print("silk: %s" % ("every text clear" if not unclear else "still meeting something: " + ", ".join(unclear)))
    if SPLIT:
        print("silk: the value apart from the reference (each beside the part): " + ", ".join(SPLIT))
    if LEGEND:
        print("silk: the value in a legend (no room beside the part): " + ", ".join(sorted(LEGEND)))
    return not unclear


def planes(pcb):
    """gen_v14.py planes <pcb>: each plane filled as one piece (2026-11-03). Where two pads of the plane's net stand side
    by side at 2.54 mm (X1's GND rows 1 and 32 and VCC rows 2 and 31, SV3's GND pins), their two 0.4 mm thermal gaps
    leave no room for the fill between them, and the two spokes that meet there form a pad-sized island joined to both
    pads (and through their other spokes to the plane) but to nothing else: harmless, but a plane in several pieces.
    Those pads are connected solid instead (no thermal relief on that plane; the island becomes part of the plane) and
    the zones filled again, until every plane is one piece. Only pads touching an island are changed; the routed copper,
    the outer layers and every other pad stay as they are. Refills and saves <pcb>."""
    import pcbnew
    changed = []
    for _ in range(3):
        G13.refill(pcb)
        b = pcbnew.LoadBoard(pcb)
        fix, pieces = [], []
        for z in b.Zones():
            lid = z.GetFirstLayer()
            if z.GetIsRuleArea() or not b.GetLayerName(lid).startswith("In"):
                continue
            poly = z.GetFilledPolysList(lid)
            big = max(range(poly.OutlineCount()), key=lambda i: abs(poly.Outline(i).Area()))
            pieces.append("%s %s %d" % (b.GetLayerName(lid), z.GetNetname(), poly.OutlineCount()))
            for i in range(poly.OutlineCount()):
                if i == big:
                    continue
                isl = pcbnew.SHAPE_POLY_SET()
                isl.AddOutline(poly.Outline(i))
                for fp in b.GetFootprints():
                    for p in fp.Pads():
                        if p.GetNetname() == z.GetNetname() and p.GetLocalZoneConnection() != pcbnew.ZONE_CONNECTION_FULL \
                                and isl.Collide(p.GetPosition(), int(p.GetSize(lid).x / 2) + pcbnew.FromMM(0.05)):
                            fix.append((fp, p))
        if not fix:
            break
        for fp, p in fix:
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            changed.append("%s.%s" % (fp.GetReference(), p.GetNumber()))
        pcbnew.SaveBoard(pcb, b)
    print("planes: %s piece(s)%s" % (", ".join(pieces), "; connected solid: " + " ".join(sorted(set(changed)))
                                     if changed else ""))
    return not fix


def fab(pcb):
    """gen_v14.py fab <pcb>: the order's files beside the board - gerbers/ (the four copper layers, both masks, both
    silkscreens, the outline, the plated and the non-plated drill file with their maps) and <board>-gerbers.zip of
    them, with the export options of the memory card v2.0's order (finish_v2.py fab). It orders nothing: the zip is
    what pcb-check reads before an order"""
    import glob, zipfile
    d = os.path.dirname(os.path.abspath(pcb)); name = os.path.basename(pcb)[:-len(".kicad_pcb")]
    ger, zipf = os.path.join(d, "gerbers"), os.path.join(d, name + "-gerbers.zip")
    if os.path.isdir(ger): shutil.rmtree(ger)
    os.makedirs(ger)
    run = lambda *a: subprocess.run(list(a), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run(CLI, "pcb", "export", "gerbers", "--no-protel-ext", "--layers",
        "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts", "-o", ger + "/", pcb)
    run(CLI, "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--generate-map",
        "--map-format", "gerberx2", "--excellon-separate-th", "-o", ger + "/", pcb)
    if os.path.exists(zipf): os.remove(zipf)
    files = sorted(glob.glob(ger + "/*"))
    with zipfile.ZipFile(zipf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files: z.write(f, os.path.basename(f))
    holes = {}
    for kind in ("PTH", "NPTH"):                            # the drill files' own count: a hole is a line X..Y.., a
        text = open(os.path.join(ger, "%s-%s.drl" % (name, kind))).read()                  # slot one with G85 after it
        holes[kind] = len(re.findall(r"^X-?[\d.]+Y-?[\d.]+", text, re.M)); holes[kind + " slots"] = text.count("G85")
    print("fab: %d files in gerbers/ and %s; %d plated holes, %d of them slots; %d not plated"
          % (len(files), os.path.basename(zipf), holes["PTH"], holes["PTH slots"], holes["NPTH"]))


DRAW_SHIFT = (12.0, 12.0)                                  # mm: the board on the placement drawing's sheet, clear of its frame


def drawing(pcb, out=None):
    """gen_v14.py drawing <pcb> [out.pdf]: the placement drawing - the outline, every part's body with its reference
    (F.Fab) and the silkscreen's texts, in one orientation, on a landscape sheet as the board lies (the board-layout
    rules; pcb-check's DRAWING looks for *placement*.pdf beside the board). Drawn from a copy of the board moved
    DRAW_SHIFT on the sheet (2026-11-30): where it lies, its top edge is the sheet frame's outer line and the frame's
    zone strip covers the text along that edge; the board file is not changed"""
    import tempfile
    import pcbnew
    out = out or os.path.join(os.path.dirname(os.path.abspath(pcb)), P + "-placement.pdf")
    b = pcbnew.LoadBoard(pcb)
    v = pcbnew.VECTOR2I(pcbnew.FromMM(DRAW_SHIFT[0]), pcbnew.FromMM(DRAW_SHIFT[1]))
    for item in list(b.GetDrawings()) + list(b.GetFootprints()) + list(b.Zones()) + list(b.GetTracks()):
        item.Move(v)
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, os.path.basename(pcb))
        pcbnew.SaveBoard(copy, b)
        gen_cf.kicad_cli("pcb", "export", "pdf", "--mode-single", "--layers", "F.Fab,F.Silkscreen,Edge.Cuts",
                         "--black-and-white", "--exclude-value", "--include-border-title", "-o", out, copy)
    m = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", open(out, "rb").read())
    w, h = float(m.group(3)) - float(m.group(1)), float(m.group(4)) - float(m.group(2))
    ok = (w > h) == (X1R - X0 > Y1B - Y0)
    print("drawing: %s, a %s sheet for a %s board: %s" % (os.path.basename(out), "landscape" if w > h else "portrait",
          "wide" if X1R - X0 > Y1B - Y0 else "tall", "PASS" if ok else "FAIL"))
    return ok


def placement_check(pcb):
    """courtyards must not overlap, every courtyard inside the outline (the connectors' fronts may reach the edge); the
    DIP sockets clear of each other and of the other parts (socket_check)"""
    import pcbnew
    b = pcbnew.LoadBoard(pcb)
    boxes = {}
    for fp in b.GetFootprints():
        bb = None
        for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            poly = fp.GetCourtyard(layer)
            if poly.OutlineCount():
                pb = poly.BBox()
                bb = (pcbnew.ToMM(pb.GetLeft()), pcbnew.ToMM(pb.GetTop()), pcbnew.ToMM(pb.GetRight()), pcbnew.ToMM(pb.GetBottom()))
        if bb is None:
            pb = fp.GetBoundingBox(False)
            bb = (pcbnew.ToMM(pb.GetLeft()), pcbnew.ToMM(pb.GetTop()), pcbnew.ToMM(pb.GetRight()), pcbnew.ToMM(pb.GetBottom()))
        boxes[fp.GetReference()] = bb
    bad = []
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        A = boxes[a]
        if a != "X1" and not (A[0] >= X0 - 0.01 and A[1] >= Y0 - 0.01 and A[2] <= X1R + 0.01 and A[3] <= Y1B + 0.01):
            if a not in ("X2", "J3", "J2"):
                bad.append("%s outside the board %s" % (a, tuple(round(v, 1) for v in A)))
        for c in refs[i + 1:]:
            C = boxes[c]
            if A[0] < C[2] - 0.05 and C[0] < A[2] - 0.05 and A[1] < C[3] - 0.05 and C[1] < A[3] - 0.05:
                bad.append("%s overlaps %s" % (a, c))
    sp, smallest, nsock = socket_check(b)
    bad += sp
    for x in bad:
        print("  " + x)
    print("placement: %d footprints, %s" % (len(boxes), "clear" if not bad else "%d problems" % len(bad)))
    print("sockets: %d DIP sockets (+%.1f mm at the sides, +%.1f at the ends): %s; the closest: %s" % (
        nsock, SIDE_WALL, END_WALL, "PASS" if not sp else "%d FAIL" % len(sp),
        ", ".join("%s-%s %.2f" % (a, c, g) for g, a, c, k in smallest)))
    return not bad



# the key connections, checked pin by pin in the schematic netlist and on the board's pads: the PS/2 section's and the
# decode's (v14_netlist.KEY, written from the design note) and the V1.3 card's that V1.4 relies on or changes
KEY = N.KEY + [
    ("IC2", "1", "LATCHOE#"), ("IC30", "12", "N$16"), ("IC27", "10", "N$16"), ("R13", "1", "N$16"),
    ("IC2", "4", "VCC"), ("IC2", "13", "VCC"), ("IC2", "14", "VCC"), ("IC2", "17", "VCC"), ("IC2", "18", "VCC"),
    ("IC18", "6", "BOARDSEL"), ("IC17", "24", "ADDR1"), ("IC17", "21", "CRTCCLOCK"), ("IC28", "12", "CRTCCLOCK"),
    ("IC28", "4", "DOTS"), ("IC25", "19", "DOTS"), ("JP2", "1", "DOTS"), ("JP2", "2", "GND"), ("R15", "2", "DOTS"),
    ("IC28", "9", "CHARCLOCK"), ("IC19", "8", "CHARCLOCK"), ("IC28", "15", "RCO"), ("SV4", "2", "DOTCLOCK"),
    ("IC27", "2", "N$86"), ("R11", "2", "N$86"), ("IC27", "5", "N$83"), ("IC17", "39", "N$83"), ("IC27", "3", "N$82"),
    ("IC17", "40", "N$82"), ("J3", "C1", "N$85"), ("LED1", "2", "N$11"), ("R2", "1", "N$11"), ("LED1", "1", "GND"),
]


def verify(netfile, pcb):
    nodes, comps = read_netlist(netfile)
    t = open(pcb).read()
    pads = {}
    for fp in G13.top_forms(t):
        if not fp.startswith("(footprint"):
            continue
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp).group(1)
        for m in re.finditer(r'\(pad "([^"]*)" .*?(?=\n\t\t\(pad |\Z)', fp, re.S):
            nn = re.search(r'\(net "([^"]*)"\)', m.group(0))
            pads[(ref, m.group(1))] = nn.group(1).lstrip("/") if nn else None
    bad = 0
    for ref, pad, want in KEY:
        sch = (nodes.get((ref, pad)) or "").lstrip("/")
        brd = pads.get((ref, pad), "(missing)")
        ok = sch == want and brd == want
        bad += not ok
        if not ok:
            print("  %-5s %-4s schematic %-11s board %-11s WANT %s" % (ref, pad, sch, brd, want))
    power = len(re.findall(r'\(segment[^()]*?(?:\([^()]*\)[^()]*?)*?\(net "(?:GND|VCC)"\)', t))
    layers = re.findall(r'\(\d+ "([^"]+\.Cu)" signal\)', t)
    zones = [z for z in G13.top_forms(t) if z.startswith("(zone") and '(net "' in z]
    planes = sorted((re.search(r'\(net "([^"]+)"', z).group(1), re.search(r'\(layer "([^"]+)"', z).group(1)) for z in zones)
    print("  %d key connections; copper layers %s; planes %s; tracks on GND/VCC %d" % (len(KEY), layers, planes, power))
    bad += layers != ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"] or planes != [("GND", "In1.Cu"), ("VCC", "In2.Cu")] or power != 0
    print("verify: %s" % ("PASS" if not bad else "%d FAIL" % bad))
    return not bad


def bom():
    """BOM.md from v14_netlist.PARTS: one line per value and footprint"""
    rows = collections.OrderedDict()
    order = lambda r: (re.match(r"[A-Z$]+", r).group(0), int(re.search(r"\d+", r).group(0)))
    for ref in sorted(N.PARTS, key=order):
        value, symid, fpid, note = N.PARTS[ref]
        value = BOM_VALUE.get(ref, value)
        if ref in N.DECOUPLE:
            note = "decoupling, 0.1 inch leads"
        key = (value, fpid.split(":")[1], N.BUY.get(ref, ""))
        rows.setdefault(key, [[], note])[0].append(ref)
    nsock = collections.Counter(ic_size(r) for r in N.PARTS if "DIP-" in N.PARTS[r][2] and r.startswith("IC"))
    L = ["# Video card V1.4 - bill of materials", "",
         "GENERATED by `gen_v14.py bom` from `v14_netlist.py` (%s) - do not edit. %d parts. Buy %s: %s." % (
             N.DATE, len(N.PARTS), N.SOCKETS,
             ", ".join("%d x %d-pin %.2f mm" % (n, p, w) for (p, w), n in sorted(nsock.items()))), "",
         "| Qty | Value | Footprint | References | Buy / note |", "|---|---|---|---|---|"]
    for (value, fp, buy), (refs, note) in rows.items():
        L.append("| %d | %s | %s | %s | %s |" % (len(refs), value, fp, ", ".join(refs), buy or (note if len(refs) == 1 else "")))
    L += ["", "The V1.3 card's parts keep their references; the PS/2 section is the V4.0 card's (`../v4.0/BOM.md`), "
          "one keyboard jack and no mouse jack.", ""]
    open(os.path.join(HERE, "BOM.md"), "w").write("\n".join(L))
    print("BOM.md: %d parts, %d lines" % (len(N.PARTS), len(rows)))


def read_netlist(path):
    """(ref, pad) -> the schematic's own net name (/NAME for a label net), ref -> the footprint path KiCad gives the
    symbol (its sheet path and first UUID: sch_wire.symbol_paths(), also for a multi-unit symbol)"""
    s = open(path).read()
    comps = W.symbol_paths(path)
    nodes = {}
    for blk in re.split(r'\(net\s*\(code', s[s.index("(nets"):])[1:]:
        name = re.search(r'\(name "([^"]*)"', blk).group(1)
        if name.startswith("unconnected-"):
            continue
        for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', blk):
            nodes[(r, p)] = name
    return nodes, comps


def read_unconnected(netfile):
    s = open(netfile).read()
    out = {}
    for name, body in re.findall(r'\(name "(unconnected-\([^"]*\))"\)(.*?)\n\t\t\)', s, re.S):
        nodes = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', body)
        if len(nodes) == 1:
            out[nodes[0]] = name
    return out


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    ok = True
    if cmd == "sch":
        sch()
    elif cmd == "checknet":
        ok = check_schematic_netlist(*a)
    elif cmd == "project":
        project()
    elif cmd == "board":
        UNCONNECTED.update(read_unconnected(a[0]))
        board(*a)
    elif cmd == "link":
        W.link(*a)
    elif cmd == "place":
        ok = placement_check(*a)
    elif cmd == "drawing":
        ok = drawing(*a)
    elif cmd == "silk":
        ok = silk_cmd(*a)
    elif cmd == "rings":
        ok = rings_cmd(*a)
    elif cmd == "jp1":
        ok = jp1_cmd(*a)
    elif cmd == "x2":
        ok = x2_cmd(*a)
    elif cmd == "geom":
        geom(*a)
        ok = True
    elif cmd == "planes":
        ok = planes(*a)
    elif cmd == "verify":
        ok = verify(*a)
    elif cmd == "fab":
        fab(*a)
    elif cmd == "bom":
        bom()
    elif cmd in ("dsn", "shuffle", "ses", "stats", "refill"):
        getattr(G13, cmd)(*a)
    else:
        raise SystemExit(__doc__)
    sys.stdout.flush()
    os._exit(0 if ok else 1)
