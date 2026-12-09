#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/io/gate/faults.py - the I/O card's gate-level tests, tested: run.py's directed tests must each time notice a fault
put into the netlist in memory (2026-11-23). The board's files are only read.

  faults.py [-v] [text]     -v: every fault, with what noticed it (else the ones that nothing did); text: only those with it

First the netlist as it is must pass. Then one fault at a time: two pins swapped, a pin moved to another net or cut, two
nets joined. The tests run in order, the parts and the bus slow, and stop at the first that fails. run.py's comparison of
the board with the schematic is left out (it would notice all of them), and so are the tests that look at the board without
running it (the pins nothing moves, the loads, the parts that are gone, the pictures beside JP1) except for the faults that
only they can see, marked static.
Last, the detectors: software that breaks the card's own rule (docs/cards/io.md 4.5: two device bits at once) is two outputs
on the data lines, and the simulator must say so.
"""
import multiprocessing, os, sys, time
import iocard as C
import run as R

VERBOSE = "-v" in sys.argv
INSPECT = ("wiring", "loads", "header", "silk")                     # the tests that look at the board without running it


def pin(p): r, n = p.rsplit(".", 1); return r, n


def swap(*pairs):
    def f(nl):
        for a, b in pairs:
            a, b = pin(a), pin(b); na, nb = nl.pins.get(a), nl.pins.get(b)
            for k, v in ((a, nb), (b, na)):
                if v is None: nl.pins.pop(k, None)
                else: nl.pins[k] = v
    return f


def move(*todo):
    """(pin, net or another pin: its net)"""
    def f(nl):
        was = dict(nl.pins)
        for p, to in todo: nl.pins[pin(p)] = was[pin(to)] if "." in to and pin(to) in was else to
    return f


def cut(*ps):
    def f(nl):
        for p in ps: nl.pins.pop(pin(p))
    return f


def join(a, b):
    def f(nl):
        na, nb = nl.pins[pin(a)], nl.pins[pin(b)]
        for k, v in list(nl.pins.items()):
            if v == nb: nl.pins[k] = na
    return f


def both(*fs):
    def f(nl):
        for g in fs: g(nl)
    return f


def header(*pads):
    """a part that is no longer on the board, back on it: (its reference, a pin, the pin whose net it is on)"""
    def f(nl):
        for ref, p, to in pads:
            nl.parts.setdefault(ref, "10k" if ref[0] == "R" else "back"); nl.pads.setdefault(ref, []).append(p); nl.pins[(ref, p)] = nl.pins[pin(to)]
    return f


def split(*ps):
    """these pins on a net of their own"""
    def f(nl):
        for p in ps: nl.pins[pin(p)] = "SPLIT"
    return f


def silk(words):
    """the silkscreen's texts changed"""
    def f(nl): nl.silk = [(k, words.get(x, x), d) for k, x, d in nl.silk]
    return f


def value(ref, v):
    def f(nl): nl.parts[ref] = v
    return f


