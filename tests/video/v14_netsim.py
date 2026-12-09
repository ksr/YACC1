#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/video/v14_netsim.py - the video card V1.4's bus side run as a circuit, gate for gate (2026-11-30).

  v14_netsim.py [-v]

hardware/cards/video/kicad/v1.4/v14_netlist.py is simulated with netsim.py's engine (as tests/video/v40_netsim.py
runs the V4.0's), with the parts' data-sheet delays at the four corners: every part slow, every part fast, rising
outputs fast and falling ones slow, and the other way round. What is simulated is what the CPU's bus reaches:

  the port decode   IC29 74LS138, IC30 74LS32 (PD and PE)
  the PS/2 section  IC32 74LS374 (data, IN PE), IC33 74HCT374 (command, OUT PD), IC34 74LS244 (status, IN PD),
                    IC35 74HCT74 (FULL, BUSY), IC36 74HCT08, IC37 7416 (-INT, the ATmega's reset)
  the window        IC18 74S85 (the block select, SV3 on $D000), IC1 74ALS08, IC19 74LS00, IC20 74LS04, IC26 74LS86
                    (E), IC27 7416, IC2 74LS373 (the latch at the odd addresses of $D800-$DFFF: bit 0 DOTS, bit 2 = 0,
                    bit 3 = 0), its -OC from IC30/D (the decode N$16 OR -MEM-RD)

The ATmega (IC31) is the bench: its pins LDDATA, -RDCMD, SRC, INTREQ and MD0-7 are driven as embedded/video-ps2 drives
them, and released (to the pull-ups and R20's pull-down) while it is in reset. The 6845, the text RAM and the picture
side are not simulated (v1.3's circuit, unchanged): their selects are watched instead - the RAM's -CER (N$52), the
6845's -CS (N$91) and E (CLK), the latch's decode (N$16) and its -OC (LATCHOE#). The bus is the microcode's: in an IN or an OUT the port number
two steps before the strobe and -VMA asserted, with the address bus on the PC (ADDR-REG-ID = PC in every step); an IN's
strobe four steps, an OUT's one; a step of 500 ns and of 2 us (the machine's 1 MHz).

What is checked:
  OUT PD        latches the command byte (walking ones, 55, AA, 00, FF) and sets BUSY; -RDCMD puts the byte on MD0-7
                and clears BUSY; MD is released again when -RDCMD ends.
  the data      LDDATA's pulse loads the data latch from MD and sets FULL; IN PD reads bit 0 FULL, bit 1 SRC, bit 2
                BUSY and bits 7..3 = 0; IN PE reads the byte and clears FULL; -RESET clears FULL (from a power-up of
                FULL and BUSY at 0 and at 1; BUSY is not on -RESET: the firmware reads and drops a command it finds).
  the ports     every port P0-PF with both strobes, at seven addresses a PC holds: only IN PD, OUT PD and IN PE
                strobe anything; FULL and BUSY move only on their own ports; the card drives DATA only in IN PD and
                IN PE (and nothing at all in an IN of another port, P8 / P9 the CompactFlash among them); no window
                select moves.
  -INT          driven only with INT-EN (JP3) fitted, INTREQ high and FULL set; released by IN PE; never driven with
                JP3 off.
  the reset     the ATmega's reset (MRST) follows the bus -RESET, low while it is low and high again after it.
  the window    a read or a write at $D000 / $D7FF selects the RAM, $D800 / $D802 / $DFFE the 6845, $D801 / $D803 /
                $DFFF the latch, $C800 / $E000 / $5801 / $C801 nothing, none of them a PS/2 strobe; the latch reads
                bit 3 = 0, bit 2 = 0 and bit 0 = DOTS (with the DOTS jumper off and on); a write to its addresses
                decodes it (N$16) but leaves its -OC high and DATA alone; an I/O cycle with the address bus in the
                window ($D801 among them) leaves every select where the address put it, the latch off and E low.
  the latch     (2026-11-30, the V1 card's review 6.4) the latch drives DATA only inside a read of its addresses: every
                span in which it drives is checked against them, in every run - none as the address bus moves, none
                in a write, none in an I/O cycle.
  everywhere    the engine's checks: the latches' and flip-flops' set-up and hold, no pulse under 5 ns on a clock,
                clear, preset or enable, and in the two straight corners no two outputs on a net for more than 3 ns.

Then the check is checked: 30 wiring faults are put into the netlist in memory, one at a time (decode bits crossed, a
strobe on the wrong OR gate, FULL's clear without -RESET, the latch's bit 3 not grounded, ...), and each must make a run
fail. A fault that passes unnoticed is a failure of this test.

On the V1.3 the latch's -OC was N$16 itself, decoded from the address and -VMA with no strobe: the first version of
this test (2026-11-30) observed 23 short drives of DATA by the latch as the address bus moved, and the latch drove DATA
in a write to its addresses. V1.4 gates it with -MEM-RD (IC30/D); such drives are now failures.
"""
import os, sys, copy, contextlib, importlib.util, time
from io import StringIO

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import netsim as E                                                  # noqa: E402  the simulator and the shared models
spec = importlib.util.spec_from_file_location("v14_netlist", os.path.join(ROOT, os.environ.get(
    "V14_NETLIST", "hardware/cards/video/kicad/v1.4/v14_netlist.py")))
N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
E.N = N
VERBOSE = E.VERBOSE

# ---- delays added to netsim.py's tables: (tPLH min, max, tPHL min, max) ns ----------------------------------------
# The bus side's figures are v40_netsim.py's (TI 74LS, NXP 74HCT at 85 C, the 74S85), with small minimums. Added:
# TI SN74LS374 clock to Q 28 ns, enable 28 / 36 ns (to high / low), disable 25 ns; the 74LS373 (D to Q, LE high) the
# 74LS family's 30 ns; TI SN74ALS08 2-14 ns; TI SN7416 (an open collector) 15 ns rising, 23 ns falling.
E.TPD.update({("HCT", "08"): (4.0, 30.0, 4.0, 30.0), ("HCT", "74"): (5.0, 40.0, 5.0, 40.0), ("HCT", "374"): (5.0, 38.0, 5.0, 38.0),
              ("LS", "32"): (3.0, 22.0, 3.0, 22.0), ("LS", "138"): (5.0, 41.0, 5.0, 41.0), ("LS", "244"): (3.0, 18.0, 3.0, 18.0),
              ("LS", "374"): (3.0, 28.0, 3.0, 28.0), ("LS", "*"): (3.0, 30.0, 3.0, 30.0), ("S", "85"): (3.0, 16.5, 3.0, 16.5),
              ("ALS", "*"): (2.0, 14.0, 2.0, 14.0), ("-", "16"): (3.0, 15.0, 3.0, 23.0)})
E.PRECLR.update({("HCT", "*"): (5.0, 40.0, 5.0, 40.0)})
E.ENABLE.update({("LS", "244"): (5.0, 30.0), ("LS", "*"): (5.0, 36.0)})
E.DISABLE.update({("LS", "244"): (5.0, 25.0), ("LS", "*"): (5.0, 25.0)})
# set-up and hold: the 74HCT74 v40_netsim.py's (15, 3); the '374s 20 ns set-up (TI SN74LS374; NXP 74HCT374 at 85 C
# less) and 5 ns hold (more than either sheet asks)
E.SETUP.update({("HCT", "74"): (15.0, 3.0), ("LS", "374"): (20.0, 5.0), ("HCT", "374"): (20.0, 5.0)})
E.EDGE_PINS["374"] = (11,)

STEP_IO = 500.0                                                     # a microcode step (v40_netsim.py's for OUT and IN)
STEP_1MHZ = 2000.0                                                  # a step at the machine's 1 MHz
TAIL = 150.0                                                        # a read's drivers are off this long after its strobe
PCS = (0xF123, 0xE000, 0xFFFF, 0x5000, 0x1000, 0xCFFF, 0x0C00)     # addresses the PC holds in an IN or an OUT
PARK = PCS[0]
READERS = {13: "IC34", 14: "IC32"}                                  # the part an IN of the port puts on DATA
PS2 = ("IC32", "IC33", "IC34", "IC35", "IC36", "IC37")
SIMULATED = ("IC1", "IC2", "IC18", "IC19", "IC20", "IC26", "IC27", "IC29", "IC30") + PS2
LEFT_OUT = [r for r in N.PARTS if r.startswith("IC") and r not in SIMULATED]
VALUES = [1 << i for i in range(8)] + [0x55, 0xAA, 0x00, 0xFF]
STROBES = ("PSTOE#", "CMDCK", "PDOE#")
SELECTS = (("N$52", "the RAM's -CER", 1), ("N$91", "the 6845's -CS", 1), ("N$16", "the latch's decode", 1),
           ("LATCHOE#", "the latch's -OC", 1), ("CLK", "the 6845's E", 0))


# ---- the added models -------------------------------------------------------------------------------------------------
def floats_high(part, pin):
    """a TTL input that nothing drives reads 1 (the built V1.0 card's open JP1 pin 6 reads bit 3 = 1; the V1.4 has no JP1)"""
    s = part.s; net = s.net(part.ref, pin); x = s.v(part.ref, pin)
    if x is None and (net is None or net not in s.pull and not any(v is not None for v in s.drv.get(net, {}).values())): return 1
    return x


class Reg374(E.Part):
    """a '374: D taken on the rising clock (pin 11), the outputs on while -OE (pin 1) is low"""
    PAIRS = N.Q374
    def init(self): self.q = [0] * 8; self.oe = None
    def eval(self):
        new = self.rose(11)
        if new:
            for d, q in self.PAIRS: self.su(d, "D")
            self.q = [self.v(d) for d, q in self.PAIRS]
        oe = self.v(1)
        if new or oe != self.oe:
            sw = oe != self.oe; self.oe = oe
            for (d, q), x in zip(self.PAIRS, self.q):
                val = (x if x is not None else "X") if oe == 0 else None
                self.out(q, val, self.onoff(oe == 0) if sw else None)


class Latch373(E.Part):
    """a '373: transparent while LE (pin 11) is high, the outputs on while -OE (pin 1) is low"""
    DQ = ((3, 2), (4, 5), (7, 6), (8, 9), (13, 12), (14, 15), (17, 16), (18, 19))
    def init(self): self.q = [None] * 8; self.on = None; self.was = None
    def eval(self):
        if self.v(11) == 1: self.q = [floats_high(self, d) for d, q in self.DQ]
        on = self.v(1) == 0
        sw = on != self.on; self.on = on
        now = (on, tuple(self.q))
        if now == self.was: return
        self.was = now
        for (d, q), x in zip(self.DQ, self.q):
            self.out(q, (x if x is not None else "X") if on else None, self.onoff(on) if sw else None)


class Buf244(E.Part):
    """a '244 with its enable and disable times; an enabled input with nothing known on it drives an unknown"""
    HALF = ((1, ((2, 18), (4, 16), (6, 14), (8, 12))), (19, ((11, 9), (13, 7), (15, 5), (17, 3))))
    def init(self): self.on = [None, None]
    def eval(self):
        for h, (oe, pairs) in enumerate(self.HALF):
            on = self.v(oe) == 0
            sw = on != self.on[h]; self.on[h] = on
            for a, y in pairs:
                val = (self.v(a) if self.v(a) is not None else "X") if on else None
                self.out(y, val, self.onoff(on) if sw else None)


class Cmp85(E.Part):
    """the 74S85 as the card uses it: A = B out (pin 6) = the four bits equal AND the A = B input (pin 3)"""
    def eval(self):
        a = [self.v(p) for p in (10, 12, 13, 15)]; b = [self.v(p) for p in (9, 11, 14, 1)]
        eq = None if None in a + b or self.v(3) is None else int(a == b and self.v(3) == 1)
        self.out(6, eq)


class Gate16(E.Gate):
    """the 7416: an unknown input is an unknown output, not a released one"""
    def eval(self):
        for a, y in E.Gate.TABLE["16"][1]:
            v = self.v(a); self.out(y, "X" if v is None else 0 if v == 1 else None)


E.MODELS.update({"374": Reg374, "373": Latch373, "244": Buf244, "85": Cmp85, "16": Gate16})


class Sim(E.Sim):
    """netsim.py's simulator, keeping the spans in which each of the card's parts drove DATA0-7 or -INT"""
    def __init__(self, *a, **k):
        E.Sim.__init__(self, *a, **k)
        self.onsince = {}; self.spans = []; self.allowed = []; self.moves = []
    def resolve(self, net):
        if net.startswith("DATA") or net == "-INT":
            for who, x in self.drv[net].items():
                if who[0] == "TB": continue
                key = (net, who)
                if x is not None and key not in self.onsince: self.onsince[key] = self.t
                elif x is None and key in self.onsince: self.spans.append((who[0], net, self.onsince.pop(key), self.t))
        return E.Sim.resolve(self, net)


# ---- the bench --------------------------------------------------------------------------------------------------------
def go(s, dt): s.run(s.t + dt)


def atm(s, **pins):
    """the ATmega's pins: a value, or None for an input (released)"""
    for k, v in pins.items():
        if k == "MD":
            for i in range(8): s.force("MD%d" % i, None if v is None else v >> i & 1)
        else: s.force(k, v)


def build(corner="max", start=0, int_en=False, dots=False, step=STEP_IO):
    """the card at power-up, FULL and BUSY at `start`, -RESET low, the ATmega in reset; SV3 5-6 fitted (the $D000
    block); INT-EN (JP3) and the DOTS jumper (JP2) as given"""
    s = Sim(fitted_out=LEFT_OUT, joined={"INTOC": "-INT"} if int_en else {})
    s.corner = corner; s.step = step
    s.parts["IC35"].q = {0: start, 1: start}
    for net in ("-IO-WR", "-IO-RD", "-MEM-RD", "-MEM-WR"): s.force(net, 1)
    s.force("-VMA", 0); s.force("N$49", 0); s.force("-RESET", 0)
    if dots: s.force("DOTS", 0)
    for i in range(4): s.force("IO-ADDR%d" % i, 0)
    address(s, PARK)
    atm(s, LDDATA=None, RDCMD=None, SRC=None, INTREQ=None, MD=None)
    s.run(0.0)
    for m in s.parts.values(): m.eval()
    go(s, 2000.0)
    return s


def boot(s):
    """-RESET ends; the firmware's setup(): LDDATA and -RDCMD high, INTREQ low, SRC 0, a command latched before: dropped"""
    s.force("-RESET", 1); go(s, 2000.0)
    atm(s, LDDATA=1, RDCMD=1, INTREQ=0, SRC=0); go(s, 2000.0)
    if s.val["BUSY"] != 0: rdcmd(s)


def rdcmd(s):
    """the firmware's read_command(): -RDCMD low, MD read, -RDCMD high. Returns (MD's byte, BUSY while low)"""
    atm(s, RDCMD=0); go(s, 2000.0)
    md = [card_bit(s, "MD%d" % i) for i in range(8)]; busy = s.val["BUSY"]
    atm(s, RDCMD=1); go(s, 2000.0)
    return byte(md), busy


def load(s, value, src=0):
    """the firmware's feed_cpu(): SRC and MD, LDDATA's low pulse (the latch and FULL take it on the rising edge)"""
    atm(s, SRC=src, MD=value); go(s, 1000.0)
    atm(s, LDDATA=0); go(s, 1000.0); atm(s, LDDATA=1); go(s, 1000.0)
    atm(s, MD=None); go(s, 1000.0)


def card_bit(s, net):
    """what the card drives on a net: its value, or None when no part of the card drives it"""
    if not any(x is not None for who, x in s.drv[net].items() if who[0] != "TB"): return None
    return s.val[net]


def byte(bits): return None if None in bits else sum(b << i for i, b in enumerate(bits))


def int_driven(s): return any(x == 0 or x == "X" for who, x in s.drv["-INT"].items() if who[0] != "TB")


def strobes(s): return {n: s.val[n] for n in STROBES}
def selects(s): return {n: s.val[n] for n, what, off in SELECTS}


def io(s, port, write=False, value=0, look=None):
    """an IN or an OUT: the port two steps before the strobe; an OUT's data with it, its strobe a step; an IN's strobe
    four steps, the byte taken a step into it. Returns (the byte the card put on DATA or None, look(s) in the strobe)"""
    st = s.step
    strobe = "-IO-WR" if write else "-IO-RD"
    for i in range(4): s.force("IO-ADDR%d" % i, port >> i & 1)
    if write:
        for i in range(8): s.force("DATA%d" % i, value >> i & 1)
    go(s, 2 * st); s.force(strobe, 0); t0 = s.t
    go(s, st)
    got = [card_bit(s, "DATA%d" % i) for i in range(8)]
    seen = look(s) if look else None
    go(s, (0 if write else 3) * st)
    s.force(strobe, 1)
    if not write and port in READERS: s.allowed.append((READERS[port], t0, s.t + TAIL))
    go(s, st)
    if write:
        for i in range(8): s.force("DATA%d" % i, None)
    for i in range(4): s.force("IO-ADDR%d" % i, 0)
    go(s, st)
    return (None if write else got), seen


def mem(s, addr, write=False, value=0, look=None):
    """a memory read or write: the address (and data) a step before the strobe, the strobe a step, the address back on
    the PC a step after. Returns (the bits the card put on DATA, look(s) in the strobe)"""
    st = s.step; t0 = s.t
    address(s, addr)
    if write:
        for i in range(8): s.force("DATA%d" % i, value >> i & 1)
    strobe = "-MEM-WR" if write else "-MEM-RD"
    go(s, st); s.force(strobe, 0); ts = s.t; go(s, st)
    got = [card_bit(s, "DATA%d" % i) for i in range(8)]
    seen = look(s) if look else None
    s.force(strobe, 1); te = s.t; go(s, st)
    if write:
        for i in range(8): s.force("DATA%d" % i, None)
    address(s, PARK)
    if not write and addr & 1 and 0xD800 <= addr <= 0xDFFF: s.allowed.append(("IC2", ts, te + TAIL))   # the read only
    go(s, st)
    return got, seen


def address(s, a):
    """the address bus: every bit at once (the corners that set rises against falls give the gates' skew)"""
    for i in range(16): s.force("ADDR%d" % i, a >> i & 1)
    s.moves.append(s.t)


def eq(chk, what, got, want):
    if got != want:
        f = (lambda x: "%02X" % x if isinstance(x, int) and not isinstance(x, bool) else repr(x))
        chk.append("%s: %s, %s wanted" % (what, f(got), f(want)))


def finish(s, chk):
    """the spans in which a part drove DATA, each inside a read that selects that part; then the engine's checks"""
    for (net, who), t0 in list(s.onsince.items()): s.spans.append((who[0], net, t0, s.t))
    s.onsince = {}
    seen = set()
    for ref, net, t0, t1 in s.spans:
        if net == "-INT": continue
        ok = any(r == ref and a <= t0 + 1e-9 and t1 <= b + 1e-9 for r, a, b in s.allowed)
        if ref == "IC2" and net == "DATA0": LATCH[ok] = LATCH.get(ok, 0) + 1   # counted once a drive (DATA0)
        if ok: continue
        if ref in seen: continue
        seen.add(ref)
        chk.append("%s drove %s from %.0f to %.0f ns, outside a read of its port or address" % (ref, net, t0, t1))
    return E.finish(s, "", chk)


# ---- the runs -----------------------------------------------------------------------------------------------------------
def handshake(corner, step=STEP_IO):
    """OUT PD, -RDCMD, LDDATA, IN PD, IN PE: the bytes through both latches, FULL, BUSY and SRC in the status"""
    s = build(corner, step=step); chk = []
    boot(s)
    eq(chk, "IN PD after the reset", io(s, 13)[0], [0] * 8)
    for v in VALUES:
        io(s, 13, True, v)
        eq(chk, "OUT PD %02X: BUSY" % v, s.val["BUSY"], 1)
        eq(chk, "OUT PD %02X: IN PD" % v, byte(io(s, 13)[0]), 0x04)
        eq(chk, "OUT PD %02X: MD before -RDCMD (the command latch's outputs off)" % v, byte([card_bit(s, "MD%d" % i) for i in range(8)]), None)
        got, busy = rdcmd(s)
        eq(chk, "OUT PD %02X: the byte on MD0-7 in -RDCMD" % v, got, v)
        eq(chk, "OUT PD %02X: BUSY in -RDCMD" % v, busy, 0)
        eq(chk, "OUT PD %02X: MD after -RDCMD (released)" % v, [card_bit(s, "MD%d" % i) for i in range(8)], [None] * 8)
        eq(chk, "OUT PD %02X: BUSY after -RDCMD" % v, s.val["BUSY"], 0)
    for n, v in enumerate(VALUES):
        src = n & 1
        load(s, v, src)
        eq(chk, "LDDATA %02X: FULL" % v, s.val["FULL"], 1)
        eq(chk, "LDDATA %02X (SRC %d): IN PD" % (v, src), byte(io(s, 13)[0]), 0x01 | src << 1)
        eq(chk, "LDDATA %02X: IN PE" % v, byte(io(s, 14)[0]), v)
        eq(chk, "LDDATA %02X: FULL after IN PE" % v, s.val["FULL"], 0)
        eq(chk, "LDDATA %02X (SRC %d): IN PD after IN PE" % (v, src), byte(io(s, 13)[0]), src << 1)
    load(s, 0x5A, 1); io(s, 13, True, 0xC3)                         # both flags at once
    eq(chk, "FULL, SRC and BUSY together: IN PD", byte(io(s, 13)[0]), 0x07)
    eq(chk, "the command with a byte waiting", rdcmd(s)[0], 0xC3)
    eq(chk, "the byte with a command taken", byte(io(s, 14)[0]), 0x5A)
    eq(chk, "both taken: IN PD", byte(io(s, 13)[0]), 0x02)
    return finish(s, chk)


def ports(corner, step=STEP_IO):
    """every port, both strobes, at addresses a PC holds: what is strobed, what moves, who drives DATA"""
    s = build(corner, step=step); chk = []
    boot(s)
    names = {13: "PD", 14: "PE", 8: "P8 (the CompactFlash)", 9: "P9 (the CompactFlash)"}
    for addr in PCS:
        address(s, addr)
        go(s, 1000.0)
        sel0 = selects(s)
        for want, (n, what, off) in zip(sel0.values(), SELECTS):
            if want != off: chk.append("address %04X, no strobe: %s is %r" % (addr, what, want))
        for port in range(16):
            for write in (False, True):
                load(s, 0x96)                                        # FULL set, BUSY clear before every cycle
                pn = names.get(port, "P%X" % port)
                cyc = "%s %s at address %04X" % ("OUT" if write else "IN", pn, addr)
                got, (stb, sel) = io(s, port, write, 0x69, look=lambda s: (strobes(s), selects(s)))
                eq(chk, cyc + ": the strobes", stb, {"PSTOE#": int((port, write) != (13, False)), "CMDCK": int((port, write) != (13, True)),
                                                     "PDOE#": int((port, write) != (14, False))})
                eq(chk, cyc + ": the window's selects", sel, sel0)
                eq(chk, cyc + ": FULL", s.val["FULL"], 0 if (port, write) == (14, False) else 1)
                eq(chk, cyc + ": BUSY", s.val["BUSY"], 1 if (port, write) == (13, True) else 0)
                if not write and port not in READERS: eq(chk, cyc + ": what the card drives on DATA", got, [None] * 8)
                if not write and port == 13: eq(chk, cyc + ": the status (FULL)", byte(got), 0x01)
                if not write and port == 14: eq(chk, cyc + ": the byte", byte(got), 0x96)
                if s.val["BUSY"] == 1:
                    eq(chk, cyc + ": the command", rdcmd(s)[0], 0x69)
                if s.val["FULL"] == 1: io(s, 14)
        address(s, PARK)
    return finish(s, chk)


def interrupt(corner, step=STEP_IO):
    """-INT = INTREQ AND FULL through INT-EN, open collector; released by IN PE"""
    chk = []; out = []
    for int_en in (False, True):
        s = build(corner, int_en=int_en, step=step); jp = "INT-EN %s" % ("fitted" if int_en else "off")
        boot(s)
        eq(chk, "%s, after the reset: -INT driven" % jp, int_driven(s), False)
        for intreq in (0, 1):
            for full in (0, 1):
                atm(s, INTREQ=intreq); go(s, 1000.0)
                if full: load(s, 0x41)
                case = "%s, INTREQ %d, FULL %d" % (jp, intreq, full)
                eq(chk, case + ": -INT driven", int_driven(s), bool(int_en and intreq and full))
                if full:
                    eq(chk, case + ": IN PE", byte(io(s, 14)[0]), 0x41)
                    eq(chk, case + ": -INT driven after IN PE", int_driven(s), False)
                atm(s, INTREQ=0); go(s, 1000.0)
        eq(chk, "%s: -INT driven at the end" % jp, int_driven(s), False)
        if not int_en:
            for ref, net, t0, t1 in s.spans:
                if net == "-INT": chk.append("INT-EN off: %s drove -INT from %.0f to %.0f ns" % (ref, t0, t1)); break
        out += finish(s, chk); chk = []
    return out


def reset(corner, start, step=STEP_IO):
    """-RESET: the ATmega's reset follows it; FULL cleared from either power-up state"""
    s = build(corner, start=start, step=step); chk = []
    eq(chk, "power-up %d, in -RESET: MRST" % start, s.val["MRST"], 0)
    eq(chk, "power-up %d, in -RESET: FULL" % start, s.val["FULL"], 0)
    eq(chk, "power-up %d, in -RESET: -INT driven" % start, int_driven(s), False)
    s.force("-RESET", 1); go(s, 2000.0)
    eq(chk, "power-up %d, after -RESET: MRST" % start, s.val["MRST"], 1)
    eq(chk, "power-up %d, after -RESET: BUSY (not on -RESET)" % start, s.val["BUSY"], start)
    atm(s, LDDATA=1, RDCMD=1, INTREQ=0, SRC=0); go(s, 2000.0)
    eq(chk, "power-up %d, setup(): FULL (no edge on LDDATA)" % start, s.val["FULL"], 0)
    if s.val["BUSY"] != 0: rdcmd(s)
    eq(chk, "power-up %d, after setup(): IN PD" % start, byte(io(s, 13)[0]), 0)
    for n in range(2):
        load(s, 0x33 + n)
        eq(chk, "a byte loaded: FULL", s.val["FULL"], 1)
        s.force("-RESET", 0); go(s, 1000.0)
        eq(chk, "-RESET %d: MRST" % n, s.val["MRST"], 0)
        atm(s, LDDATA=None, RDCMD=None, SRC=None, INTREQ=None, MD=None); go(s, 2000.0)     # the ATmega's pins: inputs
        eq(chk, "-RESET %d: FULL" % n, s.val["FULL"], 0)
        s.force("-RESET", 1); go(s, 2000.0)
        eq(chk, "after -RESET %d: MRST" % n, s.val["MRST"], 1)
        eq(chk, "after -RESET %d: FULL" % n, s.val["FULL"], 0)
        atm(s, LDDATA=1, RDCMD=1, INTREQ=0, SRC=0); go(s, 2000.0)
        eq(chk, "after -RESET %d: IN PD" % n, byte(io(s, 13)[0]), 0)
    return finish(s, chk)


def window(corner, dots, step=STEP_IO):
    """the V1.3's window: its selects for memory cycles, the latch's bits, nothing of it in an I/O cycle"""
    s = build(corner, dots=dots, step=step); chk = []
    boot(s); load(s, 0xE7)
    jp = "DOTS jumper %s" % ("on" if dots else "off")
    look = lambda s: (strobes(s), selects(s))
    idle = {"PSTOE#": 1, "CMDCK": 1, "PDOE#": 1}
    for addr, kind in ((0xD000, "ram"), (0xD7FF, "ram"), (0xD800, "crtc"), (0xD802, "crtc"), (0xDFFE, "crtc"),
                       (0xD801, "latch"), (0xD803, "latch"), (0xDFFF, "latch"), (0xC800, None), (0xE000, None),
                       (0x5801, None), (0xC801, None)):
        for write in (False, True):
            cyc = "%s %s %04X" % (jp, "write" if write else "read", addr)
            got, (stb, sel) = mem(s, addr, write, 0x3C, look=look)
            eq(chk, cyc + ": the PS/2 strobes", stb, idle)
            eq(chk, cyc + ": the selects", sel, {"N$52": int(kind != "ram"), "N$91": int(kind != "crtc"),
                                                  "N$16": int(kind != "latch"),
                                                  "LATCHOE#": int(kind != "latch" or write), "CLK": 1})
            if kind == "latch" and write:
                eq(chk, cyc + ": what the card drives on DATA in a write", got, [None] * 8)
            elif kind == "latch":
                eq(chk, cyc + ": bit 3 (a keyboard on PD / PE)", got[3], 0)
                eq(chk, cyc + ": bit 2 (V1.3 or later)", got[2], 0)
                eq(chk, cyc + ": bit 0 (DOTS)", got[0], 0 if dots else 1)
            elif not write: eq(chk, cyc + ": what the simulated parts drive on DATA", got, [None] * 8)
            eq(chk, cyc + ": FULL", s.val["FULL"], 1); eq(chk, cyc + ": BUSY", s.val["BUSY"], 0)
    # I/O cycles with the address bus in the window: the selects stay where the address put them, E stays low
    for addr in (0xD000, 0xD7FE, 0xD800, 0xD802, 0xD801, 0xDFFF):
        address(s, addr)
        go(s, 1000.0); sel0 = selects(s)
        eq(chk, "%s, address %04X, no strobe: E" % (jp, addr), sel0["CLK"], 0)
        for port, write in ((13, False), (13, True), (14, False), (0, False), (0, True), (8, False), (9, True)):
            cyc = "%s %X at address %04X" % ("OUT" if write else "IN", port, addr)
            got, sel = io(s, port, write, 0x18, look=selects)
            eq(chk, cyc + ": the window's selects", sel, sel0)
            if s.val["BUSY"] == 1: rdcmd(s)
            if s.val["FULL"] == 0: load(s, 0xE7)
        address(s, PARK)
    go(s, 1000.0)
    return finish(s, chk)


def runs(corners=("max", "min", "rise", "fall"), short=False):
    out = []
    names = {"max": "parts slow", "min": "parts fast", "rise": "rises fast, falls slow", "fall": "rises slow, falls fast"}
    for corner in corners:
        cn = names[corner]
        for step, sn in ((STEP_IO, "500 ns steps"), (STEP_1MHZ, "1 MHz")):
            if short and step != STEP_IO: continue
            out.append(("the handshake, %s, %s" % (cn, sn), lambda c=corner, st=step: handshake(c, st)))
            out.append(("-INT and INT-EN, %s, %s" % (cn, sn), lambda c=corner, st=step: interrupt(c, st)))
        out.append(("every port, both strobes, %s" % cn, lambda c=corner: ports(c)))
        for start in (0, 1):
            out.append(("-RESET from power-up %d, %s" % (start, cn), lambda c=corner, b=start: reset(c, b)))
        for dots in (False, True):
            out.append(("the window, DOTS jumper %s, %s" % ("on" if dots else "off", cn), lambda c=corner, d=dots: window(c, d)))
    return out


def faults():
    """the check checked: wiring faults put into the netlist in memory, one at a time, each of which a run must report.
    Returns the number of faults and the names of those that passed unnoticed"""
    good = copy.deepcopy(N.NETS)
    def move(pin, to):
        ref, p = pin.split(".")
        for pins in N.NETS.values():
            if (ref, p) in pins: pins.remove((ref, p))
        N.NETS.setdefault(to, []).append((ref, p))
    def swap(a, b):
        na, nb = ([k for k, pins in N.NETS.items() if tuple(x.split(".")) in pins][0] for x in (a, b))
        move(a, nb); move(b, na)
    cases = [
        ("IO-ADDR0 and IO-ADDR1 crossed at the 74LS138", lambda: swap("IC29.1", "IC29.2")),
        ("the 74LS138's -G2A on IO-ADDR0, not GND", lambda: move("IC29.4", "IO-ADDR0")),
        ("the 74LS138's G1 on VCC, not IO-ADDR3 (P5 and P6 answer too)", lambda: move("IC29.6", "VCC")),
        ("PD's and PE's selects crossed (Y5, Y6)", lambda: swap("IC29.10", "IC29.9")),
        ("-IO-RD and -IO-WR crossed at the OR gates (the command strobe on the status's gate)", lambda: swap("IC30.2", "IC30.5")),
        ("IN PE's OR gate on PSEL_D#", lambda: move("IC30.9", "PSEL_D#")),
        ("IN PE's OR gate on -IO-WR", lambda: move("IC30.10", "-IO-WR")),
        ("FULL's clear without -RESET", lambda: move("IC36.13", "VCC")),
        ("FULL's clear without IN PE", lambda: move("IC36.12", "VCC")),
        ("FULL's clear from IN PD", lambda: move("IC36.12", "PSTOE#")),
        ("LDDATA and CMDCK crossed at the flip-flops", lambda: swap("IC35.3", "IC35.11")),
        ("BUSY cleared by LDDATA, not -RDCMD", lambda: move("IC35.13", "LDDATA")),
        ("the command latch clocked by IN PE", lambda: move("IC33.11", "PDOE#")),
        ("the command latch's outputs always on", lambda: move("IC33.1", "GND")),
        ("the data latch enabled by IN PD", lambda: move("IC32.1", "PSTOE#")),
        ("two of the data latch's bits crossed (MD0, MD1)", lambda: swap("IC32.3", "IC32.4")),
        ("two of the command latch's bits crossed (DATA6, DATA7)", lambda: swap("IC33.17", "IC33.18")),
        ("FULL and BUSY crossed at the status buffer", lambda: swap("IC34.2", "IC34.6")),
        ("status bit 7's input open, not on GND", lambda: move("IC34.17", "OPEN")),
        ("-INT without the INT-EN jumper", lambda: move("IC37.8", "-INT")),
        ("-INT without FULL", lambda: move("IC36.5", "VCC")),
        ("the ATmega's reset not from the bus -RESET", lambda: move("IC36.9", "VCC")),
        ("the latch's bit 3 not grounded (open, as V1.3's JP1 pin 6)", lambda: move("IC2.8", "OPEN")),
        ("the latch's bit 2 not grounded", lambda: move("IC2.7", "OPEN")),
        ("the 6845's E from -IO-RD, not -MEM-RD", lambda: move("IC26.9", "-IO-RD")),
        ("the latch's select without ADDR0 (it answers the even addresses too)", lambda: move("IC1.10", "VCC")),
        ("the latch's -OC gate's -MEM-RD input on GND (V1.3's: on in writes)", lambda: move("IC30.13", "GND")),
        ("the latch's -OC gate's -MEM-RD input on VCC (never on)", lambda: move("IC30.13", "VCC")),
        ("the latch's -OC gate on -MEM-WR, not -MEM-RD", lambda: move("IC30.13", "-MEM-WR")),
        ("the latch's -OC gate's decode input on GND (on in every read)", lambda: move("IC30.12", "GND"))]
    missed = []
    quiet = E.VERBOSE; E.VERBOSE = False
    try:
        for name, brk in cases:
            N.NETS.clear(); N.NETS.update(copy.deepcopy(good))
            brk()
            seen = False
            for rname, f in runs(("max",), short=True):
                with contextlib.redirect_stdout(StringIO()):     # a run that fails prints its measurements
                    try: seen = bool(f())
                    except (KeyError, TypeError, ValueError) as e:
                        seen = "it stopped: %r" % e                 # the run could not go on: noticed
                if seen:
                    if quiet: print("    %-66s noticed by %s%s" % (name, rname, " (%s)" % seen if isinstance(seen, str) else ""))
                    break
            if not seen: missed.append(name)
    finally:
        N.NETS.clear(); N.NETS.update(good); E.VERBOSE = quiet
    return len(cases), missed


SUMMARY = {}
LATCH = {}                                                          # {inside a read of its addresses: how many drives}
_finish = E.finish
def _finish_and_collect(s, name, checks):
    for k, (slack, where) in s.margin.items():
        if k not in SUMMARY or slack < SUMMARY[k][0]: SUMMARY[k] = (slack, where)
    return _finish(s, name, checks)
E.finish = _finish_and_collect


def main():
    t0 = time.time()
    fails = 0
    for name, f in runs():
        out = f()
        print("%-66s %s" % (name, "PASS" if not out else "FAIL"))
        for x in out[:12]: print("    " + x)
        fails += bool(out)
    print("the closest margins over all runs (ns to spare):")
    for k in sorted(SUMMARY, key=lambda k: SUMMARY[k][0]): print("    %-28s %7.1f   %s" % (k, SUMMARY[k][0], SUMMARY[k][1]))
    bad = bool(LATCH.get(False)) or not LATCH.get(True)
    print("the latch IC2 (its -OC = N$16 OR -MEM-RD): drove DATA %d times inside a read of its addresses, %d times "
          "outside one: %s" % (LATCH.get(True, 0), LATCH.get(False, 0), "FAIL" if bad else "PASS"))
    fails += bad
    n, missed = faults()
    print("wiring faults put into the netlist: %d of %d noticed%s" % (n - len(missed), n, "".join("\n    NOT NOTICED: " + m for m in missed)))
    fails += bool(missed)
    print("v14_netsim: %d failed (%.0f s)" % (fails, time.time() - t0))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
