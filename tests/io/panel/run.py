#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/io/panel/run.py - the I/O card's front panel on the microcode emulator (2026-12-06): software/panelmodel.h.

  1. model_test.c: the model on its own - the LED and TIL311 latches by the control latch's bits, -RESET, the HD44780's
     instructions (clear, home, entry mode, display control, cursor and display shift, function set, CGRAM and DDRAM
     addresses, the 2-line address map, 4-bit mode) and the writes that come before the last instruction finished.
  2. panel.asm through the tree's ROM on y1ucemu (y1dbg's Shell, as the browser uses it): with the switches at 5A the
     program sets the LEDs A5 and the TIL311s 3C, writes two lines to the LCD with the waits it needs, and copies the
     switches to the TIL311s; `panel` then shows the TIL311s at 5A, both lines, the display and the cursor on, 2 lines,
     8 bits, no early write. The LEDs end at 0A: the monitor's uartin shows each typed key on them, and the last was
     Enter (CR made LF). `panel in 1` sets the IN line, `panel switches` the switches; `reset` clears the latches and
     leaves the LCD.
"""
import os, re, sys, shutil, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "software"))
from y1dbg.emu import Emulator          # noqa: E402
from y1dbg.shell import Shell, lcd_lines  # noqa: E402
from y1dbg.debugger import Symbols      # noqa: E402

ASM = os.path.join(ROOT, "software/assembler/asm"); DEF = os.path.join(ROOT, "software/assembler/yacc1.def")
fails = 0


def check(name, ok, why=""):
    global fails
    print("%-44s %s%s" % (name, "PASS" if ok else "FAIL", "" if ok else "  " + why))
    if not ok: fails += 1


d = tempfile.mkdtemp(prefix="y1panel-")
try:
    exe = os.path.join(d, "model_test")
    r = subprocess.run(["cc", "-O1", "-Wall", "-Wextra", "-Werror", "-o", exe, os.path.join(HERE, "model_test.c")],
                       capture_output=True, text=True)
    check("model_test builds", r.returncode == 0, r.stderr[-400:])
    if r.returncode == 0:
        r = subprocess.run([exe], capture_output=True, text=True)
        check("model_test", r.returncode == 0 and "panel model: 0 failed" in r.stdout, r.stdout[-800:])

    shutil.copy(DEF, d); open(os.path.join(d, "rcasm.rc"), "w").write("-h\n")
    shutil.copy(os.path.join(HERE, "panel.asm"), d)
    r = subprocess.run([ASM, "panel", "-d=yacc1"], cwd=d, capture_output=True)
    if not re.search(rb"^0 Errors", r.stdout, re.M): sys.exit("panel.asm did not assemble:\n" + r.stdout.decode("latin1")[-600:])
    sh = Shell(Emulator(["-m", "-s", "0x5A", "-f", os.path.join(d, "panel.img")]), Symbols(), timeout=30)
    try:
        sh.exec("waitfor HELLO")
        p = sh.emu.ok("panel")
        check("before the program: the latches clear, LCD blank", p["leds"] == 0 and p["til"] == 0 and p["switches"] == 0x5A and
              p["lcd"]["writes"] == 0 and lcd_lines(p) == [" " * 16] * 2, str(p))
        sh.blocking = False                              # c returns at once, as in the browser
        sh.exec("key G3000\\r"); sh.exec("c"); time.sleep(3); sh.exec("pause")
        p = sh.emu.ok("panel"); l = p["lcd"]
        check("the program: TIL311s = the switches", p["til"] == 0x5A, "TIL %02X" % p["til"])
        check("the program: the LEDs (the monitor's last key)", p["leds"] == 0x0A, "LEDs %02X" % p["leds"])
        check("the program: the LCD's two lines", lcd_lines(p) == ["YACC1 PANEL     ", "LCD LINE 2      "], str(lcd_lines(p)))
        check("the program: display, cursor, 2 lines, 8 bits", l["display"] and l["cursor"] and not l["blink"] and
              l["lines2"] and l["eight"] and l["writes"] == 26 and l["early"] == 0 and l["row"] == 1 and l["col"] == 10, str(l))
        out = sh.exec("panel")
        check("the shell's panel", out.startswith("switches 5A .*.**.*. (S7..S0)") and "TIL311 5A (HI 5, LO A)" in out and
              "|YACC1 PANEL     |" in out and "display on, cursor on, 2 lines, 8 bits; 26 writes" in out, out)
        sh.exec("in 1"); sh.exec("switches C3")
        p = sh.emu.ok("panel")
        check("panel in 1, switches C3", p["in"] == 1 and p["switches"] == 0xC3, str(p))
        sh.exec("reset")
        p = sh.emu.ok("panel")
        check("reset: latches cleared, the LCD kept", p["leds"] == 0 and p["til"] == 0 and
              lcd_lines(p)[0] == "YACC1 PANEL     ", str(p))
    finally:
        sh.emu.close()
finally:
    shutil.rmtree(d, ignore_errors=True)
print("panel: %d failed" % fails)
sys.exit(1 if fails else 0)
