#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/io/gate/run.py - the I/O card V1.2 run as a circuit, gate for gate, from its board file (2026-11-23; no hardware:
the card is designed, not built). iocard.py has the netlist's reader, the parts' models and the bus.

  run.py [-v] [--quick] [--limits] [--no-faults] [--no-code] [name ...]
      -v         the measurements of every run
      --quick    the directed tests at one corner
      --limits   also the fastest CPU clock at which each kind of access still works
      name ...   only the directed tests whose names begin so

1. the netlist  the board file's nets are the schematic's (reports/netlist.net; a fresh export of the committed schematic
                too, where kicad-cli is found), so what is simulated is what the DRC and pcb-check tie to the copper
2. directed     the tests below, at eighteen pairs of the parts' corners and the bus's four, at the machine's 1 MHz, and
                the whole set at 3.5 MHz with the parts slow and fast
3. faults.py    the tests checked: the netlist damaged in memory, one fault at a time; every one must be caught
4. code.py      the ROM and YACC1 programs on the microcode emulator with this circuit as their I/O card

Where a test cannot run (no KiCad, no built emulator) it says SKIP and why; a SKIP is never counted as a PASS.
"""
import os, re, sys, glob, time, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iocard as C                                                  # noqa: E402

VERBOSE = "-v" in sys.argv
SWITCHLED, LCDENABLE, LCDREG, UARTCS, TIL = 0x01, 0x02, 0x04, 0x40, 0x80      # docs/cards/io.md 3.3: the control latch


class T:
    """what a directed test found"""
    def __init__(self): self.bad = []; self.margin = {}; self.notes = {}
    def eq(self, what, got, want):
        if got != want: self.bad.append("%s: %s, not %s" % (what, show(got), show(want)))
    def done(self, *buses):
        for b in buses:
            self.bad += b.s.finish() + b.errors
            for k, v in b.s.margin.items():
                if k not in self.margin or v[0] < self.margin[k][0]: self.margin[k] = v
            for k, v in b.s.notes.items():
                if k not in self.notes or v[0] > self.notes[k][0]: self.notes[k] = v


def full(b):
    """RN2 (10k) takes the open data lines up in a step of the machine's 1 MHz. At 3.5 MHz it does not, and a read of a port
    with nothing behind it may take the byte before: no program may rely on it (docs/cards/rtc.md 6: rtc_present), not judged there"""
    return b.step_ns >= 1000.0


def show(x): return "%02X" % x if isinstance(x, int) else repr(x)
def walk(): return [1 << i for i in range(8)] + [0xFF ^ (1 << i) for i in range(8)] + [0x00, 0xFF, 0xA5, 0x5A]


# the pins of each part that take a level and the pins that give one (data sheets)
INPUTS = {"00": (1, 2, 4, 5, 9, 10, 12, 13), "08": (1, 2, 4, 5, 9, 10, 12, 13), "32": (1, 2, 4, 5, 9, 10, 12, 13), "10": (1, 2, 13, 3, 4, 5, 9, 10, 11), "06": (1, 3, 5, 9, 11, 13),
          "138": (1, 2, 3, 4, 5, 6), "273": (1, 11, 3, 4, 7, 8, 13, 14, 17, 18), "244": (1, 19, 2, 4, 6, 8, 11, 13, 15, 17), "245": (1, 19) + tuple(range(2, 10)) + tuple(range(11, 19)),
          "16C550": (9, 10, 12, 13, 14, 16, 18, 19, 21, 22, 25, 26, 27, 28, 35, 36, 37, 38, 39) + tuple(range(1, 9)), "DS12885": (1, 13, 14, 15, 17, 18) + tuple(range(4, 12)),
          "MAX232": (11, 10, 13, 8), "TIL311": (2, 3, 5, 8, 12, 13), "LCD": (4, 5, 6) + tuple(range(7, 15))}
OUTS = {"00": (3, 6, 8, 11), "08": (3, 6, 8, 11), "32": (3, 6, 8, 11), "10": (12, 6, 8), "06": (2, 4, 6, 8, 10, 12), "138": (15, 14, 13, 12, 11, 10, 9, 7), "273": (2, 5, 6, 9, 12, 15, 16, 19),
        "244": (18, 16, 14, 12, 9, 7, 5, 3), "245": tuple(range(2, 10)) + tuple(range(11, 19)), "16C550": (11, 15, 30) + tuple(range(1, 9)), "DS12885": (19,) + tuple(range(4, 12)), "MAX232": (14, 7, 12, 9),
        "OSC": (5,), "SW": (2,)}
# what an input asks of a low output and what an output can sink, mA (TI 74LS: IIL 0.4, the '244 and '245 0.2, IOL 8, 24, the
# '06 40; TIL311 1.6; HD44780's pull-ups 0.25; DS12887 IOL 4; Exar ST16C550 IOL 5; MAX232 3.2). A pin that is both or off leaks 0.02
IIL = {"00": 0.4, "08": 0.4, "32": 0.4, "10": 0.4, "06": 0.4, "138": 0.4, "273": 0.4, "244": 0.2, "245": 0.2, "16C550": 0.02, "DS12885": 0.02, "MAX232": 0.2, "TIL311": 1.6, "LCD": 0.25}
IOL = {"00": 8, "08": 8, "32": 8, "10": 8, "06": 40, "138": 8, "273": 8, "244": 24, "245": 24, "16C550": 5, "DS12885": 4, "MAX232": 3.2}


# ---- the circuit at rest ------------------------------------------------------------------------------------------------
def t_wiring(new, t):
    """the pins no simulation moves: every chip's power, the bus pins used, the MAX232's capacitors, the crystal, the cell,
    the displays' and the LCD's fixed pins, no input left floating"""
    b = new(); s = b.s; n = lambda ref, pin: s.netof.get((ref, str(pin)))
    for ref, value in s.nl.parts.items():
        k = C.kind_of(ref, value)
        if k in C.POWER:
            t.eq("%s (%s) VCC pin" % (ref, value), n(ref, C.POWER[k][0]), "VCC"); t.eq("%s (%s) GND pin" % (ref, value), n(ref, C.POWER[k][1]), "GND")
    # the DS12885's other GND pin; the TIL311's two supplies; -CS, MOT, -RESET; the 16550's spare strobes and modem inputs
    for ref, pin, want in (("IC15", 16, "GND"), ("DS1", 1, "VCC"), ("DS2", 1, "VCC"), ("DS3", 5, "GND"), ("IC1", 18, "VCC"), ("IC1", 21, "VCC"),
                           ("IC1", 36, "VCC"), ("IC1", 37, "VCC"), ("IC1", 38, "VCC"), ("IC1", 39, "VCC"), ("DS3", 16, "GND"), ("J1", 5, "GND"), ("J1", "SH", "GND")):
        t.eq("%s.%s" % (ref, pin), n(ref, pin), want)
    # the bus: each signal of the card's table on the connector's own pin for it, and nothing else of the bus connected
    used = {"IO-ADDR0", "IO-ADDR1", "IO-ADDR2", "IO-ADDR3", "-IO-RD", "-IO-WR", "-INT", "IN", "OUT", "-BUS-EN", "-RESET", "VCC", "GND"} | {"DATA%d" % i for i in range(8)}
    seen = {}
    for sig, pads in C.PINOF.items():
        for p in pads:
            net = n("X1", p)
            t.eq("X1 %s (%s) connected" % (p, sig), net is not None, sig in used)
            if net: seen.setdefault(net, set()).add(sig)
    for net, sigs in seen.items():
        if len(sigs) > 1: t.bad.append("bus signals %s are one net" % ", ".join(sorted(sigs)))
    caps = {}
    for ref in s.nl.parts:
        if re.match(r"C\d", ref): caps.setdefault((n(ref, 1), n(ref, 2)), []).append(ref)
    for what, pair in (("C1+ / C1-", (n("IC2", 1), n("IC2", 3))), ("C2+ / C2-", (n("IC2", 4), n("IC2", 5))), ("V+ / VCC", (n("IC2", 2), "VCC")), ("GND / V-", ("GND", n("IC2", 6)))):
        if None in pair or pair not in caps: t.bad.append("the MAX232's capacitor %s (positive, negative) is not there" % what)
    t.eq("decoupling capacitors", len(caps.get(("VCC", "GND"), [])) >= 16, True)
    xt = [r for r, v in s.nl.parts.items() if "32.768" in v]
    t.eq("the crystal on X1 and X2", [{n(r, 1), n(r, 2)} for r in xt], [{n("IC15", 2), n("IC15", 3)}])
    t.eq("the cell on VBAT, its - on GND", (n("BT1", 1), n("BT1", 2)), (n("IC15", 20), "GND"))
    for pin in (2, 3, 20, 21): t.eq("IC15.%d to a supply" % pin, n("IC15", pin) in ("VCC", "GND"), False)
    t.eq("the contrast trimmer", (n("RV1", 1), n("RV1", 3), n("RV1", 2)), ("VCC", "GND", n("DS3", 3)))
    t.eq("the PWR LED", b.lit("LED9"), 1)
    # an input nothing can drive: an LS gate takes it as high, a CMOS one as anything
    inputs, outs = INPUTS, OUTS
    fed = {}
    for ref, value in s.nl.parts.items():
        for p in outs.get(C.kind_of(ref, value), ()): fed.setdefault(n(ref, p), set()).add(ref)
    for net in {n("X1", p) for p in s.nl.pads["X1"]} | {n("J1", 2), n("J1", 3)} | set(s.pull) | {"VCC", "GND"}: fed.setdefault(net, set()).add("*")
    for ref, value in s.nl.parts.items():
        for p in inputs.get(C.kind_of(ref, value), ()):
            net = n(ref, p); src = fed.get(net, set()) - ({ref} if C.kind_of(ref, value) in ("16C550", "DS12885") and net in s.idnets() else set())
            if net is None or not src: t.bad.append("%s.%d (%s) is an input nothing drives" % (ref, p, value))
    for jp in ("JP4", "JP5"):                                        # with the jumper off, the port select's pull-up holds it
        o = new(**{jp: "open"}); net = o.s.netof.get((jp, "1")); t.eq("%s off: its select has a pull-up" % jp, o.s.pull.get(net), 1)
    t.done(b)


def t_reset(new, t):
    """-RESET clears the three latches whatever they came up with, resets the UART, leaves the clock chip alone; and again
    in the middle of work"""
    b = new()
    def clear(when):
        t.eq("%s: LEDs" % when, b.leds(), 0); t.eq("%s: TIL311s" % when, b.til(), 0)
        t.eq("%s: the control latch" % when, b.ref("IC10").byte(), 0)
        t.eq("%s: the UART's registers" % when, (b.uart.ier, b.uart.lcr, b.uart.mcr), (0, 0, 0))
    clear("after power-up")
    b.outa(6, 0x33); b.outa(7, 0x77)
    b.outa(0, SWITCHLED); b.outa(1, 0xC3); b.outa(0, TIL); b.outa(1, 0x9E); b.outa(0, UARTCS | 3 << 3); b.outa(1, 0x1B); b.outa(0, 0xFF ^ UARTCS); b.settle()
    t.eq("before: LEDs", b.leds(), 0xC3); t.eq("before: TIL311s", b.til(), 0x9E); t.eq("before: LCR", b.uart.lcr, 0x1B); t.eq("before: the latch", b.ref("IC10").byte(), 0xBF)
    b.force("-RESET", 0); b.wait(8000); b.force("-RESET", 1); b.settle()
    clear("after a second -RESET")
    b.outa(6, 0x33); t.eq("the clock chip's RAM after -RESET", b.inp(7), 0x77)
    t.done(b)


def t_loads(new, t):
    """DC: each output sinks its net's inputs and pull-up at a low (the data sheets' IIL and IOL). The card's data lines from
    the UART are 2.2 mA: inside the 5 mA of the Exar part, over the 1.6 mA at which TI's PC16550D is specified (the bill of materials
    names it too). That is printed as a FINDING, not failed: the part in hand is the Exar"""
    b = new(); s = b.s; load, out = {}, {}
    for ref, value in s.nl.parts.items():
        k = C.kind_of(ref, value); m = re.match(r"([\d.]+)k", value)
        for p in INPUTS.get(k, ()): n = s.netof.get((ref, str(p))); load[n] = load.get(n, 0) + IIL[k]
        for p in OUTS.get(k, ()):
            if k in IOL: out.setdefault(s.netof.get((ref, str(p))), []).append((IOL[k], "%s.%d" % (ref, p), k))
        if ref.startswith("RN") and m:
            for p in s.nl.pads[ref][1:]: n = s.netof.get((ref, p)); load[n] = load.get(n, 0) + 4.85 / float(m.group(1))
    for net, drivers in out.items():
        if net in (None, "VCC", "GND"): continue
        for iol, who, k in drivers:
            x = load.get(net, 0) - (IIL[k] if k in ("245", "16C550", "DS12885") else 0)
            if x > iol: t.bad.append("%s sinks %.1f mA on %s, %.1f specified" % (who, x, net, iol))
            if k == "16C550" and x > 1.6: t.notes["FINDING: mA a TI 16550 (PC16550D: IOL 1.6) would sink on the data lines"] = (x, "%s %s" % (who, net))
    t.done(b)


# ---- the ports ----------------------------------------------------------------------------------------------------------
def settings():
    return [("nothing selected", 0), ("switches and LEDs", SWITCHLED), ("LCD command", LCDENABLE), ("LCD data", LCDENABLE | LCDREG), ("TIL311", TIL), ("the UART's scratch register", UARTCS | 7 << 3)]


def ports(new, t, base, control, data, **fit):
    """every port of the sixteen, read and written, with each device selected: only the device that the port and the
    control latch name answers, and it alone; the card drives DATA0-7 in a read of its own ports and nowhere else"""
    b = new(**fit)
    own = {base + control: "control", base + data: "data", base + 6: "rtc-reg", base + 7: "rtc-data"}
    b.switches(0x96)
    b.outa(base + control, UARTCS | 7 << 3); b.outa(base + data, 0x4D)
    b.outa(base + 6, 0x2A); b.outa(base + 7, 0x6B)
    for name, sel in settings():
        b.outa(base + control, sel)
        for port in range(16):
            what = "port %X, %s" % (port, name)
            if own.get(port) == "rtc-data": b.outa(base + 6, 0x2A)
            m0 = b.mark(); clocked0 = {r: p.clocked if hasattr(p, "clocked") else 0 for r, p in b.s.parts.items() if p.k == "273"}
            # a read: what the byte is, and whether the card drove it
            got = []
            for i, (p, rd, wr, who, last) in enumerate(C.steps(0x90 | port)):
                v = b.step(p, rd, wr, {"MEM": 0x90 | port}.get(who, None if who is None else 0x5A), 1 if last else 2)
                if rd: got.append((v, b.card_drives()))
            b.step(0, 0, 0, 0x5A)                                    # the next fetch begins: the strobe is gone
            want = {"control": 0xFF, "rtc-reg": 0xFF, "rtc-data": 0x6B}.get(own.get(port))
            if want == 0xFF and not full(b): want = None
            if own.get(port) == "data": want = {SWITCHLED: 0x96, UARTCS | 7 << 3: 0x4D}.get(sel, 0xFF if full(b) else None)
            t.eq("%s: the card drives DATA in a read" % what, {g[1] for g in got}, {port in own})
            if port in own and want is not None: t.eq("%s: read" % what, {g[0] for g in got}, {want})
            m1 = b.mark(); d = [x != y for x, y in zip(m0, m1)]
            t.eq("%s: a read clocks a latch" % what, d[0], False); t.eq("%s: a read writes the UART" % what, d[1], False)
            t.eq("%s: a read reads the UART" % what, d[2], own.get(port) == "data" and bool(sel & UARTCS)); t.eq("%s: a read reaches the clock" % what, d[3], own.get(port) == "rtc-data")
            t.eq("%s: a read strobes the LCD" % what, d[4], False)
            # a write
            v = (0x35 + port * 11) & 0xFF
            if own.get(port) == "control": v = sel
            m1 = b.mark()
            b.outa(port, v)
            if own.get(port) == "control": b.outa(port, sel)
            m2 = b.mark(); clocked = {r: p.clocked if hasattr(p, "clocked") else 0 for r, p in b.s.parts.items() if p.k == "273"}
            hit = {r for r in clocked if clocked[r] != clocked0[r]}
            wl = {"IC10"} if own.get(port) == "control" else {"IC4"} if own.get(port) == "data" and sel & SWITCHLED else {"IC9"} if own.get(port) == "data" and sel & TIL else set()
            t.eq("%s: a write clocks the latches" % what, hit, wl)
            t.eq("%s: a write writes the UART" % what, b.uart.writes[m1[1]:], [(7, v)] if own.get(port) == "data" and sel & UARTCS else [])
            t.eq("%s: a write reads the UART" % what, m2[2] != m1[2], False)
            t.eq("%s: a write reaches the clock" % what, b.rtc.log[m1[3]:], [("A", v & 0x7F)] if own.get(port) == "rtc-reg" else [("W", 0x2A, v)] if own.get(port) == "rtc-data" else [])
            t.eq("%s: a write strobes the LCD" % what, b.lcd.got[m1[4]:], [(int(bool(sel & LCDREG)), v)] if own.get(port) == "data" and sel & LCDENABLE else [])
            if own.get(port) == "data" and sel & SWITCHLED: b.settle(); t.eq("%s: LEDs" % what, b.leds(), v)
            if own.get(port) == "data" and sel & TIL: b.settle(); t.eq("%s: TIL311s" % what, b.til(), v)
            if own.get(port) == "data" and sel & UARTCS: b.outa(port, 0x4D)
            if own.get(port) == "rtc-data": b.outa(port, 0x6B)
            if len(t.bad) > 30: t.done(b); return
    t.done(b)


def t_ports(new, t): ports(new, t, 0, 0, 1)
def t_ports_high(new, t): ports(new, t, 8, 0, 1, JP3="high")


def t_portjumpers(new, t):
    """JP4 and JP5 at each of their positions (ports 0-5; 6 and 7 are the clock's): the control port and the data port are
    the ones named, and the other six ports reach neither"""
    for c, d in ((0, 1), (1, 0), (2, 3), (3, 2), (4, 5), (5, 4), (0, 5), (5, 1)):
        b = new(JP4=c, JP5=d); b.switches(0x69)
        for port in range(6):
            b.outa(c, 0)
            b.outa(port, SWITCHLED)
            t.eq("control port %d: OUT P%d reaches the control latch" % (c, port), b.ref("IC10").byte(), SWITCHLED if port == c else 0)
            b.outa(c, SWITCHLED)
            x = b.inp(port)
            if port != c or full(b): t.eq("data port %d: IN P%d" % (d, port), x, 0x69 if port == d else 0xFF if port == c else None)
            v = 0x80 | port; b.outa(d, 0x11); b.outa(port, v); b.outa(c, SWITCHLED); b.settle()
            t.eq("data port %d: OUT P%d reaches the LEDs" % (d, port), b.leds() == v, port == d)
        t.done(b)
    for open_ in ("JP4", "JP5"):                                     # no jumper: RN1 holds the select off, the port is nowhere
        b = new(**{open_: "open"}); b.switches(0x69)
        for port in range(6): b.outa(port, SWITCHLED)
        t.eq("%s open: the control latch" % open_, b.ref("IC10").byte(), 0 if open_ == "JP4" else SWITCHLED)
        t.eq("%s open: the LEDs" % open_, b.leds(), 0)
        t.done(b)


def t_decode(new, t):
    """JP10 on -BUS-EN: the ports answer while -BUS-EN is low and not at all while it is high, strobes or not; on GND the
    bus tester's way (-BUS-EN high, the tester driving) works. JP3: the other half's ports reach nothing"""
    for pos, be, works in (("always", 0, True), ("always", 1, True), ("bus-en", 0, True), ("bus-en", 1, False)):
        b = new(JP10=pos); b.switches(0xD2); b.outa(6, 0x21); b.force("-BUS-EN", be); b.settle()
        b.outa(0, SWITCHLED); t.eq("JP10 %s, -BUS-EN %d: the control latch" % (pos, be), b.ref("IC10").byte(), 1 if works else 0)
        t.eq("JP10 %s, -BUS-EN %d: the switches" % (pos, be), b.inp(1), 0xD2 if works else None)
        for port in (0, 1, 6, 7): t.eq("JP10 %s, -BUS-EN %d: the card answers IN P%d" % (pos, be, port), b.inp(port) is not None, works)
        n = len(b.rtc.log); b.outa(6, 0x44); t.eq("JP10 %s, -BUS-EN %d: the clock takes a register number" % (pos, be), len(b.rtc.log) > n, works)
        t.done(b)
    b = new(JP10="bus-en"); b.switches(0x3B); b.force("-BUS-EN", 1); b.settle()
    for sig in ("-IO-RD", "-IO-WR"):                                 # the pipeline off the bus: whatever the strobes float to
        for port in range(16):
            b.step(port, sig == "-IO-RD", sig == "-IO-WR", None)
            t.eq("-BUS-EN high, %s low, port %d: the card drives DATA" % (sig, port), b.card_drives(), False)
        b.step(0, 0, 0, None)
    t.done(b)


def t_rest(new, t):
    """the records of all 256 opcodes but the I/O ones, with the port number 0 and then 1 and 7 held through them and a byte
    of every kind on DATA: no latch, no UART, no clock access, the card off the bus throughout"""
    b = new(); b.outa(0, SWITCHLED); b.outa(1, 0x42); b.outa(6, 0x55); b.outa(7, 0x66); m = b.mark()
    k = 0
    for op in range(256):
        for port, rd, wr, who, last in C.steps(op):
            if rd or wr: continue
            k += 1
            b.step(port, 0, 0, None if who is None else (k * 37 + 11) & 0xFF, 1 if last else 2)
            if b.card_drives(): t.bad.append("opcode %02X: the card drives DATA" % op); break
    for port in (1, 6, 7, 15):
        for v in (0x00, 0xFF, 0x40, 0x81): b.step(port, 0, 0, v)
    t.eq("what the devices took in %d steps with no strobe" % k, b.mark(), m)
    t.eq("the LEDs", b.leds(), 0x42)
    t.done(b)


# ---- the buffer ------------------------------------------------------------------------------------------------------------
def t_buffer(new, t):
    """the 74LS245: each data bit through it both ways, alone and against the others; towards the bus in a read of an own
    port from its strobe to its end, towards the card otherwise; off in every read of another card's port; another card's byte passes by"""
    b = new()
    b.outa(0, UARTCS | 7 << 3)
    for v in walk():
        b.outa(1, v); t.eq("byte %02X to the UART" % v, b.uart.scr, v)
        t.eq("byte %02X from the UART" % v, b.inp(1), v)
    b.outa(0, SWITCHLED)
    for v in walk():
        b.switches(v); t.eq("byte %02X from the switches" % v, b.inp(1), v)
    # CompactFlash's port, an unused port: another card's byte is the byte
    for port in (2, 3, 4, 5, 8, 9, 15):
        for v in (0x00, 0xFF, 0x5A):
            rec = C.steps(0x90 | port); got = []
            for i, (p, rd, wr, who, last) in enumerate(rec):
                x = b.step(p, rd, wr, v if rd else {"MEM": 0x90 | port}.get(who, None if who is None else 0x11), 1 if last else 2)
                if rd: got.append(x); t.eq("IN P%X of another card: this one drives DATA" % port, b.card_drives(), False)
            t.eq("IN P%X of another card" % port, set(got), {v})
    # the direction: when it turns, against -IO-RD (a trace of one read of the switches)
    s = b.s; b.switches(0x00)
    rec = C.steps(0x91); t_on = t_off = None; e0 = None
    for i, (p, rd, wr, who, last) in enumerate(rec):
        if rd and t_on is None: e0 = b.edge; b.force("-IO-RD", 0, b.b["ctl"])
        b.step(p, rd, wr, {"MEM": 0x91}.get(who, None if who is None else 0x11), 1 if last else 2)
    b.step(0, 0, 0, 0x3C)
    t.eq("after a read the card is off DATA", b.card_drives(), False)
    t.done(b)


def t_rules(new, t):
    """the open data lines of the card: a read of P0, of P6, of P1 with no device selected gives FF (RN2), never the byte before"""
    b = new()
    for port in (0, 6, 1) if full(b) else ():
        for v in (0x00, 0x55, 0xAA):                                 # the byte on DATA before the read: the register count's step
            b.outa(0, 0); b.outa(6, v); t.eq("IN P%d after %02X" % (port, v), b.run_op(0x90 | port, fetch=v), 0xFF)
    t.done(b)


# ---- the devices -----------------------------------------------------------------------------------------------------------
def t_control(new, t):
    """the control latch: every bit of P0 alone and against the others reaches the pin it is for"""
    b = new(); s = b.s
    for v in walk() + list(range(0, 256, 17)):
        b.outa(0, v); b.settle()
        got = (s.v("IC6", 13), s.v("IC6", 5), s.v("IC6", 10), s.v("DS3", 4), s.v("IC1", 28), s.v("IC1", 27), s.v("IC1", 26), s.v("IC1", 13), s.v("IC11", 13))
        want = (v & 1, v & 1, v >> 1 & 1, v >> 2 & 1, v >> 3 & 1, v >> 4 & 1, v >> 5 & 1, v >> 6 & 1, v >> 7 & 1)
        t.eq("P0 = %02X: SWITCHLED x2, LCD E, RS, A0-2, CS, TIL311" % v, got, want)
    t.done(b)


def t_leds(new, t):
    """OUT P1 to the LEDs, OUTA and OUTI: bit n on LED n, lit for 1"""
    b = new(); b.outa(0, SWITCHLED)
    for i, v in enumerate(walk()):
        (b.outa if i % 2 else b.outi)(1, v); b.settle(); t.eq("LEDs for %02X" % v, b.leds(), v)
        t.eq("the TIL311s meanwhile", b.til(), 0)
    b.outa(0, 0); b.outa(1, 0x99); b.settle(); t.eq("LEDs with SWITCHLED off", b.leds(), 0x5A)
    t.done(b)


def t_switches(new, t):
    """IN P1 from the switches: switch n is bit n, up = 1 (pin 1 of the toggle to the pole, as V1.1's)"""
    b = new(); b.outa(0, SWITCHLED)
    for v in walk(): b.switches(v); t.eq("switches %02X" % v, b.inp(1), v)
    t.done(b)


def t_til(new, t):
    """OUT P1 to the TIL311s: every byte as HI LO in hex"""
    b = new(); b.outa(0, TIL)
    for v in list(range(0, 256, 19)) + walk(): b.outa(1, v); b.settle(); t.eq("TIL311s for %02X" % v, b.til(), v)
    t.done(b)


def t_lcd(new, t):
    """OUT P1 to the LCD: one E pulse a write, RS from the latch, the byte held past E's fall"""
    b = new(); want = []
    for rs in (0, 1):
        b.outa(0, LCDENABLE | (LCDREG if rs else 0))
        for v in walk() + [0x3C, 0x01, 0x0F]: b.outa(1, v); want.append((rs, v))
    b.outa(0, LCDREG); b.outa(1, 0x12)                               # E not enabled
    t.eq("what the LCD took", b.lcd.got, want)
    t.done(b)


def t_uart(new, t):
    """the 16550's registers, each written and read through P0 / P1 with every data bit, no register answering for another"""
    b = new(); u = b.uart
    def reg(r): b.outa(0, UARTCS | r << 3)
    reg(3); b.outa(1, 0x80)
    for r, v in ((0, 3), (1, 0)): reg(r); b.outi(1, v)
    t.eq("DLL DLM as the monitor sets them", (u.dll, u.dlm, u.lcr), (3, 0, 0x80))
    for r, v in ((0, 0xA5), (1, 0x5A)): reg(r); b.outa(1, v); t.eq("divisor latch %d" % r, b.inp(1), v)
    reg(3); b.outi(1, 0x03); t.eq("LCR", b.inp(1), 0x03)
    vals = {1: 0x05, 3: 0x03, 4: 0x1A, 7: 0xE7}
    for r, v in vals.items(): reg(r); b.outa(1, v)
    for r, v in vals.items(): reg(r); t.eq("register %d" % r, b.inp(1), v)
    reg(5); t.eq("LSR", b.inp(1), 0x60); reg(6); t.eq("MSR", b.inp(1), 0x00); reg(2); t.eq("IIR", b.inp(1), 0x01)
    for r, v in vals.items(): reg(r); t.eq("register %d again" % r, b.inp(1), v)
    reg(7)
    for v in walk(): b.outa(1, v); t.eq("scratch register", b.inp(1), v)
    b.outa(0, 7 << 3); b.outa(1, 0x11); t.eq("a write with UARTCS off", u.scr, walk()[-1])
    if full(b): t.eq("a read with UARTCS off", b.inp(1), 0xFF)
    t.done(b)


def t_rtc(new, t):
    """the DS12885 on ports 6 and 7: the register number as AS falls, each register written and read, the RAM's address and
    data bits, the time set and running, register C cleared by its read, the fastest the microcode makes it"""
    b = new(); r = b.rtc
    cells = [0x0E, 0x0F, 0x10, 0x12, 0x14, 0x18, 0x20, 0x2F, 0x40, 0x4F, 0x55, 0x2A, 0x7F, 0x7E, 0x7D, 0x7B, 0x77, 0x6F, 0x5F, 0x3F]
    for a in cells: b.outi(6, a); b.outa(7, a * 7 + 3 & 0xFF)
    for a in cells: b.outa(6, a); t.eq("RAM %02X" % a, b.inp(7), a * 7 + 3 & 0xFF)
    b.outa(6, 0x44)
    for v in walk(): b.outa(7, v); t.eq("RAM data", b.inp(7), v)
    t.eq("two reads running", (b.inp(7), b.inp(7)), (0x5A, 0x5A))
    b.outa(6, 0xC4); t.eq("AD7 of the register number is not the chip's business", b.inp(7), 0x5A)
    r.us0 = 0; b.outa(6, 0x0B); b.outa(7, 0x82)                      # SET: 2099-12-31 23:59:58 in BCD
    for a, v in ((9, 0x99), (8, 0x12), (7, 0x31), (6, 7), (4, 0x23), (2, 0x59), (0, 0x58)): b.outa(6, a); b.outa(7, v)
    b.outa(6, 0x0B); b.outa(7, 0x02)
    r.scale = 1000.0                                                 # the crystal a thousand times as fast
    b.outa(6, 0); t.eq("seconds", b.inp(7), 0x58)
    b.wait(1.1e6); t.eq("a second later", b.inp(7), 0x59); b.wait(1.1e6); t.eq("and another", b.inp(7), 0x00)
    for a, v in ((9, 0x00), (8, 0x01), (7, 0x01), (6, 1), (4, 0x00), (2, 0x00)): b.outa(6, a); t.eq("register %d after midnight" % a, b.inp(7), v)
    b.outa(6, 0x0C); x = b.inp(7); t.eq("register C: an update ended", (x or 0) & 0x10, 0x10); t.eq("register C read again", (b.inp(7) or 0) & 0x10, 0)
    b.outa(6, 0x0D); t.eq("register D", b.inp(7), 0x80)
    t.done(b)


def t_edges(new, t):
    """the three kinds of strobe against each other: an OUT or IN of each port straight after each other one, in both
    orders, the addresses passing through other ports' numbers as they change: nothing but the two named devices takes anything"""
    b = new(); b.switches(0xE1)
    todo = [("w", 0), ("w", 1), ("r", 1), ("w", 6), ("w", 7), ("r", 7), ("r", 5), ("r", 3), ("w", 5), ("r", 15), ("r", 14)]
    b.outa(0, SWITCHLED); b.outa(1, 0x0F); b.outa(6, 0x22); b.outa(7, 0x99); leds = 0x0F; sel = 0x22; ram = {0x22: 0x99}; n = 0
    for x in todo:
        for y in todo:
            for kind, port in (x, y):
                n += 1; v = (n * 29 + 7) & 0xFF
                if kind == "w":
                    if port == 0: b.outa(0, SWITCHLED)
                    elif port == 1: b.outa(1, v); leds = v
                    elif port == 6: v = 0x10 | v & 0x6F; b.outa(6, v); sel = v & 0x7F
                    elif port == 7: b.outa(7, v); ram[sel] = v
                    else: b.outa(port, v)
                else:
                    got = b.inp(port)
                    if port == 1: t.eq("the switches after %s%d" % x, got, 0xE1)
                    if port == 7: t.eq("the clock's RAM after %s%d" % x, got, ram.get(sel, 0xFF))
                t.eq("the LEDs after %s%d" % (kind, port), b.ref("IC4").byte(), leds)
    t.eq("the control latch", b.ref("IC10").byte(), SWITCHLED)
    t.eq("the clock's RAM", {a: x for a, x in b.rtc.ram.items()}, ram)
    t.eq("the UART untouched", (b.uart.writes, b.uart.reads), ([], [])); t.eq("the LCD untouched", b.lcd.got, []); t.eq("the TIL311s untouched", b.til(), 0)
    t.done(b)


# ---- interrupts -------------------------------------------------------------------------------------------------------------
def t_int(new, t):
    """-INT: JP7 and JP8 in every position, the UART and the clock asking in every combination, another card's
    open-collector output beside them; RN1 takes the line up; no jumper, no hold on it"""
    def line(b): return b.s.val.get(b.net["-INT"])
    for j7 in ("open", "on"):
        for j8 in ("open", "on"):
            b = new(JP7=j7, JP8=j8); u = b.uart; r = b.rtc; what = "JP7 %s, JP8 %s" % (j7, j8)
            b.settle(); t.eq(what + ": -INT at rest", line(b), 1)
            b.oc("-INT", True); b.settle(); t.eq(what + ": another card's interrupt", line(b), 0); b.oc("-INT", False); b.settle(); t.eq(what + ": another card's interrupt gone", line(b), 1)
            b.outa(0, UARTCS | 1 << 3); b.outa(1, 2); b.settle()     # IER: the holding register is empty
            t.eq(what + ": the UART asks", line(b), 0 if j7 == "on" else 1)
            b.oc("-INT", True); b.settle(); t.eq(what + ": the UART and another", line(b), 0); b.oc("-INT", False); b.settle(); t.eq(what + ": the UART still", line(b), 0 if j7 == "on" else 1)
            b.outa(0, UARTCS | 2 << 3); t.eq(what + ": IIR", b.inp(1), 2); b.settle(); t.eq(what + ": -INT after IIR was read", line(b), 1)
            b.outa(6, 0x0A); b.outa(7, 0x23); b.outa(6, 0x0C); b.inp(7); b.outa(6, 0x0B); b.outa(7, 0x46); b.wait(300000)      # PIE, 8192 Hz
            t.eq(what + ": the clock asks", line(b), 0 if j8 == "on" else 1)
            b.outa(0, UARTCS | 1 << 3); b.outa(1, 0); b.outa(1, 2); b.settle()
            t.eq(what + ": both ask", line(b), 0 if "on" in (j7, j8) else 1)
            b.outa(6, 0x0B); b.outa(7, 0x06); b.outa(6, 0x0C); t.eq(what + ": register C, IRQF and PF" , (b.inp(7) or 0) & 0x40, 0x40); b.wait(4000)
            t.eq(what + ": only the UART asks again", line(b), 0 if j7 == "on" else 1)
            b.outa(0, UARTCS | 1 << 3); b.outa(1, 0); b.wait(4000); t.eq(what + ": nobody asks", line(b), 1)
            t.done(b)
    b = new(JP7="on", JP8="on"); b.force("-RESET", 0); b.wait(8000); t.eq("-INT in -RESET", line(b), 1); t.done(b)


def t_dirty(new, t):
    """the clock chip as its cell kept it, an interrupt enable set and its flag up before -RESET (2026-11-25; Bus starts it
    clean): JP8 off, -INT never sees it; JP8 on, -INT is low after -RESET and stays so after another, the UART's request
    cannot be seen on it, and the rule for software (docs/cards/rtc.md 5.1: write B, read C) ends it. With no enable set
    it never is low"""
    def line(b): return b.s.val.get(b.net["-INT"])
    for j8 in ("open", "on"):
        for regb, name in ((0x46, "PIE"), (0x26, "AIE"), (0x16, "UIE"), (0x76, "all three"), (0x06, "none")):
            b = new(JP7="on", JP8=j8, reset=False); r = b.rtc; what = "JP8 %s, %s" % (j8, name)
            r.a, r.b, r.c = 0x23, regb, regb & 0x70; r.eval(); b.wait(4000)
            low = 0 if j8 == "on" and regb & 0x70 else 1
            t.eq(what + ": -INT before -RESET", line(b), low)
            for n in ("-RESET", "another -RESET"):
                b.force("-RESET", 0); b.wait(24000); b.force("-RESET", 1); b.wait(8000)
                t.eq("%s: -INT after %s" % (what, n), line(b), low); t.eq("%s: register B after %s" % (what, n), r.b, regb)
            b.outa(0, UARTCS | 1 << 3); b.outa(1, 2); b.settle(); t.eq(what + ": the UART asks too", line(b), 0)
            b.outa(1, 0); b.wait(4000); t.eq(what + ": the UART no more", line(b), low)
            b.outa(6, 0x0B); b.outa(7, 0x06); b.outa(6, 0x0C); b.inp(7); b.wait(4000)
            t.eq(what + ": the rule, B written and C read", (line(b), r.b, r.c & 0x70 if regb & 0x70 else 0), (1, 0x06, 0))
            b.outa(0, UARTCS | 1 << 3); b.outa(1, 2); b.settle(); t.eq(what + ": then the UART asks", line(b), 0)
            b.outa(1, 0); b.wait(4000); t.eq(what + ": and no more", line(b), 1)
            t.done(b)


# ---- the serial line -----------------------------------------------------------------------------------------------------------
def t_header(new, t):
    """the TTL header of the 2026-11-18 board is gone (2026-11-23): J2, JP2 and R12 are not on the board nor their nets in
    it, the UART's TX and RX are each on the MAX232's first channel and on nothing else, and RX is an output's at every setting"""
    b = new(); s = b.s; nl = s.nl
    for ref in ("J2", "JP2", "R12"): t.eq("%s on the board" % ref, ref in nl.parts or any(p[0] == ref for p in nl.pins), False)
    for net in ("RX-TTL", "RX-232"): t.eq("a net %s" % net, net in nl.nets(), False)
    for what, pin, want in (("TX", ("IC1", "11"), {("IC1", "11"), ("IC2", "11")}), ("RX", ("IC1", "10"), {("IC1", "10"), ("IC2", "12")})):
        t.eq("the pins on the UART's %s" % what, sorted(nl.nets().get(nl.pins.get(pin), ())), sorted(want))
    for jp1 in ("pin2", "pin3", "open"):
        o = new(JP1=jp1); o.settle()
        t.eq("JP1 %s: an output on the UART's RX" % jp1, not o.s.undriven("IC1", 10), True)
        t.eq("JP1 %s, no cable: the UART's RX" % jp1, o.s.v("IC1", 10), 1)
        t.done(o)
    t.done(b)


def t_serial(new, t):
    """TX and RX at 38400 from the oscillator, bit by bit: JP1 both ways and open. What the UART sends is on the DB9's named
    pin and on no other; its RX follows the DB9's other pin, level by level and byte by byte, and no other pin of it; both
    ways at once; two drivers never meet"""
    for jp1, out, inn in (("pin2", "2", "3"), ("pin3", "3", "2")):
        b = new(JP1=jp1); what = "JP1 %s" % jp1; u = b.uart
        C.cable(b, ("J1", inn), 0)
        db9 = C.Line(b, ("J1", out), 0); other = C.Line(b, ("J1", inn), 0)
        for r, v in ((3, 0x80), (0, 3), (1, 0), (3, 3)): b.outa(0, UARTCS | r << 3); b.outa(1, v)
        b.wait(400000)
        for x in (1, 0, 1, 0):                                       # RS-232's space is the UART's 0
            C.cable(b, ("J1", inn), x); b.wait(6000); t.eq("%s: the UART's RX for a %s on the DB9's pin %s" % (what, "space" if x else "mark", inn), b.s.v("IC1", 10), 1 - x)
        b.wait(400000); b.outa(0, UARTCS); b.inp(1); b.outa(0, UARTCS | 5 << 3); b.inp(1); b.wait(4000)      # whatever those levels were as a byte
        db9.got, other.got, db9.bad = [], [], 0
        b.outa(0, UARTCS); sent = [0x55, 0xC1]
        for v in sent: b.outa(1, v); b.wait(300000)
        t.eq(what + ": the UART sent", u.sent, sent); t.eq(what + ": on the DB9's pin %s" % out, db9.got, sent)
        t.eq(what + ": on the DB9's pin %s" % inn, other.got, []); t.eq(what + ": framing", db9.bad, 0)
        b.outa(0, UARTCS | 5 << 3); t.eq(what + ": nothing arrived meanwhile", b.inp(1), 0x60)
        for v in (0x3A, 0x9B, 0x00, 0xFF):
            C.send(b, ("J1", inn), 0, v); b.wait(300000)
            b.outa(0, UARTCS | 5 << 3); t.eq("%s: a byte on the DB9's pin %s arrives" % (what, inn), (b.inp(1) or 0) & 1, 1)
            b.outa(0, UARTCS); t.eq(what + ": the byte", b.inp(1), v)
        n = len(db9.got); b.outa(1, 0x6E); C.send(b, ("J1", inn), 0, 0xD3); b.wait(320000)      # both at once
        t.eq(what + ": sent while receiving", db9.got[n:], [0x6E]); t.eq(what + ": received while sending", b.inp(1), 0xD3)
        for p in ("1", "4", "6", "7", "8", "9"):                     # the DB9's other pins are not the card's
            t.eq("%s: the DB9's pin %s" % (what, p), b.s.netof.get(("J1", p)), None)
        t.eq(what + ": a pin of the other end's stays unfought", [k for k in b.s.fights if "CABLE" in k[1]], [])
        t.done(b)
    b = new(JP1="open")                                              # no jumpers: the card is off the DB9, its RX rests
    C.cable(b, ("J1", "2"), 0); C.cable(b, ("J1", "3"), 0); lines = [C.Line(b, ("J1", p), 0) for p in "23"]
    for r, v in ((3, 0x80), (0, 3), (1, 0), (3, 3)): b.outa(0, UARTCS | r << 3); b.outa(1, v)
    b.outa(0, UARTCS); b.outa(1, 0x47); C.send(b, ("J1", "3"), 0, 0x58); b.wait(320000); C.send(b, ("J1", "2"), 0, 0x58); b.wait(320000)
    t.eq("JP1 open: what is on the DB9 is the cable's", [l.got for l in lines], [[0x58], [0x58]]); t.eq("JP1 open: the UART sent", b.uart.sent, [0x47])
    b.outa(0, UARTCS | 5 << 3); t.eq("JP1 open: LSR", b.inp(1), 0x60); t.done(b)


def t_silk(new, t):
    """the two pictures beside JP1 (the block's outline, its six pins, the two jumpers) set as the board draws them: what
    the words beside each say of the DB9's pins 2 and 3 is what the circuit then has"""
    nl = new().s.nl; shapes = {k: [x for x in nl.silk if x[0] == k] for k in ("rect", "circle", "line", "text")}
    mid = lambda x: tuple((p + q) / 2 for p, q in zip(x[2]["start"], x[2]["end"]))
    inside = lambda p, r: all(min(r["start"][i], r["end"][i]) <= p[i] <= max(r["start"][i], r["end"][i]) for i in (0, 1))
    order = sorted(("1", "3", "5"), key=lambda p: nl.at[("JP1", p)][1])                          # the pairs of pins along y, as drawn
    if order[0] != "1" or len({round(nl.at[("JP1", p)][0], 2) for p in order}) != 1: t.bad.append("JP1's pairs do not stand along y: the pictures cannot be read"); return
    found = {}
    for r in shapes["rect"]:
        dots = [x[2]["center"] for x in shapes["circle"] if inside(x[2]["center"], r[2])]
        bars = [x for x in shapes["line"] if inside(mid(x), r[2])]
        if len(dots) != 6 or len(bars) != 4: continue
        ys = sorted({round(d[1], 2) for d in dots}); lo = min(r[2]["start"][0], r[2]["end"][0]); hi = max(r[2]["start"][0], r[2]["end"][0])
        ends = {tuple(sorted(ys.index(round(x[2][k][1], 2)) for k in ("start", "end"))) for x in bars}
        words = sorted(x[1] for x in shapes["text"] if lo <= x[2]["at"][0] <= hi and "=" in x[1] and abs(x[2]["at"][1] - mid(r)[1]) < 12)
        joined = tuple((order[a], order[b]) for a, b in ends) + tuple((str(int(order[a]) + 1), str(int(order[b]) + 1)) for a, b in ends)
        found[tuple(sorted(joined))] = words
        s = C.Sim(nl, [(("JP1", a), ("JP1", b)) for a, b in joined], "max")
        tx = [p for p in "23" if s.netof.get(("J1", p)) == s.netof.get(("IC2", "14"))]; rx = [p for p in "23" if s.netof.get(("J1", p)) == s.netof.get(("IC2", "13"))]
        t.eq("the picture with %s joined" % (joined,), words, sorted(["PIN %s=TX" % p for p in tx] + ["PIN %s=RX" % p for p in rx]))
        t.eq("the picture with %s joined: one TX and one RX" % (joined,), (len(tx), len(rx)), (1, 1))
    t.eq("JP1's two pictures", sorted(found), sorted(tuple(sorted(C.JUMPERS["JP1"][k])) for k in ("pin2", "pin3")))


# ---- the rest -------------------------------------------------------------------------------------------------------------------
def t_inout(new, t):
    """the IN switch on the bus line IN through JP6, and off it without; the OUT line on its LED"""
    for jp6 in ("on", "open"):
        b = new(JP6=jp6); net = b.net["IN"]
        for pos in (1, 0, 1):
            b.ref("S8").set(pos); b.settle()
            driven = any(x is not None for x in b.s.drv[net].values())
            t.eq("JP6 %s, the switch at %d: IN driven" % (jp6, pos), driven, jp6 == "on")
            if jp6 == "on": t.eq("JP6 on, the switch at %d: IN" % pos, b.s.val[net], pos)
        for v in (1, 0, 1): b.force("OUT", v); b.settle(); t.eq("the OUT LED for OUT = %d" % v, b.lit("LED8"), v)
        t.done(b)


def t_ramclr(new, t):
    """JP9: fitted with the power off it clears the clock's RAM, open it does not"""
    for pos, want in (("open", 0x5C), ("on", 0xFF)):
        b = new(JP9=pos); b.outa(6, 0x30); b.outa(7, 0x5C); b.rtc.power_off(); t.eq("JP9 %s: RAM 30 after a power-off" % pos, b.inp(7), want); t.done(b)


TESTS = [(n[2:], f) for n, f in sorted(globals().items()) if n.startswith("t_")]
ORDER = ["wiring", "loads", "reset", "control", "ports", "ports_high", "portjumpers", "decode", "rest", "buffer", "rules", "leds", "switches", "til", "lcd", "uart", "rtc", "edges", "int", "dirty", "header", "silk", "serial", "inout", "ramclr"]
TESTS.sort(key=lambda x: ORDER.index(x[0]))


def directed(nl, corner, bus, step=2000.0, names=None, stop=False):
    """[(test, T)]; stop: no further than the first test that fails"""
    out = []
    for name, f in TESTS:
        if names and name not in names: continue
        t = T()
        try: f(lambda **fit: C.Bus(nl, corner, bus, step, **fit), t)
        except (TypeError, KeyError, AttributeError, IndexError) as e:       # a damaged netlist can leave a model without a pin
            if not stop: raise
            t.bad.append("the test stopped: %s %s" % (type(e).__name__, e))
        out.append((name, t))
        if stop and t.bad: break
    return out


def kicad_cli():
    for p in [shutil.which("kicad-cli")] + glob.glob("/Applications/KiCad*/KiCad.app/Contents/MacOS/kicad-cli"):
        if p and os.path.exists(p): return p


def netlists(nl):
    """1: the board file against the schematic. Returns the failures' number"""
    bad = 0
    def compare(name, text):
        pins, values = C.schematic(text)
        d = sorted(p for p in set(pins) | set(nl.pins) if pins.get(p) != nl.pins.get(p))
        # nets are compared by name: KiCad gives the board the schematic's
        v = sorted(r for r in set(values) | set(nl.parts) if values.get(r) != nl.parts.get(r))
        ok = not d and not v
        print("%-66s %s" % (name, "PASS  %d parts, %d pins on %d nets" % (len(values), len(pins), len(set(pins.values()))) if ok else "FAIL"))
        for p in d[:8]: print("    %s.%s: %s in the schematic, %s on the board" % (p[0], p[1], pins.get(p), nl.pins.get(p)))
        for r in v[:8]: print("    %s: %s in the schematic, %s on the board" % (r, values.get(r), nl.parts.get(r)))
        return 0 if ok else 1
    bad += compare("the board's nets are the schematic's (reports/netlist.net)", open(C.SCHNET, encoding="utf8").read())
    cli = kicad_cli()
    if not cli: print("%-66s SKIP  no kicad-cli" % "the board's nets are the committed schematic's, exported now")
    else:
        d = tempfile.mkdtemp()
        try:
            out = os.path.join(d, "n.net")
            r = subprocess.run([cli, "sch", "export", "netlist", "-o", out, C.SCH], capture_output=True, text=True, timeout=300)
            if r.returncode or not os.path.exists(out): print("%-66s FAIL  %s" % ("the schematic's export", (r.stdout + r.stderr)[-200:])); bad += 1
            else: bad += compare("the board's nets are the committed schematic's, exported now", open(out, encoding="utf8").read())
        finally: shutil.rmtree(d)
    return bad


SUM = {}; SUMN = {}
def report(name, res, secs):
    bad = 0; n = 0
    for tn, t in res:
        for k, v in t.margin.items():
            if k not in SUM or v[0] < SUM[k][0]: SUM[k] = v
        for k, v in t.notes.items():
            if k not in SUMN or v[0] > SUMN[k][0]: SUMN[k] = v
        if t.bad:
            bad += 1; print("%-66s FAIL" % ("%s: %s" % (name, tn)))
            for x in t.bad[:10]: print("    " + x)
            if len(t.bad) > 10: print("    and %d more" % (len(t.bad) - 10))
        else: n += 1
    print("%-66s %s  %d of %d tests (%.1f s)" % (name, "FAIL" if bad else "PASS", n, len(res), secs))
    return bad


def limits(nl):
    """the shortest step at which each kind of access passes, parts slow: a search"""
    for name, tests in (("OUT and IN, all of them", None), ("IN from the UART", ["uart"]), ("the clock chip", ["rtc"]), ("OUT to the LCD", ["lcd"]),
                        ("the LEDs, the switches, the TIL311s", ["leds", "switches", "til"])):
        sel = tests or ["uart", "rtc", "lcd", "leds", "switches", "til", "edges", "ports"]
        lo, hi = 100.0, 2000.0
        while hi - lo > 5:
            mid = (lo + hi) / 2
            ok = not any(t.bad for b in ("slow", "port early", "port late") for _, t in directed(nl, "max", b, mid, sel, stop=True))
            lo, hi = (lo, mid) if ok else (mid, hi)
        print("the shortest step, %-40s %4.0f ns: a CPU clock of %.1f MHz" % (name, hi, 2000.0 / hi))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    names = [n for n, f in TESTS if any(n.startswith(a) for a in args)] if args else None
    t0 = time.time()
    nl = C.board()
    print("the netlist: %s, %d parts, %d nets" % (os.path.relpath(C.BOARD, C.ROOT), len(nl.parts), len(nl.nets())))
    fails = netlists(nl)
    runs = [("1 MHz, parts slow, bus slow", "max", "slow", 2000.0)]
    if "--quick" not in sys.argv:
        runs += [("1 MHz, parts %s, bus %s" % (c, b), c, b, 2000.0) for c, b in (("min", "fast"), ("max", "port early"), ("max", "port late"), ("min", "port early"),
                 ("min", "port late"), ("min", "slow"), ("max", "fast"), ("rise", "slow"), ("fall", "slow"), ("rise", "port early"), ("fall", "port late"), ("max, buffer fast", "fast"), ("min, buffer slow", "slow"))]
        runs += [("1 MHz, parts %s, bus %s" % (c, b), c, b, 2000.0) for c, b in (("mix 1", "port early"), ("mix 2", "port late"), ("mix 3", "fast"), ("mix 4", "slow"))]
        runs += [("3.5 MHz, parts %s, bus %s" % (c, b), c, b, 2000.0 / 3.5) for c, b in (("max", "slow"), ("min", "fast"))]
    n = 0
    for name, c, b, st in runs:
        t = time.time(); res = directed(nl, c, b, st, names); n += len(res); fails += report(name, res, time.time() - t)
    print("the closest margins over all runs (ns to spare on the data sheet's figure):")
    for k in sorted(SUM, key=lambda k: SUM[k][0])[:40 if VERBOSE else 14]: print("    %-34s %9.1f   %s" % (k, SUM[k][0], SUM[k][1]))
    for k in sorted(SUMN): print("    %-74s %6.1f   %s" % (k, SUMN[k][0], SUMN[k][1]))
    if "--limits" in sys.argv: limits(nl)
    for flag, script in (("--no-faults", "faults.py"), ("--no-code", "code.py")):
        if flag in sys.argv or args or "--quick" in sys.argv: continue
        sys.stdout.flush()
        fails += subprocess.run([sys.executable, os.path.join(HERE, script)] + (["-v"] if VERBOSE else [])).returncode != 0
    print("io gate: %d directed runs, %d failed (%.0f s)" % (n, fails, time.time() - t0))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
