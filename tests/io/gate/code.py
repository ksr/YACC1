#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/io/gate/code.py - YACC1 code with the I/O card V1.2's circuit as its I/O card (2026-11-23; docs/cards/io.md).

  code.py [-v] [name ...]

The microcode emulator (y1ucemu -J) runs the ROM and a program; every step of every I/O instruction it plays is driven
onto the bus connector of the circuit (iocard.py: the board file's netlist, the parts with their delays, the 16550, the
DS12885), and what the circuit puts on DATA0-7 is what the accumulator takes. The loop is closed: nothing on the card
is modelled by the emulator. The console is a terminal at the DB9, 38400 baud: what the machine prints are the bits
decoded at J1 pin 2, what is typed are bits sent into pin 3. The other cards' steps (a fetch, a memory access) are not
sent one by one: the card's behaviour in them is run.py's test "rest".

Each session is then run on both emulators with their own model of the card (Y1IO_CARD=v1.2), and the console must be the
same (the instruction-level one has no switches and no UART registers, so "panel" is not run on it); the LEDs and the TIL311s must have taken the same bytes (-L), the LCD what the program wrote.

  monitor  the ROM's start-up, the memory dump, a program loaded by : lines and run, with the switches at 00
  panel    panel.asm: the switches, the LEDs, the TIL311s, the UART's registers, the empty ports, the LCD, at two settings
  rtc      tests/io/rtc/rtc.asm: the clock chip found, read, set over the end of 2099, waited for, its RAM and flags. Its
           crystal is ten times as fast, as Y1_CLOCK=100000 makes it in the emulators; the bus and the line are 1 MHz's

  damaged  the panel with two bits crossed at the LED latch, at the switch buffer, at the UART: the comparisons must fail

The corners differ from session to session (the parts', the bus's): run.py has them all on the directed tests.
"""
import os, re, sys, time, shutil, subprocess, tempfile
import iocard as C

VERBOSE = "-v" in sys.argv
ROOT = C.ROOT
ASM = os.path.join(ROOT, "software/assembler/asm"); DEF = os.path.join(ROOT, "software/assembler/yacc1.def")
INT = os.path.join(ROOT, "software/emulator/emulator"); UC = os.path.join(ROOT, "software/ucemu/y1ucemu")
fails = 0


quiet = False


def check(name, ok, why=""):
    global fails
    if quiet: fails += not ok; return
    print("%-66s %s%s" % (name, "PASS" if ok else "FAIL", "  " + why if why else ""), flush=True)
    fails += not ok


def assemble(src, d):
    name = os.path.splitext(os.path.basename(src))[0]
    shutil.copy(DEF, d); open(os.path.join(d, "rcasm.rc"), "w").write("-h\n"); shutil.copy(src, d)
    r = subprocess.run([ASM, name, "-d=yacc1"], cwd=d, capture_output=True)
    if not re.search(rb"^0 Errors", r.stdout, re.M): sys.exit("%s did not assemble:\n%s" % (src, r.stdout.decode("latin1")[-600:]))
    return os.path.join(d, name + ".img")


def environ(**kw):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("Y1IO_", "Y1RTC_")) and k != "Y1_CLOCK"}
    return dict(e, **kw)


class Machine:
    """y1ucemu with the circuit as its I/O card"""
    def __init__(self, nl, args, typed, switches=0, corner="max", bus="slow", scale=1.0, limit=1000000):
        self.bus = C.Bus(nl, corner, bus); b = self.bus
        b.switches(switches); b.rtc.scale = scale
        b.rtc.clock(26, 11, 20, 12, 34, 0)
        C.cable(b, ("J1", "3"), 0); self.tty = C.Line(b, ("J1", "2"), 0)
        self.keys = list(typed); self.t0 = b.edge; self.until = 0.0; self.reads = self.writes = 0
        a, aw = os.pipe(); br, bw = os.pipe()                        # the card's answers; the emulator's steps
        p = subprocess.Popen([UC, "-x", "-m", "-J", "%d,%d" % (a, bw), "-l", str(limit)] + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, pass_fds=(a, bw), env=environ())
        os.close(a); os.close(bw)
        try:
            with os.fdopen(br, "r") as f, os.fdopen(aw, "w", buffering=1) as out:
                for line in f: self.one(line.split(), out)
            self.out, self.err = (x.decode("latin1") for x in p.communicate(timeout=60))
        finally:
            if p.poll() is None: p.kill(); p.wait()
        b.wait(400000)                                               # the last byte off the line
        self.rc = p.returncode

    def one(self, f, out):
        b = self.bus; port, rd, wr, clocks, before = int(f[1]), int(f[2]), int(f[3]), int(f[5]), int(f[6])
        byte = None if f[4] == "--" else int(f[4], 16)
        start = self.t0 + before * 1000.0
        if start > b.edge + 1: b.step(0, 0, 0, None, (start - b.edge) / 1000.0)   # the instructions between: the bus as if idle
        got = b.step(port, rd, wr, byte, clocks)
        if rd and not self.rdport:                                   # the first step of an -IO-RD: the emulator waits for the byte
            self.reads += 1
            out.write("--\n" if not b.card_drives() else "%s\n" % ("%02X" % got if got is not None else self.unknown(port)))
        self.rdport = rd
        self.writes += wr
        u = b.uart
        if self.keys and b.s.t > self.until and not u.dr and u.rx is None and u.lcr == 3 and u.dll:      # the typist: a byte when the last was read
            C.send(b, ("J1", "3"), 0, self.keys.pop(0)); self.until = b.s.t + 11 * 1e9 / 38400
    rdport = 0
    def unknown(self, port): b = self.bus; b.errors.append("%.0f ns: IN P%d took a byte that was not steady" % (b.s.t, port)); return "00"

    def text(self): return bytes(self.tty.got).decode("latin1").replace("\r", "")
    def latch(self, ref): return dedupe([sum(x << i for i, x in enumerate(q)) if None not in q else None for q in self.bus.ref(ref).hist])


def dedupe(v): return [x for i, x in enumerate(v) if not i or v[i - 1] != x]


def model(emu, args, typed, switches, env, limit):
    """an emulator's own card: its console, and what its LEDs and TIL311s took (y1ucemu)"""
    uc = emu == UC
    cmd = [emu, "-x", "-m", "-l", str(limit)] + (["-L", "-s", str(switches)] if uc else []) + args
    r = subprocess.run(cmd, input=bytes(typed), capture_output=True, env=environ(Y1IO_CARD="v1.2", **env), timeout=600)
    err = r.stderr.decode("latin1")
    return r.stdout.decode("latin1").replace("\r", ""), [[int(x, 16) for x in re.findall(r"^%s=(..)" % k, err, re.M)] for k in ("LED", "TIL")]


