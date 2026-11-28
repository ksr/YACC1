#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/io/gate/iocard.py - the I/O card V1.2 as a circuit: its board file's netlist, models of its parts, and the bus
(2026-11-23). Not run by itself: run.py, faults.py and code.py are the tests.

**The netlist** is read when a test runs from hardware/cards/io/kicad/v1.2/io-v1.2.kicad_pcb: each footprint's
reference and value, and the net of each of its pads. That is the file the gerbers are plotted from, and the one
pcb-check and the DRC tie to the copper; run.py compares it pin for pin with the schematic's netlist
(reports/netlist.net, and a fresh export of the committed schematic when KiCad is there). Nothing of the circuit is
written here: gen_io12.py and io12_netlist.py are not imported, so a fault in them is not repeated here.

**The simulator** is tests/video/netsim.py's (events in nanoseconds, set-up and hold, runt pulses, two outputs on a
net). **The models** are written from the parts' data sheets: pin numbers, function tables, minimum and maximum delays.

  74LS      TI SN74LS00/06/08/10/32/138/244/245/273 (the maximum at 25 C; no sheet gives a minimum: a small one)
  16550     TI PC16550D (SNLS378C): its bus timing with -ADS low, the registers a program uses, the line bit by bit
            from the oscillator's frequency, the receiver and transmitter interrupts. MR at least 5 us
  DS12885   Dallas DS12885 (041697: the pins) and DS12887 (022798: the bus timing its sheet points to): Intel timing,
            AS, RD and WR widths, address set-up and hold, the registers, the RAM, -IRQ
  MAX232, TIL311, HD44780 (5 V timing), the oscillator can, a toggle, a jumper

**Open-collector lines** rise through their pull-up: the network's resistance (the value on the board) into the net's
capacitance (3 to 10 pF a pin, 0.5 to 1.5 pF for a centimetre of its track), to the 74LS's 1.3 V at the soonest and 2.0 V
at the latest; -INT carries the backplane's as well. ID0-7 floating are moved by their network in the same way.

**The corners** (Sim.corner): all parts at their maximum, all at their minimum, and a part's rising outputs at the
minimum with its falling ones at the maximum ("rise"), and the other way round ("fall"); the buffer against all the
others; and each part at a corner of its own, drawn from a number ("mix N").

**The bus** (class Bus) is driven at the connector's pins, named by the bus's own schematic (tools/bus_pins.py), step by
step as the microcode's records have it (firmware/microcode/ucode-generator2/test.hex through tools/ucode_wavedrom.py):
the port number, the strobes, and which step puts a byte on DATA0-7 (the memory for OUTI and the fetches, the ALU for
OUTA). The pipeline's outputs come 8 to 28 ns after a step's edge; the bus corners set the port number against the
strobes by the whole of that (they leave different 74LS374s: IOADDR0-3 one, -IO-RD and -IO-WR another).
"""
import os, re, sys, math, heapq, random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CARD = os.path.join(ROOT, "hardware", "cards", "io", "kicad", "v1.2")
BOARD = os.path.join(CARD, "io-v1.2.kicad_pcb")
SCH = os.path.join(CARD, "io-v1.2.kicad_sch")
SCHNET = os.path.join(CARD, "reports", "netlist.net")
sys.path.insert(0, os.path.join(ROOT, "tests", "video"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import netsim as E                                                  # noqa: E402  the simulator
import bus_pins                                                     # noqa: E402  the bus connector's pins
import ucode_wavedrom as W                                          # noqa: E402  test.hex

AND, OR, NOT = E.AND, E.OR, E.NOT


# ---- the board file ---------------------------------------------------------------------------------------------------
def sexp(text):
    """one s-expression as nested lists of strings"""
    stack, out = [], None
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', text):
        if m.group(2) == "(": stack.append([])
        elif m.group(2) == ")":
            done = stack.pop()
            if not stack: out = done; break
            stack[-1].append(done)
        else: stack[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    return out


def clean(net): return net.lstrip("/").replace("{slash}", "/")


class Netlist:
    """parts {ref: value}, pins {(ref, pad): net}, pads {ref: [pad...]}, length {net: mm of track}, at {(ref, pad): (x, y)},
    silk [(shape, its text or "", {item: numbers})] the front silkscreen's own drawings, as drawn"""
    def __init__(self): self.parts = {}; self.pins = {}; self.pads = {}; self.length = {}; self.at = {}; self.silk = []
    def copy(self):
        n = Netlist(); n.parts = dict(self.parts); n.pins = dict(self.pins); n.length = dict(self.length); n.at = dict(self.at); n.silk = list(self.silk)
        n.pads = {r: list(p) for r, p in self.pads.items()}
        return n
    def nets(self):
        out = {}
        for pin, net in self.pins.items(): out.setdefault(net, set()).add(pin)
        return out


def board(path=BOARD):
    """the board file's footprints, pads and nets (a KiCad 10 file: one tab before each top-level item)"""
    n = Netlist()
    for m in re.finditer(r"^\t\((footprint|segment|arc|gr_\w+)\b.*?^\t\)", open(path, encoding="utf8").read(), re.M | re.S):
        e = sexp(m.group(0))
        if m.group(1) != "footprint":
            if m.group(1).startswith("gr_") and "F.SilkS" not in m.group(0): continue
            d = {x[0]: x[1:] for x in e[1:] if isinstance(x, list)}
            if m.group(1).startswith("gr_"):
                num = {k: tuple(float(v) for v in d[k]) for k in ("at", "start", "end", "center", "mid") if k in d}
                n.silk.append((m.group(1)[3:], e[1] if m.group(1) == "gr_text" else "", num))
            elif "net" in d:
                a, b = ([float(v) for v in d[k]] for k in ("start", "end"))
                net = clean(d["net"][-1]); n.length[net] = n.length.get(net, 0.0) + math.hypot(a[0] - b[0], a[1] - b[1])
            continue
        prop = {x[1]: x[2] for x in e if isinstance(x, list) and x[0] == "property"}
        ref = prop["Reference"]
        fx, fy, fr = (float(v) for v in (next(x for x in e if isinstance(x, list) and x[0] == "at")[1:] + ["0"])[:3])
        for x in e:
            if not isinstance(x, list) or x[0] != "pad" or not x[1]: continue
            net = next((y[-1] for y in x if isinstance(y, list) and y[0] == "net"), None)
            n.pads.setdefault(ref, [])
            if x[1] not in n.pads[ref]: n.pads[ref].append(x[1])
            px, py = (float(v) for v in next(y for y in x if isinstance(y, list) and y[0] == "at")[1:3]); a = math.radians(fr)
            n.at[(ref, x[1])] = (fx + px * math.cos(a) + py * math.sin(a), fy - px * math.sin(a) + py * math.cos(a))
            if net and not net.startswith("unconnected-"):
                if n.pins.get((ref, x[1]), clean(net)) != clean(net): raise SystemExit("%s.%s is on two nets" % (ref, x[1]))
                n.pins[(ref, x[1])] = clean(net)
        if ref in n.pads: n.parts[ref] = prop.get("Value", "")
    return n


def schematic(text):
    """a KiCad netlist's {(ref, pin): net} and {ref: value}"""
    e = sexp(text)
    sec = {x[0]: x for x in e if isinstance(x, list)}
    get = lambda x, k: next((y[1] for y in x if isinstance(y, list) and y[0] == k), None)
    pins = {}
    for net in sec["nets"][1:]:
        nodes = [(get(x, "ref"), get(x, "pin")) for x in net if isinstance(x, list) and x[0] == "node"]
        if len(nodes) > 1:
            for nd in nodes: pins[nd] = clean(get(net, "name"))
    return pins, {get(x, "ref"): get(x, "value") for x in sec["components"][1:]}


