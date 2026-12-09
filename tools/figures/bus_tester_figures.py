# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/bus-tester-how-it-works.md: the bus tester V1.1 ("YACC1 TEST BOARD V1.1") drawn for a
hobbyist or a builder who has never seen the YACC1.

    python3 tools/figures/bus_tester_figures.py      writes docs/cards/images/bus-tester-*

Every fact drawn here is from docs/cards/bus-tester.md, the V1.1 board (hardware/cards/bus-tester/kicad/v1.1), the
signal table embedded/libraries/YACC/YACC_Common_header.h, embedded/bus-tester/bus-driver/bus-driver.ino and
tools/busdrv.py (the commands, the memory read), and the photo media/test board v1.1 top.jpeg (the parts fitted).

The render bus-tester-v1.1-render-top.png is made with
    python3 tools/render_populated.py hardware/cards/bus-tester/kicad/v1.1/bus-tester-v1.1.kicad_pcb OUT --top-only --turn 270 --zoom 0.62
and turned a quarter left so the bus connector is at the bottom (render_standing() below does both).
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(mcu="teal", expanders="violet", pullups="yellow", local="orange", eeprom="pink")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "bus-tester", "kicad", "v1.1", "bus-tester-v1.1.kicad_pcb")
RENDER = os.path.join(OUT, "bus-tester-v1.1-render-top.png")
P = lambda n: os.path.join(OUT, "bus-tester-" + n)

GROUPS = {
    "mcu": ["IC10", "Q1", "C6", "C7", "JP1", "CPU-RESET0", "BUS-RESET0", "S-A0", "S-B0", "R8", "R25",
            "DTR-RESET0", "FTDI-VCC0"] + ["LED%d" % i for i in range(1, 6)] + ["R9", "R11", "R13", "R14", "R15"],
    "expanders": ["IC%d" % i for i in range(1, 7)] + ["R%d" % i for i in range(2, 8)] + ["R10", "R12"],
    "pullups": ["RN1", "RN2", "RN3", "RN4"],
    "local": ["IC8", "IC9", "IN0", "OUT0"] + ["S%d" % i for i in range(8)] + ["L%d" % i for i in range(8)]
             + ["R%d" % i for i in range(16, 25)],
    "eeprom": ["IC7", "JP2"],
    "tag": ["PWR0"],
}
TAGS = {"PWR0": "PWR", "IC10": "IC10 ATmega", "JP1": "JP1 FTDI", "CPU-RESET0": "CPU-RESET", "BUS-RESET0": "BUS-RESET",
        "S-A0": "S-A", "S-B0": "S-B", "IN0": "IN", "OUT0": "OUT", "DTR-RESET0": "DTR", "FTDI-VCC0": "FTDI-VCC"}
NO_TAG = set(["S%d" % i for i in range(8)] + ["L%d" % i for i in range(8)] + ["R%d" % i for i in range(2, 26)]
             + ["LED%d" % i for i in range(1, 6)] + ["C6", "C7"])
LEGEND = [("mcu", "the microcontroller and its controls"), ("expanders", "six port expanders"),
          ("pullups", "address and data pull-ups"), ("local", "local switches and LEDs"), ("eeprom", "EEPROM")]


def render_standing():
    """Render the board populated and stand it connector down (KiCad 10 needed; about 15 s)."""
    tmp = os.path.join(OUT, "bus-tester-tmp")
    subprocess.run([sys.executable, os.path.join(REPO, "tools", "render_populated.py"), PCB, tmp, "--top-only",
                    "--turn", "270", "--zoom", "0.62"], check=True, stdout=subprocess.DEVNULL)
    from PIL import Image
    im = Image.open(tmp + "-top.png").convert("RGB").rotate(90, expand=True)
    os.remove(tmp + "-top.png")
    px = im.load(); W, H = im.size
    xs, ys = [], []
    for y in range(0, H, 3):
        for x in range(0, W, 3):
            r, g, b = px[x, y]
            if not (r > 235 and g > 235 and b > 235) and not (r < 20 and g < 20 and b < 20):
                xs.append(x); ys.append(y)
    im = im.crop((max(min(xs) - 10, 0), max(min(ys) - 10, 0), min(max(xs) + 10, W), min(max(ys) + 10, H)))
    im.save(RENDER, optimize=True)