CASES = [
    # ---- the data lines
    ("two data bits crossed at the bus side of the buffer", swap(("IC12.2", "IC12.3"))),
    ("two data bits crossed at the card's side of the buffer", swap(("IC12.18", "IC12.11"))),
    ("two data bits crossed at the bus connector", swap(("X1.A22", "X1.A23"))),
    ("two data bits crossed at the UART", swap(("IC1.1", "IC1.8"))),
    ("two data bits crossed at the clock chip", swap(("IC15.4", "IC15.5"))),
    ("two data bits crossed at the control latch", swap(("IC10.13", "IC10.14"))),
    ("two data bits crossed at the LED latch", swap(("IC4.3", "IC4.4"))),
    ("two data bits crossed at the TIL311 latch", swap(("IC9.7", "IC9.8"))),
    ("two data bits crossed at the switch buffer", swap(("IC3.18", "IC3.3"))),
    ("two data bits crossed at the LCD", swap(("DS3.7", "DS3.8"))),
    ("two data lines shorted", join("IC12.18", "IC12.17")),
    ("a data line shorted to GND", move(("IC12.15", "GND"))),
    ("a data line open at the control latch", cut("IC10.4")),
    ("a data line with no pull-up", cut("RN2.5")),
    # ---- the buffer
    ("the buffer's direction inverted (from IO-RD)", move(("IC12.1", "IC8.2"))),
    ("the buffer's direction from -IO-WR", move(("IC12.1", "IC8.3"))),
    ("the buffer's direction always to the card", move(("IC12.1", "VCC"))),
    ("the buffer's direction always to the bus", move(("IC12.1", "GND"))),
    ("the buffer always enabled", move(("IC12.19", "GND"))),
    ("the buffer never enabled", move(("IC12.19", "VCC"))),
    ("the buffer's enable from the panel's ports only", move(("IC12.19", "IC13.3"))),
    ("the buffer's enable without the data port", move(("IC13.2", "VCC"))),
    ("the buffer's enable without the control port", move(("IC13.1", "VCC"))),
    ("the buffer's enable without port 6", move(("IC13.4", "VCC"))),
    ("the buffer's enable without port 7", move(("IC13.5", "VCC"))),
    ("the buffer's enable from port 5, not 6", move(("IC13.4", "IC5.10"))),
    ("the two sides of the buffer crossed on a bit", swap(("IC12.5", "IC12.15"))),
    # ---- the ports
    ("IO-ADDR0 and 1 crossed at the connector", swap(("X1.C7", "X1.C8"))),
    ("IO-ADDR1 and 2 crossed at the decoder", swap(("IC5.2", "IC5.3"))),
    ("IO-ADDR2 cut", cut("IC5.3")),
    ("IO-ADDR3 not in the half's jumper (low)", move(("JP3.5", "GND"))),
    ("the half's jumper: pins 3 and 4 swapped", swap(("JP3.3", "JP3.4"))),
    ("the half's jumper: pins 1 and 2 swapped", swap(("JP3.1", "JP3.2"))),
    ("the decoder's G2B on GND whatever JP10 says", move(("IC5.5", "GND"))),
    ("JP10's pins 1 and 3 swapped", swap(("JP10.1", "JP10.3"))),
    ("two selects crossed on the control port's header", swap(("JP4.16", "JP4.14"))),
    ("two selects crossed on the data port's header", swap(("JP5.14", "JP5.12"))),
    ("the control and the data select crossed", swap(("IC8.11", "IC7.12"))),
    ("a select cut at the data port's header", cut("JP5.8")),
    ("-IO-RD and -IO-WR crossed at the connector", swap(("X1.B25", "X1.B26"))),
    ("the control latch's clock not gated by its port", move(("IC7.4", "VCC"))),
    ("the control latch's clock from the read strobe", move(("IC7.5", "IC8.2"))),
    ("IO-RD with no pull-up", cut("RN1.7")),
    ("IO-WR with no pull-up", cut("RN1.6")),
    ("IO-SELDATA with no pull-up", cut("RN1.3")),
    ("the pull-ups 100k", value("RN1", "100k x8")),
    # ---- the devices
    ("the LEDs' clock not gated by the data port", move(("IC6.2", "VCC"))),
    ("the LEDs' clock not gated by SWITCHLED", move(("IC6.13", "VCC"))),
    ("the switch buffer not gated by the data port", move(("IC6.4", "VCC"))),
    ("the switch buffer not gated by SWITCHLED", move(("IC6.5", "VCC"))),
    ("the switch buffer not gated by the read strobe", move(("IC6.3", "VCC"))),
    ("the TIL311 latch on SWITCHLED", move(("IC11.13", "IC6.13"))),
    ("the two TIL311s exchanged", swap(("DS1.2", "DS2.2"), ("DS1.3", "DS2.3"), ("DS1.12", "DS2.12"), ("DS1.13", "DS2.13"))),
    ("two bits of a TIL311 crossed", swap(("DS1.2", "DS1.3"))),
    ("a TIL311 blanked", move(("DS2.8", "VCC"))),
    ("the LCD's E not gated by LCDENABLE", move(("IC6.10", "VCC"))),
    ("the LCD's RS and E crossed", swap(("DS3.4", "DS3.6"))),
    ("the LCD's E inverted", move(("DS3.6", "IC7.1"))),
    ("the LCD's R/W on RS's line", move(("DS3.5", "DS3.4"))),
    ("LCDENABLE and LCDREGISTER crossed", swap(("IC10.5", "IC10.6"))),
    ("two LEDs' lines crossed", swap(("R4.2", "R5.2"))),
    ("an LED the wrong way round", swap(("LED5.1", "LED5.2"))),
    ("a switch's throws swapped", swap(("S3.1", "S3.3"))),
    ("two switches crossed", swap(("IC3.2", "IC3.4"))),
    ("the OUT LED on the line IN", move(("R1.2", "X1.C26"))),
    ("JP6 bridged: the IN switch always on the bus", join("JP6.1", "JP6.2")),
    ("IN and OUT crossed at the connector", swap(("X1.C26", "X1.C27"))),
    # ---- the UART and the serial line
    ("the UART's A0 and A1 crossed", swap(("IC1.28", "IC1.27"))),
    ("the UART's A2 and CS1 crossed", swap(("IC1.26", "IC1.13"))),
    ("the UART selected whatever the latch says", move(("IC1.13", "VCC"))),
    ("the UART selected at every port", move(("IC1.12", "VCC"))),
    ("the UART's strobes crossed", swap(("IC1.22", "IC1.19"))),
    ("the UART's -ADS high", move(("IC1.25", "VCC"))),
    ("the UART's -WR low", move(("IC1.18", "GND"))),
    ("the UART's MR from -RESET", move(("IC1.35", "IC8.5"))),
    ("the UART's MR cut to GND", move(("IC1.35", "GND"))),
    ("the oscillator not on XIN", cut("IC1.16")),
    ("the oscillator held off by its pin 1", move(("OSC1.1", "GND"))),
    ("another oscillator: 2.4576 MHz", value("OSC1", "2.4576MHz")),
    ("-BAUDOUT not on RCLK", cut("IC1.9")),
    ("JP1's pins 3 and 4 swapped", swap(("JP1.3", "JP1.4"))),
    ("JP1's pins 1 and 2 swapped", swap(("JP1.1", "JP1.2"))),
    ("JP1's pins 5 and 6 swapped", swap(("JP1.5", "JP1.6"))),
    ("JP1's pins 2 and 6 swapped", swap(("JP1.2", "JP1.6"))),
    ("JP1's pin 1 open", cut("JP1.1")),
    ("JP1's pin 2 open", cut("JP1.2")),
    ("JP1's pin 5 open", cut("JP1.5")),
    ("JP1's pin 6 open", cut("JP1.6")),
    ("JP1 bridged: both settings' TX on the DB9's pin 2", join("JP1.2", "JP1.4")),
    ("JP1 bridged: the DB9's two pins on one line", join("JP1.3", "JP1.4")),
    ("RX open at the UART", cut("IC1.10")),
    ("RX open at the MAX232, as with JP2 gone and not joined", cut("IC2.12")),
    ("RX on the MAX232's other channel", swap(("IC2.12", "IC2.9"))),
    ("static: RX on the MAX232's other channel, in and out", swap(("IC2.12", "IC2.9"), ("IC2.13", "IC2.8"))),
    ("RX and TX crossed at the UART", swap(("IC1.10", "IC1.11"))),
    ("RX and TX crossed at the MAX232's TTL side", swap(("IC2.11", "IC2.12"))),
    ("RX and TX crossed at the MAX232's RS-232 side", swap(("IC2.13", "IC2.14"))),
    ("RX and TX shorted", join("IC1.10", "IC1.11")),
    ("RX on VCC", move(("IC1.10", "VCC"))),
    ("RX from the read strobe's line", move(("IC1.10", "IC8.2"))),
    ("the DB9's pins 2 and 3 crossed", swap(("J1.2", "J1.3"))),
    ("TX on the MAX232's other channel", swap(("IC2.11", "IC2.10"))),
    ("RX straight from the RS-232 side", move(("IC1.10", "IC2.13"))),
    ("static: the header back: its TXD on the UART's RX", header(("J2", "4", "IC1.10"))),
    ("static: the header back: its RXD on the UART's TX", header(("J2", "5", "IC1.11"))),
    ("JP2 back in RX's way", both(header(("JP2", "1", "IC2.12"), ("JP2", "2", "IC1.10")), split("IC1.10", "JP2.2"))),
    ("static: R12 back: a resistor to VCC on RX", header(("R12", "1", "IC1.10"), ("R12", "2", "IC1.40"))),
    ("static: the pictures beside JP1 exchanged", silk({"PIN 2=TX": "PIN 2=RX", "PIN 2=RX": "PIN 2=TX", "PIN 3=TX": "PIN 3=RX", "PIN 3=RX": "PIN 3=TX"})),
    ("static: one word of a picture wrong", silk({"PIN 3=TX": "PIN 3=RX"})),
    ("static: the pictures missing", lambda nl: nl.silk.clear()),
    ("static: JP1 turned round on the board", lambda nl: nl.at.update({("JP1", str(p)): (0.0, float(-((p - 1) // 2))) for p in range(1, 7)})),
    # ---- the clock chip
    ("AS not gated by port 6", move(("IC14.1", "GND"))),
    ("AS gated by the read strobe", move(("IC14.2", "IC14.5"))),
    ("AS the wrong way up", move(("IC15.14", "IC14.3"))),
    ("the clock's RD not gated by port 7", move(("IC14.4", "GND"))),
    ("the clock's WR not gated by port 7", move(("IC14.9", "GND"))),
    ("the clock's RD always off", move(("IC14.4", "VCC"))),
    ("the clock's RD and WR crossed", swap(("IC15.17", "IC15.15"))),
    ("ports 6 and 7 crossed", swap(("IC14.1", "IC14.4"))),
    ("ports 6 and 7 crossed for the write alone", move(("IC14.9", "IC14.1"))),
    ("the clock's MOT high", move(("IC15.1", "VCC"))),
    ("the clock's -CS high", move(("IC15.13", "VCC"))),
    ("the clock's -RESET on the card's", move(("IC15.18", "GND"))),
    ("JP9 on VCC", move(("JP9.2", "VCC"))),
    # ---- -INT and -RESET
    ("-INT shorted to GND", move(("X1.C13", "GND"))),
    ("-INT with no pull-up", cut("RN1.2")),
    ("-INT on -INTA's pin", swap(("X1.C13", "X1.C14"))),
    ("JP7 bridged: the UART's -INT always on the bus", join("JP7.1", "JP7.2")),
    ("JP8 bridged: the clock's -IRQ always on the bus", join("JP8.1", "JP8.2")),
    ("JP7 and JP8 crossed", swap(("JP7.1", "JP8.1"))),
    ("the UART's INT not inverted", move(("JP7.1", "IC1.30"))),
    ("the INT jumper before the gate, as on V1.1, and open", both(join("JP7.2", "JP7.1"), cut("IC8.13"))),
    ("the INT gate's input on GND", move(("IC8.13", "GND"))),
    ("the latches' clear from RESET, not -B-RESET", move(("IC4.1", "IC8.6"), ("IC9.1", "IC8.6"), ("IC10.1", "IC8.6"))),
    ("the LED latch never cleared", move(("IC4.1", "VCC"))),
    ("the control latch never cleared", move(("IC10.1", "VCC"))),
    ("-RESET and -BUS-EN crossed at the connector", swap(("X1.C30", "X1.C28"))),
    ("-B-RESET with no pull-up", cut("RN1.4")),
    ("RESET with no pull-up", cut("RN1.5")),
    # ---- static: the pins nothing moves
    ("static: a chip's VCC open", cut("IC12.20")),
    ("static: a chip's GND on VCC", move(("IC13.7", "VCC"))),
    ("static: a charge-pump capacitor the wrong way round", swap(("C4.1", "C4.2"))),
    ("static: the crystal on the wrong pin", swap(("IC15.3", "IC15.4"))),
    ("static: the cell the wrong way round", swap(("BT1.1", "BT1.2"))),
    ("static: the port select with no pull-up", cut("RN1.9")),
    ("static: the pull-ups 220 ohms", value("RN1", "0.22k x8")),
    ("static: a spare gate's input open", cut("IC11.9")),
    ("static: an unused modem input open", cut("IC1.38")),
    ("static: the bus connector one pin along", swap(("X1.A19", "X1.A18"))),
]


def one(i):
    """a fault's number -> (its name, the test that noticed it and what it said, or None)"""
    name, brk = CASES[i]
    good = C.board(); nl = good.copy(); brk(nl)
    if all(getattr(nl, k) == getattr(good, k) for k in ("pins", "parts", "silk", "at")): return name, None, "the fault changed nothing"
    tests = list(INSPECT) if name.startswith("static") else [x for x, f in R.TESTS if x not in INSPECT]
    for tn, t in R.directed(nl, "max", "slow", names=tests, stop=True):
        if t.bad: return name, tn, t.bad[0]
    return name, None, "NOT NOTICED"


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    t0 = time.time()
    good = C.board()
    clean = [n for n, t in R.directed(good, "max", "slow") if t.bad]
    print("%-66s %s" % ("the netlist as it is", "PASS" if not clean else "FAIL  " + ", ".join(clean)))
    fails = bool(clean); n = 0; missed = []; by = {}
    todo = [i for i, (name, f) in enumerate(CASES) if not only or any(a in name for a in only)]
    with multiprocessing.Pool(min(4, os.cpu_count() or 1)) as pool:
        for name, tn, why in pool.imap(one, todo):
            n += 1
            if tn: by[tn] = by.get(tn, 0) + 1
            else: missed.append(name)
            if VERBOSE or not tn: print("    %-58s %s" % (name, "%s: %s" % (tn, why) if tn else why), flush=True)
    # the rule the hardware does not enforce: IC3 and the UART on the data lines together
    b = C.Bus(good); b.switches(0xFF); b.outa(0, R.SWITCHLED | R.UARTCS | 3 << 3); b.inp(1); b.idle()
    det = any("two outputs" in x for x in b.s.finish())
    print("%-66s %s" % ("two device bits at once are two outputs on the data lines", "PASS" if det else "FAIL"))
    ok = not missed and det
    print("%-66s %s  %d of %d noticed (%s)" % ("wiring faults put into the netlist", "PASS" if not missed else "FAIL", n - len(missed), n, ", ".join("%s %d" % x for x in sorted(by.items(), key=lambda x: -x[1]))))
    print("io gate faults: %d failed (%.0f s)" % (len(missed) + fails + (not det), time.time() - t0))
    sys.exit(0 if ok and not fails else 1)


if __name__ == "__main__":
    main()