# ---- delays: (tPLH min, max, tPHL min, max) ns --------------------------------------------------------------------------
# TI SN74LS data sheets, 5 V, 25 C, the maximum of the slowest input; the minimum is a small one (no sheet has it)
E.TPD.clear()
E.TPD.update({("LS", "00"): (3.0, 15.0, 3.0, 15.0), ("LS", "10"): (3.0, 15.0, 3.0, 15.0), ("LS", "08"): (3.0, 15.0, 3.0, 20.0),
              ("LS", "32"): (3.0, 22.0, 3.0, 22.0), ("LS", "06"): (3.0, 15.0, 3.0, 20.0), ("LS", "138"): (5.0, 41.0, 5.0, 41.0),
              ("LS", "244"): (3.0, 18.0, 3.0, 18.0), ("LS", "245"): (3.0, 12.0, 3.0, 12.0), ("LS", "273"): (5.0, 27.0, 5.0, 27.0)})
E.PRECLR.clear(); E.PRECLR.update({("LS", "273"): (5.0, 27.0, 5.0, 27.0)})
E.ENABLE.clear(); E.ENABLE.update({("LS", "245"): (4.0, 40.0), ("LS", "244"): (4.0, 30.0)})
E.DISABLE.clear(); E.DISABLE.update({("LS", "245"): (4.0, 28.0), ("LS", "244"): (4.0, 25.0)})
E.SETUP.clear(); E.SETUP.update({("LS", "273"): (20.0, 5.0)})
# the PC16550D: "Timing Requirements", -ADS tied low
U = {"rd": 125.0, "wr": 100.0, "csr": 30.0, "csw": 30.0, "ds": 30.0, "dh": 30.0, "wcs": 20.0, "wa": 20.0, "ar": 30.0, "aw": 30.0,
     "rcs": 20.0, "rc": 125.0, "wc": 150.0, "mr": 5000.0, "rvd": (10.0, 60.0), "hz": (0.0, 100.0)}
# the DS12887's sheet, 4.5 to 5.5 V
R = {"cyc": 385.0, "pwel": 150.0, "pweh": 125.0, "dhr": (10.0, 80.0), "dhw": 0.0, "asl": 30.0, "ahl": 10.0, "asd": 20.0,
     "pwash": 60.0, "ased": 40.0, "ddr": (20.0, 120.0), "dsw": 100.0}
# the HD44780U, 4.5 to 5.5 V
L = {"e": 230.0, "cyc": 500.0, "ds": 80.0, "h": 10.0, "as": 40.0, "ah": 10.0}
PIN_C = (3e-12, 10e-12); CM_C = (0.5e-12, 1.5e-12); BUS_C = (20e-12, 250e-12)      # a pin's, a centimetre of track's, the backplane's
RC_T = (0.24, 0.45)                                                  # to 1.3 V and to 2.0 V, from 0.2 V towards 5 V
FLOATS = 300.0                                                       # a net with a pull resistor whose value is not read
# what may overlap on the card's own ID0-7 at the end of a read: the buffer turns round (4 ns at the soonest) while the
# device is still letting go: the 16550's tHZ 100 ns after the open-collector IO-RD falls (20 ns), the DS12885's tDHR 80 ns
# after the 74LS32 (22 ns). As every bus buffer in front of a slow part; held to the data sheets' own figures
HANDOVER_ID = 125.0
OVERLAP = 12.0                                                       # everywhere else

POWER = {"00": (14, 7), "06": (14, 7), "08": (14, 7), "10": (14, 7), "32": (14, 7), "138": (16, 8), "244": (20, 10), "245": (20, 10),
         "273": (20, 10), "16C550": (40, 20), "DS12885": (24, 12), "MAX232": (16, 15), "TIL311": (14, 7), "LCD": (2, 1), "OSC": (8, 4)}


