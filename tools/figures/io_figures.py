# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/io-how-it-works.md: the I/O card V1.1 drawn for a hobbyist or a builder who has never
seen the YACC1.

    python3 tools/figures/io_figures.py      writes docs/cards/images/io-*.svg and the tinted render

Every fact drawn here is from docs/cards/io.md, the V1.1 board (hardware/cards/io/kicad/v1.1/io-v1.1.kicad_pcb), the
V1.2 design (hardware/cards/io/kicad/v1.2), firmware/monitor/monitor.asm (the UART routines), the microcode loaded in
the machine (`make keephold`, for the worked examples: OUTI P0 $70, OUTA P1 $61, INP P1 $91), the monitor's uartout and uartin and the photo
media/io v1.1 top.jpeg (the parts fitted, the IO-ADDR, DATA-ADDR and INT headers).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(decode="grey", latch="violet", uart="teal", lights="orange", switches="yellow", lcd="pink", line="brown")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "io", "kicad", "v1.1", "io-v1.1.kicad_pcb")
RENDER = os.path.join(OUT, "io-v1.1-render-top.png")
P = lambda n: os.path.join(OUT, "io-" + n)

GROUPS = {
    "decode": ["IC5", "IC8", "IC6", "IC7", "IC11", "RN2", "IO-ADDR0", "DATA-ADDR0", "IO-ADDR-HL0"],
    "latch": ["IC10"],
    "uart": ["IC1", "Y1", "IC2", "C1", "C2", "C3", "C4", "JP1", "J1"],
    "lights": ["IC4", "IC9", "HI0", "LO0"] + ["UNK%d" % i for i in range(8)] + ["R%d" % i for i in range(3, 11)],
    "switches": ["IC3"] + ["S%d" % i for i in range(8)],
    "lcd": ["X2", "TM1"],
    "line": ["IN0", "INPUT0", "OUT0", "R1", "INT0"],
    "tag": ["PWR0"],
}
TAGS = {"PWR0": "PWR", "IC10": "IC10 control latch", "IC1": "IC1 UART", "X2": "X2 LCD", "J1": "J1 DB9",
        "HI0": "HI", "LO0": "LO", "OUT0": "OUT", "IN0": "IN",
        "DATA-ADDR0": "DATA-ADDR", "IO-ADDR0": "IO-ADDR", "IO-ADDR-HL0": "IO-ADDR-HL", "INT0": "INT", "INPUT0": "INPUT"}
NO_TAG = set(["UNK%d" % i for i in range(8)] + ["R%d" % i for i in range(1, 11)] + ["S%d" % i for i in range(8)]
             + ["C1", "C2", "C3", "C4"])
LEGEND = [("decode", "port decode and strobes"), ("latch", "control latch (P0)"), ("uart", "serial port"),
          ("lights", "LEDs and hex displays"), ("switches", "switches"), ("lcd", "LCD"),
          ("line", "IN, OUT and INT")]


