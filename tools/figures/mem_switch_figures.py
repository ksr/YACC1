# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/mem-switch-how-it-works.md: the Mem Switch card V1.1 (sixteen bytes of "ROM" set on DIP
switches, at $0000-$000F) drawn for a reader who has never seen the YACC1.

    python3 tools/figures/mem_switch_figures.py [--render]   writes docs/cards/images/mem-switch-*

Every fact drawn here is from docs/cards/mem-switch.md, the V1.1 board
(hardware/cards/mem-switch/kicad/v1.1/mem-switch-v1.1.kicad_pcb, its nets read for the decoder and the switch wiring)
and the photo media/mem switch v1.1 top.jpeg. The render is made with
    python3 tools/render_populated.py hardware/cards/mem-switch/kicad/v1.1/mem-switch-v1.1.kicad_pcb OUT --top-only
(the default quarter turn stands the card with its bus connector at the bottom), cropped to the board.
bringup() is shared with tools/figures/mem_register_figures.py.
"""
import os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE  # noqa: E402
from yacc1_figs import tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(decode="teal", select="violet", bytes="orange", leds="yellow")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "mem-switch", "kicad", "v1.1", "mem-switch-v1.1.kicad_pcb")
RENDER = os.path.join(OUT, "mem-switch-v1.1-render-top.png")
P = lambda n: os.path.join(OUT, "mem-switch-" + n)

BYTES = ["%04d" % int(bin(i)[2:]) for i in range(16)]          # the DIP switches' names on the board: 0000 .. 1111
GROUPS = {
    "decode": ["V1", "IC4", "SW1", "RN1", "BRD-SEL0"],
    "select": ["IC1", "IC2", "IC3"],
    "bytes": ["IC%d" % i for i in range(5, 21)] + ["UNK" + b for b in BYTES] + ["RN%d" % i for i in range(2, 18)],
    "leds": ["RD%d" % i for i in range(16)] + ["R%d" % i for i in range(1, 18)] + ["PWR0"],
}
TAGS = {"PWR0": "PWR", "BRD-SEL0": "BRD-SEL", "V1": "V1 4078", "IC4": "IC4 74LS85", "IC1": "IC1 74ALS27",
        "IC2": "IC2 74LS138", "IC3": "IC3 74LS138", "SW1": "SW1 (ADDR4-7)", "IC5": "IC5", "IC10": "IC10", "IC20": "IC20",
        "UNK0000": "byte 0", "UNK0101": "byte 5", "UNK1111": "byte 15"}
NO_TAG = set(GROUPS["bytes"] + GROUPS["leds"]) - {"IC5", "IC10", "IC20", "UNK0000", "UNK0101", "UNK1111", "PWR0"} | {"RN1"}
LEGEND = [("decode", "address match"), ("select", "byte select"), ("bytes", "the sixteen bytes"),
          ("leds", "LEDs: byte, power")]


def render_standing():
    """The populated render, standing (bus connector at the bottom), cropped to the board."""
    from PIL import Image
    tmp = os.path.join(tempfile.mkdtemp(), "ms")
    subprocess.run([sys.executable, os.path.join(REPO, "tools", "render_populated.py"), PCB, tmp, "--top-only"],
                   check=True, stdout=subprocess.DEVNULL)
    im = Image.open(tmp + "-top.png")
    im = im.crop(im.getchannel("A").getbbox())
    im.save(RENDER, optimize=True)


def photo():
    """The card's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "mem switch v1.1 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size); clean.paste(im)
    clean.save(P("v1.1-photo.jpg"), "JPEG", quality=85, optimize=True)