class Sim(E.Sim):
    """netsim.py's simulator on a Netlist, with jumpers fitted"""
    def __init__(self, nl, joins=(), corner="max", hz=None):
        self.corner = corner; self.nl = nl; self.mixed = {}
        self.t = 0.0; self.q = []; self.seq = 0; self.pending = {}; self.floating = {}
        alias = {}
        def root(x):
            while x in alias: x = alias[x]
            return x
        for a, b in joins:                                           # a fitted jumper: two pins' nets are one
            na, nb = root(nl.pins.get(a, "%s.%s" % a)), root(nl.pins.get(b, "%s.%s" % b))
            if na == nb: continue
            if nb in ("VCC", "GND"): na, nb = nb, na
            alias[nb] = na
        self.faults = []
        self.netof = {pin: root(net) for pin, net in nl.pins.items()}
        self.shorted = self.netof.get(("X1", "A2")) == self.netof.get(("X1", "A1"))
        if self.shorted: self.faults.append("VCC and GND are one net")
        vcc, gnd = self.netof.get(("X1", "A2")), self.netof.get(("X1", "A1"))    # what the bus feeds
        ren = {vcc: "VCC", gnd: "GND"}
        self.netof = {p: ren.get(n, n if n not in ("VCC", "GND") else n + "?") for p, n in self.netof.items()}
        self.onnet = {}
        for pin, net in self.netof.items(): self.onnet.setdefault(net, []).append(pin)
        names = set(self.onnet) | {"VCC", "GND"}
        self.val = {n: None for n in names}; self.val["VCC"] = 1; self.val["GND"] = 0
        self.last = {n: -1e9 for n in names}; self.drv = {n: {} for n in names}
        self.pull = {}; self.rise = {}; self.oc = set()
        k = 0 if corner in ("min", "rise", "min, buffer slow") or corner.startswith("mix") and int(corner[4:]) % 2 else 1
        mm = {}
        for n, x in nl.length.items(): mm[root(n)] = mm.get(root(n), 0.0) + x
        def rises(net, value):
            m = re.match(r"([\d.]+)(k?)", value)
            if not m: return FLOATS
            ohms = float(m.group(1)) * (1000.0 if m.group(2) else 1.0)
            c = PIN_C[k] * len(self.onnet.get(net, ())) + CM_C[k] * mm.get(net, 0.0) / 10.0
            if any(r == "X1" for r, p in self.onnet.get(net, ())): c += BUS_C[k]
            return RC_T[k] * ohms * c * 1e9
        for ref, value in nl.parts.items():
            pads = nl.pads[ref]; nets = [self.netof.get((ref, p)) for p in pads]
            if ref.startswith("RN"):
                com = self.netof.get((ref, "1"))
                if com in ("VCC", "GND"):
                    for p in pads:
                        n = self.netof.get((ref, p))
                        if p != "1" and n: self.pull[n] = 1 if com == "VCC" else 0; self.rise[n] = rises(n, value)
            elif re.match(r"R\d", ref) and len(nets) == 2:
                for a, b in (nets, nets[::-1]):
                    if a in ("VCC", "GND") and b and b not in ("VCC", "GND"):
                        self.pull.setdefault(b, 1 if a == "VCC" else 0); self.rise.setdefault(b, rises(b, value))
        for n, v in self.pull.items(): self.val[n] = v
        self.fights = {}; self.fstart = {}; self.holds = []; self.margin = {}; self.notes = {}
        self.lastedge = {}; self.runts = {}; self.edgenets = {}; self.byname = {}; self.parts = {}; self.model_of = {}
        for ref, value in nl.parts.items():
            kind = kind_of(ref, value)
            if kind in MODELS:
                fam = "LS" if value.startswith("74LS") else "-"
                m = MODELS[kind](self, ref, fam, kind); self.parts[ref] = m
                if kind == "06": self.oc |= {(ref, str(g[-1])) for g in E.Gate.TABLE["04"][1]}
                if kind == "DS12885": self.oc.add((ref, "19"))
                for pin in EDGE_PINS.get(kind, ()):
                    net = self.netof.get((ref, str(pin)))
                    if net and net not in ("VCC", "GND"): self.edgenets.setdefault(net, []).append("%s.%d" % (ref, pin))
                for pin in (nl.pads[ref] if m.SENSE is None else m.SENSE):
                    net = self.netof.get((ref, str(pin)))
                    if net and m not in self.byname.setdefault(net, []): self.byname[net].append(m)
        self.begun = False

    def v(self, ref, pin):
        net = self.netof.get((ref, str(pin)))
        x = self.val.get(net)
        return x

    def undriven(self, ref, pin):
        """nothing on this pin's net can ever drive it (no output, no pull, no bench, no supply)"""
        net = self.netof.get((ref, str(pin)))
        if net is None: return True
        return net not in ("VCC", "GND") and net not in self.pull and not any(x is not None for x in self.drv[net].values())

    def corner_of(self, part):
        """a part's end of its ranges. "max, buffer fast" and the other way round: the 74LS245 against the rest; "mix N": each
        part at a corner of its own, drawn from the number"""
        c = self.corner
        if "buffer" in c: return ("min" if "fast" in c else "max") if part.k == "245" else c[:3]
        if c.startswith("mix"):
            if part.ref not in self.mixed: self.mixed[part.ref] = random.Random("%s %s" % (c, part.ref)).choice(("min", "max", "rise", "fall"))
            return self.mixed[part.ref]
        return c

    def timer(self, part, delay):
        net = "~" + part.ref
        if net not in self.val: self.val[net] = None; self.drv[net] = {}; self.last[net] = -1e9; self.byname[net] = [part]
        self.seq += 1
        ev = [self.t + delay, self.seq, True]
        heapq.heappush(self.q, (self.t + delay, self.seq, net, ("T", self.seq), ev))

    def resolve(self, net):
        if net[0] == "~": return (self.val[net] or 0) + 1            # a timer: every event is a change
        d = self.drv[net]
        on = sorted(k[0] for k, x in d.items() if x is not None and (k[0], k[1]) not in self.oc and k[0] != "TBOC")
        if len(on) > 1:
            if net not in self.fstart: self.fstart[net] = (self.t, tuple(on))
        elif net in self.fstart:
            t0, who = self.fstart.pop(net)
            if self.t - t0 > self.fights.get((net, who), (0, 0))[0]: self.fights[(net, who)] = (self.t - t0, t0)
        vals = [x for x in d.values() if x is not None]
        if "X" in vals: return None
        if net in ("VCC", "GND"):
            if vals and any(x != self.val[net] for x in vals): self.faults.append("%.0f ns: %s driven by %s" % (self.t, net, on))
            return self.val[net]
        if not vals:
            if net in self.pull and self.val[net] != self.pull[net] and not self.floating.get(net):
                self.floating[net] = True; self.post(net, ("PULL", net), None, self.rise.get(net, FLOATS))
            return self.val[net] if self.val[net] is not None else self.pull.get(net)
        if self.floating.get(net):                                   # driven again before the pull-up had moved it
            self.floating[net] = False
            for ev in self.pending.get(("PULL", net), ()): ev[2] = False
        return vals[0] if len(set(vals)) == 1 else None

    def worst(self, key, value, where=""):
        """a measurement kept at its largest (an overlap, a delay)"""
        if key not in self.notes or value > self.notes[key][0]: self.notes[key] = (value, where)

    def need(self, what, got, want, where):
        """a data sheet's minimum"""
        self.note(what, got - want, where)
        if got < want - 1e-9: self.faults.append("%.0f ns: %s: %s %.1f ns, %.1f wanted" % (self.t, where, what, got, want))

    def steady(self, ref, pins):
        """how long the nets on these pins have not moved"""
        return min(self.t - self.last.get(self.netof.get((ref, str(p))), -1e9) for p in pins)

    def finish(self):
        out = list(self.faults)
        live = {(n, w): (self.t - t0, t0) for n, (t0, w) in self.fstart.items()}
        for (net, who), (dur, t0) in sorted(list(self.fights.items()) + list(live.items())):
            idnet = net in self.idnets()
            key = "overlap on the card's data lines, read ends" if idnet else "overlap elsewhere"
            self.worst(key, dur, "%s %s at %.0f" % (net, "/".join(who), t0))
            if dur > (HANDOVER_ID if idnet else OVERLAP):
                out.append("two outputs on %s (%s) for %.1f ns from %.0f ns" % (net, ", ".join(who), dur, t0))
        for net, (w, t) in sorted(self.runts.items()):
            out.append("a pulse of %.1f ns on %s (%s) at %.0f ns" % (w, net, ", ".join(self.edgenets[net]), t))
        return out

    def idnets(self):
        """the nets behind the buffer: the ones the UART's data pins are on"""
        u = [r for r, m in self.parts.items() if m.k == "16C550"]
        return {self.netof.get((r, str(p))) for r in u for p in range(1, 9)}


def kind_of(ref, value):
    if value.startswith("74LS"): return value[4:]
    if re.match(r"S\d", ref): return "SW"
    if ref.startswith("OSC"): return "OSC"
    for k in ("16C550", "DS12885", "MAX232", "TIL311", "LCD"):
        if value.startswith(k): return k
    return None


# ---- the parts --------------------------------------------------------------------------------------------------------
class Part(E.Part):
    def cn(self): return self.s.corner_of(self)
    def tpd(self, value, table=None):
        t = (table or E.TPD)[self.key(table or E.TPD)]; cn = self.cn()
        if value == 1: return t[0 if cn in ("min", "rise") else 1]
        if value == 0: return t[2 if cn in ("min", "fall") else 3]
        return min(t[0], t[2]) if cn == "min" else max(t[1], t[3])
    def onoff(self, on): return (E.ENABLE if on else E.DISABLE)[self.key(E.ENABLE)][0 if self.cn() == "min" else 1]
    SENSE = None                                                     # the pins whose changes matter (all of them if None)
    def level(self, pin):
        """an LS input: an open or undriven one floats high"""
        x = self.v(pin)
        return 1 if x is None and self.s.undriven(self.ref, pin) else x
    def put(self, pin, value, delay):
        """post only what is new on the pin"""
        if not hasattr(self, "posted"): self.posted = {}
        if self.posted.get(pin, "none") == value: return
        self.posted[pin] = value
        self.s.drive(self.ref, pin, value, delay)


class Gate(Part):
    def eval(self):
        f, gates = (E.Gate.TABLE["04"] if self.k == "06" else E.Gate.TABLE[self.k])
        for g in gates:
            x = f(*[self.level(p) for p in g[:-1]])
            if self.k == "06": self.put(g[-1], "X" if x is None else 0 if x == 0 else None, self.tpd(0 if x == 0 else 1))
            else: self.put(g[-1], "X" if x is None else x, self.tpd(x))


class Dec138(Part):
    def eval(self):
        en = AND(self.level(6), NOT(self.level(4)), NOT(self.level(5)))
        adr = [self.level(p) for p in (1, 2, 3)]
        n = None if None in adr else sum(b << i for i, b in enumerate(adr))
        for i, p in enumerate((15, 14, 13, 12, 11, 10, 9, 7)):
            x = 1 if en == 0 else "X" if en is None or n is None else int(n != i)
            self.put(p, x, self.tpd(x if x != "X" else None))


