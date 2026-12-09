# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/video-how-it-works.md: the video card V1.0 drawn for a hobbyist or a builder who has never
seen the YACC1.

    python3 tools/figures/video_figures.py      writes docs/cards/images/video-*.svg and the tinted render

Every fact drawn here is from docs/cards/video.md, the V1.0 board as exported
(hardware/cards/video/kicad/v1.0-fusion-export-2026-09-18), firmware/video/chargen-remapped.bin (the character EPROM
fitted since 2026-10-20), firmware/monitor/monitor.asm (the CRTC table), hardware/cards/video/kicad/v1.4/README.md,
the microcode loaded in the machine (`make keephold`, for the worked example and its timing: STA $E5) and the photo
media/video v1.0 top.jpeg (the parts fitted and the reworks).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render, pad_boxes, board_box  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(select="grey", ram="violet", crtc="orange", clock="yellow", dots="pink", out="brown")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "video", "kicad", "v1.0-fusion-export-2026-09-18",
                   "video-v1.0-fusion-export-2026-09-18.kicad_pcb")
RENDER = os.path.join(OUT, "video-v1.0-render-top.png")
CHARGEN = os.path.join(REPO, "firmware", "video", "chargen-remapped.bin")
P = lambda n: os.path.join(OUT, "video-" + n)

GROUPS = {
    "select": ["IC18", "SV3", "RN2", "IC1", "IC19", "IC26", "IC27"],
    "ram": ["IC15"],
    "crtc": ["IC17", "IC2", "JP1"],
    "clock": ["Q2", "IC20", "IC21", "IC28", "SV4", "R8", "R9", "R10"],
    "dots": ["IC23", "IC25", "IC24", "IC22"],
    "out": ["X2", "U$3", "R11", "R12"],
    "tag": ["PWR0"],
}
TAGS = {"PWR0": "PWR", "IC15": "IC15 dual-port RAM", "IC17": "IC17 CRTC", "IC25": "IC25 characters", "X2": "X2 DB9",
        "U$3": "RCA", "Q2": "Q2"}
NO_TAG = {"R8", "R9", "R10", "R11", "R12", "RN2"}
LEGEND = [("select", "board select and gates"), ("ram", "dual-port RAM"), ("crtc", "CRT controller and latch"),
          ("clock", "dot and character clock"), ("dots", "character to dots"), ("out", "video and sync out")]