# ---------------------------------------------------------------------------------------------------------------
def block_diagram():
    f = Figure(1300, 940, "Block diagram of the I/O card V1.1")
    f.title_block("Inside the I/O card",
                  "Green is data, red control. Six chips sit straight on the bus's data lines: V1.1 has no data buffer.")
    f.rect(24, 100, 70, 810, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(64, 505, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    f.wire([(94, 140), (1270, 140)], DATA, 4, arrow=None)
    f.text(110, 130, "DATA0-7", size=13, color=DATA, weight="bold")
    xs = [110, 304, 498, 692, 886, 1080]
    devs = [("uart", "IC1 TL16C550", "the UART (a 16550)", "both"),
            ("switches", "IC3 74HC244", "switches S0-S7", "up"),
            ("lights", "IC4 74LS273", "LEDs 0-7", "down"),
            ("lights", "IC9 74LS273", "two TIL311 hex digits", "down"),
            ("lcd", "X2 HD44780", "16 x 2 LCD", "down"),
            ("latch", "IC10 74LS273", "the control latch (P0)", "down")]
    for x, (k, ref, what, d) in zip(xs, devs):
        f.chip(x, 190, 180, 96, k, ref, what, "CS0 = P1, CS1 = UART-CS" if k == "uart" else None, size=12.5)
        arrow = {"both": "both", "up": "start", "down": "end"}[d]
        f.wire([(x + 90, 140), (x + 90, 190)], DATA, 3, arrow=arrow)
        f.dot(x + 90, 140, DATA)
    # the gates under the devices
    gates = [(304, "IC6B: NAND", "IO-RD, P1, SW-LED", "enable"),
             (498, "IC6A: NAND", "IO-WR, P1, SW-LED", "clock"),
             (692, "IC11A: NAND", "IO-WR, P1, TIL311", "clock"),
             (886, "IC6C: NAND, IC7A", "IO-WR, P1, LCD-EN", "E (inverted)"),
             (1080, "IC7B: NAND", "IO-WR, P0", "clock")]
    for x, a, b, c in gates:
        f.chip(x, 330, 180, 74, "decode", a, b, c, size=11.5)
        f.wire([(x + 90, 330), (x + 90, 286)], CTRL, 2)
    # the UART's own select, and its serial line
    f.chip(110, 340, 140, 64, "uart", "IC2 232, JP1, J1", "RS-232, DB9", "to the Mac", size=11.5)
    f.wire([(160, 286), (160, 340)], DATA, 2.2, arrow="both")
    f.wire([(270, 556), (270, 300), (240, 300), (240, 286)], CTRL, 2)
    # the rails
    rails = [(460, "IO-RD, IO-WR"), (490, "P1 addressed"), (520, "P0 addressed"), (550, "the latch's bits")]
    for y, lab in rails:
        f.wire([(110, y), (1280, y)], CTRL, 2, arrow=None)
        f.text(112, y - 5, lab, size=10.5, color=CTRL, weight="bold")
    def tap(x, ys, bottom):
        f.wire([(x, 404), (x, bottom)], CTRL, 1.6, arrow=None)
        for y in ys: f.dot(x, y, CTRL)
    for x, a, b, c in gates:
        if x == 1080:
            tap(x + 90, (460, 520), 520)
        else:
            tap(x + 90, (460, 490, 550), 550)
    for y in (460, 490, 550): f.dot(270, y, CTRL)
    # IC10's bits back down to the bits rail
    f.wire([(1260, 238), (1284, 238), (1284, 550), (1280, 550)], CTRL, 2, arrow=None)
    f.text(1262, 230, "bits", size=10.5, color=CTRL)
    # the decode row
    f.chip(170, 620, 210, 84, "decode", "IC5 74HC138", "port decode", "IO-ADDR0-2; IO-ADDR3 by a strap", size=11.5)
    f.wire([(94, 662), (170, 662)], CTRL, 2.5)
    f.text(100, 654, "IO-ADDR0-3", size=10.5, color=CTRL)
    f.chip(410, 620, 210, 84, "decode", "IO-ADDR, DATA-ADDR", "jumpers: which port", "P0 = control, P1 = data", size=11.5)
    f.wire([(380, 662), (410, 662)], CTRL, 2.5)
    f.text(386, 654, "8", size=10.5, color=CTRL)
    f.chip(650, 620, 230, 84, "decode", "IC8E, IC7D", "inverters: low to high", "P1 and P0 addressed", size=11.5)
    f.wire([(620, 662), (650, 662)], CTRL, 2.5)
    f.wire([(680, 620), (680, 490)], CTRL, 2)
    f.dot(680, 490, CTRL)
    f.wire([(730, 620), (730, 520)], CTRL, 2)
    f.dot(730, 520, CTRL)
    f.chip(920, 620, 250, 84, "decode", "IC8A-D 7416, RN2", "open-collector inverters", "-IO-RD, -IO-WR, -RESET", size=11.5)
    f.wire([(94, 740), (1045, 740), (1045, 704)], CTRL, 2.5)
    f.text(110, 732, "-IO-RD, -IO-WR, -RESET", size=11, color=CTRL)
    f.wire([(1045, 620), (1045, 460)], CTRL, 2)
    f.dot(1045, 460, CTRL)
    # IN, OUT, -INT
    f.area(700, 780, 560, 120, "line", rx=8, sw=2)
    f.text(716, 804, "IN, OUT, -INT: three single bus lines, not ports", size=13, weight="bold")
    f.lines(716, 830, ["IN switch -> INPUT header -> bus IN (C26), tested by BRINH and BRINL on the ALU card",
                       "bus OUT (C27) -> OUT LED; the sequencer logic card sets OUT with ON and OFF",
                       "UART INT -> INT header -> IC8F -> bus -INT (C13)"], size=11.5, gap=19)
    for i, (y, lab) in enumerate([(810, "IN (C26)"), (840, "OUT (C27)"), (870, "-INT (C13)")]):
        f.wire([(700, y), (94, y)] if i != 1 else [(94, y), (700, y)], CTRL, 2)
        f.text(110, y - 5, lab, size=11, color=CTRL)
    f.save(P("block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
def ports():
    f = Figure(1240, 640, "The two ports: P0 chooses a device, P1 talks to it")
    f.title_block("Two ports: choose on P0, then transfer on P1",
                  "Write P0 to choose a device; P1 then reaches that device until P0 is written again.")
    bits = [("7", "TIL311", "lights"), ("6", "UART-CS", "uart"), ("5", "UART-A2", "uart"), ("4", "UART-A1", "uart"),
            ("3", "UART-A0", "uart"), ("2", "LCD-RS", "lcd"), ("1", "LCD-EN", "lcd"), ("0", "SW-LED", "switches")]
    x0, y0 = 60, 110
    f.text(x0, y0 - 10, "The byte written to P0 (IC10)", size=14, weight="bold")
    for i, (b, n, k) in enumerate(bits):
        x = x0 + i * 92
        f.area(x, y0, 86, 60, k, rx=5)
        f.text(x + 43, y0 + 24, "bit " + b, size=12, anchor="middle", color=MUTED)
        f.text(x + 43, y0 + 46, n, size=12, anchor="middle", weight="bold", mono=True)
    rows = [
        ("switches", "bit 0 set", "INP P1 reads the switches; OUTA P1 lights the LEDs", "OUTI P0,$01"),
        ("lcd", "bit 1 set (bit 2: 0 = command, 1 = character)", "OUTA P1 sends a byte to the LCD", "OUTI P0,$06"),
        ("uart", "bit 6 set, bits 3-5 = register 0-7", "INP P1 / OUTA P1 read or write that UART register",
         "OUTI P0,$68"),
        ("lights", "bit 7 set", "OUTA P1 shows the byte on the two hex digits", "OUTI P0,$80"),
    ]
    y = 220
    f.text(60, y, "Set one device bit:", size=13, color=MUTED, weight="bold")
    f.text(520, y, "then P1 reaches:", size=13, color=MUTED, weight="bold")
    f.text(1060, y, "for example", size=13, color=MUTED, weight="bold")
    for i, (k, when, what, ex) in enumerate(rows):
        yy = y + 18 + i * 66
        f.area(60, yy, 1150, 52, k, rx=6)
        f.text(76, yy + 32, when, size=13, weight="bold")
        f.text(520, yy + 32, what, size=13)
        f.text(1060, yy + 32, ex, size=13, mono=True)
    f.lines(60, 520, ["The bits are flags, not a number: nothing stops two being set at once. Set exactly one device bit.",
                      "With SWITCH-LED and UART-CS both set, a read of P1 would have the switch buffer and the UART driving the bus together.",
                      "Which ports are the control and the data port is set by two jumpers (section 9); the monitor and Y1/OS use P0 and P1."],
            size=13, gap=22)
    f.save(P("ports.svg"))


# ---------------------------------------------------------------------------------------------------------------
def write_timing():
    f = Figure(1060, 600, "The timing of a write to the I/O card: OUTA P1, steps 5 to 7")
    f.title_block("A write: the device takes the byte as -IO-WR ends",
                  "OUTA P1's steps 5-7, with SWITCH-LED set in the control latch. One microcode step = 2 µs at 1 MHz.")
    t = Timing(f, 24, 120, 260, row_h=58, name_w=190)
    t.steps(3, ["set-up (step 5)", "strobe (step 6)", "hold (step 7)"], 104, 500)
    t.signal("IO-ADDR0-3", [(0, 3, "bus")], CTRL, note=("1: P1, the data port", 0.1))
    t.signal("DATA0-7", [(0, 3, "bus")], DATA, note=("the accumulator, from the ALU card (steps 3-8)", 0.1))
    t.signal("-IO-WR", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL)
    t.signal("IC4 clock", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL, note=("IC6A: NAND(IO-WR, P1, SWITCH-LED)", 2.05))
    y, hi, lo = t.signal("LEDs", [(0, 2.02, "bus"), (2.02, 3, "bus")], INK)
    f.text(t.X(1), (hi + lo) / 2 + 5, "the last byte", size=12, anchor="middle")
    f.text(t.X(2.5), (hi + lo) / 2 + 5, "the new byte", size=12, anchor="middle", weight="bold")
    f.wire([(t.X(2), 510), (t.X(2), 420)], CTRL, 2.5)
    f.lines(t.X(2) - 10, 528, ["The trailing (rising) edge: the 74LS273 takes", "DATA0-7 here, so the byte must stay a step longer."],
            size=13, weight="bold", color=CTRL, anchor="end")
    t.key(24, 580)
    f.save(P("write-timing.svg"))


# ---------------------------------------------------------------------------------------------------------------
def read_timing():
    f = Figure(1140, 600, "The timing of a read from the I/O card: INP P1, steps 4 to 7")
    f.title_block("A read: the card has one step to put its byte on the bus",
                  "INP P1's steps 4-7, with SWITCH-LED set. One microcode step = 2 µs at 1 MHz.")
    t = Timing(f, 24, 120, 220, row_h=58, name_w=190)
    t.steps(4, ["step 4", "step 5", "step 6", "step 7"], 104, 500)
    t.signal("IO-ADDR0-3", [(0, 4, "bus")], CTRL, note=("1: P1", 0.1))
    t.signal("-IO-RD", [(0, 1, 1), (1, 4, 0)], CTRL, note=("low from step 5 to the end of the record", 1.05))
    t.signal("DATA0-7", [(0, 1, "z"), (1, 1.15, "x"), (1.15, 4, "bus")], DATA, note=("the switches, through IC3", 1.2))
    t.signal("-AC-LD", [(0, 2, 1), (2, 3, 0), (3, 4, 1)], CTRL, note=("on the ALU card", 3.05))
    y, hi, lo = t.signal("accumulator", [(0, 2.02, "bus"), (2.02, 4, "bus")], INK)
    f.text(t.X(1), (hi + lo) / 2 + 5, "old value", size=12, anchor="middle")
    f.text(t.X(3), (hi + lo) / 2 + 5, "the switches", size=12, anchor="middle", weight="bold")
    f.path("M%g,%g L%g,%g" % (t.X(1), 470, t.X(2), 470), CTRL, 2.5, arrow="both")
    f.text(t.X(1.5), 462, "2 µs", size=13, anchor="middle", color=CTRL, weight="bold")
    f.lines(t.X(0), 520, ["The accumulator takes the byte at the leading edge of -AC-LD, one step after -IO-RD falls.",
                          "The switch buffer and the UART need a small part of that step to put their byte on the bus."],
            size=13, weight="bold", color=CTRL)
    t.key(24, 580)
    f.save(P("read-timing.svg"))


# ---------------------------------------------------------------------------------------------------------------
def uart():
    f = Figure(1240, 640, "Talking to the 16550 UART through P0 and P1")
    f.title_block("The serial port: eight registers behind one data port",
                  "The register number goes in bits 3-5 of P0, with UART-CS (bit 6). Then P1 reads or writes that register.")
    regs = [("0", "receive / transmit byte", "$40"), ("1", "interrupt enable", "$48"), ("2", "interrupt id / FIFO control", "$50"),
            ("3", "line control (bit 7: divisor access)", "$58"), ("4", "modem control", "$60"), ("5", "line status", "$68"),
            ("6", "modem status", "$70"), ("7", "scratch", "$78")]
    f.text(24, 104, "register", size=12.5, color=MUTED, weight="bold")
    f.text(110, 104, "what it is", size=12.5, color=MUTED, weight="bold")
    f.text(430, 104, "P0 byte", size=12.5, color=MUTED, weight="bold")
    for i, (r, what, b) in enumerate(regs):
        y = 116 + i * 40
        f.area(24, y, 480, 34, "uart" if r in ("0", "5") else "off", rx=5)
        f.text(44, y + 23, r, size=14, weight="bold", mono=True)
        f.text(110, y + 23, what, size=13)
        f.text(430, y + 23, b, size=13, mono=True, weight="bold")
    f.text(24, 460, "With bit 7 of the line control set, registers 0 and 1", size=12.5, color=MUTED)
    f.text(24, 478, "hold the baud-rate divisor instead.", size=12.5, color=MUTED)
    # send a byte
    def loop(x, title, code):
        f.text(x, 104, title, size=14, weight="bold")
        for i, (c, n) in enumerate(code):
            y = 118 + i * 34
            f.rect(x, y, 128, 28, stroke=INK, fill="#f6f8fa", rx=5)
            f.text(x + 10, y + 19, c, size=12, mono=True, weight="bold")
            f.text(x + 138, y + 19, n, size=11.5)
    loop(540, "Sending (the monitor's uartout)",
         [("PUSH", "keep the byte"), ("OUTI P0,$68", "register 5: line status"), ("INP P1", "read it"),
          ("ANDI $40", "bit 6: transmitter empty?"), ("BRZ back", "not yet: ask again"), ("POP", "the byte again"),
          ("OUTI P0,$40", "register 0"), ("OUTA P1", "the byte goes out")])
    loop(900, "Receiving (uartin, its UART part)",
         [("OUTI P0,$68", "register 5: line status"), ("INP P1", "read it"), ("ANDI $01", "bit 0: a byte arrived?"),
          ("BRZ back", "not yet: ask again"), ("OUTI P0,$40", "register 0"), ("INP P1", "the byte, in AC")])
    for x0, n in ((540, 1), (900, 0)):
        ya, yb = 118 + (4 if n else 3) * 34 + 14, 118 + n * 34 + 14
        f.path("M%g,%g C%g,%g %g,%g %g,%g" % (x0, ya, x0 - 26, ya, x0 - 26, yb, x0, yb), CTRL, 2, arrow="end")
    f.text(540, 420, "Start-up sets the divisor to 3 and the format to 8 data bits, no parity, 1 stop bit:", size=12.5)
    f.text(540, 440, "1.8432 MHz / 16 / 3 = 38400 baud. (The oscillator's marking is not legible in the photo;", size=12.5)
    f.text(540, 460, "1.8432 MHz is what the working 38400 baud implies.)", size=12.5)
    # the line
    y = 530
    boxes = [(24, "IC1 UART", "TX and RX, logic levels"), (284, "IC2 232", "to RS-232 levels"),
             (544, "JP1", "straight or crossed"), (804, "J1 DB9", "pin 2, pin 3; pin 5 ground"),
             (1064, "the Mac", "a USB serial adapter")]
    for i, (bx, a, b) in enumerate(boxes):
        f.area(bx, y, 170, 70, "uart" if i < 4 else "off", rx=6)
        f.text(bx + 85, y + 28, a, size=13, anchor="middle", weight="bold")
        f.text(bx + 85, y + 50, b, size=11, anchor="middle")
        if i < 4:
            f.wire([(bx + 170, y + 35), (bx + 260, y + 35)], DATA, 2.5, arrow="both")
    f.save(P("uart.svg"))


# ---------------------------------------------------------------------------------------------------------------
def header(f, x, y, cols, rows, caps, w=26):
    """A pin header drawn as standing: cols across, rows down; caps = list of ((c, r), (c, r)) pairs."""
    for c in range(cols):
        for r in range(rows):
            f.rect(x + c * w, y + r * w, 18, 18, stroke=INK, fill="#d1d5db", rx=3)
    for (c1, r1), (c2, r2) in caps:
        xa, ya = x + min(c1, c2) * w - 4, y + min(r1, r2) * w - 4
        f.rect(xa, ya, abs(c2 - c1) * w + 26, abs(r2 - r1) * w + 26, stroke=INK, fill="none", sw=2.5, rx=5)


def jumpers():
    f = Figure(1268, 560, "The headers and jumpers of the I/O card V1.1")
    f.title_block("Jumpers: which ports, which serial wiring, interrupts",
                  "Drawn with the card standing, as in the photo. The positions are read from the photo, except where it says not recorded.")
    cards = [
        (24, "IO-ADDR and DATA-ADDR (2 x 8)", ["One jumper each: the port the", "card answers as control port, and", "as data port. The photo shows",
                                                 "IO-ADDR on P0 and DATA-ADDR on P1."]),
        (334, "IO-ADDR-HL (2 x 3)", ["Two jumpers: the card decodes", "P0-P7 or P8-P15. In the machine", "the low half: the console works",
                                     "on P0 and P1."]),
        (644, "JP1 (2 x 3)", ["Two jumpers: the card's TX on DB9", "pin 2 (straight) or pin 3 (crossed).", "Both are fitted; which way",
                              "cannot be read from the photo."]),
        (954, "INPUT and INT (1 x 2)", ["INPUT joins the IN switch to the", "bus line IN: fitted (BRINH works).", "INT joins the UART's interrupt",
                                         "to -INT: open in the photo."]),
    ]
    for x, t, rows in cards:
        f.rect(x, 90, 290, 440, stroke=RULE, fill=PAPER, rx=10)
        f.text(x + 16, 118, t, size=14, weight="bold")
        f.lines(x + 16, 400, rows, size=12, gap=18)
    # IO-ADDR / DATA-ADDR: 2 cols x 8 rows; port 0 at the bottom of IO-ADDR, port 1 next one up on DATA-ADDR
    header(f, 60, 150, 2, 8, [((0, 7), (1, 7))])
    header(f, 190, 150, 2, 8, [((0, 6), (1, 6))])
    f.text(83, 368, "IO-ADDR", size=11, anchor="middle", weight="bold")
    f.text(213, 368, "DATA-ADDR", size=11, anchor="middle", weight="bold")
    f.text(124, 344, "P0", size=11, color=CTRL, weight="bold")
    f.text(254, 318, "P1", size=11, color=CTRL, weight="bold")
    f.text(124, 160, "P7", size=11, color=MUTED)
    # IO-ADDR-HL: 2 cols x 3 rows, jumpers on pins 3-5 and 4-6 (the upper two rows)
    header(f, 440, 170, 2, 3, [((0, 0), (0, 1)), ((1, 0), (1, 1))])
    f.lines(510, 186, ["pins 5, 6", "pins 3, 4", "pins 1, 2 (H)"], size=11, color=MUTED, gap=26)
    f.text(440, 280, "3-5 and 4-6: P0-P7", size=12, weight="bold")
    f.text(440, 300, "1-3 and 2-4: P8-P15", size=12, color=MUTED)
    # JP1: the two settings
    header(f, 680, 170, 2, 3, [((0, 0), (0, 1)), ((1, 0), (1, 1))])
    header(f, 800, 170, 2, 3, [((0, 1), (0, 2)), ((1, 1), (1, 2))])
    f.text(700, 270, "3-5, 4-6", size=11.5, anchor="middle")
    f.text(700, 288, "crossed", size=11.5, anchor="middle", color=MUTED)
    f.text(820, 270, "1-3, 2-4", size=11.5, anchor="middle")
    f.text(820, 288, "straight", size=11.5, anchor="middle", color=MUTED)
    f.text(760, 330, "not recorded", size=12.5, anchor="middle", color=CTRL, weight="bold")
    # INPUT and INT
    header(f, 990, 180, 2, 1, [((0, 0), (1, 0))])
    f.text(1060, 194, "INPUT: fitted", size=12, weight="bold")
    header(f, 990, 250, 2, 1, [])
    f.text(1060, 264, "INT: open", size=12, weight="bold")
    f.save(P("jumpers.svg"))


# ---------------------------------------------------------------------------------------------------------------
def v12():
    f = Figure(1240, 560, "What the I/O card V1.2 changes")
    f.title_block("V1.2: a data buffer and a clock",
                  "Designed 2026-11-18, ordered 2026-12-02, not built yet. To software it is the V1.1 card, plus the clock on P6 and P7.")
    for i, (x, t) in enumerate([(24, "V1.1 (in the machine)"), (634, "V1.2")]):
        f.rect(x, 90, 582, 440, stroke=RULE, fill=PAPER, rx=10)
        f.text(x + 16, 118, t, size=15, weight="bold")
        f.rect(x + 20, 140, 50, 360, stroke=INK, fill="#f6f8fa", rx=6)
        f.text(x + 45, 320, "the bus", size=12, anchor="middle", weight="bold", rotate=-90)
    # V1.1: every device on DATA
    f.wire([(94, 180), (590, 180)], DATA, 3.5, arrow=None)
    f.text(104, 172, "DATA0-7", size=12, color=DATA, weight="bold")
    for j, n in enumerate(["UART", "switches", "LEDs", "TIL311", "LCD"]):
        x = 110 + j * 96
        f.area(x, 220, 86, 50, "lights" if n in ("LEDs", "TIL311") else ("uart" if n == "UART" else ("lcd" if n == "LCD" else "switches")), rx=5)
        f.text(x + 43, 250, n, size=12, anchor="middle", weight="bold")
        f.wire([(x + 43, 180), (x + 43, 220)], DATA, 2, arrow=None)
    f.lines(110, 320, ["Six chips on each data line (the control latch too).", "The INT header sits before IC8's gate:",
                       "left open, the gate pulls -INT low."], size=12.5, gap=20)
    # V1.2: buffer, ID0-7, clock
    f.chip(730, 150, 130, 70, "decode", "IC12 74LS245", "data buffer", None, size=12)
    f.wire([(860, 185), (1200, 185)], DATA, 3.5, arrow=None)
    f.text(870, 176, "ID0-7, the card's own lines", size=12, color=DATA, weight="bold")
    for j, n in enumerate(["UART", "panel", "LCD", "clock"]):
        x = 880 + j * 82
        k = {"UART": "uart", "panel": "lights", "LCD": "lcd", "clock": "off"}[n]
        f.area(x, 230, 78, 50, k, rx=5)
        f.text(x + 39, 260, n, size=12, anchor="middle", weight="bold")
        f.wire([(x + 39, 185), (x + 39, 230)], DATA, 2, arrow=None)
    f.wire([(704, 185), (730, 185)], DATA, 3, arrow="both")
    f.lines(724, 320, ["One chip on each bus data line: the buffer.", "IC15, a DS12885 clock with a CR2032 cell, on P6 and P7.",
                       "The INT jumper after the gate: open, -INT is free.", "JP10: decode always, or only while -BUS-EN is low.",
                       "The DB9 at the front edge; 218 mm, four layers."], size=12.5, gap=20)
    f.save(P("v12.svg"))


# ---------------------------------------------------------------------------------------------------------------
def photo():
    """The card's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "io v1.1 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size)
    clean.paste(im)
    clean.save(P("v1.1-photo.jpg"), "JPEG", quality=85, optimize=True)


def render():
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.1-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=20)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "io")
    block_diagram()
    ports()
    photo()
    write_timing()
    read_timing()
    uart()
    jumpers()
    v12()
    if os.path.exists(RENDER):
        render()
