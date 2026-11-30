#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/video/kbd.py - the video card V1.4's PS/2 keyboard and the ROM's console input (2026-11-30).

  kbd.py [name ...] [-v]      run the cases (all by default); -v prints each run's console output and stderr

The V1.4 is the V1.3 card with the V4.0's PS/2 keyboard on the I/O ports PD (status: bit 0 FULL) and PE (the byte),
and bit 3 of its JP1 latch ($D801) tied low to say so (hardware/cards/video/kicad/v1.4/README.md). The ROM's kbst
reads PD only when a card was found at reset and its latch reads bits 2 and 3 = 0; const, uartin and uartinne take a
waiting key before the UART. The emulators model the card with Y1VID_CARD=v1.4 (software/videomodel.h): Y1VID_KEYS
queues keys, Y1VID_KBD=stdin makes the console input the keyboard (the UART then receives nothing) and, on the
instruction-level emulator, takes the ROM's machine path (BRDEV branches) instead of port 2. Every case runs on the
instruction-level emulator (int) and the microcode one (uc); on int the monitor's 0 command is the machine's stop loop,
so those runs end at an instruction limit.

  monitor   V1.4, everything typed on the keyboard: VC, VW (text on the screen), VS; the screen and the status show
            the keys arrived (the UART had none), the queue is empty at the end
  queue     V1.4, keys queued (Y1VID_KEYS) before the console's: on uc the UART has VS and 0, and the queued line runs
            first (the ROM polls the keyboard before the UART); on int the console is the keyboard too
  const     a program loaded with the monitor's ':' loader through the keyboard, polling the console with CONST
            ($FFF8) and reading it with UARTINNE ($FFFC), prints each byte in hex until Q: const and uartinne take
            the keyboard's bytes (Enter = CR, made LF); on a V1.0 card the same through the UART
  nokbd     cards without the keyboard - V1.0 (latch FF), V1.3 (FB, FA), a V1.0 whose bit 3 floats low but bit 2 is
            held high (F7), and no card at all (-N, latch F3) - on the machine path with the UART: the monitor and the
            const program work, and the card model counts no IN PD or IN PE. A control: latch F3 on a card model
            without the keyboard (the ROM believes it is a V1.4) is counted, so the count would show a stray read;
            and the monitor still works there, because a status with bits 7..3 set (the undriven bus, $FF on uc) is
            no key
  gate      y1ucemu -G (the V1.0 at gate level) refuses Y1VID_CARD=v1.4; an unknown Y1VID_CARD is refused
"""
import os, sys, re, subprocess, shutil, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EMUS = [("int", os.path.join(ROOT, "software/emulator/emulator")),
        ("uc", os.path.join(ROOT, "software/ucemu/y1ucemu"))]
LST = open(os.path.join(ROOT, "firmware/monitor/monitor.lst")).read()
MON_EXIT = re.search(r"^([0-9a-f]{4})h: CMD_EXIT\b", LST, re.M).group(1).upper()   # the monitor's 0 command
VERBOSE = "-v" in sys.argv
STRAY = "video: IN PD / IN PE read"
fails = 0

# the const program: CONST until a byte waits, UARTINNE, the byte in hex and a blank, until Q; then back to the monitor
PROG = """; kbd.py's console program (2026-11-30)
stringout:  EQU 0ffc0h
charout:    EQU 0ffc4h
showbytea:  EQU 0ffe0h
const:      EQU 0fff8h
uartinne:   EQU 0fffch
        ORG 3000h
start:  MVIW R7,s_head
        JSR stringout
loop:   JSR const
        BRZ loop
        JSR uartinne
        LDTI 51h
        BREQ done
        JSR showbytea
        LDAI 20h
        JSR charout
        BR loop
done:   MVIW R7,s_done
        JSR stringout
        RET