# ---------------------------------------------------------------------------------------------------------------
def block_diagram():
    f = Figure(1240, 880, "Block diagram of the video card V1.0")
    f.title_block("Inside the video card",
                  "Blue is address, green data, red control; dashed red is a clock. Left: the CPU's side. Right: the display's side, which never waits for the CPU.")
    f.rect(24, 100, 70, 750, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(64, 475, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    # board select
    f.chip(130, 110, 230, 96, "select", "IC18 74LS85, SV3", "board select", "ADDR12-15 = the jumpers, and -VMA", size=12)
    f.wire([(94, 150), (130, 150)], ADDR, 3)
    f.text(98, 141, "ADDR12-15", size=10, color=ADDR)
    f.chip(130, 250, 230, 96, "select", "IC1, IC19, IC26, IC27", "the gates", "ADDR11, ADDR0: which part answers", size=12)
    f.wire([(245, 206), (245, 250)], CTRL, 2.5)
    f.text(253, 232, "BOARDSEL", size=11, color=CTRL)
    f.wire([(94, 300), (130, 300)], CTRL, 2.5)
    f.text(98, 291, "strobes", size=10, color=CTRL)
    # the RAM
    f.area(420, 110, 250, 330, "ram", rx=8, sw=2)
    f.text(545, 136, "IC15 IDT7134", size=13.5, anchor="middle", weight="bold")
    f.text(545, 156, "dual-port RAM", size=12, anchor="middle", color=AREA["ram"][0])
    f.rect(436, 176, 100, 248, stroke=AREA["ram"][0], fill=PAPER, rx=6)
    f.rect(554, 176, 100, 248, stroke=AREA["ram"][0], fill=PAPER, rx=6)
    f.lines(486, 200, ["CPU port", "", "2K of the 4K:", "$D000-$D7FF", "(its A11 is", "tied low)", "", "read and", "write"], size=11.5, anchor="middle", gap=17)
    f.lines(604, 200, ["display", "port", "", "all 4K;", "read only,", "always on"], size=11.5, anchor="middle", gap=17)
    f.wire([(94, 380), (436, 380)], ADDR, 3)
    f.text(110, 372, "ADDR0-10", size=11.5, color=ADDR, weight="bold")
    f.wire([(94, 410), (436, 410)], DATA, 3, arrow="both")
    f.text(110, 402, "DATA0-7", size=11.5, color=DATA, weight="bold")
    f.wire([(360, 300), (390, 300), (390, 230), (436, 230)], CTRL, 2.5)
    f.text(396, 222, "-CE", size=10.5, color=CTRL)
    # the CRTC
    f.area(420, 500, 250, 150, "crtc", rx=8, sw=2)
    f.text(545, 526, "IC17 6845 (an SY6545 fitted)", size=12.5, anchor="middle", weight="bold")
    f.text(545, 546, "the CRT controller", size=12, anchor="middle", color=AREA["crtc"][0])
    f.lines(436, 574, ["counts characters and lines;", "makes the RAM address, the glyph", "row, sync and display enable"],
            size=11.5, gap=17)
    f.wire([(94, 600), (420, 600)], DATA, 2.5, arrow="both")
    f.text(110, 592, "DATA0-7: its registers", size=11, color=DATA)
    f.wire([(360, 320), (400, 320), (400, 560), (420, 560)], CTRL, 2.5)
    f.lines(408, 456, ["-CS, E, RS = ADDR1,", "-RESET"], size=10.5, color=CTRL, gap=14)
    f.wire([(604, 500), (604, 424)], ADDR, 3)
    f.text(612, 470, "MA0-11", size=11, color=ADDR, weight="bold")
    # latch
    f.chip(130, 690, 230, 90, "crtc", "IC2 74HC373, JP1", "the read-back latch", "odd upper-half addresses: the card's version (JP1)", size=11)
    f.wire([(94, 735), (130, 735)], DATA, 2.5, arrow="start")
    f.wire([(340, 346), (340, 690)], CTRL, 2.5)
    f.text(348, 520, "-OE", size=10.5, color=CTRL)
    # the dot side
    chain = [(730, 110, "dots", "IC23 74LS174", "the character code"), (730, 250, "dots", "IC25 2732", "the character shapes"),
             (730, 390, "dots", "IC24 74LS166", "shift out, dot by dot"), (1000, 390, "dots", "IC26, IC22, IC19", "inverse; blank the edges"),
             (1000, 530, "out", "IC27 7416", "video and sync drivers"), (1000, 670, "out", "RCA (DB9 not fitted)", "to the monitor")]
    for x, y, k, a, b in chain:
        f.chip(x, y, 200, 90, k, a, b, None, size=12)
    f.wire([(670, 150), (730, 150)], DATA, 3)
    f.text(676, 142, "VDATA", size=10.5, color=DATA)
    f.wire([(830, 200), (830, 250)], DATA, 3)
    f.wire([(830, 340), (830, 390)], DATA, 3)
    f.text(838, 370, "5 dots", size=10.5, color=DATA)
    f.wire([(930, 435), (1000, 435)], DATA, 3)
    f.wire([(1100, 480), (1100, 530)], DATA, 3)
    f.wire([(1100, 620), (1100, 670)], DATA, 3)
    f.wire([(670, 520), (712, 520), (712, 300), (730, 300)], ADDR, 2.5)
    f.text(675, 466, "RA0-2:", size=10.5, color=ADDR)
    f.text(675, 480, "glyph", size=10.5, color=ADDR)
    f.text(675, 494, "row", size=10.5, color=ADDR)
    f.wire([(670, 620), (960, 620), (960, 460), (1000, 460)], CTRL, 2.5)
    f.text(690, 612, "DE (display on), CURSOR", size=10.5, color=CTRL)
    f.wire([(670, 640), (980, 640), (980, 575), (1000, 575)], CTRL, 2.5)
    f.text(700, 656, "HS, VS", size=10.5, color=CTRL)
    # clock
    f.chip(730, 720, 220, 110, "clock", "Q2 11.0592 MHz crystal", "IC20 oscillator, IC21 / 2 (SV4)", "IC28 74LS163: characters = dots / 6", size=12)
    f.wire([(730, 775), (545, 775), (545, 650)], CTRL, 2.2, dash="5 4")
    f.text(553, 700, "CRTC clock", size=10.5, color=CTRL)
    f.wire([(950, 760), (975, 760), (975, 170), (930, 170)], CTRL, 2.2, dash="5 4")
    f.wire([(975, 450), (930, 450)], CTRL, 2.2, dash="5 4")
    f.text(980, 300, "character clock", size=10.5, color=CTRL)
    f.text(980, 314, "to IC23 and IC22;", size=10.5, color=CTRL)
    f.text(980, 328, "dot clock to IC24", size=10.5, color=CTRL)
    # the inverse bit
    f.wire([(670, 190), (690, 190), (690, 225), (950, 225), (950, 420), (1000, 420)], DATA, 2.2)
    f.text(940, 240, "VDATA7: inverse", size=10.5, color=DATA, anchor="end")
    f.save(P("block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
def address_map():
    f = Figure(1240, 600, "The video card's 4K block at $D000")
    f.title_block("The card in the memory map: $D000-$DFFF",
                  "The memory card leaves the block free; SV3 sets the card to answer there. The screen is ordinary memory to the CPU.")
    x, y = 60, 100
    f.area(x, y, 300, 260, "ram", rx=6)
    f.text(x + 150, y + 30, "$D000-$D7FF", size=15, anchor="middle", weight="bold", mono=True)
    f.text(x + 150, y + 52, "the screen RAM (2K)", size=13, anchor="middle")
    f.lines(x + 20, y + 92, ["80 x 24 = 1,920 bytes are shown;", "one byte a character;", "bit 7 set: inverse video;", "$D780-$D7FF (128 bytes): not shown"], size=12.5, gap=20)
    f.area(x, y + 270, 300, 124, "crtc", rx=6)
    f.text(x + 150, y + 296, "$D800-$DFFF", size=15, anchor="middle", weight="bold", mono=True)
    for i, (ad, t) in enumerate([("$D800", "6845 address register"), ("$D802", "6845 data register"),
                                 ("odd", "the latch ($D801): JP1's byte")]):
        f.text(x + 20, y + 322 + i * 19, ad, size=12.5, mono=True, weight="bold")
        f.text(x + 86, y + 322 + i * 19, t, size=12.5)
    f.text(x + 20, y + 379, "even addresses above repeat $D800, $D802", size=11.5, color=MUTED)
    f.text(x, y + 424, "Never write an odd address from $D801 up:", size=12.5, color=CTRL, weight="bold")
    f.text(x, y + 442, "the latch drives the bus even then.", size=12.5, color=CTRL)
    # the screen grid
    gx, gy, cw, rh = 480, 120, 8.4, 15
    f.text(gx, 104, "The screen: the byte at $D000 + 80 x text row + column", size=14, weight="bold")
    f.rect(gx, gy, 80 * cw, 24 * rh, stroke=INK, fill="#111827", rx=4)
    msg = "HELLO"
    for i, ch in enumerate(msg):
        f.rect(gx + i * cw, gy, cw, rh, stroke="#93c5fd", fill="none", sw=1, rx=1)
        f.text(gx + i * cw + cw / 2, gy + 11.5, ch, size=10, anchor="middle", color="#ffffff", mono=True)
    f.rect(gx + 79 * cw, gy + 23 * rh, cw, rh, stroke="#93c5fd", fill="none", sw=1, rx=1)
    notes = [(gx, gy + 24 * rh + 22, "row 0, columns 0-4: $D000-$D004 hold H E L L O in ASCII ($48 $45 $4C $4C $4F)"),
             (gx, gy + 24 * rh + 42, "row 23, column 79: $D000 + 80 x 23 + 79 = $D77F, the last byte shown")]
    for nx, ny, t in notes:
        f.text(nx, ny, t, size=12.5)
    f.text(gx, gy + 24 * rh + 70, "64 shapes: bits 0-5 pick one (A, $41, is shape $01). The driver stores lower case as upper case. Bit 6 is not used.",
           size=12.5, color=MUTED)
    f.save(P("address-map.svg"))


# ---------------------------------------------------------------------------------------------------------------
def glyph_rows(code):
    d = open(CHARGEN, "rb").read()
    return [d[code * 8 + r] for r in range(8)]


def char_to_dots():
    f = Figure(1240, 640, "How a character becomes dots on the screen")
    f.title_block("From a byte to dots: the letter H",
                  "For each scan line the 6845 gives the RAM address and the line inside the character; the EPROM gives that line's dots.")
    rows = glyph_rows(0x08)
    x0, y0, s = 60, 110, 34
    f.text(x0, y0 - 10, "IC25, address code x 8 + line: $08 x 8 + line", size=13, weight="bold")
    for r, b in enumerate(rows):
        f.text(x0 - 10, y0 + r * s + 22, str(r), size=12, anchor="end", color=MUTED, mono=True)
        for c in range(6):
            on = c < 5 and (b & (0x80 >> c))
            f.rect(x0 + c * s, y0 + r * s, s - 3, s - 3, stroke=RULE if c < 5 else MUTED,
                   fill="#111827" if on else ("#ffffff" if c < 5 else "#f3f4f6"), rx=3, dash=None if c < 5 else "3 3")
        f.text(x0 + 6 * s + 12, y0 + r * s + 22, "$%02X" % b, size=12, mono=True)
    f.lines(x0, y0 + 8 * s + 22, ["A dark square is a 1 bit, a lit dot. Line 1:", "$88 = 1000 1000: D7 ... D3 = 1 0 0 0 1.",
                                  "The 6th column is always dark (the gap", "between letters); line 0 is blank (the gap",
                                  "between text rows)."], size=12, color=MUTED, gap=17)
    steps = [
        ("ram", "1", "The address", ["The 6845's MA0-11 give the RAM address of", "the next byte: 80 x text row + column", "(the CPU sees it at $D000 + that)."]),
        ("dots", "2", "The code", ["The display port gives the byte ($48, H);", "IC23 holds its low six bits, $08, for", "one character time."]),
        ("dots", "3", "The shape", ["IC25, the character EPROM, gets the code", "on its address inputs A3-A8 and the line", "(RA0-2) on A0-A2: out come that line's dots."]),
        ("dots", "4", "The dots", ["IC24 loads them and shifts one out on", "every dot clock: 6 dots in 543 ns."]),
        ("out", "5", "The video", ["IC22 delays bit 7 and DE two character times", "to match; IC26 inverts the dot (XOR), IC19", "blanks outside the text, IC27 drives the jack."]),
    ]
    for i, (k, n, t, lines) in enumerate(steps):
        y = 100 + i * 96
        x = 420
        f.area(x, y, 790, 86, k, rx=8)
        f.badge(x + 26, y + 28, n, AREA[k][0])
        f.text(x + 50, y + 33, t, size=14, weight="bold", color=AREA[k][0])
        f.lines(x + 230, y + 26, lines, size=12.5, gap=18)
    f.save(P("char-to-dots.svg"))


# ---------------------------------------------------------------------------------------------------------------
def frame():
    f = Figure(1240, 640, "One line and one frame on the video card V1.0")
    f.title_block("Clocks and timing: 15.75 kHz lines, 60.1 Hz frames",
                  "11.0592 MHz crystal, 6 dots a character: the ROM's table for the 6845 makes the line and frame rates of television.")
    # the clock chain
    chain = [("Q2 + IC20, SV4 on 1-2", "11.0592 MHz (not halved by IC21)", "dots: 90 ns each"), ("IC28 74LS163", "counts 0-5", "1.8432 MHz characters"),
             ("6845, R0 = 116", "117 characters a line", "63.5 µs: 15.75 kHz"), ("6845, R4-R9", "262 lines a frame", "16.6 ms: 60.1 Hz")]
    for i, (a, b, c) in enumerate(chain):
        x = 24 + i * 300
        f.area(x, 96, 260, 86, "clock" if i < 2 else "crtc", rx=8)
        f.text(x + 130, 122, a, size=13.5, anchor="middle", weight="bold")
        f.text(x + 130, 144, b, size=12.5, anchor="middle")
        f.text(x + 130, 166, c, size=12.5, anchor="middle", color=MUTED)
        if i < 3:
            f.wire([(x + 260, 139), (x + 300, 139)], INK, 2)
    # the frame, drawn to scale: 117 chars x 262 lines
    X0, Y0, sx, sy = 120, 240, 5.4, 1.2
    W, H = 117 * sx, 262 * sy
    f.rect(X0, Y0, W, H, stroke=INK, fill="#f3f4f6", rx=2)
    f.rect(X0, Y0, 80 * sx, 192 * sy, stroke=AREA["ram"][0], fill="#111827", rx=2)
    f.text(X0 + 40 * sx, Y0 + 96 * sy + 5, "80 x 24 characters: 43.4 µs of each line, 192 lines", size=13,
           anchor="middle", color="#ffffff", weight="bold")
    f.rect(X0 + 94 * sx, Y0, 9 * sx, H, stroke=CTRL, fill="#fecaca", rx=1)
    f.text(X0 + 98.5 * sx, Y0 + H + 18, "HS", size=12, anchor="middle", color=CTRL, weight="bold")
    f.rect(X0, Y0 + 27 * 8 * sy, W, 16 * sy, stroke=CTRL, fill="#fecaca", rx=1)
    f.text(X0 + W + 8, Y0 + 27 * 8 * sy + 14, "VS", size=12, color=CTRL, weight="bold")
    f.text(X0, Y0 - 8, "one frame, to scale: across, the 117 character times of a line; down, the 262 lines", size=12.5, color=MUTED)
    f.lines(X0, Y0 + H + 40, ["Grey: blanked (dark on the screen). The monitor starts a line just after HS and a frame just after VS,",
                              "so the grey right of HS is the left margin and the grey below VS the top. Left and right: 14 character times each."],
            size=12, color=MUTED, gap=17)
    # the table
    tx = 820
    f.text(tx, 250, "The ROM's 6845 table (R0-R11)", size=14, weight="bold")
    tab = [("R0", "116", "a line is 117 characters"), ("R1", "80", "80 shown"), ("R2", "94", "HS starts at 94"),
           ("R3", "9", "HS is 9 wide"), ("R4", "31", "32 character rows a frame"), ("R5", "6", "and 6 more lines"),
           ("R6", "24", "24 rows shown"), ("R7", "27", "VS at row 27"), ("R8", "0", "not interlaced"),
           ("R9", "7", "8 lines a row"), ("R10", "$67", "cursor: blinks, from line 7"), ("R11", "7", "cursor to line 7")]
    f.text(tx, 590, "R0, R4, R9 hold the count minus one; R1, R6 the count.", size=11.5, color=MUTED)
    for i, (r, v, t) in enumerate(tab):
        y = 276 + i * 24
        f.text(tx, y, r, size=12.5, mono=True, weight="bold")
        f.text(tx + 46, y, v, size=12.5, mono=True)
        f.text(tx + 92, y, t, size=12.5)
    f.save(P("frame.svg"))


# ---------------------------------------------------------------------------------------------------------------
def write_timing():
    f = Figure(1100, 660, "The timing of STA $D000 on the video card, steps 13 to 17")
    f.title_block("A write to the screen: STA $D000, steps 13-17",
                  "From the microcode loaded in the machine (19 steps, 0-18). One step = 2 µs at 1 MHz.")
    t = Timing(f, 24, 120, 160, row_h=58, name_w=200)
    t.steps(5, ["step 13", "step 14", "step 15", "step 16", "step 17"], 104, 558)
    y, hi, lo = t.signal("ADDR0-15", [(0, 1, "bus"), (1, 5, "bus")], ADDR)
    f.text(t.X(0.5), (hi + lo) / 2 + 5, "the PC", size=12, anchor="middle")
    f.text(t.X(3), (hi + lo) / 2 + 5, "$D000, from R2", size=12, anchor="middle", weight="bold")
    t.signal("BOARDSEL", [(0, 1.08, 0), (1.08, 5, 1)], CTRL, note=("IC18: block $D matches SV3", 1.15))
    t.signal("-VMA", [(0, 5, 0)], CTRL, note=("low: the address is valid", 1.5))
    t.signal("RAM CPU -CE", [(0, 1.15, 1), (1.15, 5, 0)], CTRL, note=("ADDR11 = 0: the RAM half", 1.2))
    y, hi, lo = t.signal("DATA0-7", [(0, 1, "z"), (1, 4, "bus"), (4, 5, "z")], DATA)
    f.text(t.X(2.5), (hi + lo) / 2 + 5, "$48, the accumulator", size=12, anchor="middle", weight="bold")
    t.signal("-MEM-WR", [(0, 2, 1), (2, 3, 0), (3, 5, 1)], CTRL)
    y, hi, lo = t.signal("RAM at $D000", [(0, 3.02, "bus"), (3.02, 5, "bus")], INK)
    f.text(t.X(1.5), (hi + lo) / 2 + 5, "the old byte", size=12, anchor="middle")
    f.text(t.X(4), (hi + lo) / 2 + 5, "$48: H", size=12, anchor="middle", weight="bold")
    f.wire([(t.X(3), 570), (t.X(3), 498)], CTRL, 2.5)
    f.lines(t.X(3) - 10, 586, ["The trailing (rising) edge of -MEM-WR: the RAM takes", "the byte, which stays on the bus a step longer."],
            size=13, weight="bold", color=CTRL, anchor="end")
    t.key(24, 643)
    f.save(P("write-timing.svg"))


def photo():
    """The card's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "video v1.0 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size)
    clean.paste(im)
    clean.save(P("v1.0-photo.jpg"), "JPEG", quality=85, optimize=True)


# ---------------------------------------------------------------------------------------------------------------
def reworks():
    """The board as built, with its reworks marked: the parts at their places, standing (connector down)."""
    f = Figure(1240, 760, "The video card V1.0 as it is in the machine: the reworks")
    f.title_block("The card as built: five faults cured, two parts fitted",
                  "Drawn from the board file, bus connector at the bottom; the numbers mark where each change is. Fixes 1-5 cure faults of the board as drawn.")
    boxes = pad_boxes(PCB)
    x0b, y0b, x1b, y1b = board_box(PCB)
    s = 3.6
    ox, oy = 60, 96
    X = lambda by: ox + (by - y0b) * s
    Y = lambda bx: oy + (x1b - bx) * s
    f.rect(X(y0b), Y(x1b), (y1b - y0b) * s, (x1b - x0b) * s, stroke=INK, fill="#ecfdf5", rx=8)
    kind = {}
    for k, refs in GROUPS.items():
        for r in refs:
            kind[r] = k
    for ref, (ax, ay, bx, by) in boxes.items():
        if not (ref.startswith("IC") or ref in ("X1", "X2", "U$3", "SV3", "SV4", "JP1", "Q2", "C16")):
            continue
        k = kind.get(ref, "off")
        if ref == "X1": k = "off"
        x, y, w, h = X(ay), Y(bx), (by - ay) * s, (bx - ax) * s
        f.area(x, y, w, h, k, rx=3)
        if ref.startswith("IC") and w > 30:
            f.text(x + w / 2, y + h / 2 + 4, ref, size=10.5, anchor="middle", weight="bold")
        elif ref in ("SV3", "SV4", "JP1", "Q2", "U$3", "X2"):
            f.text(x + w + 4, y + h / 2 + 4, "RCA" if ref == "U$3" else "DB9" if ref == "X2" else ref, size=10, color=MUTED)
    f.text(X(y0b) + 8, Y(x0b) + 18, "bus connector (bottom edge)", size=11, color=MUTED)
    marks = [
        ("1", "IC17", "red wire: the 6845's register select (RS) moved from ADDR0 to ADDR1, so its data register can be reached"),
        ("2", "IC1", "short red loop: IC1 pin 2 bent out and tied to 5 V, so the 6845's enable pulse E comes straight from the strobes"),
        ("3", "IC27", "4.7k pull-ups on two open-collector lines: a term of the 6845's chip select (IC27 pin 8), and the latch's -OE"),
        ("4", "IC28", "IC28 a 74LS163 for the drawn 74HC160: a synchronous clear, so it divides by 6 and the character clock is one dot wide"),
        ("5", "C16", "thin wire from C16's place to the bus connector: it joins the card's two 5 V nets (half the card had no supply)"),
        ("6", "Q2", "fitted: Q2, the 11.0592 MHz crystal (the design gave no value): 80 x 24 with even margins"),
        ("7", "JP1", "fitted: a jumper on JP1 3-4, so bit 2 of the byte at $D801 is 1 and the ROM picks the 80 x 24 table"),
    ]
    lx = 640
    for i, (n, ref, t) in enumerate(marks):
        ax, ay, bx, by = boxes[ref]
        cx, cy = X((ay + by) / 2), Y((ax + bx) / 2)
        f.badge(cx + ((by - ay) * s) / 2 + 6, cy - ((bx - ax) * s) / 2 - 4, n, CTRL, r=11)
        y = 110 + i * 78
        f.badge(lx + 14, y + 6, n, CTRL, r=13)
        words, line, out = t.split(), "", []
        for w in words:
            if len(line) + len(w) + 1 > 62:
                out.append(line); line = w
            else:
                line = (line + " " + w).strip()
        out.append(line)
        f.lines(lx + 40, y + 10, out, size=12.5, gap=18)
    f.text(lx, 670, "Also: the 6845's light-pen input is tied to ground. All of these are drawn in V1.2 and later.",
           size=12, color=MUTED)
    f.save(P("reworks.svg"))


# ---------------------------------------------------------------------------------------------------------------
def jumpers():
    f = Figure(1240, 480, "The jumpers of the video card V1.0")
    f.title_block("Jumpers: the block, the dot clock and the card's revision",
                  "The settings of the card in the machine. On SV3 a jumper is a 0; on JP1 a jumper is a 1.")
    cards = [
        (24, "SV3 (2 x 4): which 4K block", ["A pair with a jumper is a 0, open a 1,", "compared with ADDR15-12.",
                                             "Only pins 5-6 joined: 1101 = $D,", "the card answers at $D000-$DFFF."]),
        (434, "SV4 (1 x 3): the dot clock", ["1-2: the crystal itself (11.0592 MHz);", "2-3: half of it.", "In the machine: 1-2."]),
        (844, "JP1 (2 x 7): the read-back latch", ["The byte the CPU reads at $D801 (and", "every odd address above). A jumper on",
                                                  "3-4 makes bit 2 a 1: the ROM loads the", "80 x 24 table of V1.0-V1.2."]),
    ]
    for x, t, rows in cards:
        f.rect(x, 90, 372, 360, stroke=RULE, fill=PAPER, rx=10)
        f.text(x + 16, 118, t, size=14, weight="bold")
        f.lines(x + 16, 360, rows, size=12.5, gap=19)
    w = 30
    # SV3: 4 pairs across, bit names
    for i, (b, fit) in enumerate([("ADDR15", False), ("ADDR14", False), ("ADDR13", True), ("ADDR12", False)]):
        x = 80 + i * 70
        f.text(x + 10, 160, "%d" % (2 * i + 1), size=10.5, anchor="middle", color=MUTED)
        f.text(x + 10, 238, "%d" % (2 * i + 2), size=10.5, anchor="middle", color=MUTED)
        for r in range(2):
            f.rect(x, 170 + r * w, 20, 20, stroke=INK, fill="#d1d5db", rx=3)
        if fit:
            f.rect(x - 5, 165, 30, w + 30, stroke=INK, fill="none", sw=2.5, rx=5)
        f.text(x + 10, 258, b, size=11, anchor="middle", weight="bold")
        f.text(x + 10, 280, "0" if fit else "1", size=13, anchor="middle", mono=True, color=CTRL if fit else INK)
    f.text(80, 310, "ADDR15-12 must be 1 1 0 1", size=12.5)
    # SV4
    for i, l in enumerate(["1", "2", "3"]):
        x = 520 + i * w
        f.rect(x, 180, 20, 20, stroke=INK, fill="#d1d5db", rx=3)
        f.text(x + 10, 230, l, size=12, anchor="middle")
    f.rect(515, 175, w + 30, 30, stroke=INK, fill="none", sw=2.5, rx=5)
    # JP1
    for c in range(7):
        for r in range(2):
            f.rect(880 + c * w, 170 + r * w, 20, 20, stroke=INK, fill="#d1d5db", rx=3)
        f.text(890 + c * w, 160, "%d" % (2 * c + 1), size=10, anchor="middle", color=MUTED)
        f.text(890 + c * w, 238, "%d" % (2 * c + 2), size=10, anchor="middle", color=MUTED)
    f.rect(875 + 1 * w, 165, 30, w + 30, stroke=INK, fill="none", sw=2.5, rx=5)
    f.lines(880, 262, ["pin 3 is 5 V; pin 4 is the latch's input for", "bit 2 (the maker calls it 3D): joined, bit 2 = 1"], size=11.5, gap=17)
    f.save(P("jumpers.svg"))


# ---------------------------------------------------------------------------------------------------------------
# ---------------------------------------------------------------------------------------------------------------
def render():
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.0-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=20)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "video")
    block_diagram()
    address_map()
    char_to_dots()
    frame()
    write_timing()
    photo()
    reworks()
    jumpers()
    if os.path.exists(RENDER):
        render()
