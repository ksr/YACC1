# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/sequencer-memory-how-it-works.md: the sequencer memory card V2.1 drawn for a hobbyist or
a builder who has never seen the YACC1.

    python3 tools/figures/sequencer_memory_figures.py    writes docs/cards/images/sequencer-memory-*.svg and the
                                                          tinted render

Every fact drawn here is from docs/cards/sequencer-memory.md, the Sequencer4 firmware
(embedded/sequencer-card/sequencer4/), tools/ucode_send.py, the boot log tests/sequencer/boot-run-mode-2026-09-21-sequencer4.log,
firmware/microcode/yaccsignaldata2.h (the byte map), the microcode loaded in the machine (`make keephold`, for the
worked example) and the V2.1 board (hardware/cards/sequencer-memory/kicad/v2.1/sequencer-memory-v2.1.kicad_pcb).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(store="violet", loader="lime", expand="yellow", eeprom="pink", panel="teal", hdr="grey")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "sequencer-memory", "kicad", "v2.1", "sequencer-memory-v2.1.kicad_pcb")
RENDER = os.path.join(OUT, "sequencer-memory-v2.1-render-top.png")
P = lambda n: os.path.join(OUT, "sequencer-memory-" + n)
I2C = "#1f2328"   # the I2C wires and the serial line: neither address, data nor bus control

GROUPS = {
    "store": ["IC1", "IC2", "IC3", "IC4", "IC5", "IC6", "IC7", "IC8"],
    "loader": ["IC15", "Q1"],
    "expand": ["IC10", "IC11", "IC12", "IC13", "IC14", "R2", "R3"],
    "eeprom": ["IC9", "JP2"],
    "panel": ["UCODE0", "START0", "LOCAL-CPU-RESET0", "LOADING0", "READY0", "FAULT0", "PWR0", "JP3", "DTR-RESET0",
              "FTDI-VCC0", "R1", "R4", "R6", "R7", "R8", "R9", "C19"],
    "hdr": ["SV1", "SV2", "JP1", "CADDR14", "R5"],
}
# the board's own lettering names most parts; tag only the parts it does not name plainly
TAGS = {"IC15": "IC15 ATmega328P", "IC9": "IC9 EEPROM", "JP2": "JP2"}
NO_TAG = {r for g in GROUPS.values() for r in g} - set(TAGS)
LEGEND = [("store", "the microcode RAM"), ("loader", "the loader (ATmega328P)"), ("expand", "port expanders"),
          ("eeprom", "EEPROM socket"), ("panel", "switches, LEDs, serial"), ("hdr", "headers to the logic card")]

# the eight bytes of a control word: (byte, RAM chip, expander, what the byte controls), from yaccsignaldata2.h
BYTES = [(0, "IC4", "IC14", ["register", "numbers"]), (1, "IC3", "IC14", ["register", "strobes"]),
         (2, "IC2", "IC13", ["memory and", "I/O strobes"]), (3, "IC1", "IC13", ["address register,", "I/O port"]),
         (4, "IC8", "IC11", ["ALU code,", "-VMA"]), (5, "IC7", "IC11", ["accumulator,", "BR-TEST"]),
         (6, "IC6", "IC12", ["interrupts, end", "of the record"]), (7, "IC5", "IC12", ["branch register,", "operand"])]