class Reg273(Part):
    PAIRS = E.Reg273.PAIRS; SENSE = (11, 1)
    def init(self): self.q = [1] * 8; self.up = False; self.hist = []                # it comes up as it likes: all ones is the awkward way
    def eval(self):
        edge = self.rose(11); table = None
        if self.s.begun and None in (self.level(1), self.level(11)):        # (not read as inactive: 2026-11-25)
            self.s.faults.append("%.0f ns: %s's clear or clock is unknown" % (self.s.t, self.ref))
        if self.level(1) == 0: new = [0] * 8; table = E.PRECLR
        elif edge:
            for d, q in self.PAIRS: self.su(d, "D")
            new = [self.level(d) for d, q in self.PAIRS]
            self.clocked = getattr(self, "clocked", 0) + 1; self.hist.append(new)
        else: new = self.q
        if new != self.q or not self.up:
            self.up = True; self.q = new
            for (d, q), x in zip(self.PAIRS, self.q): self.put(q, "X" if x is None else x, self.tpd(x, table))
    def byte(self): return None if None in self.q else sum(x << i for i, x in enumerate(self.q))


class Buffer(Part):
    """a '244 or '245 output bit: its enable and disable times, its delay, only what changes posted"""
    def bit(self, pin, on, value):
        st = self.st.setdefault(pin, [False, 0.0])
        t = self.s.t
        if on and not st[0]: st[0] = True; st[1] = t + self.onoff(True)
        elif not on and st[0]: st[0] = False; self.put(pin, None, self.onoff(False)); return
        if on: self.put(pin, "X" if value is None else value, max(self.tpd(value), st[1] - t))


class Buf245(Buffer):
    def init(self): self.st = {}
    def eval(self):
        g, d = self.level(19), self.level(1)
        if (g is None or d is None) and self.s.begun and g != 1: self.s.faults.append("%.0f ns: %s's enable or direction is unknown" % (self.s.t, self.ref))
        for i in range(8):
            a, b = 2 + i, 18 - i
            self.bit(b, g == 0 and d == 1, self.level(a)); self.bit(a, g == 0 and d == 0, self.level(b))


class Buf244(Buffer):
    HALF = ((1, ((2, 18), (4, 16), (6, 14), (8, 12))), (19, ((11, 9), (13, 7), (15, 5), (17, 3))))
    def init(self): self.st = {}
    def eval(self):
        for oe, pairs in self.HALF:
            for a, y in pairs: self.bit(y, self.level(oe) == 0, self.level(a))


class Toggle(Part):
    """a toggle: its pole (2) on the throw of pin 1 when up, of pin 3 when down, as the built V1.1's are wired"""
    def init(self): self.pos = 0
    def set(self, pos): self.pos = pos; self.eval()
    def eval(self):
        x = self.v(1 if self.pos else 3)
        self.put(2, x if x is not None else None, 0.0)


class Osc(Part):
    """a can: 1 nothing or its enable, 4 GND, 5 the output, 8 VCC"""
    SENSE = ()
    def eval(self): pass
    def hz(self):
        m = re.match(r"([\d.]+)MHz", self.s.nl.parts[self.ref])
        n = lambda p: self.s.netof.get((self.ref, p))
        return float(m.group(1)) * 1e6 if m and n("8") == "VCC" and n("4") == "GND" and n("1") != "GND" else None


class Max232(Part):
    """T1 11 -> 14, T2 10 -> 7, R1 13 -> 12, R2 8 -> 9: each inverts. The RS-232 side as a level: 1 = positive = space.
    A receiver's 5k pull-down makes an open input a mark (its output 1); a transmitter's pull-up makes an open input 1"""
    def eval(self):
        fast = self.cn() == "min"
        for a, y in ((11, 14), (10, 7)):
            x = self.level(a); self.put(y, "X" if x is None else 1 - x, 500.0 if fast else 3500.0)
        for a, y in ((13, 12), (8, 9)):
            x = self.v(a)
            if x is None and self.s.undriven(self.ref, a): x = 0
            self.put(y, "X" if x is None else 1 - x, 200.0 if fast else 1000.0)


class Til311(Part):
    """A B C D = pins 3 2 13 12, latch strobe 5 (low: follows), blanking 8 (high: dark)"""
    SENSE = ()
    def eval(self): pass
    def digit(self):
        if self.v(8) != 0 or self.v(1) != 1 or self.v(5) != 0: return None
        b = [self.v(p) for p in (3, 2, 13, 12)]
        return None if None in b else sum(x << i for i, x in enumerate(b))


class Lcd(Part):
    """the module's bus: RS 4, R/W 5, E 6, DB0-7 = 7-14; a byte is taken as E falls"""
    SENSE = (6, 4, 5)
    def init(self): self.e = None; self.got = []; self.tr = self.tf = self.rise0 = -1e9
    def eval(self):
        e = self.v(6); was = self.e; self.e = e; s = self.s; w = "the LCD (%s)" % self.ref
        if not s.begun or e is None: return
        if was == 1 and e == 1: s.faults.append("%.0f ns: %s: RS or R/W moves while E is high" % (s.t, w))
        if was == 0 and e == 1:
            s.need("LCD RS before E", s.steady(self.ref, (4, 5)), L["as"], w)
            s.need("LCD E cycle", s.t - self.rise0, L["cyc"], w); self.rise0 = s.t; self.tr = s.t
        if was == 1 and e == 0:
            s.need("LCD E width", s.t - self.tr, L["e"], w)
            s.need("LCD data set-up", s.steady(self.ref, range(7, 15)), L["ds"], w)
            for p in list(range(7, 15)) + [4]:
                n = s.netof.get((self.ref, str(p)))
                if n: s.holds.append((n, s.t, L["h"], w + " pin %d" % p))
            d = [self.v(p) for p in range(7, 15)]
            if self.v(5) == 0: self.got.append((self.v(4), None if None in d else sum(x << i for i, x in enumerate(d))))
            else: s.faults.append("%.0f ns: %s's R/W is not low" % (s.t, w))


