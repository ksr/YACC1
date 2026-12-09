#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/video/v41_netsim.py - the video card V4.1's netlist run as a circuit (2026-11-24): all of the V4.0's runs
(tests/video/v40_netsim.py) on hardware/cards/video/kicad/v4.1/v41_netlist.py, and the second card's side of J5 / J6.

  v41_netsim.py [-v] [--limits] [--faults]      as v40_netsim.py

Added to the models: the 74ACT257 (TI SCHS248C, 5 V +- 0.5 V, 50 pF, -40..85 C: input to Y 2.8-9.7, select to Y 4-14,
enable and disable 4.1-14.6 ns). A second card, as a model that keeps to the headers: it decides on XD2's fall (74ACT74),
with GWR and GRDOE# as they stand, whether it takes the next CPU slot (XTK#); in it its address is on GA (74ACT257 behind
an inverter) after XADIS, off before XADIS ends; a write raises XWR a gate after the address's enable, so that the -WE
pulse (which needs only 45 of its 79 ns) begins with the address there, and puts its byte on GD while XWE# is low
(74ACT244); a read takes GD as the slot ends. Its parts' delays are its own: slow, fast, and against a fast and a slow V4.1.

Checked: a byte the second card writes lands in the RAM at its address and nowhere else, in both halves of the 128K; a
byte it reads is the RAM's; the CPU's writes and reads in between at every phase all come out; the picture is not
disturbed; the RAM's write pulse, address and data; no two outputs on a net; BANK; XPRES in the status. Without it the
card is the V4.0."""
import os, sys
os.environ["V4_NETLIST"] = "hardware/cards/video/kicad/v4.1/v41_netlist.py"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import v40_netsim as V                                              # noqa: E402
E, N = V.E, V.N
COUNT, DOT = V.COUNT, V.DOT
V.E_READ = 0                                                        # the 6845 is only written

E.TPD.update({("ACT", "257"): (2.8, 9.7, 2.8, 9.7)})
V.SELTPD.update({("ACT", "257"): (4.0, 14.0, 4.0, 14.0)})
E.ENABLE.update({("ACT", "257"): (4.1, 14.6)}); E.DISABLE.update({("ACT", "257"): (4.1, 14.6)})


class Mux257(V.Mux157):
    """a '257: the '157 with three-state outputs, pin 15 their enable"""
    def init(self): self.sel = "?"; self.y = ["?"] * 4; self.on = None
    def eval(self):
        sel, on = self.v(1), self.v(15) == 0
        moved = sel != self.sel; self.sel = sel
        sw = on != self.on; self.on = on
        for i, (a, b, y) in enumerate(self.SEC):
            val = None if not on else "X" if sel is None or (self.v(b) if sel == 1 else self.v(a)) is None else self.v(b) if sel == 1 else self.v(a)
            if val == self.y[i] and not sw: continue
            self.y[i] = val
            if sw: self.out(y, val, self.onoff(on))
            else: self.out(y, val, table=V.SELTPD if moved else None)


E.MODELS["257"] = Mux257

GA = ["GA%d" % i for i in range(16)]; GD = ["GD%d" % i for i in range(8)]


class Card2:
    """the second card at the headers. work: a list of ("w", address, byte) and ("r", address); done: what was read"""
    # its parts (74ACT at 50 pF): a flip-flop, a gate, a three-state buffer's or multiplexer's enable and disable
    SLOW = {"ff": 12.0, "gate": 10.5, "on": 14.6, "off": 14.6, "buf_on": 10.5, "buf_off": 10.5}
    FAST = {"ff": 2.0, "gate": 1.0, "on": 4.1, "off": 4.1, "buf_on": 1.0, "buf_off": 1.5}
    def __init__(self, s, d):
        self.s = s; self.d = d; self.work = []; self.reads = []; self.take = None; self.ck = None; self.we = None; self.slots = 0
        for n in ("XD2", "XWE#"): s.byname.setdefault(n, []).append(self)
        for n, v in (("XTK#", 1), ("XADIS", 0), ("XWR", 0), ("XA16", 0)): self.put(n, v, 0.0)
    k = "card2"
    def put(self, net, v, t): self.s.post(net, ("CARD2", net), v, t)
    def eval(self):
        s, d = self.s, self.d
        ck, we = s.val.get("XD2"), s.val.get("XWE#")
        if ck != self.ck:
            was, self.ck = self.ck, ck
            if was == 1 and ck == 0:                                # the slot is over: off the address, then the multiplexers back
                if self.take:
                    op = self.take
                    if op[0] == "r":
                        v = [s.val[n] for n in GD]
                        s.note("card 2: the byte read before its clock", s.t - max(s.last[n] for n in GD) - 2.5, "%.1f ns" % s.t)
                        self.reads.append((op[1], None if None in v else sum(b << i for i, b in enumerate(v))))
                    for n in GA: self.put(n, None, 2 * d["gate"] + d["off"])
                    self.put("XADIS", 0, 2 * d["gate"] + d["off"] + d["gate"])
                busy = s.val.get("GWR") != 0 or s.val.get("GRDOE#") != 1      # (the CPU is in the window: its slot)
                self.take = self.work.pop(0) if self.work and not busy and s.val.get("GFXON") == 1 else None
                t = d["ff"]
                self.put("XTK#", 0 if self.take else 1, t)
                self.put("XWR", 0, d["gate"]); self.put("XA16", 0, d["gate"])
            elif was == 0 and ck == 1 and self.take:                # the slot begins: the multiplexers off, then the address
                self.slots += 1
                self.put("XADIS", 1, d["gate"])
                self.put("XA16", self.take[1] >> 16 & 1, d["gate"])
                for i, n in enumerate(GA): self.put(n, self.take[1] >> i & 1, 2 * d["gate"] + d["on"])
                if self.take[0] == "w": self.put("XWR", 1, 3 * d["gate"])     # not before the address is there
        if we != self.we:
            was, self.we = self.we, we
            if self.take and self.take[0] == "w" and ck == 1:
                for i, n in enumerate(GD): self.put(n, self.take[2] >> i & 1 if we == 0 else None, d["gate"] + (d["buf_on"] if we == 0 else d["buf_off"]))
            elif we == 1:
                for n in GD: self.put(n, None, d["gate"] + d["buf_off"])


def engine(d6845, count0, corner, cd, cpu=True, step=1000.0, phases=24, judge=True):
    """the second card busy all the time (random addresses over the 128K), the CPU writing and reading the window in between"""
    import random
    rnd = random.Random(41)
    s = V.build(d6845, count0, corner); chk = []
    V.clock(s, 40)
    s.force("XPRES", 1)
    ram = s.parts["IC28"]
    ram.default = lambda a: (a * 7 + (a >> 8) * 13 + (a >> 11) * 29 + (a >> 15) * 101 + 0x51 + (a >> 16) * 0x77) & 255
    c2 = Card2(s, cd)
    V.out_port(s, 12, 0x40 | 0x10 | 5)
    crtc = s.parts["IC10"]; n0 = len(crtc.log); shown = [0x000, 0x155, 0x2AA, 0x3FF]
    want_mem, writes, want_reads, cpu_reads = {}, [], [], []
    for p in range(phases):
        for _ in range(8):
            a = rnd.randrange(1 << 17)
            if a < 1 << 15: a |= 1 << 15                            # (not the page shown)
            if rnd.random() < .5: v = rnd.randrange(256); c2.work.append(("w", a, v)); writes.append((a, v))
            else: c2.work.append(("r", a))
        if not crtc.script: crtc.script = [{"ma": shown[i % 4] ^ (i >> 2 & 0x3F), "ra": 5, "de": 1, "tag": 1} for i in range(64)]
        if cpu:
            off = 0x123 + 37 * p & 0x7FF; val = 0x5A ^ (p * 29 & 255)
            t0 = V.phase_time(s, p * COUNT / phases, s.t + 30.0)
            end = V.mem_write(s, 0xD800 | off, val, step, t0); V.clock_to(s, end + 10.0)
            writes.append((V.gaddr(1, 5, off), val))
            for a in (off, off ^ 0x400):
                got = []
                t1 = V.phase_time(s, p * COUNT / phases, s.t + 30.0)
                end = V.mem_read(s, 0xD800 | a, step, t1, got); V.clock_to(s, end + 10.0)
                cpu_reads.append((p, a, V.gaddr(1, 5, a), got[0][0], s.t))
        while c2.work or c2.take: V.clock(s, 16)
    V.clock(s, 48)
    seen = [(a, v) for i, (t, a, v) in enumerate(ram.wrote) if i == 0 or (a, v) != tuple(ram.wrote[i - 1][1:])]
    if sorted(set(seen)) != sorted(set(writes)): chk.append("the RAM was written %r..., not %r..." % (sorted(set(seen) - set(writes))[:3], sorted(set(writes) - set(seen))[:3]))
    # what each read should have been: the writes before it in the order they happened
    mem = dict()
    for t, a, v in ram.wrote: mem.setdefault(a, []).append((t, v))
    at = lambda a, t: ([v for tw, v in mem.get(a, []) if tw < t] or [ram.default(a)])[-1]
    for k in ("RAM address to write end", "RAM data set-up", "RAM write pulse"):
        if k in s.margin and s.margin[k][0] < 0: chk.append("%s: %.1f ns to spare, %s" % ((k,) + s.margin[k]))
    for a, v in c2.reads:
        ok = {ram.default(a)} | {x for _, x in mem.get(a, [])}
        if v not in ok: chk.append("card 2 read %r at %05X, not %r" % (v, a, sorted(ok)))
    bad = [(p, a, v, at(g, t)) for p, a, g, v, t in cpu_reads if v != at(g, t)]
    for p, a, v, e in bad[:3]: chk.append("phase %d: the CPU read %r at offset %03X, not %02X" % (p, v, a, e))
    if c2.slots < phases * 8: chk.append("card 2 had %d slots for %d operations" % (c2.slots, phases * 8))
    for t, c in crtc.log[n0:]:
        e = V.edge_of(s, t)
        if e + 44 >= s.nck: continue
        text, graf, mix = V.want(s, c)
        if V.stream(s, "GDOT", e + 27, 16) != graf or V.stream(s, "VG", e + 28, 16) != mix: chk.append("the picture while card 2 works: count MA %03X" % c["ma"]); break
    if not judge or corner in ("rise", "fall"): aside(s, corner, cd)  # (E.finish does not judge handovers in those two corners)
    if not judge: s.fights = {}                                     # one card's parts at their least delays, the other's at their
    return finish(s, chk)                                           # most (another supply and temperature): what it does, not handovers


ASIDE = {}                                                          # (card 2, V4.1's corner): the worst overlap not judged, or None


def aside(s, corner, cd):
    """a pair of cards whose handovers are not judged: the longest two outputs were on a net together, for the summary"""
    k = ("slow" if cd is Card2.SLOW else "fast", {"max": "slow", "min": "fast", "rise": "rises fast, falls slow", "fall": "rises slow, falls fast"}[corner])
    for (net, who), (dur, t0) in s.fights.items():
        if "TB" not in who and (ASIDE.get(k) is None or dur > ASIDE[k][0]): ASIDE[k] = (dur, net, who, t0)
    ASIDE.setdefault(k, None)


def finish(s, chk):
    s.fights = {k: v for k, v in s.fights.items() if "TB" not in k[1]}
    return E.finish(s, "", chk)


def bank(corner):
    """BANK, control 2 bit 4: the CPU's window in the RAM's upper half; the display stays in the lower; the status' bit 0"""
    s = V.build(V.D6845_MAX, 1, corner); chk = []
    V.clock(s, 40)
    for pres in (0, 1):
        s.force("XPRES", pres); b = V.in_port(s, 12)
        if b[0] != pres or b[4:] != [1, 1, 1, 0]: chk.append("XPRES %d: the status reads %r" % (pres, b))
    s.force("XPRES", None)
    ram = s.parts["IC28"]
    for ctl1, step in ((0x00, V.STEP_DIRECT), (0x40, V.STEP_SLOT)):
        for bk in (1, 0):
            V.out_port(s, 15, bk << 4); V.out_port(s, 12, ctl1 | 0x13)
            t = V.mem_write(s, 0xD800 | 0x155, 0x90 | bk, step, s.t + 50.0); V.clock_to(s, t + 10.0)
            a = bk << 16 | V.gaddr(1, 3, 0x155)
            if not ram.wrote or ram.wrote[-1][1:] != (a, 0x90 | bk): chk.append("BANK %d, control 1 %02X: wrote %r" % (bk, ctl1, ram.wrote[-1:]))
            got = []; t = V.mem_read(s, 0xD800 | 0x155, step, s.t + 50.0, got); V.clock_to(s, t + 10.0)
            if got[0][0] != 0x90 | bk: chk.append("BANK %d, control 1 %02X: read %r" % (bk, ctl1, got))
    V.out_port(s, 15, 0x10); V.out_port(s, 12, 0x40)
    V.show(s, V.line((0x155, 0x000), 5), chk, "the picture with BANK = 1")
    return finish(s, chk)


