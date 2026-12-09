#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""print_1to1.py - the 1:1 check print of the YACC1 video card V1.4 (US Letter, portrait; 2026-12-01, from the I/O card
V1.2's print_1to1.py): print it at 100 %, measure its two 100 mm bars, and lay the parts whose fit matters on it before
any order - the keyboard jack (Same Sky MD-60SM, a footprint drawn for this card) and the RCA jack (the V1.0 card's
footprint).

    python3 print_1to1.py <geometry .json> <out .pdf>

The JSON comes from gen_v14.py geom (KiCad's Python reads the board; this script needs only reportlab, which the
system python3 has). build.sh writes video-v1.4-1to1.pdf beside the board on every build.

The sheet shows the board at 1:1, component side up, as the card stands in the backplane: the bus connector X1 at
the bottom, the front edge at the top, so the silkscreen reads upright. Black is the silkscreen as the board has it
(KiCad's own outlines of every text and line); grey is each pad, with its hole at the drilled size in white (a cross
in the holes of 1.5 mm and more; a slot drawn as its own rounded shape); blue is the parts' bodies (the Fab layer);
yellow marks the parts to lay on it, numbered (a part with no body drawn: the box round its pads). Beside the board:
what the board has for each (pins, pitches, holes), measured here from
the pads, to hold against the part or its data sheet. A 100 mm bar across and one down: both must measure 100 mm, or
the print is not 1:1. The foot carries the board file's SHA-256: the same board gives the same PDF, byte for byte.
"""
import sys, json, math
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.pdfgen.canvas import FILL_EVEN_ODD
from reportlab.pdfbase.pdfmetrics import stringWidth

PW, PH = letter                                # 612 x 792 pt = 215.9 x 279.4 mm
L0, B0 = 17.0, 36.0                            # the standing board's bottom left corner on the page, mm
COL = 143.0                                    # the text column beside the board, mm from the left
BLUE = colors.Color(0.10, 0.30, 0.85)
PAD = colors.Color(0.74, 0.74, 0.74)
MARK = colors.Color(1.0, 0.95, 0.62)
CALL = colors.Color(0.85, 0.33, 0.05)
GREY = colors.Color(0.40, 0.40, 0.40)

# the parts to lay on the print: (number, references, what the part is, the side of the board its number stands on,
# the reference its leader goes to)
KEY = [
    (1, ["J2"], "Mini-DIN 6 socket, Same Sky MD-60SM", "r", "J2"),
    (2, ["J3"], "RCA jack, right angle (the V1.0 card's part)", "l", "J3"),
]


def dist(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def facts(n, fps, edge):
    """what the board has for key part n, from its pads and body: the lines of the table"""
    if n == 1:
        f = fps["J2"]
        p = {q["n"]: q for q in f["pads"] if q["n"] != "S"}
        sh = [q for q in f["pads"] if q["n"] == "S"]
        drills = sorted({tuple(sorted(q["drill"])) for q in sh})
        near = min(abs(edge[2] - q["x"]) for q in p.values())
        return ["%d pins, holes %.2f mm" % (len(p), p["1"]["drill"][0]),
                "pins 1-2 %.2f mm, 3-4 %.2f mm, 5-6 %.2f mm apart" % (dist(p["1"], p["2"]), dist(p["3"], p["4"]),
                                                                       dist(p["5"], p["6"])),
                "rows %.2f mm apart (pins 3 and 5)" % dist(p["3"], p["5"]),
                "%d shield slots: %s mm" % (len(sh), ", ".join("%.1f x %.1f" % d for d in drills)),
                "the outer two %.2f mm apart" % max(dist(a, b) for a in sh for b in sh),
                "the nearest pin %.2f mm inside the front edge" % near,
                "the body's face %.1f mm from the edge" % (edge[2] - f["box"][2])]
    f = fps["J3"]
    p = {q["n"]: q for q in f["pads"]}
    return ["four pins, holes %.2f mm" % p["C1"]["drill"][0],
            "C1 (the centre pin) to S1 %.2f mm, S1 to S3 %.2f mm" % (dist(p["C1"], p["S1"]), dist(p["S1"], p["S3"])),
            "S2 %.2f mm from C1, towards the edge" % dist(p["C1"], p["S2"]),
            "S2 %.2f mm inside the front edge" % (edge[2] - p["S2"]["x"]),
            "no body on the board's Fab layer: hold the jack's own data"]


def main(src, out):
    d = json.load(open(src))
    ex0, ey0, ex1, ey1 = d["edge"]
    fps = {f["ref"]: f for f in d["fps"]}
    # the card standing: the board's x runs up the page, its y across (a quarter turn of the drawing, not a mirror)
    XY = lambda x, y: ((L0 + (y - ey0)) * mm, (B0 + (x - ex0)) * mm)
    W, H = ey1 - ey0, ex1 - ex0                                # the standing board: across and up
    name = "%s %s" % (d["card"], d["rev"])
    c = canvas.Canvas(out, pagesize=(PW, PH), pageCompression=1, invariant=1)
    c.setTitle("%s - 1:1 check print" % name)
    c.setAuthor("YACC1-D hardware/cards/video/kicad/v1.4/print_1to1.py")

    def text(s, x, y, size=6.6, font="Helvetica", color=colors.black, anchor="l", angle=0):
        c.saveState()
        c.setFillColor(color)
        c.setFont(font, size)
        c.translate(x * mm, y * mm)
        c.rotate(angle)
        {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[anchor](0, 0, s)
        c.restoreState()

    def wrapped(s, x, y, width, size=6.6, font="Helvetica", lead=3.0, color=colors.black):
        line = ""
        for w in s.split():
            t = (line + " " + w).strip()
            if stringWidth(t, font, size) <= width * mm:
                line = t
            else:
                text(line, x, y, size, font, color)
                y -= lead
                line = w
        text(line, x, y, size, font, color)
        return y - lead

    def filled(polys, color):
        c.setFillColor(color)
        for poly in polys:
            p = c.beginPath()
            for r in poly:
                p.moveTo(*XY(*r[0]))
                for q in r[1:]:
                    p.lineTo(*XY(*q))
                p.close()
            c.drawPath(p, stroke=0, fill=1, fillMode=FILL_EVEN_ODD)

    def box(f):                                                # a part's body on the page: left, bottom, right, top;
        bx = f["box"]                                          # a part with no body drawn: the box round its pads
        if bx is None:
            m = 0.8
            bx = (min(q["x"] - q["size"][1] / 2 for q in f["pads"]) - m, min(q["y"] - q["size"][1] / 2 for q in f["pads"]) - m,
                  max(q["x"] + q["size"][1] / 2 for q in f["pads"]) + m, max(q["y"] + q["size"][1] / 2 for q in f["pads"]) + m)
        (a, b), (e, g) = XY(bx[0], bx[1]), XY(bx[2], bx[3])
        return min(a, e), min(b, g), max(a, e), max(b, g)

    def bar(x, y, up):
        """a 100 mm bar from (x, y), across or up, a tick every 10 mm"""
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.8)
        dx, dy = (0, 1) if up else (1, 0)
        c.line(x * mm, y * mm, (x + 100 * dx) * mm, (y + 100 * dy) * mm)
        for k in range(11):
            h = 3.5 if k % 5 == 0 else 2.0
            c.line((x + 10 * k * dx) * mm, (y + 10 * k * dy) * mm,
                   (x + 10 * k * dx - h * dy) * mm, (y + 10 * k * dy + h * dx) * mm)
        if up:                                                 # its words run up the page, on the side away from the ticks
            text("0", x + 3.4, y, 7, angle=90)
            text("100 mm", x + 3.4, y + 100, 7, anchor="r", angle=90)
            text("CHECK: exactly 100 mm", x + 3.4, y + 50, 7.5, "Helvetica-Bold", anchor="c", angle=90)
        else:
            text("0", x, y - 3.4, 7, anchor="c")
            text("100 mm", x + 100, y - 3.4, 7, anchor="c")
            text("CHECK: exactly 100 mm", x + 50, y - 3.6, 7.5, "Helvetica-Bold", anchor="c")

    # --- the parts to lay on it, marked under everything else
    c.setFillColor(MARK)
    for n, refs, what, side, at in KEY:
        for r in refs:
            a, b, e, g = box(fps[r])
            c.rect(a, b, e - a, g - b, stroke=0, fill=1)
    # --- the board: silkscreen, outline, pads, bodies, holes
    filled(d["silk"], colors.black)
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.7)
    c.rect(L0 * mm, B0 * mm, W * mm, H * mm, stroke=1, fill=0)
    pads = [p for f in d["fps"] for p in f["pads"]]
    filled([[p["poly"]] for p in pads], PAD)
    filled(d["fab"], BLUE)
    for p in pads:
        dia = p["drill"][0]
        if not dia:
            continue
        if p["drill"][1] != dia:                               # a slot: its outline, a stadium of the drill's size
            w, h = p["drill"]
            r, half = min(w, h) / 2, (max(w, h) - min(w, h)) / 2
            t = math.radians(-p.get("rot", 0))                 # (KiCad's angles turn the other way on its y-down board)
            ax = (math.cos(t), math.sin(t)) if w >= h else (-math.sin(t), math.cos(t))
            pts = []
            for s_, c0 in ((1, 0.0), (-1, math.pi)):
                cx, cy = p["x"] + s_ * half * ax[0], p["y"] + s_ * half * ax[1]
                base = math.atan2(ax[1], ax[0]) + c0
                pts += [(cx + r * math.cos(base - math.pi / 2 + math.pi * k / 16),
                         cy + r * math.sin(base - math.pi / 2 + math.pi * k / 16)) for k in range(17)]
            path = c.beginPath()
            path.moveTo(*XY(*pts[0]))
            for q in pts[1:]:
                path.lineTo(*XY(*q))
            path.close()
            c.setFillColor(colors.white)
            c.setStrokeColor(colors.black)
            c.setLineWidth(0.3)
            c.drawPath(path, stroke=1, fill=1)
            continue
        x, y = XY(p["x"], p["y"])
        c.setFillColor(colors.white)
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.3)
        c.circle(x, y, dia / 2 * mm, stroke=1, fill=1)
        if dia >= 1.5:
            c.setLineWidth(0.15)
            c.line(x - dia / 2 * mm, y, x + dia / 2 * mm, y)
            c.line(x, y - dia / 2 * mm, x, y + dia / 2 * mm)
    # --- the numbers of the parts to lay on it, at the board's sides
    for n, refs, what, side, at in KEY:
        a, b, e, g = box(fps[at])
        y = (b + g) / 2
        x0, x1 = ((L0 - 7) * mm, a) if side == "l" else ((L0 + W + 7) * mm, e)
        c.setStrokeColor(CALL)
        c.setLineWidth(0.5)
        c.line(x0, y, x1, y)
        c.setFillColor(CALL)
        c.circle(x0, y, 2.6 * mm, stroke=0, fill=1)
        text(str(n), x0 / mm, y / mm - 1.15, 9, "Helvetica-Bold", colors.white, "c")
    # --- the edges
    low = min(x for poly in d["silk"] for r in poly for x, y in r)   # the connector's outline hangs over the edge
    text("BUS CONNECTOR X1: the card stands on this edge", L0 + W / 2, B0 + (low - ex0) - 3.3, 6.5, color=GREY,
         anchor="c")
    text("FRONT EDGE: the top of the standing card", L0, B0 + H + 1.6, 6.5, color=GREY)
    # --- the bars
    bar(L0, 17.0, False)
    bar(204.0, 60.0, True)
    # --- the title and the column beside the board
    text("%s - 1:1 check print, component side up" % name, L0, PH / mm - 9.5, 12, "Helvetica-Bold")
    text("The board is %.1f x %.1f mm, drawn as the card stands in the backplane." % (H, W), L0, PH / mm - 14.0, 7.5)
    y = B0 + H - 1.0
    text("How to use this sheet", COL, y, 8, "Helvetica-Bold")
    y -= 4.0
    for s in ('1. Print on US Letter at 100 % ("Actual size"), not "Fit" or "Scale to fit".',
              "2. Measure both bars with a ruler: each must be exactly 100 mm. If not, the print is not 1:1.",
              "3. Lay each numbered part on its yellow place, pins on the holes. Every pin must stand in a white "
              "hole and the body inside its blue outline."):
        y = wrapped(s, COL, y, 52, lead=3.0) - 0.8
    y -= 1.0
    y = wrapped("Black: the silkscreen. Grey: pads. White: holes at the drilled size. Blue: the parts' bodies. "
                "Yellow: the parts to lay on it.", COL, y, 52, 6.2, "Helvetica-Oblique", 2.8, GREY) - 3.0
    text("What the board has for each", COL, y, 8, "Helvetica-Bold")
    y -= 5.2
    for n, refs, what, side, at in KEY:
        c.setFillColor(CALL)
        c.circle((COL + 2.2) * mm, (y + 0.9) * mm, 2.2 * mm, stroke=0, fill=1)
        text(str(n), COL + 2.2, y - 0.05, 8, "Helvetica-Bold", colors.white, "c")
        who = refs[0] if len(refs) == 1 else ("%s-%s" % (refs[0], refs[-1]) if len(refs) > 2 else ", ".join(refs))
        text(who, COL + 6.0, y, 7.2, "Helvetica-Bold")
        y -= 3.2
        text(what, COL + 6.0, y, 6.8, "Helvetica-Bold")
        y -= 3.2
        for line in facts(n, fps, d["edge"]):
            y = wrapped(line, COL + 6.0, y, 47)
        y -= 2.6
    wrapped("The figures are measured from this board's pads and bodies: hold them against the part itself or "
            "its data sheet.", COL, y, 52, 6.2, "Helvetica-Oblique", 2.8, GREY)
    # --- the foot
    text("%s (%s) - 1:1 check print - %s, SHA-256 %s - print_1to1.py"
         % (name, d["date"], d["pcb"], d["sha256"][:16]), L0, 7.5, 6.2, color=GREY)
    c.showPage()
    c.save()
    print("print_1to1: %s, US Letter portrait, the board %.1f x %.1f mm at 1:1 (board file %s)"
          % (out.split("/")[-1], H, W, d["sha256"][:12]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