class Uart(Part):
    """the 16550. DR and the holding register as in the 16450 mode the ROM uses (no FIFO); no modem lines, no loop-back"""
    D = tuple(range(1, 9)); SENSE = (12, 13, 14, 18, 19, 21, 22, 25, 35, 10)
    def init(self):
        self.reset(); self.rd = self.wr = False; self.writes = []; self.reads = []; self.mr = None; self.sel = False
        self.t_rd = self.t_wr = self.t_end = -1e9; self.sin = None; self.tx = None; self.rx = None; self.sent = []; self.rdreg = None
        self.dll = self.dlm = self.scr = 0; self.thr = None; self.on = False; self.t_cs = -1e9
    def reset(self):
        self.ier = self.lcr = self.mcr = self.fcr = 0; self.rbr = 0; self.dr = 0; self.oe = 0; self.thri = False; self.thr = None; self.tx = None; self.rx = None
    def bit_ns(self):
        """a bit's time, if the oscillator's output is on XIN and the baud rate goes round to RCLK"""
        s = self.s; xin = s.netof.get((self.ref, "16")); osc = [p for r, p in s.parts.items() if p.k == "OSC" and s.netof.get((r, "5")) == xin and xin]
        hz = osc[0].hz() if len(osc) == 1 else None
        div = self.dlm << 8 | self.dll
        return 16e9 * div / hz if hz and div else None
    def rclk(self): return self.s.netof.get((self.ref, "15")) is not None and self.s.netof.get((self.ref, "15")) == self.s.netof.get((self.ref, "9"))
    def selected(self):
        if self.v(25) != 0: return None                              # -ADS: the address and the selects latched, never open
        return AND(self.v(12), self.v(13), NOT(self.v(14)))
    def reg(self): b = [self.v(p) for p in (28, 27, 26)]; return None if None in b else sum(x << i for i, x in enumerate(b))
    def lsr(self): return (0x20 if self.thr is None else 0) | (0x40 if self.thr is None and self.tx is None else 0) | self.dr | self.oe << 1
    def cause(self):
        if self.ier & 4 and self.oe: return 6
        if self.ier & 1 and self.dr: return 4
        if self.ier & 2 and self.thri: return 2
        return 1
    def irq(self): self.put(30, int(self.cause() != 1), 100.0)
    def value(self, r):
        dlab = self.lcr & 0x80
        if r == 0: return self.dll if dlab else self.rbr
        if r == 1: return self.dlm if dlab else self.ier
        return {2: self.cause(), 3: self.lcr, 4: self.mcr, 5: self.lsr(), 6: 0, 7: self.scr}[r]
    def eval(self):
        s = self.s; w = "the UART (%s)" % self.ref; now = s.t; k = 0 if self.cn() == "min" else 1
        mr = self.v(35)
        if mr == 1:
            if self.mr != 1: self.t_mr = now
            self.reset()
        elif self.mr == 1 and s.begun: s.need("16550 MR width", now - self.t_mr, U["mr"], w)
        self.mr = mr
        if mr is None and s.begun: s.faults.append("%.0f ns: %s's MR is unknown" % (now, w))
        sel = self.selected(); rs, ws = OR(self.v(22), NOT(self.v(21))), OR(self.v(19), NOT(self.v(18)))
        if sel == 1 and not self.sel: self.t_cs = now
        self.sel = sel == 1
        rd, wr = sel == 1 and rs == 1, sel == 1 and ws == 1
        if rd and not self.rd:
            s.need("16550 select before RD", now - self.t_cs, U["csr"], w); s.need("16550 address before RD", s.steady(self.ref, (26, 27, 28)), U["ar"], w)
            s.need("16550 between accesses", now - self.t_end, U["rc"], w); self.t_rd = now
        if wr and not self.wr:
            s.need("16550 select before WR", now - self.t_cs, U["csw"], w); s.need("16550 address before WR", s.steady(self.ref, (26, 27, 28)), U["aw"], w)
            s.need("16550 between accesses", now - self.t_end, U["wc"], w); self.t_wr = now
        if wr and not self.wr and rd: s.faults.append("%.0f ns: %s read and written at once" % (now, w))
        r = self.reg()
        if rd:
            if r is None: s.faults.append("%.0f ns: %s read at an unknown register" % (now, w))
            elif not self.rd:
                v = self.value(r); self.rdreg = r
                for i, p in enumerate(self.D): self.put(p, "X", 5.0)
                for i, p in enumerate(self.D): self.posted[p] = v >> i & 1; s.drive(self.ref, p, v >> i & 1, U["rvd"][k])
        elif self.rd:
            s.need("16550 RD width", now - self.t_rd, U["rd"], w); self.t_end = now
            # tRCS asks the select for 20 ns after RD ends. An INP drops the port number with -IO-RD, so the select goes as
            # the strobe does, as on the built V1.1 (the same gates): measured, not judged (the byte was taken long before)
            self.t_rs = now if rs == 0 else None; self.t_sel = now if sel != 1 else None
            for p in self.D: self.put(p, None, U["hz"][k])
            r0 = self.rdreg; self.reads.append(r0)
            if r0 == 0 and not self.lcr & 0x80: self.dr = 0
            if r0 == 2 and self.cause() == 2: self.thri = False
            if r0 == 5: self.oe = 0
        if self.wr and not wr:
            s.need("16550 WR width", now - self.t_wr, U["wr"], w); self.t_end = now
            s.need("16550 data before WR's end", s.steady(self.ref, self.D), U["ds"], w)
            d = [self.v(p) for p in self.D]
            for p in self.D: s.holds.append((s.netof.get((self.ref, str(p))), now, U["dh"] - 0.1, w + " D%d" % (p - 1)))
            for p in (12, 13, 26, 27, 28): s.holds.append((s.netof.get((self.ref, str(p))), now, U["wcs"], w + " pin %d" % p))
            if None in d or r is None: s.faults.append("%.0f ns: %s written with unknown data or register" % (now, w))
            else: self.write(r, sum(x << i for i, x in enumerate(d)))
        if rs == 0 and getattr(self, "t_sel", None) is not None and getattr(self, "t_rs", None) is None:
            s.worst("16550 tRCS: the select gone before RD's end by", now - self.t_sel, w); self.t_sel = None
        if sel == 0 and getattr(self, "t_rs", None) is not None:
            s.worst("16550 tRCS: the select gone before RD's end by", self.t_rs - now, w); self.t_rs = None
        self.rd, self.wr = rd, wr
        self.serial()
        self.irq()
    def write(self, r, v):
        self.writes.append((r, v)); dlab = self.lcr & 0x80
        if r == 0 and dlab: self.dll = v
        elif r == 0: self.thr = v; self.thri = False; self.s.timer(self, 1.0)
        elif r == 1 and dlab: self.dlm = v
        elif r == 1:
            if v & 2 and not self.ier & 2 and self.thr is None: self.thri = True
            self.ier = v & 15
        elif r == 2: self.fcr = v
        elif r == 3: self.lcr = v
        elif r == 4: self.mcr = v & 31
        elif r == 7: self.scr = v
    def serial(self):
        s = self.s; now = s.t; bit = self.bit_ns()
        # transmit: the start bit, the data bits (LCR says how many; no parity is modelled), a stop bit
        if self.tx and now >= self.tx - 0.01: self.tx = None
        if self.tx is None and self.thr is not None and bit:
            n = 5 + (self.lcr & 3); v, self.thr = self.thr, None
            self.sent.append(v); self.thri = True
            for i, b in enumerate([0] + [v >> j & 1 for j in range(n)] + [1]): s.drive(self.ref, 11, b, 10.0 + i * bit)
            self.tx = now + (n + 2) * bit; s.timer(self, self.tx - now)
        if not hasattr(self, "line"): self.line = True; s.drive(self.ref, 11, 1, 10.0)
        # receive: sampled at mid-bit after a falling edge
        x = self.v(10); was = self.sin; self.sin = x
        if was == 1 and x == 0 and self.rx is None and bit and self.rclk() and self.mr == 0:
            self.rx = [now + (i + 0.5) * bit for i in range(7 + (self.lcr & 3))]; self.bits = []
            for tt in self.rx: s.timer(self, tt - now)
        while self.rx and now >= self.rx[0] - 0.01:
            self.rx.pop(0); self.bits.append(self.v(10))
            if not self.rx:
                b = self.bits; self.rx = None
                if b[0] == 0 and b[-1] == 1 and None not in b:
                    if self.dr: self.oe = 1
                    self.rbr = sum(z << i for i, z in enumerate(b[1:-1])); self.dr = 1
                break