def session(nl, name, typed, images=(), switches=0, env={}, corner="max", bus="slow", scale=1.0, lcd=None, mask=None, stop=None, useint=True, want=(), limit=1000000):
    t0 = time.time()
    lst = open(os.path.join(ROOT, "firmware/monitor/monitor.lst"), errors="replace").read()
    stop = re.search(r"^([0-9a-f]{4})h: CMD_EXIT\b", lst, re.M).group(1).upper()
    args = ["-E", stop] + [x for i in images for x in ("-f", i)]
    m = Machine(nl, args, typed, switches, corner, bus, scale, limit)
    b = m.bus; bad = b.s.finish() + b.errors
    text = m.text(); title = "%s (parts %s, bus %s)" % (name, corner, bus)
    if VERBOSE: print(text)
    check("%s: no fault in the circuit" % title, not bad and m.tty.bad == 0, "; ".join(bad[:3]) or "%d IN, %d OUT, %d characters (%.0f s)" % (m.reads, m.writes, len(m.tty.got), time.time() - t0))
    check("%s: the program ended" % name, m.rc == 0 and "HALT" in m.err and "step limit" not in m.err and not m.keys, m.err.strip().split("\n")[0][:120] if "step limit" in m.err or m.rc else "")
    check("%s: what it must print" % name, all(w in text for w in want), "" if all(w in text for w in want) else repr(text[-200:]))
    ref, (leds, til) = model(UC, args, typed, switches, env, 400000000)
    same = mask(text) == mask(ref) if mask else text == ref
    check("%s: the console is the microcode emulator's own" % name, same, "" if same else diff(text, ref))
    if useint:
        ref2, _ = model(INT, [x for x in args if x != "-E" and x != stop], typed, switches, env, 20000000)
        f = mask or (lambda x: x)
        # the instruction-level emulator does not echo what is typed and its 0 command is a HALT: what the program printed
        a, c = program(f(text)), program(f(ref2))
        check("%s: what the program printed is the instruction-level emulator's" % name, a == c and bool(a), "" if a == c else diff(a, c))
    # the latches clear at reset; the emulator's report starts with the first byte
    check("%s: the LEDs took the same bytes" % name, m.latch("IC4") == leds and bool(leds), "%d" % len(leds) if m.latch("IC4") == leds else diff(m.latch("IC4"), leds))
    check("%s: the TIL311s took the same bytes" % name, m.latch("IC9") == til, "%d" % len(til) if m.latch("IC9") == til else diff(m.latch("IC9"), til))
    check("%s: the LCD took what was written" % name, b.lcd.got == (lcd or []), "" if b.lcd.got == (lcd or []) else repr(b.lcd.got))
    check("%s: the LEDs and the displays show it" % name, b.leds() == (leds[-1] if leds else 0) and b.til() == (til[-1] if til else 0), "LEDs %s TIL311s %s" % (b.leds(), b.til()))


