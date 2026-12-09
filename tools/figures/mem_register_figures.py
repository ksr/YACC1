# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/mem-register-how-it-works.md: the Mem Register card V1.0 (sixteen bytes of RAM made of
74x374 latches, at $0010-$001F) drawn for a reader who has never seen the YACC1.

    python3 tools/figures/mem_register_figures.py [--render]   writes docs/cards/images/mem-register-*

Every fact drawn here is from docs/cards/mem-register.md, the V1.0 board
(hardware/cards/mem-register/kicad/v1.0/mem-register-v1.0.kicad_pcb, its nets read for the latches and decoders), the
photo media/mem register v1.0 top.jpeg, and the microcode loaded in the machine
(firmware/microcode/ucode-generator2/build/kh/test.hex, `make keephold`): STAVR R3 ($4B) puts R3 on the address lines
from step 4, drives the accumulator onto the data lines in steps 4-6 (-AC-RD) and asserts -MEM-WR in step 5 only;
LDAVR R3 ($43) puts R3 on the address lines and asserts -MEM-RD in steps 3-7, and -AC-LD in step 5; its step 2
counts R0 up, and in a count step the counted card drives $FFFF on the data lines (register-how-it-works section 6). R3, not R7: during
bring-up only index register card 0 (R0-R3) was fitted.
The render is made as for the Mem Switch card (tools/figures/mem_switch_figures.py), whose bringup() is used here.
"""
import os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE  # noqa: E402
from yacc1_figs import tinted_render  # noqa: E402
from mem_switch_figures import bringup  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(decode="teal", rsel="violet", wsel="pink", bytes="orange", leds="yellow")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "mem-register", "kicad", "v1.0", "mem-register-v1.0.kicad_pcb")
RENDER = os.path.join(OUT, "mem-register-v1.0-render-top.png")
P = lambda n: os.path.join(OUT, "mem-register-" + n)

GROUPS = {
    "decode": ["V1", "IC4", "SW1", "RN1", "BRD-SEL0"],
    "rsel": ["IC1", "IC2", "IC3"],
    "wsel": ["IC7", "IC5", "IC6"],
    "bytes": ["IC%d" % i for i in range(8, 24)],
    "leds": ["RD%d" % i for i in range(1, 17)] + ["WR%d" % i for i in range(1, 17)] + ["RN2", "RN3", "RN4", "RN5", "PWR0", "R1"],
}
TAGS = {"PWR0": "PWR", "BRD-SEL0": "BRD-SEL", "V1": "V1 4078", "IC4": "IC4 74LS85", "IC1": "IC1 74ALS27",
        "IC2": "IC2 74LS138", "IC3": "IC3 74LS138", "IC7": "IC7 74ALS27", "IC5": "IC5 74LS138", "IC6": "IC6 74LS138",
        "IC8": "IC8 byte 0", "IC11": "IC11 byte 3", "IC23": "IC23 byte 15"}
NO_TAG = set(GROUPS["bytes"] + GROUPS["leds"]) - {"IC8", "IC11", "IC23", "PWR0"} | {"RN1"}
LEGEND = [("decode", "address match"), ("rsel", "read select"), ("wsel", "write select"),
          ("bytes", "the sixteen bytes"), ("leds", "LEDs: read, write, power")]


def render_standing():
    """The populated render, standing (bus connector at the bottom), cropped to the board."""
    from PIL import Image
    tmp = os.path.join(tempfile.mkdtemp(), "mr")
    subprocess.run([sys.executable, os.path.join(REPO, "tools", "render_populated.py"), PCB, tmp, "--top-only"],
                   check=True, stdout=subprocess.DEVNULL)
    im = Image.open(tmp + "-top.png")
    im = im.crop(im.getchannel("A").getbbox())
    im.save(RENDER, optimize=True)


def photo():
    """The card's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "mem register v1.0 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size); clean.paste(im)
    clean.save(P("v1.0-photo.jpg"), "JPEG", quality=85, optimize=True)


