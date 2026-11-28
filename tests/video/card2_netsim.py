#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/video/card2_netsim.py - the second card's slot front end against the video card V4.1's netlist (2026-11-26):
hardware/cards/video-card2/README.md is the design it checks.

  card2_netsim.py [act|f] [LAG_SLOW LAG_FAST]   the front end's parts (default f) and its address delay, ns (14 9)
  card2_netsim.py --fpga [MHZ]                  the slot path in an FPGA with a clock of its own, for comparison

The front end is v41_netsim.py's model of a second card (a flip-flop on XD2's fall decides the slot, XADIS from it on XD2's
rise, the address on GA a buffer's enable later, XWR a gate after that, the byte on GD while XWE# is low) with one thing
added: a delay of LAG ns between XADIS and the address buffer's enable, the "12 ns after XADIS" rule of
docs/cards/video-v4.md section 14. Every pair of corners is judged, the mixed ones too (the card and the V4.1 at opposite
ends of their parts' figures), which v41_netsim.py leaves aside.

The parts: "act" is v41_netsim.py's model (74ACT at 50 pF, TI's -40..85 C figures); "f" is 74F74, 74F gates and FCT244-
class buffers (0..70 C sheet figures, to be confirmed on the sheets of the parts bought)."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import v41_netsim as W                                              # noqa: E402
V = W.V; GA, GD = W.GA, W.GD
BASE = W.Card2

PARTS = {"act": (BASE.SLOW, BASE.FAST),
         "f": ({"ff": 9.2, "gate": 6.0, "on": 6.2, "off": 5.6, "buf_on": 6.2, "buf_off": 5.6},
               {"ff": 3.0, "gate": 1.5, "on": 1.5, "off": 1.5, "buf_on": 1.5, "buf_off": 1.5})}


class Front(BASE):
    """v41_netsim's second card with a delay (d["lag"]) before its address goes on GA"""
    def put(self, net, v, t):
        if v is not None and net in GA and self.s.val.get("XD2") == 1: t += self.d.get("lag", 0.0)
        BASE.put(self, net, v, t)


class Fpga(BASE):
    """the slot path in an FPGA whose clock (period T) is not locked to the video card's: XD2 through a two-flip-flop
    synchroniser, each output on a clock edge; XWR with XADIS, the address N1 clocks later, GD driven through one gate
    while XWE# is low and not before Nd clocks, a read taken Nr clocks after the slot was seen to begin"""
    def __init__(self, s, d):
        super().__init__(s, d)
        self.q = []; self.n = 0; self.rnd = random.Random(7); self.rise = None; self.wr_ok = None; self.ckv = self.wev = None
        s.byname.setdefault("C2TICK", []).append(self)
        s.val.setdefault("C2TICK", 0); s.last.setdefault("C2TICK", -1e9); s.drv.setdefault("C2TICK", {})
    def at(self, t, f):
        self.q.append((t, f)); self.n += 1; self.s.post("C2TICK", ("TB", "C2TICK", self.n), self.n, t - self.s.t)
    def seen(self, t): return t + self.d["tin"] + (1.0 + self.rnd.random()) * self.d["T"]
    def out(self, net, v, t): self.put(net, v, t - self.s.t)
    def eval(self):
        s, d = self.s, self.d
        s.drv["C2TICK"] = {k: v for k, v in s.drv["C2TICK"].items() if v == s.val.get("C2TICK")}
        due = sorted([x for x in self.q if x[0] <= s.t + 1e-9], key=lambda x: x[0])
        self.q = [x for x in self.q if x[0] > s.t + 1e-9]
        for t, f in due: f()
        ck, we = s.val.get("XD2"), s.val.get("XWE#")
        if ck != self.ckv:
            was, self.ckv = self.ckv, ck
            if was == 1 and ck == 0: self.at(self.seen(s.t), self.fall)
            elif was == 0 and ck == 1: self.at(self.seen(s.t), self.rise_)
        if we != self.wev:
            was, self.wev = self.wev, we
            if was is not None and self.take and self.take[0] == "w":
                if we == 0 and ck == 1:
                    on = max(s.t, self.wr_ok if self.wr_ok is not None else 1e18) + d["gate"] + d["buf_on"]
                    for i, n in enumerate(GD): self.out(n, self.take[2] >> i & 1, on)
                elif we == 1:
                    for n in GD: self.put(n, None, d["gate"] + d["buf_off"])
    def rise_(self):
        s, d = self.s, self.d; te = self.rise = s.t
        if not self.take: return
        self.slots += 1; op = self.take; self.wr_ok = te + d["Nd"] * d["T"] + d["tco"]
        self.out("XADIS", 1, te + d["tco"]); self.out("XA16", op[1] >> 16 & 1, te + d["tco"])
        for i, n in enumerate(GA): self.out(n, op[1] >> i & 1, te + d["N1"] * d["T"] + d["tco"])
        if op[0] == "w": self.out("XWR", 1, te + d["tco"])
    def fall(self):
        s, d = self.s, self.d; tf = s.t
        if self.take:
            op = self.take
            if op[0] == "r":
                ts = self.rise + d["Nr"] * d["T"] - d["tin"]
                v = [s.val[n] for n in GD]; lc = max(s.last[n] for n in GD)
                s.note("card 2 (FPGA): GD steady before its take", ts - lc - 1.0, "%.1f ns" % s.t)
                self.reads.append((op[1], None if None in v or lc > ts else sum(b << i for i, b in enumerate(v))))
            for n in GA: self.out(n, None, tf + d["tco"])
            self.out("XWR", 0, tf + d["tco"]); self.out("XA16", 0, tf + d["tco"])
            self.out("XADIS", 0, tf + d["N2"] * d["T"] + d["tco"])
        busy = s.val.get("GWR") != 0 or s.val.get("GRDOE#") != 1
        self.take = self.work.pop(0) if self.work and not busy and s.val.get("GFXON") == 1 else None
        self.out("XTK#", 0 if self.take else 1, tf + d["tco"])