# ---------------------------------------------------------------------------------------------------------------
def block_diagram():
    f = Figure(1240, 880, "Block diagram of the sequencer memory card V2.1")
    f.title_block("Inside the sequencer memory card",
                  "Blue: the microcode address. Green: the control words. Red: control. Dark: the loader's I2C bus, serial line and switch wires.")
    # the headers to the logic card
    s, fill = AREA["hdr"]
    f.rect(30, 100, 80, 720, stroke=s, fill=fill, rx=8)
    f.text(76, 460, "SV1, SV2, JP1: to the sequencer logic card", size=14, anchor="middle", weight="bold", rotate=-90)
    # the RAM
    f.area(300, 100, 520, 250, "store", sw=2)
    f.text(560, 124, "The microcode RAM: eight 62256, one for each byte of the word", size=14, anchor="middle", weight="bold")
    for i, ref in enumerate(["IC8", "IC7", "IC6", "IC5", "IC4", "IC3", "IC2", "IC1"]):
        x, y = 320 + (i % 4) * 124, 140 + (i // 4) * 98
        b = [t for t in BYTES if t[1] == ref][0][0]
        f.rect(x, y, 110, 84, stroke=AREA["store"][0], fill=PAPER, rx=5)
        f.text(x + 55, y + 34, ref, size=14, anchor="middle", weight="bold")
        f.text(x + 55, y + 56, "byte %d" % b, size=13, anchor="middle", color=AREA["store"][0])
    # address in
    f.wire([(110, 160), (300, 160)], ADDR, 3)
    f.lines(124, 150, ["CADDR0-13, in"], size=12, color=ADDR)
    f.lines(124, 186, ["opcode and step,", "from the logic card"], size=11.5, color=MUTED)
    # data out
    f.wire([(300, 318), (110, 318)], DATA, 3)
    f.lines(124, 308, ["64 control bits, out"], size=12, color=DATA)
    f.lines(124, 340, ["to the logic card's", "pipeline"], size=11.5, color=MUTED)
    # A14
    f.chip(150, 220, 116, 56, "hdr", "CADDR14", "jumper, R5", size=12)
    f.wire([(266, 248), (300, 248)], ADDR, 2)
    # the RAM's own control pins, from the loader
    f.wire([(880, 650), (880, 220), (820, 220)], CTRL, 2.5)
    f.lines(890, 196, ["-CS, -OE, -WE: the RAM's", "control pins, from the loader"], size=12, color=CTRL)
    # the expanders
    f.chip(160, 430, 120, 74, "expand", "IC10", "MCP23017", "address", size=13)
    f.wire([(220, 430), (220, 400), (286, 400), (286, 160)], ADDR, 2.5, arrow=None)
    f.dot(286, 160, ADDR)
    f.wire([(330, 400), (790, 400)], DATA, 2.5, arrow=None)
    f.wire([(560, 400), (560, 350)], DATA, 2.5, arrow=None)
    f.dot(560, 400, DATA)
    for i, (ref, bb) in enumerate([("IC14", "bytes 0, 1"), ("IC13", "bytes 2, 3"), ("IC11", "bytes 4, 5"), ("IC12", "bytes 6, 7")]):
        x = 330 + i * 120
        f.chip(x, 430, 110, 74, "expand", ref, "MCP23017", bb, size=13)
        f.wire([(x + 55, 430), (x + 55, 400)], DATA, 2.5, arrow=None)
        f.dot(x + 55, 400, DATA)
    f.lines(910, 420, ["Five port expanders, 80 pins", "(78 used). The loader can", "make each pin drive or", "release its line.",
                       "IC10 sets the address,", "the other four the word."], size=12, color=MUTED)
    # I2C
    f.wire([(200, 560), (790, 560)], I2C, 2.5, arrow=None)
    for x in (220, 385, 505, 625, 745):
        f.wire([(x, 560), (x, 504)], I2C, 2, arrow=None)
        f.dot(x, 560, I2C)
    f.text(384, 592, "I2C: SDA, SCL", size=12)
    # the EEPROM adaptor
    f.chip(150, 610, 220, 96, "eeprom", "IC9: the EEPROM adaptor", "two 24LC512, 64 KB each:", "keep the microcode, power off", size=13)
    f.wire([(260, 610), (260, 560)], I2C, 2, arrow=None)
    f.dot(260, 560, I2C)
    # the loader
    f.chip(520, 610, 260, 96, "loader", "IC15 ATmega328P", "16 MHz, Arduino bootloader", "the loader", size=13)
    f.wire([(650, 610), (650, 560)], I2C, 2, arrow=None)
    f.dot(650, 560, I2C)
    f.wire([(780, 650), (880, 650)], CTRL, 2.5, arrow=None)
    # the panel
    f.area(950, 580, 260, 220, "panel", sw=1.6)
    f.text(1080, 604, "Switches, LEDs, serial", size=14, anchor="middle", weight="bold")
    f.lines(966, 630, ["UCODE: DOWNLOAD / WRITE MEM", "START", "LEDs: LOADING, READY, FAULT,", "PWR",
                       "JP3: the serial cable", "to the Mac", "LOCAL-CPU-RESET button,", "DTR-RESET jumper"],
            size=12, gap=20)
    f.wire([(780, 690), (950, 690)], I2C, 2, arrow="both")
    # BUS-READY, to the logic card
    f.wire([(600, 706), (600, 750), (110, 750)], CTRL, 2.5)
    f.text(130, 742, "BUS-READY, out: high when the microcode is in and checked", size=12, color=CTRL)
    # the reset line: in from JP1, from the button and the DTR jumper; to the loader and all five expanders
    f.wire([(110, 800), (820, 800)], CTRL, 2.5, arrow=None)
    f.wire([(700, 800), (700, 706)], CTRL, 2.5)
    f.dot(700, 800, CTRL)
    f.wire([(820, 800), (820, 520), (780, 520), (780, 504)], CTRL, 2.5)
    f.text(828, 536, "to all five", size=11.5, color=CTRL)
    f.wire([(950, 780), (820, 780)], CTRL, 2.5, arrow=None)
    f.dot(820, 780, CTRL)
    f.text(130, 792, "-MEM-CPU-RESET (JP1): resets the loader and the five expanders", size=12, color=CTRL)
    f.text(130, 830, "It is pulled low by the LOCAL-CPU-RESET button, by the Mac through the DTR-RESET jumper, and (only if the",
           size=11.5, color=MUTED)
    f.text(130, 848, "logic card's JP2 were fitted, which it must not be) by the logic card.", size=11.5, color=MUTED)
    f.save(P("block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
def store_layout():
    f = Figure(1240, 560, "How the microcode is laid out in the sequencer memory card's RAM")
    f.title_block("Where a control word lives",
                  "The address is the opcode and the step; the word is eight bytes, one in each RAM chip. Example: BRZ ($A1), step 11.")
    # the address bits
    x0, y0, bw = 100, 110, 64
    f.text(24, y0 + 30, "address", size=14, weight="bold")
    for i in range(15):
        bit = 14 - i
        x = x0 + i * bw
        kind = "hdr" if bit == 14 else None
        if kind:
            f.area(x, y0, bw - 4, 44, kind, rx=4)
        else:
            f.rect(x, y0, bw - 4, 44, stroke=ADDR, fill="#eff6ff", rx=4)
        f.text(x + bw / 2 - 2, y0 + 18, "A%d" % bit, size=12, anchor="middle", weight="bold")
        val = "0" if bit == 14 else str((0x284B >> bit) & 1)
        f.text(x + bw / 2 - 2, y0 + 37, val, size=14, anchor="middle", mono=True, color=ADDR)
    f.text(x0 + 15 * bw, y0 - 10, "the RAM's pins A0-A13 are the lines CADDR0-13", size=12, anchor="end", color=ADDR)
    # braces
    def brace(xa, xb, y, rows, color):
        f.wire([(xa, y), (xa, y + 10), (xb, y + 10), (xb, y)], color, 2, arrow=None)
        f.lines((xa + xb) / 2, y + 30, rows, size=12.5, anchor="middle", color=color)
    brace(x0 + 2, x0 + bw - 6, y0 + 52, ["jumper", "on: 0"], AREA["hdr"][0])
    brace(x0 + bw + 2, x0 + 9 * bw - 6, y0 + 52, ["CADDR6-13: the opcode, from the instruction register", "$A1 = BRZ"], ADDR)
    brace(x0 + 9 * bw + 2, x0 + 15 * bw - 6, y0 + 52, ["CADDR0-5: the step, from the step counter", "11"], ADDR)
    f.text(24, 270, "So the record of opcode n starts at n x 64, and its step s is at n x 64 + s:  $A1 x 64 + 11 = $284B.",
           size=14)
    # the word
    y1 = 310
    f.text(24, y1 + 50, "the word", size=14, weight="bold")
    vals = ["03", "D4", "FF", "00", "A1", "1E", "03", "D1"]
    for i, (b, ram, exp, job) in enumerate(BYTES):
        x = 100 + i * 140
        f.area(x, y1, 130, 140, "store", rx=6)
        f.text(x + 65, y1 + 22, "byte %d" % b, size=14, anchor="middle", weight="bold")
        f.text(x + 65, y1 + 42, "in %s" % ram, size=13, anchor="middle", color=AREA["store"][0])
        f.text(x + 65, y1 + 74, "$" + vals[i], size=20, anchor="middle", mono=True, color=DATA, weight="bold")
        f.lines(x + 65, y1 + 104, job, size=12, anchor="middle", color=MUTED)
    f.lines(24, y1 + 180, [
        "In this word, byte 5 is $1E: its bit 0 is -AC-RD, and it is 0, so the ALU card puts the accumulator on the data bus; its bit 3,",
        "BR-TEST, is 1, so the logic card takes the ALU card's answer. Byte 4 carries the ALU code in its bits 3-6: 4, \"is the byte on the",
        "data bus zero?\". (Byte 4 is $A1, the same as the opcode, only by chance.) The bytes are from the microcode in the machine."],
        size=13, gap=20)
    f.save(P("store-layout.svg"))


# ---------------------------------------------------------------------------------------------------------------
def two_modes():
    f = Figure(1240, 600, "Who drives the sequencer memory card's RAM pins: while it copies, and while the machine runs")
    f.title_block("Taking turns on the RAM's pins",
                  "Only one side may drive a line at a time. BUS-READY says whose turn it is.")
    for k, (title, sub) in enumerate([("Copying (BUS-READY low)", "after every reset, for about 54 s"),
                                      ("Running (BUS-READY high)", "after READY")]):
        x0 = 24 + k * 610
        on = k == 1
        f.rect(x0, 70, 586, 500, stroke=RULE, fill=PAPER, rx=10)
        f.text(x0 + 20, 98, title, size=16, weight="bold")
        f.text(x0 + 20, 118, sub, size=12.5, color=MUTED)
        # logic card
        f.rect(x0 + 20, 150, 170, 220, stroke=INK if on else MUTED, fill=PAPER, rx=8, dash=None if on else "6 4")
        f.lines(x0 + 105, 176, ["the logic card"], size=13, anchor="middle", color=INK if on else MUTED, weight="bold")
        f.lines(x0 + 105, 214, ["address buffers:", "drive CADDR" if on else "off (-BUS-EN high)"], size=12,
                anchor="middle", color=INK if on else MUTED)
        f.lines(x0 + 105, 300, ["pipeline:", "takes each word" if on else "off: nothing", "" if on else "reaches the bus"],
                size=12, anchor="middle", color=INK if on else MUTED)
        # RAM
        f.area(x0 + 230, 150, 140, 220, "store", sw=2)
        f.lines(x0 + 300, 186, ["the RAM", "IC1-IC8"], size=14, anchor="middle")
        f.lines(x0 + 300, 262, ["-CS low, -OE low:", "drives its word"] if on else
                ["writing: -OE high,", "-WE pulsed: it", "does not drive", "checking: -OE low"],
                size=11.5, anchor="middle", color=CTRL)
        # expanders
        f.rect(x0 + 410, 150, 156, 220, stroke=AREA["expand"][0], fill=AREA["expand"][1] if not on else PAPER, rx=8,
               dash="6 4" if on else None)
        f.lines(x0 + 488, 176, ["the port", "expanders"], size=13, anchor="middle", color=INK if not on else MUTED, weight="bold")
        f.lines(x0 + 488, 240, ["IC10 drives", "the address"] if not on else ["all inputs:", "they drive", "nothing"],
                size=12, anchor="middle", color=INK if not on else MUTED)
        if not on:
            f.lines(x0 + 488, 300, ["the other four", "drive the word,", "or read it back"], size=12, anchor="middle")
        # wires: address above, data below
        if on:
            f.wire([(x0 + 190, 214), (x0 + 230, 214)], ADDR, 3)
            f.wire([(x0 + 230, 314), (x0 + 190, 314)], DATA, 3)
        else:
            f.wire([(x0 + 410, 214), (x0 + 370, 214)], ADDR, 3)
            f.wire([(x0 + 410, 314), (x0 + 370, 314)], DATA, 3, arrow="both")
        rows = (["Address pins: IC10 drives them; the logic card's address",
                 "buffers are switched off by -BUS-EN.",
                 "Data pins: the four data expanders drive them while -OE",
                 "is high and the RAM's outputs are off. To check the copy,",
                 "they become inputs and -OE goes low. The logic card only",
                 "ever reads these pins; its pipeline is switched off too, so",
                 "the words being copied never reach the bus."] if not on else
                ["The expanders become inputs, -CS and -OE are held low,",
                 "and BUS-READY goes high. The logic card's -BUS-EN goes",
                 "low: it drives CADDR0-13, and the RAM answers each",
                 "address with its word. The loader only watches now."])
        f.lines(x0 + 20, 404, rows, size=12.5, gap=19)
    f.save(P("two-modes.svg"))


# ---------------------------------------------------------------------------------------------------------------
def boot_timeline():
    f = Figure(1240, 600, "What the sequencer memory card does after a reset, until the machine can run")
    f.title_block("From reset to READY",
                  "Times from the card's start-up log of 2026-09-21. The scale is in seconds; the LED blinks are not to scale.")
    x0, x1, sc = 220, 1180, (1180 - 220) / 56.0
    X = lambda t: x0 + t * sc
    y = 110
    f.text(24, y + 24, "what the card is doing", size=13, weight="bold")
    bars = [(0, 1, "#f3f4f6", ""), (1, 17, "#e5e7eb", "copy: EEPROM to RAM, 16 s"),
            (17, 46, "#f3f4f6", "check: read back and compare, 29 s"), (46, 54, "#e5e7eb", "print")]
    for a, b, fill, label in bars:
        f.rect(X(a), y, X(b) - X(a), 40, stroke=INK, fill=fill, rx=4)
        if label: f.text((X(a) + X(b)) / 2, y + 25, label, size=12.5, anchor="middle")
    f.text(X(0.5), y + 60, "start-up", size=11, anchor="middle", color=MUTED)
    rows = [("LOADING LED", [(0, 1, "flash"), (1, 46, "blink"), (46, 54, "left"), (54, 56, "off")], "#ca8a04", 24),
            ("READY LED", [(0, 1, "flash"), (1, 54, "off"), (54, 56, "on")], "#16a34a", 12),
            ("FAULT LED", [(0, 1, "flash"), (1, 56, "off")], "#dc2626", 0),
            ("BUS-READY", [(0, 1, "float"), (1, 54, "low"), (54, 56, "high")], CTRL, 0)]
    for i, (name, parts, col, fo) in enumerate(rows):
        yy = 210 + i * 60
        f.text(24, yy + 22, name, size=13, weight="bold", color=col if name == "BUS-READY" else INK)
        for a, b, st in parts:
            if st in ("on", "high"):
                f.wire([(X(a), yy + 8), (X(b), yy + 8)], col, 3, arrow=None)
            elif st in ("off", "low"):
                f.wire([(X(a), yy + 30), (X(b), yy + 30)], col, 3, arrow=None)
            elif st == "blink":
                xs = X(a)
                while xs < X(b) - 8:
                    f.wire([(xs, yy + 30), (xs, yy + 8), (xs + 6, yy + 8), (xs + 6, yy + 30), (xs + 12, yy + 30)], col, 1.5, arrow=None)
                    xs += 12
            elif st == "left":
                f.wire([(X(a), yy + 19), (X(b), yy + 19)], col, 2, arrow=None, dash="5 4")
                f.text((X(a) + X(b)) / 2, yy + 50, "stays as it was", size=11, anchor="middle", color=MUTED)
            elif st == "float":
                f.wire([(X(a), yy + 19), (X(b), yy + 19)], MUTED, 2, arrow=None, dash="3 3")
            elif st == "flash":
                xa = X(a) + fo * 0.7
                f.wire([(X(a), yy + 30), (xa + 2, yy + 30), (xa + 2, yy + 8), (xa + 7, yy + 8), (xa + 7, yy + 30),
                        (X(b), yy + 30)], col, 2, arrow=None)
        if name == "LOADING LED":
            f.text(X(23), yy + 50, "on or off in turn at every record: it flickers through the copy and the check",
                   size=11, anchor="middle", color=MUTED)
        if name == "BUS-READY":
            f.text(X(0), yy + 50, "not driven in the first second", size=11, color=MUTED)
    ya = 470
    f.wire([(x0, ya), (x1, ya)], INK, 1.5, arrow=None)
    for t in (0, 10, 20, 30, 40, 50):
        f.wire([(X(t), ya), (X(t), ya + 6)], INK, 1.5, arrow=None)
        f.text(X(t), ya + 22, "%d s" % t, size=12, anchor="middle")
    f.wire([(X(54), 200), (X(54), ya)], CTRL, 1.5, arrow=None, dash="5 4")
    f.text(X(54), ya + 22, "54 s", size=12, anchor="middle", color=CTRL, weight="bold")
    f.lines(24, 524, [
        "At 54 s the loader makes the expanders inputs, lights READY and raises BUS-READY; the machine can run. If the check finds",
        "a difference, FAULT blinks six times, over and over, and BUS-READY stays low. Each LED is drawn in its own colour; BUS-READY",
        "is a line to the logic card. At the start the three LEDs flash once each, one after the other."],
        size=12.5, gap=19)
    f.save(P("boot-timeline.svg"))


# ---------------------------------------------------------------------------------------------------------------
def copy_one_word():
    f = Figure(1240, 470, "How the loader writes one control word into the RAM")
    f.title_block("Copying one word: BRZ ($A1), step 11",
                  "Five I2C messages and one strobe. The loader does this 16,384 times in the 16 s copy.")
    steps = [
        ("expand", "IC10", "address", ["GPA = $4B,", "GPB = $28: the", "address $284B on", "CADDR0-13"]),
        ("expand", "IC14", "bytes 0, 1", ["$03 and $D4 on", "the pins of", "IC4 and IC3"]),
        ("expand", "IC13", "bytes 2, 3", ["$FF and $00 on", "the pins of", "IC2 and IC1"]),
        ("expand", "IC11", "bytes 4, 5", ["$A1 and $1E on", "the pins of", "IC8 and IC7"]),
        ("expand", "IC12", "bytes 6, 7", ["$03 and $D1 on", "the pins of", "IC6 and IC5"]),
        ("loader", "-WE", "low, then high", ["the ATmega's own", "pin: all eight", "chips store", "their byte"]),
    ]
    x, y, w, gap = 24, 100, 186, 14
    for i, (kind, ref, sub, rows) in enumerate(steps):
        f.area(x, y, w, 180, kind, rx=8)
        f.badge(x + 24, y + 26, i + 1, AREA[kind][0])
        f.text(x + 46, y + 31, ref, size=16, weight="bold")
        f.text(x + 46, y + 52, sub, size=12, color=AREA[kind][0])
        f.lines(x + 14, y + 88, rows, size=12.5, gap=19)
        if i < 5:
            f.wire([(x + w, y + 115), (x + w + gap, y + 115)], INK, 2)
        x += w + gap
    f.lines(24, 330, [
        "Messages 1-5 set the address and the eight bytes; they stay on the pins. The RAM's -OE is high all through the copy,",
        "so its own outputs are off and only the expanders drive the data pins. The 62256 stores its byte at the rising edge of -WE.",
        "",
        "Before the first word of a record, the loader reads the whole record, 512 bytes, from the EEPROM."],
        size=13, gap=21)
    f.save(P("copy-one-word.svg"))


# ---------------------------------------------------------------------------------------------------------------
def download():
    f = Figure(1240, 700, "Downloading new microcode into the sequencer memory card's EEPROM from the Mac")
    f.title_block("Downloading new microcode: tools/ucode_send.py",
                  "The Mac and the card talk over the serial cable. Time runs down the picture.")
    xm, xc = 300, 900
    f.chip(xm - 130, 90, 260, 60, "hdr", "the Mac", "tools/ucode_send.py", size=13)
    f.chip(xc - 130, 90, 260, 60, "loader", "the card", "UCODE switch on DOWNLOAD", size=13)
    f.wire([(xm, 150), (xm, 620)], MUTED, 1.5, arrow=None, dash="4 4")
    f.wire([(xc, 150), (xc, 620)], MUTED, 1.5, arrow=None, dash="4 4")

    def msg(y, frm, to, label, note=None, col=I2C, mono=True):
        f.wire([(frm, y), (to, y)], col, 2.5)
        f.text((xm + xc) / 2, y - 8, label, size=13, anchor="middle", mono=mono, weight="bold" if mono else "normal",
               italic=not mono)
        if note: f.text((xm + xc) / 2, y + 18, note, size=11.5, anchor="middle", color=MUTED)

    def side(x, y, rows, anchor):
        f.lines(x, y, rows, size=12, anchor=anchor, color=INK)

    msg(190, xm, xc, "opening the port pulls the cable's DTR line low", "the DTR-RESET jumper turns that into a reset of the card",
        CTRL, mono=False)
    side(xc + 20, 220, ["LOADING on: waiting for START"], "start")
    side(xc + 20, 252, ["press START (by hand)"], "start")
    msg(300, xc, xm, ">>", "the prompt: \"send the next record\"")
    side(xc + 20, 300, ["READY LED flashes; the card", "is not reading meanwhile"], "start")
    side(xm - 20, 330, ["waits a moment"], "end")
    msg(380, xm, xc, "% cc ii d0 d1 ... d511", "one record: a start mark, a checksum the card ignores, the record number, 512 bytes")
    side(xc + 20, 410, ["writes the 512 bytes into the", "EEPROM at record ii"], "start")
    side(xm - 20, 410, ["about 2.5 s a record"], "end")
    msg(480, xc, xm, ">>", "the next prompt")
    f.text((xm + xc) / 2, 520, "... one record after each prompt: only the records that changed since the last download, or all 256 with --all ...",
           size=12, anchor="middle", color=MUTED, italic=True)
    msg(570, xm, xc, "!", "sent after the last record: \"that is all\"")
    side(xc + 20, 600, ["LOADING goes out; the card does", "nothing more until it is reset"], "start")
    f.lines(24, 650, ["Then put UCODE back on WRITE MEM and reset the card: it copies the new microcode into its RAM and checks it",
                      "(the timeline picture). ucode_send.py --boot-check then compares the five records the card prints with the file."],
            size=12.5, gap=19)
    f.save(P("download.svg"))


# ---------------------------------------------------------------------------------------------------------------
def run_timing():
    f = Figure(1060, 560, "A control word read from the sequencer memory card while the machine runs")
    f.title_block("Running: one word for each step",
                  "Clock periods of 1 µs. A name starting with - is active when low.")
    t = Timing(f, 24, 140, 260, row_h=72, name_w=200)
    t.steps(3, ["0 to 1 µs", "1 to 2 µs", "2 to 3 µs"], 124, 440)
    # one step: two clock periods, from one change of the step number to the next
    f.wire([(t.X(0), 100), (t.X(0), 92), (t.X(2), 92), (t.X(2), 100)], INK, 1.8, arrow=None)
    f.text(t.X(1), 86, "one step on CADDR: two clock periods", size=13, anchor="middle", weight="bold")
    t.signal("CNT-CLK", [(0, 1, 0), (1, 2, 1), (2, 3, 0)], CTRL,
             note=("the counter's lowest bit", 0.03))
    t.signal("CADDR0-13", [(0, 0.08, "x"), (0.08, 2, "bus"), (2, 2.08, "x"), (2.08, 3, "bus")], ADDR,
             note=("the step number changes: a new address", 0.1))
    t.signal("RAM data", [(0, 0.16, "x"), (0.16, 2, "bus"), (2, 2.16, "x"), (2.16, 3, "bus")], DATA,
             note=("the new word, at most 55 ns after the address", 0.18))
    t.signal("control lines", [(0, 1, "bus"), (1, 3, "bus")], CTRL, note=("the pipeline's copy of the word, on the bus", 1.03))
    f.wire([(t.X(1), 440), (t.X(1), 196)], INK, 2)
    f.lines(t.X(1) + 8, 470, ["CNT-CLK rises: the logic card's pipeline takes the word.",
                              "The RAM had a whole clock period, 1 µs, to answer; it needs at most 55 ns."], size=13, weight="bold")
    t.key(24, 540)
    f.save(P("run-timing.svg"))


# ---------------------------------------------------------------------------------------------------------------
def panel():
    f = Figure(1240, 560, "The switches, LEDs and jumpers of the sequencer memory card")
    f.title_block("Switches, LEDs and jumpers",
                  "The parts along the top edge, in the order they sit on the card, and three more further down, with their settings in the machine.")
    s, fill = AREA["panel"]
    items = [
        ("UCODE", "toggle", ["WRITE MEM (right):", "copy the EEPROM", "into the RAM and", "run. DOWN LOAD", "(left): take new", "microcode"]),
        ("START", "button", ["starts a", "download"]),
        ("LOCAL-CPU-", "button", ["resets this", "card's micro-", "controller and", "the expanders:", "the copy starts", "again"]),
        ("LOADING", "LED", ["yellow: busy", "copying, checking", "or downloading"]),
        ("READY", "LED", ["green: the", "microcode is", "in the RAM and", "checked"]),
        ("FAULT", "LED", ["red: blinks a", "code (5: a bad", "character from", "the Mac; 6: the", "check failed)"]),
        ("JP3 FTDI", "header", ["the serial cable", "to the Mac,", "black wire to", "BLK"]),
        ("DTR-RESET", "jumper", ["fitted: the Mac", "can reset the", "card"]),
        ("FTDI-VCC", "jumper", ["open: power", "comes from the", "logic card, not", "the USB cable"]),
        ("PWR", "LED", ["red: the card", "has power"]),
    ]
    x, y, w, gap = 24, 90, 112, 7
    for name, kind, rows in items:
        f.rect(x, y, w, 236, stroke=s, fill=fill, rx=8, sw=1.6)
        f.text(x + w / 2, y + 22, name, size=12 if len(name) < 10 else 11, anchor="middle", weight="bold")
        f.text(x + w / 2, y + 36, "RESET" if name == "LOCAL-CPU-" else "", size=11, anchor="middle", weight="bold")
        f.text(x + w / 2, y + 52, kind, size=11, anchor="middle", color=s, italic=True)
        cx = x + w / 2
        if kind == "toggle":
            f.rect(cx - 22, y + 74, 44, 26, stroke=INK, fill="#ffffff", rx=4)
            f.path("M%g,%g L%g,%g" % (cx, y + 88, cx, y + 64), INK, 4)
            f.text(cx - 26, y + 92, "DOWN", size=9.5, anchor="end", color=MUTED)
            f.text(cx + 26, y + 92, "WRITE", size=9.5, anchor="start", color=MUTED)
        elif kind == "LED":
            col = {"LOADING": "#facc15", "READY": "#22c55e"}.get(name, "#ef4444")
            f.circle(cx, y + 86, 16, stroke=INK, fill=col)
        elif kind == "button":
            f.rect(cx - 18, y + 68, 36, 36, stroke=INK, fill="#e5e7eb", rx=3)
            f.circle(cx, y + 86, 9, stroke=INK, fill="#9ca3af")
        else:
            n = 6 if kind == "header" else 2
            for k in range(n):
                f.rect(cx - n * 7 + k * 14 + 1, y + 78, 12, 12, stroke=INK, fill="#9ca3af", rx=2)
        f.lines(x + 8, y + 140, rows, size=11, gap=16)
        x += w + gap
    jy = 370
    f.text(24, jy, "Further down the card", size=15, weight="bold")
    rows = [("hdr", "CADDR14 jumper", "picks which half of the RAM is used (A14). Fitted on the card: the lower half."),
            ("eeprom", "JP2 (EEPROM)", "1-2: the EEPROM can be written (needed for a download); 2-3: protected. On the card: 1-2, since downloads work."),
            ("hdr", "SV1, SV2, JP1", "the connectors that plug onto the sequencer logic card: address, control bits, power, BUS-READY, reset.")]
    for i, (kind, n, t_) in enumerate(rows):
        yy = jy + 24 + i * 44
        f.area(24, yy, 200, 32, kind, rx=6)
        f.text(36, yy + 21, n, size=12.5, weight="bold")
        f.text(240, yy + 21, t_, size=12.5)
    f.save(P("panel.svg"))


# ---------------------------------------------------------------------------------------------------------------
def one_step():
    """One microcode step, round the machine: the address up to this card, the word down, onto the bus, to the ALU."""
    f = Figure(1240, 640, "One microcode step followed round the machine: BRZ, step 11")
    f.title_block("One step, round the machine",
                  "BRZ ($A1), step 11: the step that asks whether the accumulator is zero.")
    # this card
    f.area(380, 80, 470, 130, "store", sw=2.5)
    f.text(615, 106, "Sequencer memory card (this card)", size=15, anchor="middle", weight="bold")
    f.text(615, 134, "eight RAM chips answer with the eight bytes at $284B:", size=13, anchor="middle")
    f.text(615, 164, "03 D4 FF 00 A1 1E 03 D1", size=17, anchor="middle", mono=True, color=DATA, weight="bold")
    f.text(615, 192, "plugged onto the logic card through SV1, SV2 and JP1", size=12, anchor="middle", color=MUTED)
    # the logic card
    f.rect(30, 270, 820, 210, stroke=INK, fill=PAPER, rx=10)
    f.text(46, 294, "Sequencer logic card", size=15, weight="bold")
    f.rect(50, 310, 220, 52, stroke=INK, fill="#ede9fe", rx=6)
    f.lines(160, 332, ["instruction register", "$A1 (BRZ)"], size=12.5, anchor="middle")
    f.rect(50, 376, 220, 52, stroke=INK, fill="#ffedd5", rx=6)
    f.lines(160, 398, ["step counter", "step 11"], size=12.5, anchor="middle")
    f.rect(520, 330, 200, 64, stroke=INK, fill="#fce7f3", rx=6)
    f.lines(620, 354, ["pipeline", "holds the word for the step"], size=12.5, anchor="middle")
    f.rect(520, 414, 200, 50, stroke=INK, fill="#f3f4f6", rx=6)
    f.lines(620, 436, ["branch latch", "set if BR-COND is 1"], size=12, anchor="middle")
    # 1: the address up
    f.wire([(270, 336), (300, 336), (300, 150), (380, 150)], ADDR, 3)
    f.wire([(270, 402), (300, 402), (300, 336)], ADDR, 3, arrow=None)
    f.dot(300, 336, ADDR)
    f.badge(318, 118, 1, ADDR)
    f.lines(306, 170, ["CADDR0-13"], size=12, color=ADDR, weight="bold")
    f.lines(312, 240, ["the address $284B", "goes up"], size=12, color=ADDR)
    # 2: the word down
    f.wire([(620, 210), (620, 330)], DATA, 3.5)
    f.badge(645, 240, 2, DATA)
    f.lines(665, 236, ["64 bits come down"], size=12, color=DATA)
    # BUS-READY
    f.wire([(820, 210), (820, 270)], CTRL, 2.5)
    f.lines(830, 236, ["BUS-READY: high, so", "-BUS-EN lets the", "pipeline drive"], size=11.5, color=CTRL)
    # 3: onto the bus
    f.wire([(30, 530), (1210, 530)], CTRL, 3, arrow=None)
    f.text(40, 552, "the bus: the control lines", size=12, color=CTRL)
    f.wire([(640, 394), (640, 404), (760, 404), (760, 530)], CTRL, 2.5, arrow=None)
    f.dot(760, 530, CTRL)
    f.badge(785, 500, 3, CTRL)
    f.lines(560, 512, ["when CNT-CLK rises"], size=11.5, color=CTRL)
    # the ALU card
    f.rect(930, 270, 280, 210, stroke=INK, fill=PAPER, rx=10)
    f.text(946, 294, "ALU card", size=15, weight="bold")
    f.badge(960, 326, 4, CTRL)
    f.lines(980, 320, ["-AC-RD low: it puts the", "accumulator on DATA0-7"], size=12)
    f.lines(980, 366, ["ALU0-3 = 4: it answers", "\"is that byte zero?\"", "on BR-COND"], size=12)
    f.wire([(1070, 530), (1070, 480)], CTRL, 2.5)
    f.dot(1070, 530, CTRL)
    # BR-COND back to the branch latch
    f.wire([(930, 450), (720, 450)], CTRL, 2.5)
    f.text(860, 442, "BR-COND", size=11.5, color=CTRL, weight="bold")
    f.lines(24, 586, ["Every step goes round the same way; only the address and the word change. BR-TEST, also set in this word, lets",
                      "the branch latch on the logic card take the ALU card's answer."], size=12.5, gap=19)
    f.save(P("one-step.svg"))


def photos():
    """The card's photos from media/, smaller and with their metadata left out."""
    from PIL import Image, ImageOps
    for src, dst, w in (("sequencer memory v2.1 top.jpeg", "v2.1-photo.jpg", 1100),
                        ("sequencer top.jpeg", "on-the-logic-card-photo.jpg", 1000)):
        im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", src))).convert("RGB")
        im.thumbnail((w, w * 2))
        clean = Image.new("RGB", im.size)
        clean.paste(im)
        clean.save(P(dst), "JPEG", quality=85, optimize=True)



def render():
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v2.1-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2,
                  font_px=20, turn=0)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "seqmem")
    one_step()
    photos()
    block_diagram()
    store_layout()
    two_modes()
    boot_timeline()
    copy_one_word()
    download()
    run_timing()
    panel()
    if os.path.exists(RENDER):
        render()