# the MC6845's write, ns, by bus grade (1, 1.5, 2 MHz): E high, RS / CS before E, data before E's end, all held after it.
# 1 MHz: Motorola's MC6845 sheet, page 3 (RS / CS 160; Hitachi's 140). 1.5 and 2 MHz: Hitachi's HD6845R / HD6845S, U70-A
# (1987), book page 141, the A and B grades. Read 2026-11-25. Motorola also asks E high for 25 us at most (Hitachi gives no
# most): not checked here, docs/cards/video-v4.md section 14
WR6845 = {"1 MHz": (450, 160, 195, 10), "1.5 MHz": (280, 140, 80, 10), "2 MHz (B)": (220, 70, 60, 10)}


def crtc_write(corner, step, grade):
    """OUT PA and OUT PB as the microcode does them (port and data two steps before -IO-WR, a step after it) with a step of
    `step` ns: the 6845's E against RS, CS and the data, as its grade asks; R/W low and E low in every IN of PA to PF"""
    s = V.build(V.D6845_MAX, 1, corner); chk = []
    V.clock(s, 8)
    pw, tas, tdsw, hold = WR6845[grade]
    tap = {n: V.Tap(s, n) for n in ["CRTCE", "CRTCCS#", "IO-ADDR0"] + ["DATA%d" % i for i in range(8)]}
    for port, value in ((10, 0x0E), (11, 0xA5), (10, 0x0F), (11, 0x5A)):
        t0 = s.t + 5.0
        for i in range(4): s.force("IO-ADDR%d" % i, port >> i & 1, 5.0 + V.BUS_SLOW["strobe"])
        for i in range(8): s.force("DATA%d" % i, value >> i & 1, 5.0 + V.BUS_SLOW["strobe"])
        s.force("-IO-WR", 0, 5.0 + 2 * step + V.BUS_FAST["strobe"]); s.force("-IO-WR", 1, 5.0 + 3 * step + V.BUS_FAST["strobe"])
        for i in range(4): s.force("IO-ADDR%d" % i, 0, 5.0 + 4 * step)
        for i in range(8): s.force("DATA%d" % i, None, 5.0 + 4 * step)
        V.clock_to(s, s.t + 5.0 + 5 * step)
        up = [t for t, v in tap["CRTCE"].t if v == 1 and t > t0]; dn = [t for t, v in tap["CRTCE"].t if v == 0 and t > t0]
        if len(up) != 1 or len(dn) != 1: chk.append("OUT port %X: E rose %d times" % (port, len(up))); continue
        last = lambda n, t: max([x for x, v in tap[n].t if x <= t], default=-1e9); nxt = lambda n, t: min([x for x, v in tap[n].t if x > t], default=1e9)
        for what, spare in (("E's width", dn[0] - up[0] - pw), ("RS, CS before E", up[0] - max(last("IO-ADDR0", up[0]), last("CRTCCS#", up[0])) - tas),
                            ("the data before E's end", dn[0] - max(last("DATA%d" % i, dn[0]) for i in range(8)) - tdsw),
                            ("RS, CS, data held", min([nxt("IO-ADDR0", dn[0]), nxt("CRTCCS#", dn[0])] + [nxt("DATA%d" % i, dn[0]) for i in range(8)]) - dn[0] - hold)):
            s.note("6845 write, %s: %s" % (grade, what), spare, "step %.0f ns" % step)
            if spare < 0: chk.append("OUT port %X, step %.0f ns, %s: %s short by %.1f ns" % (port, step, grade, what, -spare))
    e0 = len(tap["CRTCE"].t)
    for port in range(10, 16): V.in_port(s, port)
    if len(tap["CRTCE"].t) != e0: chk.append("the 6845's E moves in an IN")
    if s.netof[("IC10", "22")] != "GND": chk.append("the 6845's R/W is not low")
    return finish(s, chk)