class Rtc(Part):
    """the DS12885. MOT low: AS falling takes the register number, DS low reads, R/-W low writes (taken as it rises)"""
    AD = tuple(range(4, 12)); SENSE = (13, 14, 15, 17, 18, 1)
    def init(self):
        self.a, self.b, self.c = 0x26, 0x06, 0; self.ram = {}; self.alarm = {1: 0, 3: 0, 5: 0}; self.adr = None
        self.log = []; self.us0 = 0; self.scale = 1.0; self.tset = 0.0; self.hold = None; self.seen = 0
        self.as_ = self.rd = self.wr = None; self.t_asr = self.t_asf = self.t_end = self.t_rd = self.t_wr = self.t_cyc = -1e9; self.mute = False
        self.clock(26, 11, 20, 12, 34, 0)
    # ---- the time: microseconds since 2000-01-01, running while DV = 010 and SET = 0
    def clock(self, y, mo, d, h, mi, sec, dow=None):
        import datetime
        self.us0 = int((datetime.datetime(2000 + y, mo, d, h, mi, sec) - datetime.datetime(2000, 1, 1)).total_seconds()) * 1000000
        self.tset = self.s.t; self.seen = self.us0
        self.dow = 0 if dow is None else (dow - 1 - ((self.us0 // 86400000000 + 6) % 7)) % 7
    def runs(self): return self.a >> 4 & 7 == 2 and not self.b & 0x80
    def us(self): return self.us0 + (self.s.t - self.tset) / 1000.0 * self.scale if self.runs() else self.us0
    def enc(self, v): return v if self.b & 4 else v // 10 << 4 | v % 10
    def dec(self, v): return v if self.b & 4 else (v >> 4) * 10 + (v & 15)
    def fields(self, us):
        import datetime
        t = datetime.datetime(2000, 1, 1) + datetime.timedelta(seconds=int(us // 1000000))
        h = self.enc(t.hour) if self.b & 2 else self.enc(t.hour % 12 or 12) | (0x80 if t.hour >= 12 else 0)
        dow = (int(us // 86400000000) + 6 + self.dow) % 7 + 1
        return {0: self.enc(t.second), 2: self.enc(t.minute), 4: h, 6: dow, 7: self.enc(t.day), 8: self.enc(t.month), 9: self.enc(t.year % 100)}
    def flags(self):
        if not self.runs(): return
        u = self.us()
        if u // 1000000 > self.seen // 1000000: self.c |= 0x10
        rs = self.a & 15
        if rs:
            p = 1e6 / (32768 >> (rs - 1)) if rs > 2 else (1e6 / 256 if rs == 1 else 1e6 / 128)
            if u // p > self.seen // p: self.c |= 0x40
        for n in range(int(self.seen // 1000000) + 1, int(u // 1000000) + 1):
            f = self.fields(n * 1000000)
            if all(self.alarm[k] >= 0xC0 or self.alarm[k] == f[k - 1] for k in (1, 3, 5)): self.c |= 0x20
        self.seen = u
    def irq(self):
        """-IRQ, open drain; and a timer for the next flag that is enabled"""
        self.flags()
        low = bool(self.c & self.b & 0x70)
        self.put(19, 0 if low else None, 100.0)
        if self.runs() and self.b & 0x70 and not low:
            rs = self.a & 15
            p = (1e6 / (32768 >> (rs - 1)) if rs > 2 else 1e6 / 256) if self.b & 0x40 and rs else 1e6
            u = self.us(); self.s.timer(self, ((u // p + 1) * p - u) * 1000.0 / self.scale + 1.0)
    def value(self, r):
        if r in self.alarm: return self.alarm[r]
        if r < 10: return (self.shadow if self.hold else self.fields(self.us()))[r]
        if r == 10:
            f = self.us() % 1000000
            return self.a | (0x80 if self.runs() and (f >= 1000000 - 244 or f < 1984) else 0)
        if r == 11: return self.b
        if r == 12:
            self.flags(); return self.c | (0x80 if self.c & self.b & 0x70 else 0)
        if r == 13: return 0x80
        return self.ram.get(r, 0xFF)
    hold = None
    def write(self, r, v):
        self.log.append(("W", r, v))
        if r in self.alarm: self.alarm[r] = v
        elif r < 10 or r in (10, 11):
            self.flags()
            f = dict(self.shadow) if self.hold else self.fields(self.us())
            frac = 0 if self.hold else self.us() % 1000000
            if r == 10: self.a = v & 0x7F
            elif r == 11: self.b = v
            else: f[r] = v
            self.shadow = f
            self.hold = not self.runs()
            if not self.hold: self.load(f); self.us0 += int(frac); self.seen = self.us0
        elif r >= 14: self.ram[r] = v
    def load(self, f):
        d = self.dec; h = d(f[4] & 0x7F) if not self.b & 2 else d(f[4])
        if not self.b & 2: h = h % 12 + (12 if f[4] & 0x80 else 0)
        self.clock(d(f[9]), max(1, d(f[8])), max(1, d(f[7])), h, d(f[2]), d(f[0]), f[6])
    def power_off(self):
        """VCC away, the cell holding: -RCLR low clears the RAM to ones"""
        if self.s.netof.get((self.ref, "21")) == "GND": self.ram.clear()
    def eval(self):
        s = self.s; now = s.t; w = "the clock (%s)" % self.ref; k = 0 if self.cn() == "min" else 1
        if self.v(1) != 0 and self.s.netof.get((self.ref, "1")) is not None:
            if s.begun and not self.mute: self.mute = True; s.faults.append("%s: MOT is not low" % w)
            return
        if self.v(18) == 0: self.b &= 0x8F; self.c = 0               # -RESET: the interrupt enables and flags cleared
        sel = self.v(13) == 0
        a, rd, wr = self.v(14), self.v(17), self.v(15)
        if s.begun and (None in (a, rd, wr)): s.faults.append("%.0f ns: %s: a strobe is unknown" % (now, w)); return
        if a == 1 and self.as_ == 0:
            s.need("DS12885 DS/WR high before AS", now - self.t_end, R["asd"], w); self.t_asr = now
            if rd == 0 or wr == 0: s.faults.append("%.0f ns: %s: AS while DS or WR is low" % (now, w))
        if a == 0 and self.as_ == 1:
            s.need("DS12885 AS width", now - self.t_asr, R["pwash"], w); s.need("DS12885 address before AS falls", s.steady(self.ref, self.AD), R["asl"], w)
            for p in self.AD: s.holds.append((s.netof.get((self.ref, str(p))), now, R["ahl"], w + " AD%d" % (p - 4)))
            d = [self.v(p) for p in self.AD]
            if sel:
                self.adr = None if None in d else sum(x << i for i, x in enumerate(d)) & 0x7F
                self.log.append(("A", self.adr))
            self.t_asf = now
        for name, old, new in (("RD", self.rd, rd), ("WR", self.wr, wr)):
            if old == 1 and new == 0 and sel:
                s.need("DS12885 AS before %s" % name, now - self.t_asf, R["ased"], w)
                s.need("DS12885 between %ss (PWEL)" % name, now - self.t_end, R["pwel"], w)
                s.need("DS12885 cycle", now - self.t_cyc, R["cyc"], w); self.t_cyc = now
                if a == 1: s.faults.append("%.0f ns: %s: %s while AS is high" % (now, w, name))
                if rd == 0 and wr == 0: s.faults.append("%.0f ns: %s read and written at once" % (now, w))
                if name == "RD": self.t_rd = now
                else: self.t_wr = now
        if rd == 0 and self.rd == 1 and sel:
            v = self.value(self.adr) if self.adr is not None else None; self.log.append(("R", self.adr, v))
            for i, p in enumerate(self.AD):
                self.put(p, "X", 10.0)
                self.posted[p] = "data"; s.drive(self.ref, p, "X" if v is None else v >> i & 1, R["ddr"][k])
            self.reading = (self.adr,)
        if rd == 1 and self.rd == 0 and getattr(self, "reading", None) is not None:
            s.need("DS12885 RD width (PWEH)", now - self.t_rd, R["pweh"], w); self.t_end = now
            for p in self.AD: self.put(p, None, R["dhr"][k])
            if self.reading == (12,): self.c = 0
            self.reading = None
        if wr == 1 and self.wr == 0 and sel:
            s.need("DS12885 WR width (PWEH)", now - self.t_wr, R["pweh"], w); s.need("DS12885 data before WR rises", s.steady(self.ref, self.AD), R["dsw"], w)
            self.t_end = now
            for p in self.AD: s.holds.append((s.netof.get((self.ref, str(p))), now, R["dhw"] + 0.1, w + " AD%d" % (p - 4)))
            d = [self.v(p) for p in self.AD]
            if None in d or self.adr is None: s.faults.append("%.0f ns: %s written with unknown data or register" % (now, w))
            else: self.write(self.adr, sum(x << i for i, x in enumerate(d)))
        self.as_, self.rd, self.wr = a, rd, wr
        self.irq()


MODELS = {k: Gate for k in ("00", "06", "08", "10", "32")}
MODELS.update({"138": Dec138, "273": Reg273, "245": Buf245, "244": Buf244, "SW": Toggle, "OSC": Osc, "MAX232": Max232, "TIL311": Til311,
               "LCD": Lcd, "16C550": Uart, "DS12885": Rtc})
EDGE_PINS = {"273": (11, 1), "DS12885": (14, 15, 17), "16C550": (18, 19, 21, 22, 35), "LCD": (6,)}


# ---- the bus ------------------------------------------------------------------------------------------------------------
PINOF = {}                                                           # signal -> the connector's pads
for _pad, _sig in bus_pins.pinout().items(): PINOF.setdefault(_sig, []).append(_pad)
# after a step's edge: ctl = the strobes, addr = the port number, on / off = another card's byte comes onto and leaves DATA
# (the memory's byte follows -MEM-RD, a strobe itself: by 25 ns at the soonest, its card's gates and buffer, and 120 at the latest)
BUSES = {"slow": {"ctl": 28.0, "addr": 28.0, "on": 148.0, "off": 60.0}, "fast": {"ctl": 8.0, "addr": 8.0, "on": 33.0, "off": 12.0},
         "port early": {"ctl": 28.0, "addr": 8.0, "on": 53.0, "off": 60.0}, "port late": {"ctl": 8.0, "addr": 28.0, "on": 128.0, "off": 12.0}}
TAKE = 90.0                                                          # a byte read must be on DATA this long before the step
                                                                     # ends: the ALU's way in (a 74LS245, the function multiplexer,
                                                                     # the invert gates) and the accumulator's set-up
_sig, RECS = W.signal_table(), W.microcode()
_S = {n: (b, bt) for n, b, bt in _sig}


def on(w, n): return W.active(w, _S[n][0], _S[n][1], n)
def port_of(w): return sum(on(w, "IOADDR%d" % i) << i for i in range(4))


def steps(op):
    """an opcode's record: [(port, -IO-RD, -IO-WR, who drives DATA0-7, is it the last step)]"""
    out = []
    for i in range(64):
        w = RECS[op][i * 8:i * 8 + 8]
        who = ("MEM" if on(w, "-MEM-RD") else "ALU" if on(w, "-ALU-FUNC") and on(w, "-AC-RD") else
               "REG" if on(w, "-REG-FUNC-RD") else "TMP" if on(w, "-TMP-REG-RD0") or on(w, "-TMP-REG-RD1") else
               "SEQ" if on(w, "-BRANCH-RD") or on(w, "-INT-JMP") else None)
        last = on(w, "UCODE-COUNT-RESET")
        out.append((port_of(w), on(w, "-IO-RD"), on(w, "-IO-WR"), who, last))
        if last: break
    return out


# the jumpers as the README's table has them ("In the machine" is the default)
JUMPERS = {"JP3": {"low": (("3", "5"), ("4", "6")), "high": (("1", "3"), ("2", "4")), "open": ()},
           "JP4": dict([(n, ((str(15 - 2 * n), str(16 - 2 * n)),)) for n in range(8)] + [("open", ())]),
           "JP5": dict([(n, ((str(15 - 2 * n), str(16 - 2 * n)),)) for n in range(8)] + [("open", ())]),
           "JP10": {"always": (("1", "2"),), "bus-en": (("2", "3"),), "open": ()},
           "JP1": {"pin2": (("1", "3"), ("2", "4")), "pin3": (("3", "5"), ("4", "6")), "open": ()}}
for _j in ("JP6", "JP7", "JP8", "JP9"): JUMPERS[_j] = {"on": (("1", "2"),), "open": ()}
MACHINE = {"JP3": "low", "JP4": 0, "JP5": 1, "JP10": "always", "JP1": "pin2", "JP6": "on", "JP7": "open", "JP8": "open", "JP9": "open"}


class Bus:
    """the card in the machine: jumpers fitted, -RESET given, the bus driven step by step"""
    def __init__(self, nl, corner="max", bus="slow", step=2000.0, reset=True, **jumpers):
        fit = dict(MACHINE, **jumpers); joins = []
        for ref, pos in fit.items(): joins += [((ref, a), (ref, b)) for a, b in JUMPERS[ref][pos]]
        self.s = Sim(nl, joins, corner); self.b = BUSES[bus]; self.step_ns = step; self.fit = fit
        s = self.s
        self.net = {sig: s.netof.get(("X1", pads[0])) for sig, pads in PINOF.items()}
        self.data = [self.net["DATA%d" % i] for i in range(8)]
        self.state = {}; self.byte = None; self.reply = None; self.errors = []; self.windows = []; self.edge = 0.0
        self.force("IN", None)
        for sig in ("-IO-RD", "-IO-WR", "-MEM-RD", "-MEM-WR", "-INTA", "-RUN", "-HL-SWAP", "-TMP-REG-RD0"): self.force(sig, 1)
        for sig in ("-VMA", "-BUS-EN", "OUT", "IO-ADDR0", "IO-ADDR1", "IO-ADDR2", "IO-ADDR3"): self.force(sig, 0)
        self.force("-RESET", 0 if reset else 1)
        for m in s.parts.values(): m.eval()                          # power: what the parts do before they settle is not judged
        s.run(4000.0)
        s.begun = True; s.faults = [f for f in s.faults if f.startswith("VCC")]; s.fights = {}; s.runts = {}; s.margin = {}; s.notes = {}; s.holds = []
        for m in s.parts.values():
            if m.k == "LCD": m.got = []; m.tr = m.rise0 = -1e9
            if m.k == "DS12885": m.log = []; m.t_end = m.t_cyc = m.t_asf = m.t_asr = -1e9; m.adr = None
            if m.k == "16C550": m.writes = []; m.reads = []
        if reset:
            s.run(24000.0); self.force("-RESET", 1); s.run(26000.0)
        self.edge = s.t
        self.watch = DriveWatch(self)
        for n in self.data:
            if n: s.byname.setdefault(n, []).append(self.watch)

    def force(self, sig, value, delay=0.0):
        net = self.net.get(sig)
        if net and net not in ("VCC", "GND") and self.state.get(sig, "none") != value: self.state[sig] = value; self.s.force(net, value, delay)

    def oc(self, sig, low):
        """another card's open-collector output"""
        net = self.net.get(sig)
        if net: self.s.post(net, ("TBOC", sig), 0 if low else None, 0.0)

    def put(self, byte, delay):
        """DATA0-7 from another card (None: nothing)"""
        for i in range(8): self.force("DATA%d" % i, None if byte is None else byte >> i & 1, delay)

    def step(self, port, rd, wr, byte, clocks=2):
        """one microcode step: what the pipeline and the other cards do after its leading edge. Returns the byte on DATA0-7
        as the CPU takes it at the step's end: an int, or None where a line has no known level that somebody drives"""
        s, b = self.s, self.b
        for i in range(4): self.force("IO-ADDR%d" % i, port >> i & 1, b["addr"])
        self.force("-IO-RD", 0 if rd else 1, b["ctl"]); self.force("-IO-WR", 0 if wr else 1, b["ctl"])
        self.put(byte, b["off"] if byte is None else b["on"])
        end = self.edge + self.step_ns * clocks / 2
        s.run(end - TAKE)
        got = self.driven()
        s.run(end - 0.01); self.edge = end; s.t = end
        return got

    def driven(self):
        """the byte that somebody drives onto DATA0-7 now, or None"""
        s = self.s; v = 0
        for i, n in enumerate(self.data):
            if n is None or s.val[n] is None or not any(x is not None for x in s.drv[n].values()): return None
            v |= s.val[n] << i
        return v

    def card_drives(self):
        """the card drives some of DATA0-7 now"""
        return any(x is not None and k[0] not in ("TB", "TBOC") for n in self.data if n for k, x in self.s.drv[n].items())

    def run_op(self, op, value=0, fetch=0x5A, operand=None, next_op=0x00):
        """one instruction's record. value: what the ALU holds (OUTA) or the operand byte (OUTI). Returns what an INP's
        accumulator takes: the byte at the end of the step before -AC-LD"""
        taken = []; seen = 0
        rec = steps(op)
        for i, (port, rd, wr, who, last) in enumerate(rec):
            byte = {"MEM": (op if i < 2 else value if operand is None else operand), "ALU": value, "REG": fetch, "TMP": fetch ^ 0xFF, "SEQ": 0xC3, None: None}[who]
            self.now = (op, i, port, rd, wr)
            got = self.step(port, rd, wr, byte, 1 if last else 2)
            if rd: taken.append(got)
        return taken[0] if taken else None

    def idle(self, n=1):
        for _ in range(n): self.step(0, 0, 0, 0x5A); self.step(0, 0, 0, None)
    def wait(self, ns):
        self.step(0, 0, 0, 0x5A)                                     # the next fetch begins: a strobe of the step before ends
        n = max(1, int(ns / self.step_ns)); end = self.edge + n * self.step_ns
        self.put(None, self.b["off"]); self.s.run(end - 0.01); self.edge = end; self.s.t = end

    def outa(self, port, v): self.run_op(0x60 | port, v)
    def outi(self, port, v): self.run_op(0x70 | port, v)
    def inp(self, port): return self.run_op(0x90 | port)
    def settle(self): self.idle(2)

    # ---- the card's devices
    def part(self, kind): return [m for m in self.s.parts.values() if m.k == kind]
    def ref(self, r): return self.s.parts.get(r)
    @property
    def uart(self): return self.part("16C550")[0]
    @property
    def rtc(self): return self.part("DS12885")[0]
    @property
    def lcd(self): return self.part("LCD")[0]

    def lit(self, ref):
        """an LED: its anode (2) through one resistor to a level, its cathode (1) at 0"""
        s = self.s; a = s.netof.get((ref, "2")); c = s.netof.get((ref, "1"))
        if a is None or s.val.get(c) != 0: return None
        for r in s.nl.parts:
            if not re.match(r"R\d", r): continue
            n = [s.netof.get((r, p)) for p in s.nl.pads[r]]
            if len(n) == 2 and a in n:
                o = n[1] if n[0] == a else n[0]
                return s.val.get(o)
        return None
    def leds(self):
        b = [self.lit("LED%d" % i) for i in range(8)]
        return None if None in b else sum(x << i for i, x in enumerate(b))
    def til(self):
        hi, lo = (self.ref(r).digit() if self.ref(r) else None for r in ("DS1", "DS2"))
        return None if None in (hi, lo) else hi << 4 | lo
    def switches(self, v):
        for i in range(8): self.ref("S%d" % i).set(v >> i & 1)
        self.s.run(self.s.t)
    def mark(self):
        """everything the card's devices have taken so far, for what an access changed"""
        s = self.s; lat = {r: (getattr(m, "clocked", 0)) for r, m in s.parts.items() if m.k == "273"}
        return (tuple(sorted(lat.items())), len(self.uart.writes), len(self.uart.reads), len(self.rtc.log), len(self.lcd.got))


class DriveWatch:
    """watches DATA0-7: when the card drives them, is a read of one of its ports on the bus? (a step's grace after it ends)"""
    k = "watch"; LATE = 70.0                                          # the strobe's way through the buffer's disable
    def __init__(self, bus): self.bus = bus; self.told = 0; self.end = -1e9; self.ok = False
    def eval(self):
        b = self.bus; s = b.s
        rd = s.val.get(b.net["-IO-RD"])
        if rd == 0: self.end = s.t
        if b.card_drives() and rd != 0 and s.last.get(b.net["-IO-RD"], -1e9) < s.t - self.LATE and self.told < 3:
            self.told += 1; b.errors.append("%.0f ns: the card drives DATA with -IO-RD high" % s.t)


# ---- the terminal ---------------------------------------------------------------------------------------------------------
class Line:
    """a serial line's receiver at 8N1 on one pin of a connector: idle = the level of a mark (1 on TTL, 0 on RS-232)"""
    k = "line"
    def __init__(self, bus, pin, idle, bit=1e9 / 38400):
        self.bus = bus; self.s = bus.s; self.net = self.s.netof.get(pin); self.idle = idle; self.bit = bit; self.got = []; self.rx = None; self.x = None; self.ref = "line%s%s" % pin
        self.bad = 0
        if self.net: self.s.byname.setdefault(self.net, []).append(self); self.x = self.level()
    def level(self):
        v = self.s.val.get(self.net)
        return None if v is None else v ^ (1 - self.idle)
    def eval(self):
        s = self.s; x = self.level(); was = self.x; self.x = x
        if was == 1 and x == 0 and self.rx is None:
            self.rx = [s.t + (i + 0.5) * self.bit for i in range(10)]; self.bits = []
            for t in self.rx: s.timer(self, t - s.t)
        while self.rx and s.t >= self.rx[0] - 0.01:
            self.rx.pop(0); self.bits.append(x)
            if not self.rx:
                self.rx = None; b = self.bits
                if b[0] == 0 and b[9] == 1 and None not in b: self.got.append(sum(z << i for i, z in enumerate(b[1:9])))
                else: self.bad += 1
                break


def send(bus, pin, idle, byte, bit=1e9 / 38400, off=False):
    """a byte, 8N1, onto a connector's pin from the other end of the cable"""
    net = bus.s.netof.get(pin)
    if net is None: return
    for i, b in enumerate([0] + [byte >> j & 1 for j in range(8)] + [1]):
        bus.s.post(net, ("CABLE", "%s%s" % pin), b if idle else 1 - b, 10.0 + i * bit)
def cable(bus, pin, idle):
    """a cable's idle line on a connector's pin"""
    net = bus.s.netof.get(pin)
    if net: bus.s.post(net, ("CABLE", "%s%s" % pin), idle, 0.0)