def photo():
    """The card's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "test board v1.1 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size); clean.paste(im)
    clean.save(P("v1.1-photo.jpg"), "JPEG", quality=85, optimize=True)


def in_the_machine():
    f = Figure(1180, 520, "Where the bus tester sits: in place of the CPU")
    f.title_block("The bus tester takes the control unit's place",
                  "The sequencer logic card comes out; the tester drives the bus from the Mac, one command at a time.")
    # the Mac
    f.rect(40, 110, 200, 120, stroke=INK, fill="#ffffff", rx=10)
    f.text(140, 150, "the Mac", size=15, anchor="middle", weight="bold")
    f.lines(140, 176, ["a Python script sends", "commands, reads replies"], size=12.5, anchor="middle", gap=18)
    f.wire([(240, 170), (340, 170)], INK, 2.5, arrow="both")
    f.lines(290, 150, ["USB serial", "19200 baud"], size=11.5, anchor="middle", gap=15)
    # the cards
    w, gap, x0, top, bot = 142, 12, 340, 110, 330
    cards = [("Bus tester", "this card", ["drives or reads", "every line"], True),
             ("Sequencer logic", "taken out", ["with the sequencer", "memory on it; it", "drives 17 lines", "whatever -BUS-EN", "says"], False),
             ("Memory", "card under test", ["RAM, ROM,", "CompactFlash"], False),
             ("I/O, video", "cards under test", ["any card that", "answers on the bus"], False),
             ("ALU, registers", "may stay in", ["the tester names", "register 8, which", "no card holds"], False)]
    for i, (name, tag, words, this) in enumerate(cards):
        x = x0 + i * (w + gap)
        out = tag == "taken out"
        f.rect(x, top, w, bot - top, stroke=INK if this else AREA["off"][0], fill="#ffffff", sw=4 if this else 1.5,
               dash="7 5" if out else None)
        f.text(x + w / 2, top + 26, name, size=14, anchor="middle", weight="bold", color=MUTED if out else INK)
        f.text(x + w / 2, top + 48, tag, size=12, anchor="middle", italic=True, color=CTRL if out else MUTED)
        f.lines(x + 14, top + 80, words, size=12.5, gap=18, color=MUTED if out else INK)
        if not out:
            for j, c in enumerate((ADDR, DATA, CTRL)):
                lx = x + 34 + j * 36
                f.wire([(lx, bot), (lx, 402 + j * 18)] if this else [(lx, 402 + j * 18 - 5), (lx, bot)], c, 2.5,
                       arrow="both" if c == DATA or this and c == CTRL else "end")
    f.rect(330, 390, 790, 60, stroke=INK, fill="#fafafa", rx=4)
    for j, c in enumerate((ADDR, DATA, CTRL)):
        f.path("M340,%g L1110,%g" % (402 + j * 18, 402 + j * 18), c, 4)
    f.text(330, 478, "The bus: address (blue), data (green), control (red). With the CPU's control unit out, the tester sets each line itself.",
           size=12.5)
    f.text(330, 498, "Data goes both ways; the tester also reads three control lines (BR-COND, -INT, IN).", size=12.5, color=MUTED)
    f.save(P("in-the-machine.svg"))


def block_diagram():
    f = Figure(1240, 680, "Block diagram of the bus tester V1.1")
    f.title_block("Inside the bus tester",
                  "One microcontroller; six port expanders on a two-wire I2C link. 84 of their 96 pins are bus pins; IC6's other twelve are local.")
    f.chip(40, 120, 220, 110, "mcu", "IC10 ATmega328", "the microcontroller", "runs the sketch loaded (bus-driver for tests)", size=11)
    f.rect(40, 270, 220, 70, stroke=INK, fill="#ffffff", rx=8)
    f.text(150, 298, "JP1: FTDI cable", size=12.5, anchor="middle", weight="bold")
    f.text(150, 318, "to the Mac, 19200 baud", size=11.5, anchor="middle")
    f.wire([(150, 270), (150, 230)], INK, 2.2, arrow="both")
    f.lines(40, 380, ["Also on the ATmega: the crystal (16 MHz),", "CPU-RESET (resets this card, not the bus),",
                      "five error LEDs, two switches (S-A, S-B)", "and the BUS-RESET button (not read)."], size=12, gap=18)
    # the I2C link
    f.wire([(260, 175), (330, 175)], INK, 3, arrow=None)
    f.wire([(330, 136), (330, 505), (260, 505)], INK, 3, arrow="end")
    f.text(338, 655, "I2C: two wires (SCL, SDA) shared by IC1-IC7; R10 and R12 pull them up", size=11.5, color=MUTED)
    exps = [("IC1", "0x20", "A3-A18", "ADDR0-15", ADDR), ("IC2", "0x21", "A19-A30, B3-B6", "DATA0-15", DATA),
            ("IC3", "0x22", "B7-B22", "register controls", CTRL), ("IC4", "0x23", "B23-B30, C3-C10", "memory, I/O, TMP strobes;\nregister and port numbers", CTRL),
            ("IC5", "0x24", "C11-C26", "ALU lines, -VMA, -INT, -INTA,\nBR-COND, IN, -IO-ADDR-LD", CTRL), ("IC6", "0x25", "C27-C30", "OUT, -BUS-EN, -RUN, -RESET;\nand the local byte", CTRL)]
    y0, h, g = 100, 72, 10
    for i, (ic, addr, pins, what, c) in enumerate(exps):
        y = y0 + i * (h + g)
        f.wire([(330, y + h / 2), (380, y + h / 2)], INK, 2.2, arrow="both")
        f.chip(380, y, 230, h, "expanders", "%s MCP23017" % ic, "I2C address %s" % addr, None, size=12)
        f.wire([(610, y + h - 11), (900, y + h - 11)], c, 3, arrow="both")
        lines = what.split("\n")
        f.text(622, y + 16, "pins " + pins, size=11.5, color=c, weight="bold")
        f.lines(622, y + 31, lines, size=11, gap=13, color=c)
    f.rect(900, 100, 80, 6 * (h + g) - g, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(940, 100 + (6 * (h + g) - g) / 2, "the bus connector", size=14, anchor="middle", weight="bold", rotate=-90)
    # pull-ups on address and data
    f.chip(1010, 120, 210, 76, "pullups", "RN3, RN4: address", "RN1, RN2: data (their", "sockets empty in the photo)", size=11.5)
    f.wire([(1010, 158), (980, 158)], INK, 1.8, arrow=None)
    f.chip(40, 560, 220, 80, "local", "IC8 374, IC9 244", "the local byte: S0-S7, L0-L7,", "and the IN switch and OUT LED", size=11)
    f.wire([(495, 100 + 5 * (h + g) + h), (495, 600), (260, 600)], INK, 2, arrow="both")
    f.text(505, 620, "IC6's other twelve pins: the local byte (not the bus)", size=11, color=MUTED)
    f.chip(40, 470, 220, 70, "eeprom", "IC7 EEPROM", "on the I2C link (0x57);", "not used by the sketch", size=11.5)
    f.save(P("block-diagram.svg"))


def read_example():
    f = Figure(1240, 580, "Reading one byte of memory from the bus tester")
    f.title_block("A memory read, one command at a time",
                  "Each column is one command from the Mac. Nothing depends on how long a column lasts: the tester sets a level and leaves it.")
    t = Timing(f, 24, 130, 240, row_h=62, name_w=150)
    t.steps(4, ["WR-ADDRBUS:61440#", "-MEM-RD:1#", "RD-DATABUS-L:0#", "-MEM-RD:0#"], 114, 400)
    y, hi, lo = t.signal("ADDR0-15", [(0, 4, "bus")], ADDR)
    f.text(t.X(2), (hi + lo) / 2 + 5, "$F000, from the tester (IC1)", size=12, anchor="middle", weight="bold")
    t.signal("-MEM-RD", [(0, 1, 1), (1, 3, 0), (3, 4, 1)], CTRL, note=("from the tester (IC4)", 1.05))
    y, hi, lo = t.signal("DATA0-7", [(0, 1, "z"), (1, 1.12, "x"), (1.12, 3, "bus"), (3, 4, "z")], DATA)
    f.text(t.X(2.06), (hi + lo) / 2 + 5, "the memory's byte", size=12, anchor="middle", weight="bold")
    y, hi, lo = t.signal("reply", [(0, 4, "z")], INK, label_color=INK)
    for i, r in enumerate(["Data: 61440 Complete >>", ">>", "Data: n Complete >>", ">>"]):
        f.rect(t.X(i + 0.5) - 7.6 * len(r) / 2 - 6, (hi + lo) / 2 - 11, 7.6 * len(r) + 12, 22, stroke="#ffffff", fill="#ffffff", sw=0)
        f.text(t.X(i + 0.5), (hi + lo) / 2 + 5, r, size=12.5, anchor="middle", mono=True, weight="bold" if i == 2 else "normal")
    f.lines(24, 452, ["Before these, once: ADDR-REG-ID3:1# (register 8: no register card drives the address), -BUS-EN:1# (the cards",
                      "may act), -VMA:1# (the address is valid), ADDRBUS-WR-MODE:1# and DATABUS-RD-MODE:1#. Numbers in commands",
                      "are decimal: 61440 is $F000. A line command answers >> alone; a bus command first sends Data: n (n the value) and Complete."],
            size=12.5, gap=19)
    t.key(24, 545)
    f.save(P("read-example.svg"))


if __name__ == "__main__":
    if "--render" in sys.argv or not os.path.exists(RENDER):
        render_standing()
    photo()
    in_the_machine()
    block_diagram()
    read_example()
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.1-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=1, font_px=20, turn=0)