def faults41():
    import copy, io, contextlib
    good = copy.deepcopy(N.NETS)
    def move(pin, to):
        ref, p = pin.split(".")
        for pins in N.NETS.values():
            if (ref, p) in pins: pins.remove((ref, p))
        N.NETS.setdefault(to, []).append((ref, p))
    eng = lambda: engine(V.D6845_MAX, 1, "max", Card2.SLOW, phases=8)
    cases = [("WRQ's D not gated by XTK#", lambda: move("IC34.2", "GWR"), eng),
             ("the CPU's write buffer on in card 2's writes", lambda: (move("IC29.1", "GWE#"), move("IC29.19", "GWE#")), eng),
             ("the -WE pulse without XWR", lambda: move("IC37.9", "WRQ"), eng),
             ("the RAM's -OE without XWR", lambda: move("IC36.4", "WRQ"), eng),
             ("a multiplexer not let go by XADIS", lambda: move("IC25.15", "GND"), eng),
             ("the RAM's -OE by a read in card 2's write slot", lambda: move("IC38.13", "GRDOE#"), eng),
             ("XA16 not wired", lambda: move("IC47.10", "GND"), eng),
             ("BANK not wired", lambda: move("IC48.9", "GND"), lambda: bank("max")),
             ("BANK in the display's slots too", lambda: move("IC48.10", "VCC"), lambda: bank("max")),
             ("the 6845's E and R/W as the V4.0's", lambda: (move("IC22.1", "-IO-RD"), move("IC10.22", "-IO-WR")), lambda: crtc_write("max", 1000.0, "1 MHz")),
             ("XPRES not in the status", lambda: move("IC7.2", "GND"), lambda: bank("max"))]
    missed = []; quiet = E.VERBOSE; E.VERBOSE = False
    try:
        for name, brk, run in cases:
            N.NETS.clear(); N.NETS.update(copy.deepcopy(good)); brk()
            with contextlib.redirect_stdout(io.StringIO()): out = run()
            if not out: missed.append(name)
    finally:
        N.NETS.clear(); N.NETS.update(good); E.VERBOSE = quiet
    return len(cases), missed