def block_diagram():
    f = Figure(1240, 700, "Block diagram of the Mem Register card V1.0")
    f.title_block("Inside the Mem Register card",
                  "One address match, then a read selector and a write selector, each picking one of the sixteen latches.")
    bus_x, bus_w = 24, 70
    f.rect(bus_x, 100, bus_w, 500, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(bus_x + bus_w / 2, 350, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    # the match: one wire, its own input on each decoder (G1)
    f.chip(170, 110, 380, 70, "decode", "V1 4078 + IC4 74LS85 + SW1", "address match",
           "ADDR8-15 all 0, and ADDR4-7 = SW1 (0001: $0010)", size=12)
    f.wire([(94, 145), (170, 145)], ADDR, 3)
    f.text(100, 137, "ADDR4-15", size=11.5, color=ADDR, weight="bold")
    f.wire([(550, 145), (630, 145), (630, 380), (660, 380)], INK, 2.2)
    f.wire([(630, 240), (660, 240)], INK, 2.2)
    f.dot(630, 240, INK)
    f.text(640, 140, "match (BRD-SEL): high for this card's sixteen addresses", size=11.5)
    hop = lambda y: "M390,%g L622,%g A8,8 0 0 1 638,%g L660,%g" % (y, y, y, y)
    # read path
    f.chip(170, 220, 220, 84, "rsel", "IC1 74ALS27", "two NOR gates", "low when all three are low", size=12)
    f.wire([(94, 262), (170, 262)], CTRL, 3)
    f.lines(100, 224, ["-VMA", "-BUS-EN", "-MEM-RD"], size=11, gap=13, color=CTRL)
    f.chip(660, 220, 230, 84, "rsel", "IC2, IC3 74LS138", "read decoders", "-RD0 to -RD15: one low", size=12)
    f.path(hop(262), INK, 2.2, arrow="end")
    # write path
    f.chip(170, 360, 220, 84, "wsel", "IC7 74ALS27", "two NOR gates", "low when all three are low", size=12)
    f.wire([(94, 402), (170, 402)], CTRL, 3)
    f.lines(100, 364, ["-VMA", "-BUS-EN", "-MEM-WR"], size=11, gap=13, color=CTRL)
    f.chip(660, 360, 230, 84, "wsel", "IC5, IC6 74LS138", "write decoders", "-WR0 to -WR15: one low", size=12)
    f.path(hop(402), INK, 2.2, arrow="end")
    # the low address bits: a branch into both pairs of decoders
    f.path("M94,330 L622,330 A8,8 0 0 1 638,330 L760,330", ADDR, 2.5)
    f.wire([(760, 330), (760, 304)], ADDR, 2.5)
    f.wire([(760, 330), (760, 360)], ADDR, 2.5)
    f.dot(760, 330, ADDR)
    f.text(100, 322, "ADDR0-3", size=11.5, color=ADDR, weight="bold")
    f.text(400, 322, "go to all four decoders", size=11, color=ADDR)
    f.lines(170, 475, ["ADDR0-2 pick one of eight outputs; ADDR3 picks the decoder:",
                       "IC2 / IC5 for bytes 0-7, IC3 / IC6 for bytes 8-15."], size=11, gap=15, color=MUTED)
    # the latches
    f.chip(960, 270, 230, 120, "bytes", "IC8-IC23 74LS374", "sixteen 8-bit latches", "-OC low: outputs on; CLK rising: store", size=12)
    f.wire([(890, 262), (930, 262), (930, 300), (960, 300)], INK, 2.2)
    f.text(894, 282, "-RDn", size=11, weight="bold")
    f.text(957, 292, "-OC", size=10.5, color=MUTED, anchor="end")
    f.wire([(890, 402), (930, 402), (930, 360), (960, 360)], INK, 2.2)
    f.text(894, 394, "-WRn", size=11, weight="bold")
    f.text(957, 352, "CLK", size=10.5, color=MUTED, anchor="end")
    # the LEDs: green on -RDn, red on -WRn
    f.chip(960, 140, 230, 64, "leds", "RD1-RD16 (green)", "lit while its byte is read", None, size=11.5)
    f.wire([(910, 262), (910, 172), (960, 172)], INK, 1.6)
    f.dot(910, 262, INK)
    f.chip(960, 430, 180, 64, "leds", "WR1-WR16 (red)", "lit while written", None, size=11.5)
    f.wire([(910, 402), (910, 462), (960, 462)], INK, 1.6)
    f.dot(910, 402, INK)
    # data both ways
    f.wire([(1170, 390), (1170, 560), (94, 560)], DATA, 3, arrow="both")
    f.text(110, 552, "DATA0-7: the latches' inputs and outputs are both wired to these lines", size=11.5, color=DATA,
           weight="bold")
    f.text(24, 640, "The decoder outputs are named from 0, the LED labels on the board start at 1: byte 0's LEDs are RD1 "
           "and WR1.", size=12, color=MUTED)
    f.save(P("block-diagram.svg"))


def one_byte():
    """One byte: a 74LS374 with its inputs and outputs on the same data lines."""
    f = Figure(1100, 470, "One byte of the Mem Register card: a 74LS374")
    f.title_block("One byte: a latch whose inputs and outputs share the data lines",
                  "Its inputs only listen. Its outputs are off unless the byte is read, so they never drive the lines "
                  "while the CPU does.")
    cx, cy, cw, ch = 400, 120, 260, 250
    f.rect(cx, cy, cw, ch, stroke=AREA["bytes"][0], fill=AREA["bytes"][1], sw=2, rx=6)
    f.text(cx + cw / 2, cy + 30, "74LS374", size=16, anchor="middle", weight="bold")
    f.text(cx + cw / 2, cy + 50, "eight flip-flops", size=12.5, anchor="middle", color=MUTED)
    f.text(cx + 14, cy + 110, "D0-D7", size=13, weight="bold", mono=True)
    f.text(cx + cw - 14, cy + 110, "Q0-Q7", size=13, weight="bold", anchor="end", mono=True)
    f.text(cx + 14, cy + 200, "CLK", size=13, weight="bold", mono=True)
    f.text(cx + cw - 14, cy + 200, "-OC", size=13, weight="bold", anchor="end", mono=True)
    # the data lines: in to D, out from Q round the top
    f.path("M120,%g L%g,%g" % (cy + 105, cx, cy + 105), DATA, 3, arrow="end")
    f.path("M%g,%g L%g,%g L%g,%g L120,%g L120,%g" % (cx + cw, cy + 105, cx + cw + 110, cy + 105, cx + cw + 110, cy - 20,
                                                     cy - 20, cy + 95), DATA, 3, arrow="end")
    f.dot(120, cy + 105, DATA)
    f.path("M40,%g L120,%g" % (cy + 105, cy + 105), DATA, 3, arrow="both")
    f.text(40, cy + 95, "DATA0-7", size=13, color=DATA, weight="bold")
    f.lines(cx + cw + 120, cy + 110, ["three-state outputs:", "off unless -OC is low"], size=12, gap=16, color=MUTED)
    # the controls
    f.path("M180,%g L%g,%g" % (cy + 195, cx, cy + 195), INK, 2.2, arrow="end")
    f.text(180, cy + 185, "-WRn from IC5/IC6", size=12.5, weight="bold")
    f.path("M%g,%g L%g,%g" % (cx + cw + 200, cy + 195, cx + cw, cy + 195), INK, 2.2, arrow="end")
    f.text(cx + cw + 200, cy + 185, "-RDn from IC2/IC3", size=12.5, weight="bold", anchor="end")
    f.lines(40, 410, ["Write: -WRn goes low with -MEM-WR and back high when -MEM-WR ends. On that rising edge the eight",
                      "flip-flops store what is on DATA0-7, and keep it. Read: -RDn low turns the outputs on, and the byte",
                      "goes out on the same lines. At any other time the outputs are off and the latch only listens."],
            size=13, gap=20)
    f.save(P("one-byte.svg"))


def write_timing():
    f = Figure(1240, 560, "STAVR R3 writing $42 to $0013 on the Mem Register card")
    f.title_block("A write: STAVR R3, with R3 = $0013 and the accumulator = $42",
                  "Steps 3-8 of the instruction, as the microcode runs it. One step is two periods of the clock.")
    t = Timing(f, 24, 130, 160, row_h=58, name_w=170)
    t.steps(6, ["3", "4", "5", "6", "7", "8"], 114, 450)
    y, hi, lo = t.signal("ADDR0-15", [(0, 1, "bus"), (1, 6, "bus")], ADDR)
    f.text(t.X(0.5), (hi + lo) / 2 + 5, "PC", size=12, anchor="middle", weight="bold")
    f.text(t.X(3.5), (hi + lo) / 2 + 5, "$0013, from R3", size=12, anchor="middle", weight="bold")
    t.signal("-MEM-WR", [(0, 2, 1), (2, 3, 0), (3, 6, 1)], CTRL, note=("from the sequencer", 2.05))
    t.signal("-WR3", [(0, 2.1, 1), (2.1, 3.1, 0), (3.1, 6, 1)], INK, note=("delayed by IC7 and IC5", 3.2))
    y, hi, lo = t.signal("DATA0-7", [(0, 1, "z"), (1, 4, "bus"), (4, 6, "z")], DATA)
    f.text(t.X(2.5), (hi + lo) / 2 + 5, "$42, from the accumulator", size=12, anchor="middle", weight="bold")
    y, hi, lo = t.signal("byte 3", [(0, 3.1, "bus"), (3.1, 6, "bus")], INK)
    f.text(t.X(1.55), (hi + lo) / 2 + 5, "what it held before", size=12, anchor="middle")
    f.text(t.X(4.55), (hi + lo) / 2 + 5, "$42", size=12, anchor="middle", weight="bold")
    x = t.X(3.1)
    f.path("M%g,%g L%g,%g" % (x, 114, x, 450), CTRL, 1.6, dash="3 3")
    f.text(x + 6, 466, "-WR3 goes high: IC11 (byte 3) stores the byte", size=12, color=CTRL, weight="bold")
    f.text(24, 500, "The accumulator drives the data lines in steps 4, 5 and 6: one step before -MEM-WR goes low and one "
           "step after it goes high, so the byte is steady when the latch stores it.", size=12.5)
    t.key(24, 535)
    f.save(P("write-timing.svg"))


def read_timing():
    f = Figure(1240, 560, "LDAVR R3 reading $0013 on the Mem Register card")
    f.title_block("A read: LDAVR R3, with R3 = $0013 and byte 3 holding $42",
                  "Steps 2-7 of the instruction, as the microcode runs it. One step is two periods of the clock.")
    t = Timing(f, 24, 130, 160, row_h=58, name_w=170)
    t.steps(6, ["2", "3", "4", "5", "6", "7"], 114, 450)
    y, hi, lo = t.signal("ADDR0-15", [(0, 1, "bus"), (1, 6, "bus")], ADDR)
    f.text(t.X(0.5), (hi + lo) / 2 + 5, "PC", size=12, anchor="middle", weight="bold")
    f.text(t.X(3.5), (hi + lo) / 2 + 5, "$0013, from R3", size=12, anchor="middle", weight="bold")
    t.signal("-MEM-RD", [(0, 1, 1), (1, 6, 0)], CTRL, note=("from the sequencer", 1.05))
    t.signal("-RD3", [(0, 1.1, 1), (1.1, 6, 0)], INK, note=("delayed by IC1 and IC2", 1.15))
    y, hi, lo = t.signal("DATA0-7", [(0, 1, "bus"), (1, 1.1, "z"), (1.1, 6, "bus")], DATA)
    f.text(t.X(0.5), (hi + lo) / 2 + 5, "$FF, card 0", size=12, anchor="middle", weight="bold")
    f.text(t.X(3.55), (hi + lo) / 2 + 5, "$42, from IC11 (byte 3)", size=12, anchor="middle", weight="bold")
    t.signal("-AC-LD", [(0, 3, 1), (3, 4, 0), (4, 6, 1)], CTRL, note=("the accumulator takes the byte", 3.05))
    f.text(24, 500, "Byte 3's outputs drive the data lines for as long as -RD3 is low; the accumulator takes the byte in "
           "step 5, and byte 3 still holds it.", size=12.5)
    t.key(24, 535)
    f.save(P("read-timing.svg"))


if __name__ == "__main__":
    if "--render" in sys.argv or not os.path.exists(RENDER):
        render_standing()
    photo()
    bringup(P("in-the-machine.svg"), "register")
    block_diagram()
    one_byte()
    write_timing()
    read_timing()
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.0-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=20)
