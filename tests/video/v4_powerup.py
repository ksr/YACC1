#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/video/v4_powerup.py - the video card V4's netlist from every power-up state (2026-11-25).

  v4_powerup.py [v4.0|v4.1] [--faults]      (v4.1 when neither is named)

A flip-flop that no reset reaches comes up as it likes; a card that needs one to come up 0 may not start (a 74HCT74 on
System-5's IO panel, 2026-11-25). v40_netsim.py starts every flip-flop at 0 and begins with -RESET, so it would not show
it. Here every flip-flop, register and shift register starts at 0, at 1, and unknown, and the dot counter at 0 and at 15
(0 and 1); the dot clock runs; -RESET is first high (the machine has no power-on reset), then low, then high; and then
the runs of v40_netsim.py (and v41_netsim.py's BANK run and a second card's) are judged as they are there. What a run
does before -RESET is not judged.

Two things the simulator does otherwise are closed here. An output with nothing known on it drives an unknown (there a
flip-flop's unknown output is an undriven net, which a pull-down reads as 0). And once -RESET has ended, a clock, clear,
preset, output enable, select, mode or write input that is unknown or on no net is a failure, where the models read it
as inactive.

The PS/2 section (IC42-IC46, with FULL and BUSY) is run too, without the ATmega's program: the bench stands for its pins,
floating while it is in reset, then the pulses of embedded/video-ps2. What the program decides is not tested here."""
import os, sys
ARGS = [a for a in sys.argv[1:] if not a.startswith("-")]
CARD = ARGS[0] if ARGS else "v4.1"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["V4_NETLIST"] = "hardware/cards/video/kicad/%s/%s_netlist.py" % (CARD, CARD.replace(".", ""))
X = None
if CARD == "v4.1": import v41_netsim as X                           # noqa: E402
import v40_netsim as V                                              # noqa: E402
E, N = V.E, V.N

START = 0                                                           # what the flip-flops come up as: 0, 1 or None (unknown)

# ---- the models made strict ---------------------------------------------------------------------------------------------
DRIVES = {"74", "163", "273", "299", "85", "138", "00", "02", "04", "08", "10", "11", "21", "32", "86"}    # always-on outputs
_out = E.Part.out
def out(self, pin, value, delay=None, table=None):
    if value is None and (self.k in DRIVES or self.k in ("574", "374") and self.v(1) == 0):
        self.s.drive(self.ref, pin, "X", self.tpd(None, table) if delay is None else delay)
    else: _out(self, pin, value, delay, table)
E.Part.out = out


class Gate16(E.Gate):
    """the 7416: an unknown input is an unknown output, not a released one"""
    def eval(self):
        for a, y in E.Gate.TABLE["16"][1]:
            v = self.v(a); self.out(y, "X" if v is None else 0 if v == 1 else None, 23.0)


class Reg374(E.Part):
    """a '374 (TI SN74LS374: set-up 20 ns, hold 0; 28 ns to the outputs)"""
    PAIRS = E.Reg273.PAIRS
    def init(self): self.q = [0] * 8; self.oe = None
    def eval(self):
        new = self.rose(11)
        if new:
            for d, q in self.PAIRS: self.s.setup(self.ref, d, 20.0, 5.0, "74374 D")
            self.q = [self.v(d) for d, q in self.PAIRS]
        oe = self.v(1)
        if new or oe != self.oe:
            self.oe = oe
            for (d, q), x in zip(self.PAIRS, self.q): self.out(q, (x if x is not None else "X") if oe == 0 else None, 28.0)


E.MODELS.update({"16": Gate16, "374": Reg374})

# the pins that act on the part by themselves, by model
CONTROL = {"74": (1, 3, 4, 10, 11, 13), "163": (1, 2, 7, 9, 10), "273": (1, 11), "574": (1, 11), "374": (1, 11), "299": (1, 2, 3, 9, 12, 19),
           "244": (1, 19), "257": (1, 15), "157": (1, 15), "138": (1, 2, 3, 4, 5, 6), "ram": (22, 24, 29, 30), "crtc": (21,)}


class Guard:
    """reports a control pin that is unknown (or on no net) once -RESET has ended"""
    k = "guard"
    def __init__(self, s):
        self.s = s; self.on = False; self.at = {}
        for ref, m in s.parts.items():
            for p in CONTROL.get(m.k, ()): self.at.setdefault(s.netof.get((ref, str(p))), []).append("%s.%d" % (ref, p))
        for net in self.at:
            if net is not None: s.byname.setdefault(net, []).append(self)
    def arm(self):
        self.on = True
        if None in self.at: self.s.faults.append("on no net: %s" % ", ".join(self.at[None]))
        self.eval()
    def eval(self):
        if not self.on: return
        for net, pins in self.at.items():
            if net is not None and self.s.val.get(net) is None and net not in getattr(self, "told", ()):
                self.told = getattr(self, "told", set()) | {net}
                self.s.faults.append("%.1f ns: %s is unknown at %s" % (self.s.t, net, ", ".join(pins)))


def start(s):
    """every flip-flop as the run says"""
    for m in s.parts.values():
        if m.k == "74": m.q = {0: START, 1: START}
        elif m.k in ("273", "574", "299", "374"): m.q = [START] * 8
        elif m.k == "163": m.n = s.count0


_build = V.build
BUS0 = False                                                        # the bench holds DATA0-7 at 0 (the ports run strobes
                                                                    # every port with nobody on the bus)
def build(d, count0=1, corner="max", text_only=False):
    """V.build with a power-up in place of its start: the clock running, -RESET high, low, high"""
    V.Sim.count0 = count0; V.Sim.corner = corner
    s = V.Sim(fitted_out=V.PS2 + (list(N.TEXT_ONLY_LEFT_OFF) if text_only else []))
    s.count0 = count0; s.d = d; s.bus = V.BUS_FAST if corner == "min" else V.BUS_SLOW
    s.nck = 0; s.samples = {}; s.probes = []; s.pseq = 0; s.text_only = text_only
    start(s)
    for net in ("-IO-WR", "-IO-RD", "-MEM-RD", "-MEM-WR", "-RESET"): s.force(net, 1)
    s.force("-VMA", 0); s.force("SEL1", 0)
    for i in range(4): s.force("IO-ADDR%d" % i, 0)
    for i in range(16): s.force("ADDR%d" % i, 0)
    s.quiet = True
    s.run(0.0)
    for m in s.parts.values(): m.eval()
    s.run(400.0); s.t0 = 400.0
    V.clock(s, 100)                                                 # before RESET: not judged
    s.force("-RESET", 0); V.clock(s, 100)
    s.force("-RESET", 1); V.clock(s, 100)
    s.faults = []; s.fights = {}; s.fstart = {}; s.runts = {}; s.margin = {}; s.holds = []; s.h2 = []
    for m in s.parts.values():
        if m.k == "299": m.loads = []
        if m.k == "ram": m.wrote = []
    s.guard = Guard(s); s.guard.arm()
    s.quiet = False
    if BUS0:
        for i in range(8): s.force("DATA%d" % i, 0)
    s.loads = [0, 0]; s.ctl = [0, 0]
    for nets in (N.CTL1, N.CTL2):
        for n in nets:
            if n and s.val[n] != 0: s.faults.append("after -RESET: %s is %r" % (n, s.val[n]))
    s.taps = {n: V.Tap(s, n) for n in ["RDCK", "D2"] + ["GD%d" % i for i in range(8)]} if not text_only else {}
    if not text_only:
        s.parts["IC28"].default = lambda a: (a * 7 + (a >> 8) * 13 + (a >> 11) * 29 + (a >> 15) * 101 + 0x51) & 255
    return s


# ---- the PS/2 section ---------------------------------------------------------------------------------------------------
def ps2(full, busy, corner="max"):
    """the flags and the two latches from the power-up state full, busy (0, 1 or None); JP1 fitted"""
    V.Sim.count0 = 1; V.Sim.corner = corner
    s = V.Sim(joined={"INTOC": "-INT"}); chk = []; s.count0 = 1; s.quiet = True
    s.pull["-INT"] = 1; s.val["-INT"] = 1                           # the I/O card's pull-up
    start(s); ff = s.parts["IC45"]; ff.q = {0: full, 1: busy}
    for net in ("-IO-WR", "-IO-RD", "-MEM-RD", "-MEM-WR", "-RESET"): s.force(net, 1)
    s.force("-VMA", 0); s.force("SEL1", 0)
    for i in range(4): s.force("IO-ADDR%d" % i, 0)
    for i in range(16): s.force("ADDR%d" % i, 0)
    s.run(0.0)
    for m in s.parts.values(): m.eval()
    t = [0.0]
    def go(ns): t[0] += ns; s.run(t[0])
    def eq(what, got, want):
        if got != want: chk.append("%s: %r, not %r" % (what, got, want))
    def atmega(**pins):
        for net, v in pins.items(): s.force(net, v)
    def bus(port, strobe, value=None):
        for i in range(4): s.force("IO-ADDR%d" % i, port >> i & 1)
        if value is not None:
            for i in range(8): s.force("DATA%d" % i, value >> i & 1)
        go(1000); s.force(strobe, 0); go(1000)
        got = [s.val["DATA%d" % i] for i in range(8)]
        s.force(strobe, 1); go(500)
        for i in range(8): s.force("DATA%d" % i, None)
        for i in range(4): s.force("IO-ADDR%d" % i, 0)
        go(1000)
        return None if None in got else sum(b << i for i, b in enumerate(got))
    go(5000); s.force("-RESET", 0); go(5000)
    eq("in -RESET: the ATmega's reset", s.val["MRST"], 0)
    s.force("-RESET", 1); go(5000)
    s.faults = []; s.fights = {}; s.fstart = {}; s.holds = []; s.h2 = []; s.runts = {}
    g = Guard(s); g.at = {net: [p for p in pins if p.split(".")[0] in V.PS2] for net, pins in g.at.items()}
    g.at = {net: pins for net, pins in g.at.items() if pins}; g.arm()
    eq("after -RESET: the ATmega's reset", s.val["MRST"], 1)
    eq("after -RESET: FULL", s.val["FULL"], 0); eq("after -RESET: -INT", s.val["-INT"], 1)
    eq("after -RESET: BUSY, which -RESET does not reach", s.val["BUSY"], busy)
    st = bus(13, "-IO-RD")                                          # SRC: the ATmega's pin, floating
    # setup(): LDDATA and RDCMD high, INTREQ low; a command latched before the reset is read and dropped
    atmega(LDDATA=1, RDCMD=1, INTREQ=0, SRC=0); go(2000)
    eq("setup(): FULL, no edge on LDDATA", s.val["FULL"], 0)
    if busy != 0: atmega(RDCMD=0); go(1000); atmega(RDCMD=1); go(1000)
    eq("after setup(): BUSY", s.val["BUSY"], 0); eq("after setup(): IN PD", bus(13, "-IO-RD"), 0)
    bus(13, "-IO-WR", 0xA5); eq("OUT PD: BUSY", s.val["BUSY"], 1); eq("IN PD", bus(13, "-IO-RD"), 4)
    atmega(RDCMD=0); go(1000)
    eq("the command on MD0-7", [s.val["MD%d" % i] for i in range(8)], [0xA5 >> i & 1 for i in range(8)])
    atmega(RDCMD=1); go(1000); eq("the command taken: BUSY", s.val["BUSY"], 0)
    for what, reset in (("IN PE", False), ("-RESET", True)):
        atmega(**{"MD%d" % i: 0x3C >> i & 1 for i in range(8)}); go(1000)
        atmega(LDDATA=0); go(1000); atmega(LDDATA=1); go(1000)
        atmega(**{"MD%d" % i: None for i in range(8)}); go(1000)
        eq("a byte loaded: FULL", s.val["FULL"], 1); eq("IN PD", bus(13, "-IO-RD"), 1); eq("no interrupt asked: -INT", s.val["-INT"], 1)
        atmega(INTREQ=1); go(1000); eq("INTREQ and FULL: -INT", s.val["-INT"], 0)
        if reset: s.force("-RESET", 0); go(5000); s.force("-RESET", 1); go(5000)
        else: eq("IN PE", bus(14, "-IO-RD"), 0x3C)
        eq("after %s: FULL" % what, s.val["FULL"], 0); eq("after %s: -INT, INTREQ still high" % what, s.val["-INT"], 1)
        atmega(INTREQ=0); go(1000)
    s.fights = {k: v for k, v in s.fights.items() if "TB" not in k[1]}
    return V.finish(s, chk)


def ports(corner):
    global BUS0
    BUS0 = True
    try: return V.ports(corner)
    finally: BUS0 = False


# ---- the runs -----------------------------------------------------------------------------------------------------------
def runs(short=False):
    D, M = V.D6845_MAX, V.D6845_MIN
    out = []
    for corner, d in (("max", D),) if short else (("max", D), ("min", M)):
        cn = "parts slow" if corner == "max" else "parts fast"
        for c0 in (0, 15):
            out.append(("the picture, %s, counter from %d" % (cn, c0), lambda d=d, c0=c0, corner=corner: V.picture(d, c0, corner)))
        out.append(("the window, slot mode, 3.5 MHz, %s" % cn, lambda d=d, corner=corner: V.window(d, 0, corner, phases=8)))
        out.append(("the window, direct mode, 6 MHz, %s" % cn, lambda d=d, corner=corner: V.window(d, 15, corner, step=V.STEP_DIRECT, direct=True, phases=8)))
        out.append(("switching the mode, %s" % cn, lambda d=d, corner=corner: V.switching(d, 0, corner, phases=8)))
        out.append(("the text-only build, %s" % cn, lambda d=d, corner=corner: V.text_only(d, 15, corner)))
        out.append(("the syncs, %s" % cn, lambda d=d, corner=corner: V.syncs(d, corner)))
        out.append(("the ports, %s" % cn, lambda corner=corner: ports(corner)))
        if X:
            out.append(("BANK, %s" % cn, lambda corner=corner: X.bank(corner)))
            kd = X.Card2.SLOW if corner == "max" else X.Card2.FAST
            out.append(("card 2 and the CPU at 2 MHz, %s" % cn, lambda d=d, corner=corner, kd=kd: X.engine(d, 0, corner, kd, phases=6)))
    return out


def faults():
    """the check checked: a clear taken off, a clear left open; each a fault that some start must show"""
    import copy, io, contextlib
    global START
    good = copy.deepcopy(N.NETS)
    def move(pin, to):
        ref, p = pin.split(".")
        for pins in N.NETS.values():
            if (ref, p) in pins: pins.remove((ref, p))
        N.NETS.setdefault(to, []).append((ref, p))
    pic = lambda: V.picture(V.D6845_MAX, 0, "max"); win = lambda: V.window(V.D6845_MAX, 0, "max", phases=4)
    cases = [("control 1 not cleared by -RESET", lambda: move("IC5.1", "VCC"), pic), ("control 2 not cleared by -RESET", lambda: move("IC6.1", "VCC"), pic),
             ("control 1's clear open", lambda: move("IC5.1", "OPEN"), pic), ("WRQ's clear open", lambda: move("IC34.1", "OPEN"), win),
             ("the graphics shifter's clear open", lambda: move("IC33.9", "OPEN"), pic), ("the P56 flip-flop's preset open", lambda: move("IC35.4", "OPEN"), win),
             ("WRQ's clear by a flip-flop no reset reaches", lambda: (move("IC34.1", "STUCK"), move("IC45.9", "STUCK")), win),
             ("FULL not cleared by -RESET or IN PE", lambda: move("IC45.1", "VCC"), lambda: ps2(1, 0)),
             ("FULL cleared by IN PE, not by -RESET", lambda: move("IC45.1", "PDOE#"), lambda: ps2(1, 0)),
             ("BUSY not cleared by RDCMD", lambda: move("IC45.13", "VCC"), lambda: ps2(0, 1)),
             ("FULL's clear open", lambda: move("IC45.1", "OPEN"), lambda: ps2(0, 0)),
             ("-INT without FULL", lambda: move("IC9.5", "VCC"), lambda: ps2(0, 0))]
    missed = []; quiet = E.VERBOSE; E.VERBOSE = False
    try:
        for name, brk, run in cases:
            N.NETS.clear(); N.NETS.update(copy.deepcopy(good)); brk()
            seen = False
            for START in (0, 1, None):
                with contextlib.redirect_stdout(io.StringIO()):
                    try: seen = seen or bool(run())
                    except (KeyError, TypeError): seen = True
            if not seen: missed.append(name)
    finally:
        N.NETS.clear(); N.NETS.update(good); E.VERBOSE = quiet; START = 0
    return len(cases), missed


def main():
    global START
    V.build = build; fails = n = 0
    for START, sn in ((0, "0"), (1, "1"), (None, "unknown")):
        bad = []
        for name, f in runs():
            o = f(); n += 1
            if o: bad.append((name, o))
        print("%s, every flip-flop starting at %-8s %s" % (CARD, sn, "PASS  %d runs" % len(runs()) if not bad else "FAIL"))
        for name, o in bad:
            print("    " + name)
            for x in o[:5]: print("        " + x)
        fails += len(bad)
    START = 0; bad = []
    for full in (0, 1, None):
        for busy in (0, 1, None):
            for corner in ("max", "min"):
                o = ps2(full, busy, corner); n += 1
                if o: bad.append(("FULL %r, BUSY %r, %s" % (full, busy, corner), o))
    print("%s, the PS/2 flags and latches, FULL and BUSY from 0, 1, unknown   %s" % (CARD, "PASS" if not bad else "FAIL"))
    for name, o in bad:
        print("    " + name)
        for x in o[:5]: print("        " + x)
    fails += len(bad)
    if "--faults" in sys.argv:
        k, missed = faults()
        print("wiring faults put in: %d of %d noticed%s" % (k - len(missed), k, "".join("\n    NOT NOTICED: " + m for m in missed))); fails += bool(missed)
    print("v4_powerup %s: %d runs, %d failed" % (CARD, n, fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
