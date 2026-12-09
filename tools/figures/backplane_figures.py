# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/backplane-how-it-works.md: the YACC1's backplane V2.0 and its bus, drawn for a hobbyist
or a builder who has never seen the YACC1.

    python3 tools/figures/backplane_figures.py      writes docs/cards/images/backplane-*

Every fact drawn here is from docs/cards/backplane.md, docs/system/BUS.md (the pin table, from the Bus V3.2
template), the V2.0 board (hardware/bus/backplane/kicad/v2.0/backplane-v2.0.kicad_pcb: the outline and the places of
X1-X8, C1-C8, R1, the LED and the power pads), its KiCad render (reports/backplane-v2.0-top.png) and the photo
media/system1-cropped.jpeg (cards standing in the backplane).
"""
import math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine  # noqa: E402

# the board's areas and their colours (the key of the page's first table)
name_areas(sockets="grey", power="yellow")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "bus", "backplane", "kicad", "v2.0", "backplane-v2.0.kicad_pcb")
P = lambda n: os.path.join(OUT, "backplane-" + n)


def footprints():
    """{reference: (x, y, angle)} of the board's parts, and the outline's corners, from the board file."""
    s = open(PCB, encoding="utf-8").read()
    parts = {}
    for p in s.split("\n\t(footprint ")[1:]:
        at = re.search(r"\n\t\t\(at ([\d.-]+) ([\d.-]+)\s*([\d.-]*)\)", p)
        ref = re.search(r'\(property "Reference" "([^"]+)"', p)
        if at and ref:
            parts[ref.group(1)] = (float(at.group(1)), float(at.group(2)), float(at.group(3) or 0))
    pts = []
    for blk in re.findall(r'\(gr_line(.*?)\(layer "Edge.Cuts"\)', s, re.S):
        pts += [(float(a), float(b)) for a, b in re.findall(r"\((?:start|end) ([\d.-]+) ([\d.-]+)\)", blk)]
    return parts, pts


def top_view():
    parts, pts = footprints()
    f = Figure(1240, 640, "The backplane V2.0 seen from above")
    f.title_block("The backplane V2.0 from above: eight sockets, one on each side",
                  "Drawn to scale from the board file: an octagon 304.8 mm (12 inches) across. The cards stand in the sockets.")
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    sc, ox, oy = 1.62, 60, 96
    X = lambda x: ox + (x - x0) * sc
    Y = lambda y: oy + (y - y0) * sc
    # the outline: the hull of the edge points, in angle order around the centre
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    hull = sorted(set((round(x, 2), round(y, 2)) for x, y in pts), key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    s, fill = "#1f2328", "#ecfdf5"
    f.path("M" + " L".join("%g,%g" % (X(x), Y(y)) for x, y in hull) + " Z", s, 2, fill=fill)
    st, fl = AREA["sockets"]
    for n in range(1, 9):
        x, y, a = parts["X%d" % n]
        # a socket: 90 mm long (the DIN 41612's body), 10 mm deep, along its side of the octagon
        L, D = 90, 10
        t = math.radians(-a)
        ux, uy = math.cos(t + math.pi / 2), math.sin(t + math.pi / 2)    # along the socket
        vx, vy = -uy, ux                                                  # across it
        c = [(x + ux * L / 2 + vx * D / 2, y + uy * L / 2 + vy * D / 2), (x - ux * L / 2 + vx * D / 2, y - uy * L / 2 + vy * D / 2),
             (x - ux * L / 2 - vx * D / 2, y - uy * L / 2 - vy * D / 2), (x + ux * L / 2 - vx * D / 2, y + uy * L / 2 - vy * D / 2)]
        f.path("M" + " L".join("%g,%g" % (X(px), Y(py)) for px, py in c) + " Z", st, 2, fill=fl)
        # the label, a little towards the centre
        lx, ly = x + (cx - x) * 0.17, y + (cy - y) * 0.17
        f.text(X(lx), Y(ly) + 5, "X%d" % n, size=14, anchor="middle", weight="bold")
        # pin A1: the footprint's pad A1 at (-2.54, -39.37), turned by the footprint's angle
        th = math.radians(a)
        px, py = -2.54, -39.37
        ax, ay = x + px * math.cos(th) + py * math.sin(th), y - px * math.sin(th) + py * math.cos(th)
        f.dot(X(ax), Y(ay), INK, r=3.5)
    ps, pf = AREA["power"]
    for ref, label, dx in (("UNK5V0", "+5 V", 1), ("GND0", "GND", -1)):
        x, y, _ = parts[ref]
        f.dot(X(x), Y(y), ps, r=7); f.dot(X(x), Y(y), pf, r=4)
    x, y, _ = parts["UNK5V0"]
    f.text(X(x) + 14, Y(y) + 4, "+5 V and GND pads", size=12, color=ps, weight="bold")
    for n in range(1, 9):
        x, y, _ = parts["C%d" % n]
        f.dot(X(x), Y(y), ps, r=6); f.dot(X(x), Y(y), pf, r=3.5)
    x, y, _ = parts["PWR0"]
    f.dot(X(x), Y(y), ps, r=6); f.dot(X(x), Y(y), pf, r=3.5)
    f.wire([(X(x), Y(y) + 6), (X(x), 614)], ps, 1.2, arrow=None)
    f.text(X(x) + 6, 618, "the PWR LED, and R1 beside it", size=11.5, color=ps, weight="bold")
    x, y, _ = parts["R1"]
    f.rect(X(x) - 6, Y(y) - 3, 12, 6, stroke=ps, fill=pf, rx=1.5, sw=1.5)
    # the text beside it
    tx = 620
    f.lines(tx, 120, ["Every socket's 96 pins are wired to the same", "pins of the other seven: pin A3 of X1 to pin A3",
                      "of X2 ... X8, and so on. 84 pins carry signals,", "12 carry power (six +5 V, six ground).", "",
                      "There is no logic on the board: no buffers,", "no pull-up resistors, no clock.", "",
                      "Power comes in on two wire pads (+5 V and", "GND). Each socket has an electrolytic", "capacitor beside it, C1-C8 (the dots);",
                      "the PWR LED, with R1, shows the board has power.", "",
                      "Which card stands in which socket does not", "matter to the bus: every socket is the same.",
                      "The numbers X1-X8 follow no order round the ring.", "",
                      "The black dot on each socket is pin A1: row A is", "on the inside of the ring, row C on the outside.",
                      "The board itself is printed BUS BOARD V2.0."],
            size=13.5, gap=21)
    f.save(P("top-view.svg"))


# the pins, from docs/system/BUS.md section 3
def pin_table():
    A = {1: "GND", 2: "+5 V (VCC)", 31: "+5 V (VCC)", 32: "GND"}
    B = dict(A); C = dict(A)
    for i in range(16): A[3 + i] = "ADDR%d" % i
    for i in range(12): A[19 + i] = "DATA%d" % i
    for i in range(4): B[3 + i] = "DATA%d" % (12 + i)
    names_b = ["-REG-FUNC-RD", "-REG-FUNC-LD"] + ["REG-RD-ID%d" % i for i in range(4)] + ["REG-LD-ID%d" % i for i in range(4)] + \
              ["-REG-RD-LO", "-REG-LD-LO", "-REG-RD-HI", "-REG-LD-HI", "-REG-DN", "-REG-UP", "-MEM-RD", "-MEM-WR", "-IO-RD",
               "-IO-WR", "-TMP-REG-RD0", "-TMP-REG-LD0", "-TMP-REG-RD1", "-TMP-REG-LD1"]
    for i, n in enumerate(names_b): B[7 + i] = n
    names_c = ["ADDR-REG-ID%d" % i for i in range(4)] + ["IO-ADDR%d" % i for i in range(4)] + \
              ["-IO-ADDR-LD", "-VMA", "-INT", "-INTA", "-ALU-FUNC"] + ["ALU%d" % i for i in range(4)] + \
              ["-AC-LD-INV", "-AC-RD", "-AC-LD", "-SR-LD", "BR-COND", "-HL-SWAP", "IN", "OUT", "-BUS-EN", "-RUN", "-RESET"]
    for i, n in enumerate(names_c): C[3 + i] = n
    return {"A": A, "B": B, "C": C}


def kind(name):
    if name in ("GND", "+5 V (VCC)"): return "power"
    if name.startswith("ADDR") and not name.startswith("ADDR-REG"): return "addr"
    if name.startswith("DATA"): return "data"
    return "ctrl"


NOT_SEQ = {"-INT": "I/O", "IN": "I/O", "BR-COND": "ALU"}   # control lines a card other than the sequencer drives
UNUSED = {"-IO-ADDR-LD", "-INTA", "-RUN"}


def pinmap():
    t = pin_table()
    rh, top = 24, 150
    f = Figure(1240, top + 32 * rh + 110, "The 96 pins of the YACC1 bus")
    f.title_block("The bus: 96 pins in three rows, A, B and C",
                  "Every socket and every card has the same pins. The pin assignment has its own version number, V3.2. Blue: address. Green: data. Red: control. Yellow: power.")
    colw, x0 = 390, 40
    colour = {"addr": ADDR, "data": DATA, "ctrl": CTRL}
    FIRST = {("B", 7), ("B", 9), ("B", 17), ("B", 23), ("B", 25), ("B", 27), ("C", 3), ("C", 7), ("C", 12), ("C", 13),
             ("C", 15), ("C", 25), ("C", 26), ("C", 28)}
    for j, row in enumerate("ABC"):
        x = x0 + j * colw
        f.text(x + 150, top - 22, "row " + row, size=15, anchor="middle", weight="bold")
        for n in range(1, 33):
            y = top + (n - 1) * rh
            name = t[row][n]
            k = kind(name)
            if k == "power":
                s, fl = AREA["power"]
                f.rect(x, y, 330, rh - 3, stroke=s, fill=fl, rx=3, sw=1)
                c = INK
            else:
                f.rect(x, y, 330, rh - 3, stroke=colour[k], fill="#ffffff", rx=3, sw=1.2)
                c = colour[k]
            if (row, n) in FIRST:
                f.rect(x - 6, y - 3.5, 342, 2.5, stroke=INK, fill=INK, rx=0, sw=0.5)
            f.text(x + 10, y + 16, "%s%d" % (row, n), size=12, mono=True, color=MUTED)
            f.text(x + 62, y + 16, name, size=12.5, mono=True, weight="bold", color=MUTED if name in UNUSED else c)
            if name in NOT_SEQ:
                f.text(x + 322, y + 16, "from the " + NOT_SEQ[name] + " card", size=11, anchor="end", color=MUTED, italic=True)
            elif name in UNUSED:
                f.text(x + 322, y + 16, "unused", size=11, anchor="end", color=MUTED, italic=True)
    yb = top + 32 * rh + 30
    f.lines(x0, yb, ["A name that starts with \"-\" is active low. Grey names: no card acts on them. Every control line not",
                     "marked is driven by the sequencer logic card; the address lines by the index register cards; the data lines by",
                     "whichever card the sequencer selects in that step (memory, ALU, registers, I/O ...). A dark rule separates the families."], size=13, gap=20)
    f.save(P("pinmap.svg"))


def step_timing():
    f = Figure(1140, 640, "Three microcode steps of a memory write on the bus: set-up, strobe, hold")
    f.title_block("How the bus is timed: three steps of a write",
                  "There is no clock on the bus. Each step is two periods of the sequencer's 1 MHz clock; every control line changes at a step boundary.")
    t = Timing(f, 24, 130, 250, row_h=60, name_w=210)
    t.steps(3, ["step n: set-up", "step n+1: strobe", "step n+2: hold"], 114, 500)
    pieces = []
    for i in range(6):
        pieces.append((i * 0.5, i * 0.5 + 0.25, 1)); pieces.append((i * 0.5 + 0.25, i * 0.5 + 0.5, 0))
    t.signal("the clock", pieces, MUTED, note=("on the sequencer logic card only; not on the bus", 0.02), label_color=INK)
    y, hi, lo = t.signal("control lines", [(0, 1, "bus"), (1, 2, "bus"), (2, 3, "bus")], CTRL)
    for i, w in enumerate(["control word n", "word n+1", "word n+2"]):
        f.text(t.X(i + 0.5), (hi + lo) / 2 + 5, w, size=12, anchor="middle")
    t.signal("ADDR0-15", [(0, 3, "bus")], ADDR, note=("the address, from an index register card, steady for all three steps", 0.05))
    t.signal("DATA0-7", [(0, 3, "bus")], DATA, note=("the byte, from the card the control word selects (the ALU card for STA)", 0.05))
    t.signal("-MEM-WR", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL, note=("one bit of the control word, drawn alone", 0.05))
    f.wire([(t.X(2), 512), (t.X(2), 440)], CTRL, 2.5)
    f.lines(t.X(2) + 8, 530, ["trailing edge: the memory takes the byte here. The", "drivers stay on one more step, because a control",
                              "word that ended the strobe and switched them off", "at once would race the memory."],
            size=12.5, color=CTRL, weight="bold", gap=17)
    f.lines(24, 530, ["Not drawn: a register that takes its data at the", "leading edge of its strobe (the accumulator, -AC-LD)",
                      "needs the data on the bus in the step before."], size=12.5, color=MUTED, gap=17)
    t.key(24, 625)
    f.save(P("step-timing.svg"))


def pictures():
    """The machine's photo, the top cut off (it shows only the shelf), without metadata; and the render,
    images/backplane-v2.0-render-top.png (made by the board's own tools), cropped to the board."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "system1-cropped.jpeg"))).convert("RGB")
    w, h = im.size
    im = im.crop((0, int(h * 0.09), w, h))
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size); clean.paste(im)
    clean.save(P("machine-photo.jpg"), "JPEG", quality=85, optimize=True)
    # the render with its black margin cut away (the board's bounding box plus 3 %)
    r = Image.open(P("v2.0-render-top.png")).convert("RGB")
    x0, y0, x1, y1 = r.convert("L").point(lambda v: 255 if v > 40 else 0).getbbox()
    m = int(0.03 * max(x1 - x0, y1 - y0))
    r = r.crop((max(0, x0 - m), max(0, y0 - m), min(r.width, x1 + m), min(r.height, y1 + m)))
    r.thumbnail((900, 900))
    r.save(P("v2.0-render-crop.png"), optimize=True)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), None, title="The YACC1's cards on the bus")
    top_view()
    pinmap()
    step_timing()
    pictures()