def program(text):
    """from the first line a test program prints to its last"""
    m = re.search(r"^(?:RTC |PROGRAM ).*?^DONE *$", text, re.M | re.S)
    return m.group(0) if m else ""


def diff(a, b):
    n = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return "at %d of %d and %d: %r, not %r" % (n, len(a), len(b), a[max(0, n - 20):n + 40], b[max(0, n - 20):n + 40])


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    missing = [p for p in (ASM, INT, UC) if not os.path.exists(p)]
    if missing:
        print("%-66s FAIL  not built: %s (make)" % ("the programs", ", ".join(os.path.relpath(p, ROOT) for p in missing))); sys.exit(1)
    nl = C.board(); d = tempfile.mkdtemp(); t0 = time.time()
    try:
        panel = assemble(os.path.join(HERE, "panel.asm"), d); rtc = assemble(os.path.join(ROOT, "tests/io/rtc/rtc.asm"), d)
        loaded = assemble(os.path.join(HERE, "hello.asm"), d)
        lcd = [(0, 0x3C), (0, 0x01), (0, 0x0F), (1, 0x41), (1, 0x42), (1, 0xA5)]
        todo = {
            "monitor": lambda: session(nl, "monitor", open(loaded, "rb").read() + b"G3000" + b"0", want=("LOADED", "PROGRAM ABC", "DONE"), corner="max", bus="slow"),
            "panel": lambda: [session(nl, "panel, switches %02X" % sw, b"G3000" + b"0", [panel], switches=sw, lcd=lcd, useint=False, corner=c, bus=bb,
                                      want=("SW %02X %02X %02X " % (sw, sw, sw), "UART 00 FF A5 5A 01 80 33 CC 03", "EMPTY FF FF FF", "DONE"))
                              for sw, c, bb in ((0xB4, "max", "port early"), (0x4B, "min", "port late"))],
            "rtc": lambda: session(nl, "rtc", b"G3000" + b"0", [rtc], env={"Y1RTC_TIME": "2026-11-20 12:34:00", "Y1_CLOCK": "100000"}, scale=10.0, corner="mix 5", bus="slow",
                                   want=("RTC A5 5A", "REGS 26 06 80", "FOUND 1A 0B 14 0C 22", "SET 58 59 00", "AFTER 00 01 01 00 00 01", "RAM 11 22 33", "FLAGS 10 00", "DONE"))}
        def damaged():
            global quiet, fails
            import faults as F
            for pair in ((), ("IC4.3", "IC4.4"), ("IC3.16", "IC3.14"), ("IC1.1", "IC1.2")):
                bad = nl.copy(); keep, fails, quiet = fails, 0, True
                if pair: F.swap(pair)(bad)
                session(bad, "damaged", b"G3000" + b"0", [panel], switches=0xB4, lcd=lcd, useint=False, want=("DONE",), limit=600000)
                n, fails, quiet = fails, keep, False
                if pair: check("damaged, %s and %s crossed: noticed" % pair, n > 0, "%d comparisons failed" % n)
                else: check("damaged, the same run with nothing crossed: nothing to notice", n == 0, "%d comparisons failed" % n if n else "")
        todo["damaged"] = damaged
        for name, f in todo.items():
            if not only or any(name.startswith(a) for a in only): f()
    finally: shutil.rmtree(d)
    print("io gate code: %d failed (%.0f s)" % (fails, time.time() - t0))
    sys.exit(1 if fails else 0)


HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    main()
