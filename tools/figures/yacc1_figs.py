# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The YACC1's own drawings for the cards' "how it works" pages, shared by every card's figure script.

    in_the_machine(path, mark)     the cards on the bus, with the page's own card marked
    pad_boxes(pcb)                 each footprint's pads as a box in board millimetres
    tinted_render(...)             a populated KiCad render with the card's areas outlined, tinted and tagged

The render is made by tools/render_populated.py (connector at the bottom). tinted_render() finds the board in the
picture by its green, and maps board millimetres onto it from the board's outline (Edge.Cuts), so no hand-fitted
numbers are needed for a new card.
"""
import math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, AREA, RENDER, ADDR, DATA, CTRL, INK, MUTED  # noqa: E402

# The cards of the machine as it runs today (docs/system/MACHINE.md). Links: (signal colour, "in"/"out"/"both"),
# as seen from the card. The sequencer memory card has no bus connector: it plugs onto the logic card.
CARDS = [
    ("seqlogic", "Sequencer logic", ["the CPU clock, the", "run, step and halt", "switches, and the step", "counter; drives most", "control lines"],
     [(DATA, "both"), (CTRL, "both")]),
    ("register", "Index registers", ["two cards, R0-R7;", "R0 is the program", "counter. The register", "that the microcode",
                                     "picks drives the", "address lines"], [(ADDR, "out"), (DATA, "both"), (CTRL, "in")]),
    ("alu", "ALU", ["the accumulator,", "the arithmetic and", "logic, and the branch", "test (BR-COND)"],
     [(DATA, "both"), (CTRL, "both")]),
    ("memory", "Memory", ["RAM and ROM,", "the registers TMP0", "and TMP1, and the", "CompactFlash disk"],
     [(ADDR, "in"), (DATA, "both"), (CTRL, "in")]),
    ("io", "I/O", ["the serial console", "(a UART), switches,", "LEDs, two hex digits", "and an LCD"],
     [(DATA, "both"), (CTRL, "both")]),
    ("video", "Video", ["uses the addresses", "$D000-$DFFF for its", "screen memory and", "its 6845 display chip"],
     [(ADDR, "in"), (DATA, "both"), (CTRL, "in")]),
]


def in_the_machine(path, mark, title=None):
    """The YACC1's cards on the bus. mark: the key of the page's card ('seqlogic', 'seqmem', 'register', 'alu',
    'memory', 'io', 'video', or None); that card is drawn with a heavy edge and 'this card'."""
    f = Figure(1100, 660, title or "The YACC1's cards on the bus")
    f.title_block(title or "Where the card sits in the machine",
                  "Seven cards plug into one bus (the index registers are two); the CPU is four of them. Each acts on what it sees.")

    def card(x, y, w, h, key, name):
        this = key == mark
        f.rect(x, y, w, h, stroke=INK if this else AREA["off"][0], fill="#ffffff", sw=4 if this else 1.5)
        f.text(x + w / 2, y + 24, name, size=14, anchor="middle", weight="bold")
        if this:
            f.rect(x + w / 2 - 44, y - 13, 88, 22, stroke=INK, fill=INK, rx=11)
            f.text(x + w / 2, y + 3, "this card", size=12, anchor="middle", weight="bold", color="#ffffff")

    lines = {ADDR: 482, DATA: 500, CTRL: 518}
    w, gap, x0, top, bot = 160, 12, 40, 250, 450
    # the sequencer memory card, plugged onto the logic card
    card(x0, 76, w, 92, "seqmem", "Sequencer memory")
    f.lines(x0 + 12, 120, ["holds the microcode;", "it has no bus connector"], size=13, gap=18)
    for lx in (x0 + 50, x0 + 110):
        f.rect(lx - 9, 168, 18, top - 168, stroke=INK, fill="#d1d5db", sw=1.2, rx=2)
    f.text(x0 + w + 10, 214, "plugs onto the sequencer logic card through three headers: SV1, SV2 and JP1", size=12.5, color=MUTED)
    # the bus
    f.rect(30, 470, 1040, 62, stroke=INK, fill="#fafafa", rx=4)
    for c, y in lines.items():
        f.path("M40,%g L1060,%g" % (y, y), c, 4)
    for i, (key, name, words, links) in enumerate(CARDS):
        x = x0 + i * (w + gap)
        card(x, top, w, bot - top, key, name)
        f.lines(x + 12, top + 52, words, size=13, gap=19)
        for j, (c, d) in enumerate(links):
            lx = x + 40 + j * 40
            y1, y2 = bot, lines[c]
            # an arrowhead on the bus side stops just above its line, so it is not lost in the line's own colour
            yb = y2 - 5 if d in ("out", "both") else y2
            f.wire([(lx, y1), (lx, yb)] if d == "out" else [(lx, yb), (lx, y1)], c, 2.5,
                   arrow="both" if d == "both" else "end")
    f.text(40, 556, "The bus: a backplane of 96-pin DIN 41612 connectors, three rows of 32 pins called A, B and C.",
           size=13, weight="bold")
    f.text(40, 576, "There is no clock on the bus: the only CPU clock is on the sequencer logic card. The other cards act when a",
           size=13)
    f.text(40, 594, "control line changes. Of the 16 data lines, memory and the I/O ports use DATA0-7; DATA8-15 carry the high byte",
           size=13)
    f.text(40, 612, "when a register moves 16 bits in one step.", size=13)
    f.legend(40, 642, [("wire", ADDR, "address ADDR0-15"), ("wire", DATA, "data DATA0-15"),
                       ("wire", CTRL, "control: strobes and enables")], size=12.5)
    f.text(640, 642, "Arrow into a card: it listens. Arrow out of a card: it drives.", size=12.5, weight="bold")
    f.save(path)


# -- the board ---------------------------------------------------------------------------------------------------
def pad_boxes(pcb):
    """Each footprint's pads as absolute board coordinates (mm): {ref: (xmin, ymin, xmax, ymax)}."""
    s = open(pcb, encoding="utf-8").read()
    out = {}
    for blk in s.split("\n\t(footprint ")[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        at = re.search(r'^\s*"[^"]*"\s*(?:\(locked[^)]*\)\s*)?\(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
        if not at: continue
        x, y, r = float(at.group(1)), float(at.group(2)), math.radians(float(at.group(3) or 0))
        pts = []
        for m in re.finditer(r'\(pad "[^"]*" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s*\(size ([\d.]+) ([\d.]+)\)', blk):
            px, py, w, h = map(float, m.groups())
            ax, ay = x + px * math.cos(r) + py * math.sin(r), y - px * math.sin(r) + py * math.cos(r)
            pts += [(ax - w / 2, ay - h / 2), (ax + w / 2, ay + h / 2)]
        if pts:
            out[ref] = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    return out


def board_box(pcb):
    """The board outline's extent in mm, from the Edge.Cuts lines, arcs and rectangles."""
    s = open(pcb, encoding="utf-8").read()
    xs, ys = [], []
    for blk in s.split("\n\t(gr_")[1:]:
        blk = blk.split("\n\t(")[0] if "\n\t(" in blk else blk
        if '(layer "Edge.Cuts")' not in blk: continue
        for p in re.finditer(r'\((?:start|mid|end) ([-\d.]+) ([-\d.]+)\)', blk):
            xs.append(float(p.group(1))); ys.append(float(p.group(2)))
    return min(xs), min(ys), max(xs), max(ys)


def tinted_render(render_png, pcb, groups, legend, out, tags=None, no_tag=(), font_px=22, cols=4, turn=90):
    """Outline and tint each area of a populated render (bus connector at the bottom), tag every part, add a legend.

    groups: {area name: [refs]} (the name "tag" tags the parts without an outline); legend: [(area name, label)]; tags: {ref: text} to replace the bare reference.
    turn=90 (the cards drawn with their bus connector on the left, rendered turned): board x runs up the picture and
    board y across it. turn=0: a board drawn as it stands (the sequencer memory card), rendered as drawn."""
    from PIL import Image, ImageDraw, ImageFont
    tags = tags or {}
    im = Image.open(render_png).convert("RGBA")
    # the board in the picture: the extent of its green
    px = im.convert("RGB").load()
    W, H = im.size
    gx, gy = [], []
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            r, g, b = px[x, y]
            if g > r + 12 and g > b + 4 and g < 140:
                gx.append(x); gy.append(y)
    gx.sort(); gy.sort()
    k = len(gx) // 400                                     # ignore stray green pixels at the very edges
    L, R, T = gx[k], gx[-1 - k], gy[k]
    x0, y0, x1, y1 = board_box(pcb)

    # one scale from the width (both side edges are clear); the top edge anchors the height, since the bus
    # connector hides the bottom edge
    if turn == 90:
        sc = (R - L) / (y1 - y0)

        def P(bx, by): return L + (by - y0) * sc, T + (x1 - bx) * sc
    else:
        sc = (R - L) / (x1 - x0)

        def P(bx, by): return L + (bx - x0) * sc, T + (by - y0) * sc

    boxes = pad_boxes(pcb)
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_px)
    hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    marks = []
    for kind, refs in groups.items():
        line = RENDER.get(kind, "#1f2328")                     # kind "tag": a tag only, no outline
        for ref in refs:
            bx0, by0, bx1, by1 = boxes[ref]
            (ax, ay), (cx, cy) = P(bx0 - 1.2, by0 - 1.2), P(bx1 + 1.2, by1 + 1.2)
            l, r_, t, b = min(ax, cx), max(ax, cx), min(ay, cy), max(ay, cy)
            if kind != "tag":
                d.rounded_rectangle([l, t, r_, b], 8, fill=hexrgb(line) + (80,), outline=hexrgb(line) + (255,), width=5)
            if ref not in no_tag: marks.append(((l + r_) / 2, b, tags.get(ref, ref), line, r_ - l < 40))
    im = Image.alpha_composite(im, over)
    d = ImageDraw.Draw(im)
    for cx, by, text, line, narrow in marks:
        w = d.textlength(text, font=font)
        if narrow: by += font_px + 12                          # a thin part: the tag goes under it
        box = [cx - w / 2 - 6, by - font_px - 10, cx + w / 2 + 6, by - 4]
        d.rounded_rectangle(box, 5, fill=(255, 255, 255, 240), outline=hexrgb(line) + (255,), width=3)
        d.text((cx - w / 2, by - font_px - 9), text, font=font, fill=(31, 35, 40, 255))
    bbox = im.convert("RGB").point(lambda v: 255 if v > 12 else 0).getbbox()
    im = im.crop((max(0, bbox[0] - 10), max(0, bbox[1] - 10), min(W, bbox[2] + 10), min(H, bbox[3] + 10)))
    lh = 46
    sheet = Image.new("RGBA", (im.width, im.height + 20 + lh * ((len(legend) + cols - 1) // cols) + 10), (255, 255, 255, 255))
    sheet.paste(im, (0, 0))
    d = ImageDraw.Draw(sheet)
    lf = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    for i, (k_, t) in enumerate(legend):
        x = 24 + (i % cols) * (im.width - 24) / cols
        y = im.height + 22 + (i // cols) * lh
        s_, fill = AREA[k_]
        d.rounded_rectangle([x, y + 4, x + 30, y + 30], 4, fill=hexrgb(fill) + (255,), outline=hexrgb(s_) + (255,), width=4)
        d.text((x + 42, y + 2), t, font=lf, fill=(31, 35, 40, 255))
    sheet.convert("RGB").save(out, optimize=True)   # PIL writes no text chunks: no metadata in the file