def bringup(path, mark):
    """The machine during CPU bring-up: the memory card out, the two bring-up cards in. mark: 'switch' or 'register'."""
    f = Figure(1180, 570, "The YACC1 during CPU bring-up, with the two bring-up cards")
    f.title_block("Where the card sits: CPU bring-up, with the memory card removed",
                  "The memory card is taken out; the Mem Switch card gives the CPU its program, and the Mem Register card gives it RAM.")
    w, gap, x0, top, bot = 150, 12, 30, 110, 350
    cards = [("Sequencer", "two cards", ["logic and memory:", "the control unit,", "runs each", "instruction"], "seq"),
             ("ALU", "", ["arithmetic and", "logic; holds the", "accumulator"], None),
             ("Index register", "card 0 only", ["R0 (the PC),", "R1 (the stack", "pointer), R2, R3"], "reg"),
             ("I/O card", "", ["LEDs show the", "program's", "output"], None),
             ("Mem Switch", "$0000-$000F", ["16 bytes on", "DIP switches:", "the program"], "switch"),
             ("Mem Register", "$0010-$001F", ["16 bytes of", "RAM: variables", "and the stack"], "register"),
             ("Memory card", "taken out", ["its RAM, and its", "ROM after a reset,", "would also answer", "at $0000-$001F"], "out")]
    for i, (name, sub, words, key) in enumerate(cards):
        x = x0 + i * (w + gap)
        this, out = key == mark, key == "out"
        f.rect(x, top, w, bot - top, stroke=INK if this else AREA["off"][0], fill="#ffffff", sw=4 if this else 1.5,
               dash="7 5" if out else None)
        if this:
            f.rect(x + w / 2 - 44, top - 13, 88, 22, stroke=INK, fill=INK, rx=11)
            f.text(x + w / 2, top + 3, "this card", size=12, anchor="middle", weight="bold", color="#ffffff")
        f.text(x + w / 2, top + 34, name, size=14, anchor="middle", weight="bold", color=MUTED if out else INK)
        if sub:
            f.text(x + w / 2, top + 54, sub, size=12, anchor="middle", italic=True,
                   color=CTRL if out else (INK if key in ("switch", "register") else MUTED),
                   weight="bold" if key in ("switch", "register") else "normal")
        f.lines(x + 12, top + 86, words, size=12.5, gap=18, color=MUTED if out else INK)
        if not out:
            for j, c in enumerate((ADDR, DATA, CTRL)):
                lx = x + 40 + j * 35
                drives = (key, j) in (("seq", 2), ("reg", 0), ("switch", 1))
                f.wire([(lx, bot), (lx, 412 + j * 18)], c, 2.5, arrow=None)
                if drives:
                    f.path("M%g,%g L%g,%g" % (lx, bot, lx, bot + 34), c, 2.5, arrow="end")
    f.rect(20, 400, 1140, 60, stroke=INK, fill="#fafafa", rx=4)
    for j, c in enumerate((ADDR, DATA, CTRL)):
        f.path("M30,%g L1150,%g" % (412 + j * 18, 412 + j * 18), c, 4)
    f.text(20, 488, "The bus: address (blue), data (green), control (red). The arrows show a fetch from the Mem Switch card: "
           "R0 drives the address,", size=12.5)
    f.text(20, 506, "the sequencer the control lines, and the Mem Switch card the data.", size=12.5)
    f.text(20, 530, "The clock comes from a bench function generator plugged into the sequencer logic card's oscillator "
           "socket, in place of the crystal oscillator; run slowly, each byte's LEDs can be seen to light.", size=12.5,
           color=MUTED)
    f.save(path)