def main():
    fails = 0; runs = [("BANK and XPRES, parts slow", bank, ("max",)), ("BANK and XPRES, parts fast", bank, ("min",))]
    for cn, d, corner in (("slow", V.D6845_MAX, "max"), ("fast", V.D6845_MIN, "min"), ("rises fast, falls slow", V.D6845_MAX, "rise"), ("rises slow, falls fast", V.D6845_MIN, "fall")):
        for kn, kd in (("slow", Card2.SLOW), ("fast", Card2.FAST)):
            runs.append(("card 2 (%s) and the CPU at 2 MHz, V4.1 %s" % (kn, cn), lambda d, corner, kd, j: engine(d, 1, corner, kd, judge=j), (d, corner, kd, (kn == "slow") == (corner == "max"))))
    # every clock the card is specified for: 1 MHz with any grade, 3.5 and 6 MHz with the B grade (the parts list's)
    for corner, cn in (("max", "slow"), ("min", "fast"), ("rise", "rises fast"), ("fall", "falls fast")):
        for mhz, grade in ((1.0, "1 MHz"), (1.0, "2 MHz (B)"), (3.5, "2 MHz (B)"), (6.0, "2 MHz (B)")):
            runs.append(("the 6845 written at %.1f MHz, %s grade, parts %s" % (mhz, grade, cn), crtc_write, (corner, 2000.0 / mhz, grade)))
    runs.append(("card 2 and the CPU at 2 MHz, 96 phases, parts slow", lambda: engine(V.D6845_MAX, 1, "max", Card2.SLOW, phases=96), ()))
    runs.append(("card 2 and the CPU at 2 MHz, 96 phases, parts fast", lambda: engine(V.D6845_MAX, 1, "min", Card2.FAST, phases=96), ()))
    runs.append(("card 2 (slow) and the CPU at 1 MHz, V4.1 slow", lambda: engine(V.D6845_MAX, 1, "max", Card2.SLOW, step=2000.0, phases=12), ()))
    for name, f, args in runs:
        out = f(*args)
        print("%-66s %s" % (name, "PASS" if not out else "FAIL"))
        for x in out[:8]: print("    " + x)
        fails += bool(out)
    print("the closest margins of these runs (ns to spare):")
    for k in sorted(V.SUMMARY, key=lambda k: V.SUMMARY[k][0])[:14]: print("    %-28s %7.1f   %s" % (k, V.SUMMARY[k][0], V.SUMMARY[k][1]))
    print("handovers not judged in these pairs, and the longest overlap there (%.1f ns is allowed where they are judged):" % E.OVERLAP)
    for (kn, cn), w in sorted(ASIDE.items()):
        print("    card 2 %s, V4.1 %-24s %s" % (kn, cn, "none" if w is None else "%.1f ns (%.1f): %s (%s) at %.1f ns" % (w[0], E.OVERLAP - w[0], w[1], ", ".join(w[2]), w[3])))
    if "--faults" in sys.argv:
        keep = dict(V.SUMMARY); n, missed = faults41(); V.SUMMARY.clear(); V.SUMMARY.update(keep)
        print("wiring faults of the second card's side: %d of %d noticed%s" % (n - len(missed), n, "".join("\n    NOT NOTICED: " + m for m in missed)))
        fails += bool(missed)
    if "--own" in sys.argv: sys.exit(1 if fails else 0)
    print("the second card's side: %d failed; the V4.0's runs on the V4.1:" % fails)
    try: V.main()
    except SystemExit as x: sys.exit(1 if fails or x.code else 0)


if __name__ == "__main__":
    main()