def pairs(cls, slow, fast, phases):
    W.Card2 = cls
    fails = 0
    for cn, d6, corner in (("slow", V.D6845_MAX, "max"), ("fast", V.D6845_MIN, "min")):
        for kn, kd in (("slow", slow), ("fast", fast)):
            out = W.engine(d6, 1, corner, kd, phases=phases, judge=True)
            print("  card 2 %s, V4.1 %s: %s" % (kn, cn, "PASS" if not out else "FAIL"))
            for x in out[:4]: print("      " + x)
            fails += bool(out)
    W.Card2 = BASE
    print("  the closest margins (ns to spare):")
    for k in sorted(V.SUMMARY, key=lambda k: V.SUMMARY[k][0])[:6]: print("      %-34s %7.1f   %s" % (k, V.SUMMARY[k][0], V.SUMMARY[k][1]))
    return fails


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    if "--fpga" in sys.argv:
        mhz = float(a[0]) if a else 200.0; T = 1000.0 / mhz
        n1 = max(2, int(-(-20.0 // T))); common = dict(T=T, N1=n1, N2=max(1, int(-(-10.0 // T))), Nr=int(130.0 / T), Nd=int(60.0 / T))
        slow = dict(BASE.SLOW, tin=6.0, tco=7.0, gate=4.5, buf_on=8.0, buf_off=8.0, **common)
        fast = dict(BASE.FAST, tin=1.0, tco=1.5, gate=1.0, buf_on=1.5, buf_off=1.5, **common)
        print("the slot path in an FPGA at %.0f MHz, its own clock: address %d clocks after XADIS" % (mhz, n1))
        fails = pairs(Fpga, slow, fast, 24)
    else:
        kind = a[0] if a and a[0] in PARTS else "f"; nums = [float(x) for x in a if x not in PARTS]
        lag_s, lag_f = (nums + [14.0, 9.0][len(nums):])[:2]
        slow, fast = (dict(x, lag=l) for x, l in zip(PARTS[kind], (lag_s, lag_f)))
        print("the front end, %s parts, the address %.1f ns (slow) / %.1f ns (fast) after XADIS's enable path" % (kind, lag_s, lag_f))
        fails = pairs(Front, slow, fast, 48)
    print("card2_netsim: %s" % ("PASS" if not fails else "%d FAILED" % fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