def block_diagram():
    f = Figure(1240, 660, "Block diagram of the Mem Switch card V1.1")
    f.title_block("Inside the Mem Switch card",
                  "Two checks on the address (page and block) and the read lines select the card; ADDR0-3 pick one byte, "
                  "whose buffer puts its switch settings on the data lines.")
    bus_x, bus_w = 24, 70
    f.rect(bus_x, 100, bus_w, 530, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(bus_x + bus_w / 2, 365, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    # the address checks
    f.chip(170, 110, 220, 74, "decode", "V1 4078", "8-input NOR", "high when ADDR8-15 are all 0", size=12)
    f.wire([(94, 147), (170, 147)], ADDR, 3)
    f.text(100, 139, "ADDR8-15", size=11.5, color=ADDR, weight="bold")
    f.chip(470, 110, 240, 74, "decode", "IC4 74LS85", "4-bit comparator", "ADDR4-7 = SW1 ?", size=12)
    f.wire([(390, 147), (470, 147)], INK, 2.2)
    f.text(398, 139, "page 0", size=11, color=MUTED)
    f.wire([(94, 210), (590, 210), (590, 184)], ADDR, 3)
    f.text(100, 202, "ADDR4-7", size=11.5, color=ADDR, weight="bold")
    f.chip(790, 110, 160, 74, "decode", "SW1", "4 switches", "ON = 1; all OFF: $0000", size=12)
    f.wire([(790, 147), (710, 147)], INK, 2.2)
    f.text(716, 139, "block", size=11, color=MUTED)
    # the read NOR
    f.chip(170, 260, 220, 84, "select", "IC1 74ALS27", "NOR, then a NOR as inverter", "output low when all three inputs are low", size=11.5)
    f.wire([(94, 302), (170, 302)], CTRL, 3)
    f.lines(100, 262, ["-VMA", "-BUS-EN", "-MEM-RD"], size=11, gap=13, color=CTRL)
    # the two decoders: four inputs each on the left (G1, -G2A, A-C, -G2B); crossings drawn as hops
    def hline(y, x0, x1, cross, color=INK, sw=2.2, arrow="end"):
        d = "M%g,%g" % (x0, y)
        for c in sorted(cross):
            d += " L%g,%g A7,7 0 0 1 %g,%g" % (c - 7, y, c + 7, y)
        f.path(d + " L%g,%g" % (x1, y), color, sw, arrow=arrow)
    f.chip(470, 236, 240, 88, "select", "IC2 74LS138", "ADDR3 = 0: bytes 0-7", None, size=12)
    f.chip(470, 350, 240, 88, "select", "IC3 74LS138", "ADDR3 = 1: bytes 8-15", None, size=12)
    xa3, xa, xe, xm = 404, 418, 434, 450        # the vertical runs: ADDR3, ADDR0-2, IC1's enable, the match
    for top, (g1, g2a, abc, g2b) in ((236, (250, 268, 290, 310)), (350, (364, 382, 404, 424))):
        f.wire([(xm, g1), (470, g1)], INK, 2.2)
        hline(g2a, xe, 470, [xm])
        hline(abc, xa, 470, [xe, xm], ADDR, 2.2)
        hline(g2b, xa3, 470, [xa, xe, xm], ADDR, 2.2)
        for y, n in ((g1, "G1"), (g2a, "-G2A"), (abc, "A-C"), (g2b, "-G2B")):
            f.text(475, y + 4, n, size=9.5, color=MUTED)
    f.circle(464, 424, 4.5, stroke=ADDR, fill="#ffffff", sw=1.8)       # IC3's ADDR3 arrives inverted
    # IC1's enable, the match and the low address bits, down the left side
    hline(302, 390, xe, [xa3, xa], INK, 2.2, arrow=None)
    f.path("M%g,268 L%g,382" % (xe, xe), INK, 2.2)
    f.dot(xe, 302, INK); f.dot(xe, 268, INK); f.dot(xe, 382, INK)
    f.wire([(680, 184), (680, 222), (xm, 222), (xm, 364)], INK, 2.2, arrow=None)
    f.dot(xm, 250, INK); f.dot(xm, 364, INK)
    f.text(690, 216, "match (also on the test pin BRD-SEL): the address is one of this card's 16 bytes", size=11.5)
    f.wire([(94, 470), (xa, 470), (xa, 290)], ADDR, 3, arrow=None)
    f.dot(xa, 404, ADDR)
    f.wire([(xa, 470), (xa3, 470)], ADDR, 2.2, arrow=None)
    f.path("M%g,470 L%g,310" % (xa3, xa3), ADDR, 2.2)
    f.dot(xa3, 424, ADDR); f.dot(xa, 470, ADDR)
    f.text(100, 462, "ADDR0-3", size=11.5, color=ADDR, weight="bold")
    f.lines(170, 500, ["ADDR0-2 go to both decoders' A-C inputs. ADDR3 goes straight to IC2's -G2B and,",
                       "inverted by IC1's third gate (the circle), to IC3's -G2B."], size=11, gap=15, color=ADDR)
    # the select lines and the bytes
    f.wire([(710, 280), (760, 280), (760, 470)], INK, 2.2, arrow=None)
    f.wire([(710, 394), (760, 394)], INK, 2.2, arrow=None)
    f.dot(760, 394, INK)
    f.text(770, 300, "-SEL0 to -SEL15:", size=12, weight="bold")
    f.text(770, 317, "one of them low", size=12)
    f.wire([(760, 470), (800, 470)], INK, 2.2)
    f.chip(800, 440, 190, 70, "bytes", "IC5-IC20 74LS244", "one buffer per byte", None, size=12)
    f.chip(1030, 440, 190, 70, "bytes", "16 DIP switch blocks", "8 switches each, pulled up", "ON = 0, OFF = 1", size=12)
    f.wire([(1030, 475), (990, 475)], INK, 2.2)
    f.wire([(895, 510), (895, 580), (94, 580)], DATA, 3)
    f.text(110, 572, "DATA0-7: the settings of the selected byte's eight switches", size=11.5, color=DATA, weight="bold")
    f.chip(1030, 300, 180, 64, "leds", "RD0-RD15", "one LED per byte", "lit while it is read", size=12)
    f.wire([(760, 420), (1120, 420), (1120, 364)], INK, 1.8)
    f.dot(760, 420, INK)
    f.text(24, 640, "No write path: the card ignores -MEM-WR. The board's schematic names the select lines SW0-SW15.",
           size=12, color=MUTED)
    f.save(P("block-diagram.svg"))


def address_walk():
    """Reading $0005: which part of the address each chip looks at."""
    f = Figure(1240, 470, "Reading $0005 from the Mem Switch card")
    f.title_block("Following one address: $0005",
                  "The address is split into four parts. The top twelve bits must match this card; the bottom four choose the byte.")
    bits = "0000000000000101"
    x0, y0, bw = 150, 110, 58
    for i, b in enumerate(bits):
        n = 15 - i
        x = x0 + i * bw
        group = "decode" if n >= 4 else "select"
        f.rect(x, y0, bw - 6, 44, stroke=AREA[group][0], fill=AREA[group][1], sw=1.6, rx=4)
        f.text(x + (bw - 6) / 2, y0 + 30, b, size=20, anchor="middle", weight="bold", mono=True)
        f.text(x + (bw - 6) / 2, y0 - 8, "%d" % n, size=11, anchor="middle", color=MUTED)
    f.text(24, y0 + 30, "$0005 =", size=18, weight="bold", mono=True)
    f.text(24, y0 - 8, "ADDR bit:", size=11, color=MUTED)
    groups = [(15, 8, "ADDR8-15 = 0", "V1: all zero, so page 0", "decode"),
              (7, 4, "ADDR4-7 = 0000", "IC4: equal to SW1 (all OFF), so the address is in this card's block", "decode"),
              (3, 3, "ADDR3 = 0", "IC2 is the decoder that answers", "select"),
              (2, 0, "ADDR0-2 = 101", "IC2's output 5 goes low: -SEL5", "select")]
    for k, (hi, lo, what, who, g) in enumerate(groups):
        xa = x0 + (15 - hi) * bw
        xb = x0 + (15 - lo) * bw + bw - 6
        y = 180
        f.path("M%g,%g L%g,%g L%g,%g L%g,%g" % (xa, y, xa, y + 8, xb, y + 8, xb, y), AREA[g][0], 2)
        cx = (xa + xb) / 2
        ty = 222 + (k % 2) * 46
        f.wire([(cx, y + 8), (cx, ty - 16)], AREA[g][0], 1.6)
        f.text(cx, ty, what, size=13, anchor="middle", weight="bold", color=INK)
        f.text(cx, ty + 18, who, size=12, anchor="middle", color=MUTED)
    f.lines(24, 340, ["With -VMA, -BUS-EN and -MEM-RD all low, -SEL5 goes low and turns on IC10, the 74LS244 of byte 5: the",
                      "settings of the block marked 0101 go out on DATA0-7, and RD5 lights."], size=13, gap=20)
    f.text(24, 420, "The board names each switch block by its byte number in binary: byte 5 is the block marked 0101.",
           size=12.5, color=MUTED)
    f.save(P("address-walk.svg"))


def one_bit():
    """One bit of one byte: a switch, a pull-up and a buffer input."""
    f = Figure(1000, 430, "One bit of a Mem Switch byte")
    f.title_block("One bit: a switch to ground and a pull-up",
                  "Switch ON connects the buffer's input to 0 V. OFF leaves the pull-up to hold it at 5 V.")
    for k, (state, bit) in enumerate([("OFF", 1), ("ON", 0)]):
        ox = 40 + k * 480
        f.text(ox, 112, "switch %s: the bit reads %d" % (state, bit), size=15, weight="bold")
        # +5 V and the pull-up
        f.text(ox + 120, 150, "+5 V", size=13, anchor="middle", weight="bold")
        f.path("M%g,156 L%g,176" % (ox + 120, ox + 120), INK, 2)
        f.rect(ox + 110, 176, 20, 56, stroke=AREA["bytes"][0], fill=AREA["bytes"][1], rx=2)
        f.text(ox + 140, 208, "pull-up (RN2-RN17)", size=12, color=MUTED)
        f.path("M%g,232 L%g,270" % (ox + 120, ox + 120), INK, 2)
        f.dot(ox + 120, 270)
        # the node to the buffer
        f.path("M%g,270 L%g,270" % (ox + 120, ox + 270), INK, 2)
        f.path("M%g,250 L%g,290 L%g,270 Z" % (ox + 270, ox + 270, ox + 305), AREA["bytes"][0], 2, fill=AREA["bytes"][1])
        f.text(ox + 250, 312, "one buffer of the 74LS244 (enabled)", size=12, color=MUTED)
        f.path("M%g,270 L%g,270" % (ox + 305, ox + 360), DATA, 2.5)
        f.text(ox + 366, 275, "DATA: %d" % bit, size=14, weight="bold", color=DATA, mono=True)
        # the switch to ground
        f.path("M%g,270 L%g,300" % (ox + 120, ox + 120), INK, 2)
        f.dot(ox + 120, 300)
        if state == "ON":
            f.path("M%g,300 L%g,340" % (ox + 120, ox + 120), INK, 2.5)
        else:
            f.path("M%g,300 L%g,334" % (ox + 120, ox + 100), INK, 2.5)
        f.dot(ox + 120, 340)
        f.path("M%g,340 L%g,356" % (ox + 120, ox + 120), INK, 2)
        f.path("M%g,356 L%g,356 M%g,362 L%g,362 M%g,368 L%g,368" % (ox + 104, ox + 136, ox + 110, ox + 130, ox + 116, ox + 124), INK, 2)
        f.text(ox + 146, 330, "DIP switch", size=12, color=MUTED)
        f.text(ox + 146, 372, "0 V", size=13, weight="bold")
    f.text(40, 410, "So a byte is entered inverted: every switch that should read 1 is OFF, every 0 is ON (with 74LS244s, as drawn).", size=13)
    f.save(P("one-bit.svg"))


def read_timing():
    f = Figure(1240, 520, "A read of the Mem Switch card, in the order things happen")
    f.title_block("One read, in the order things happen",
                  "Not to scale: the card has no clock; it simply reacts to the bus lines. Each column is one stage of the CPU's read.")
    t = Timing(f, 24, 130, 240, row_h=56, name_w=170)
    t.steps(4, ["address set", "-MEM-RD goes low", "the byte is out", "-MEM-RD goes high"], 114, 440)
    y, hi, lo = t.signal("ADDR0-15", [(0, 0.15, "x"), (0.15, 4, "bus")], ADDR)
    f.text(t.X(2.1), (hi + lo) / 2 + 5, "$0005, from the CPU", size=12, anchor="middle", weight="bold")
    t.signal("match", [(0, 0.5, 0), (0.5, 4, 1)], INK, note=("V1 and IC4 settle: the address is in this card's block", 0.55))
    t.signal("-MEM-RD", [(0, 1, 1), (1, 3, 0), (3, 4, 1)], CTRL, note=("-VMA and -BUS-EN are already low", 1.05))
    t.signal("-SEL5", [(0, 1.3, 1), (1.3, 3.2, 0), (3.2, 4, 1)], INK, note=("three gates later (IC1 twice, then IC2)", 1.35))
    y, hi, lo = t.signal("DATA0-7", [(0, 1.3, "z"), (1.3, 1.6, "x"), (1.6, 3.35, "bus"), (3.35, 4, "z")], DATA)
    f.text(t.X(2.45), (hi + lo) / 2 + 5, "byte 5's switch settings", size=12, anchor="middle", weight="bold")
    f.text(t.X(2.5), 462, "the CPU takes the byte in while -MEM-RD is low", size=12, anchor="middle", color=CTRL, weight="bold")
    t.key(24, 495)
    f.save(P("read-timing.svg"))


if __name__ == "__main__":
    if "--render" in sys.argv or not os.path.exists(RENDER):
        render_standing()
    photo()
    bringup(P("in-the-machine.svg"), "switch")
    block_diagram()
    address_walk()
    one_bit()
    read_timing()
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.1-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=20)