s_head: DB "KEYS: ",0
s_done: DB "END",0dh,0ah,0
"""


def build():
    d = tempfile.mkdtemp()
    shutil.copy(os.path.join(ROOT, "software/assembler/yacc1.def"), d)
    open(os.path.join(d, "rcasm.rc"), "w").write("-h\n")
    open(os.path.join(d, "kbd.asm"), "w").write(PROG)
    r = subprocess.run([os.path.join(ROOT, "software/assembler/asm"), "kbd", "-d=yacc1"], cwd=d, capture_output=True)
    if not re.search(rb"^0 Errors", r.stdout, re.M): sys.exit("assembling the const program failed:\n%s" % r.stdout.decode("latin1")[-600:])
    img = open(os.path.join(d, "kbd.img"), "rb").read()
    shutil.rmtree(d)
    return img


def run(tag, emu, script, env, extra=()):
    cmd = [emu, "-x", "-m", "-V", "-l", str(400000000 if tag == "uc" else 20000000)] + list(extra)
    if tag == "uc": cmd += ["-E", MON_EXIT]
    data = script if isinstance(script, bytes) else script.encode("latin1")
    r = subprocess.run(cmd, input=data, capture_output=True, timeout=1800, env=dict(os.environ, **env))
    out, err = r.stdout.decode("latin1").replace("\r", ""), r.stderr.decode("latin1")
    if VERBOSE: print(out + "\n" + err)
    return out, err


def screen(err):
    return [l[1:-1] for l in err.splitlines() if l.startswith("|")]


def check(name, tag, ok, why=""):
    global fails
    print("%-8s %-4s %s%s" % (name, tag, "PASS" if ok else "FAIL", "" if ok else "  " + why))
    if not ok: fails += 1


V14 = {"Y1VID_CARD": "v1.4", "Y1VID_KBD": "stdin"}


def case_monitor(tag, emu):
    out, err = run(tag, emu, "VC\nVW0102 typed on the keyboard\nVS\n0\n", V14)
    s = screen(err)
    ok = len(s) == 24 and s[1].startswith("  TYPED ON THE KEYBOARD ") and \
        "VIDEO 01  MIRROR 00  CRTC 00  ROW 00  COL 00  COLS 50" in out and \
        "video: V1.4 PS/2 keyboard empty, 0 queued" in err and STRAY not in err
    check("monitor", tag, ok, "%r / %r" % (out[-300:], s[:2]))


def case_queue(tag, emu):
    env = {"Y1VID_CARD": "v1.4", "Y1VID_KEYS": "VC\\rVW0000 from the queue\\r"}
    if tag == "int": env["Y1VID_KBD"] = "stdin"           # the fast emulator reaches the keyboard on the machine path only
    out, err = run(tag, emu, "VS\n0\n", env)
    s = screen(err)
    i, j = out.find("VW0000 from the queue"), out.find("VIDEO 01  MIRROR 00")
    ok = len(s) == 24 and s[0].startswith("FROM THE QUEUE ") and 0 <= i < j and \
        "video: V1.4 PS/2 keyboard empty, 0 queued" in err and STRAY not in err
    check("queue", tag, ok, "%r / %r" % (out[-300:], s[:1]))


def case_const(tag, emu):
    img = build()
    for env, how in ((V14, "V1.4 keyboard"), ({"Y1VID_KBD": "stdin"}, "V1.0, the UART")):
        if tag == "uc" and "Y1VID_CARD" not in env: env = {}   # y1ucemu always takes the machine path
        out, err = run(tag, emu, img + b"G3000ab1\nQ0\n", env)
        ok = "KEYS: 61 62 31 0A END" in out and STRAY not in err and \
            (("video: V1.4 PS/2 keyboard empty, 0 queued" in err) == ("Y1VID_CARD" in env))
        check("const", tag, ok, "%s: %r" % (how, out[-300:]))


def case_nokbd(tag, emu):
    img = build()
    keys = {"Y1VID_KEYS": "never read\\r"}
    for latch, extra in (("FF", ()), ("FB", ()), ("FA", ()), ("F7", ()), ("F3", ("-N",))):
        env = dict(keys, Y1VID_LATCH=latch)
        if tag == "int": env["Y1VID_KBD"] = "stdin"           # the machine path: kbst runs (the UART keeps the input)
        out, err = run(tag, emu, b"VS\nH\n" + img + b"G3000xy\nQ0\n", env, extra)
        ok = "KEYS: 78 79 0A END" in out and "INTEL-HEX LOAD" in out and STRAY not in err and \
            ("VIDEO 00" if extra else "VIDEO 01") in out
        check("nokbd", tag, ok, "latch %s%s: %r / %r" % (latch, " -N" if extra else "", out[-200:],
                                                        [l for l in err.splitlines() if l.startswith(STRAY)]))
    env = {"Y1VID_LATCH": "F3"}                                # the control: the ROM reads PD, nothing answers
    if tag == "int": env["Y1VID_KBD"] = "stdin"
    out, err = run(tag, emu, "VS\n0\n", env)
    m = re.search(STRAY + r" (\d+) times", err)
    ok = bool(m) and int(m.group(1)) > 0 and "VIDEO 01  MIRROR 00  CRTC 00  ROW 00  COL 00  COLS 50" in out
    check("nokbd", tag, ok, "latch F3 on a card without the keyboard: %r / %r" % (out[-200:], err[-300:]))


def case_gate(tag, emu):
    if tag != "uc": return
    r = subprocess.run([emu, "-x", "-m", "-G", "v1.0", "-l", "1000"], input=b"", capture_output=True,
                       env=dict(os.environ, Y1VID_CARD="v1.4"), timeout=60)
    ok = r.returncode != 0 and b"no gate model" in r.stderr
    r = subprocess.run([emu, "-x", "-m", "-l", "1000"], input=b"", capture_output=True,
                       env=dict(os.environ, Y1VID_CARD="v9"), timeout=60)
    ok = ok and r.returncode == 2 and b"the cards are v1.0, v1.3 and v1.4" in r.stderr
    check("gate", tag, ok, r.stderr.decode("latin1"))


CASES = {"monitor": case_monitor, "queue": case_queue, "const": case_const, "nokbd": case_nokbd, "gate": case_gate}
names = [a for a in sys.argv[1:] if not a.startswith("-")] or list(CASES)
for n in names:
    for tag, emu in EMUS:
        CASES[n](tag, emu)
print("%d failed" % fails)
sys.exit(1 if fails else 0)
