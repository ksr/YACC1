# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/protocard-how-it-works.md: the Protocard V1.0 (a bus card with every connector pin brought
out to header rows) drawn for a reader who has never seen the YACC1.

    python3 tools/figures/protocard_figures.py      writes docs/cards/images/protocard-*

Every fact drawn here is from docs/cards/protocard.md, the V1.0 board
(hardware/cards/protocard/kicad/v1.0/protocard-v1.0.kicad_pcb: each header pin sits in the column of the connector pin
it is wired to, SV1/SV4 over row A, SV2/SV5 over row B, SV3/SV6 over row C, pin 1 on the right with the card standing),
the Bus V3.2 pin names (pin_table() in tools/figures/backplane_figures.py), and the microcode loaded in the machine
(firmware/microcode/ucode-generator2/build/kh/test.hex, `make keephold`): OUTA PA ($6A) puts port 1010 on IO-ADDR0-3
and the accumulator on the data lines in steps 3-8, and asserts -IO-WR in step 6 only. The example circuit (a 74LS138
and a 74HCT374 on port PA) is an illustration, not a card of the machine. The render is the existing
docs/cards/images/protocard-v1.0-render-top.png; this script only tints a copy of it.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE  # noqa: E402
from yacc1_figs import tinted_render  # noqa: E402
from backplane_figures import pin_table, kind  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(headers="teal", power="yellow", proto="grey", example="orange")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "protocard", "kicad", "v1.0", "protocard-v1.0.kicad_pcb")
RENDER = os.path.join(OUT, "protocard-v1.0-render-top.png")
P = lambda n: os.path.join(OUT, "protocard-" + n)

GROUPS = {"headers": ["SV1", "SV2", "SV3", "SV4", "SV5", "SV6"], "power": ["PWR0", "R1"]}
TAGS = {"PWR0": "PWR", "SV1": "SV1 (row A, pins 1-20)", "SV4": "SV4 (row A, pins 21-32)"}
NO_TAG = {"SV2", "SV3", "SV5", "SV6", "R1"}
LEGEND = [("headers", "the header holes: three rows, six headers SV1-SV6"), ("power", "power LED and its resistor")]

# the example: an output port at PA, the pins it uses
EXAMPLE = {"IO-ADDR0", "IO-ADDR1", "IO-ADDR2", "IO-ADDR3", "-IO-WR"} | {"DATA%d" % i for i in range(8)}


def in_the_machine():
    f = Figure(1180, 470, "Where the protocard sits: in any free socket")
    f.title_block("Where the protocard sits: in any free socket, alongside the other cards",
                  "Every pin of the bus is wired to a header hole; a circuit built on the card connects to the lines it needs.")
    w, gap, x0, top, bot = 150, 12, 30, 110, 300
    cards = [("Sequencer", ["two cards:", "the control unit;", "drives the", "control lines"]), ("ALU", ["arithmetic,", "the accumulator"]),
             ("Index register", ["two cards:", "R0-R7; drive", "the address"]), ("Memory", ["RAM, ROM,", "CompactFlash"]), ("I/O card", ["serial console,", "switches, LEDs"]),
             ("Video", ["the screen"]), ("Protocard", ["your circuit,", "wired to the", "header rows"])]
    for i, (name, words) in enumerate(cards):
        x = x0 + i * (w + gap)
        this = name == "Protocard"
        f.rect(x, top, w, bot - top, stroke=INK if this else AREA["off"][0], fill="#ffffff", sw=4 if this else 1.5)
        if this:
            f.rect(x + w / 2 - 44, top - 13, 88, 22, stroke=INK, fill=INK, rx=11)
            f.text(x + w / 2, top + 3, "this card", size=12, anchor="middle", weight="bold", color="#ffffff")
        f.text(x + w / 2, top + 34, name, size=14, anchor="middle", weight="bold")
        f.lines(x + 12, top + 66, words, size=12.5, gap=18)
        for j, c in enumerate((ADDR, DATA, CTRL)):
            lx = x + 40 + j * 35
            f.wire([(lx, bot), (lx, 362 + j * 18)], c, 2.5, arrow=None)
    f.rect(20, 350, 1140, 60, stroke=INK, fill="#fafafa", rx=4)
    for j, c in enumerate((ADDR, DATA, CTRL)):
        f.path("M30,%g L1150,%g" % (362 + j * 18, 362 + j * 18), c, 4)
    f.text(20, 438, "The bus: address (blue), data (green), control (red; the I/O port number IO-ADDR0-3 is among the control lines).", size=12.5)
    f.text(20, 458, "The protocard has no chip of its own: it brings each bus pin out to a header hole.", size=12.5)
    f.save(P("in-the-machine.svg"))


def header_map(path, highlight=None, title=None, sub=None):
    """The header rows as the card stands: row C on top, row A nearest the connector, pin 32 on the left."""
    t = pin_table()
    cw, x0 = 36, 70
    f = Figure(x0 + 32 * cw + 40, 620, title or "The protocard's header rows and the bus signal on each hole")
    f.title_block(title or "What is on each header hole (Bus V3.2 names)",
                  sub or "Each hole sits straight above the connector pin it is wired to: same row, same pin number.")
    colour = {"addr": ADDR, "data": DATA, "ctrl": CTRL}
    rows = [("C", "SV6", "SV3"), ("B", "SV5", "SV2"), ("A", "SV4", "SV1")]
    top, rh = 120, 140
    for r, (row, left, right) in enumerate(rows):
        y = top + r * rh
        f.text(24, y + 70, row, size=20, weight="bold", anchor="middle")
        for n in range(1, 33):
            x = x0 + (32 - n) * cw
            name = t[row][n]
            k = kind(name)
            on = highlight is None or name in highlight
            if k == "power":
                s, fl = AREA["power"]
                f.rect(x + 2, y, cw - 4, 118, stroke=s, fill=fl, rx=3, sw=1)
                c = INK
            else:
                f.rect(x + 2, y, cw - 4, 118, stroke=colour[k] if on else RULE,
                       fill="#ffffff" if highlight is None or not on else AREA["example"][1], rx=3, sw=2 if (highlight and on) else 1)
                c = colour[k] if on else "#b6bcc4"
            f.text(x + cw / 2 + 4, y + 112, name, size=11, mono=True, weight="bold", color=c, rotate=-90)
            if r == 2:
                f.text(x + cw / 2, y + 136, str(n), size=11, anchor="middle", color=MUTED)
        # the two headers of this row
        f.path("M%g,%g L%g,%g" % (x0 + 2, y - 6, x0 + 12 * cw - 2, y - 6), AREA["headers"][0], 2)
        f.text(x0 + 6 * cw, y - 11, left + ": connector pins 21-32 (" + left + " pins 1-12)", size=11.5, anchor="middle", color=AREA["headers"][0])
        f.path("M%g,%g L%g,%g" % (x0 + 12 * cw + 2, y - 6, x0 + 32 * cw - 2, y - 6), AREA["headers"][0], 2)
        f.text(x0 + 22 * cw, y - 11, right + ": connector pins 1-20 (" + right + " pins 1-20)", size=11.5, anchor="middle", color=AREA["headers"][0])
    f.text(x0 + 16 * cw, top + 3 * rh + 18, "connector pin number", size=11.5, anchor="middle", color=MUTED)
    f.text(24, top + 3 * rh + 46, "Yellow: power (GND and +5 V, in pins 1, 2, 31 and 32 of every row). Blue: address. "
           "Green: data. Red: control, the I/O port number IO-ADDR0-3 included. A name that starts with \"-\" is active low.", size=12.5)
    f.save(path)


def example_circuit():
    f = Figure(1180, 470, "An example: an output port at PA built on the protocard")
    f.title_block("An example: eight LEDs on port PA, with two chips",
                  "Not a card of the machine: a first circuit to build on the protocard. OUTA PA shows the accumulator on the LEDs.")
    # the decoder
    f.chip(330, 110, 240, 150, "example", "74LS138", "3-to-8 decoder", "-Y2 low: a write to PA", size=13)
    ins = [("IO-ADDR0  (C7)", "A  pin 1"), ("IO-ADDR1  (C8)", "B  pin 2"), ("IO-ADDR2  (C9)", "C  pin 3"),
           ("IO-ADDR3  (C10)", "G1  pin 6"), ("-IO-WR  (B26)", "-G2A  pin 4"), ("GND", "-G2B  pin 5")]
    for i, (sig, pin) in enumerate(ins):
        y = 130 + i * 22
        c = CTRL if sig.startswith(("IO", "-IO")) else INK
        f.wire([(170, y), (330, y)], c, 2, arrow="end")
        f.text(160, y + 4, sig, size=12, anchor="end", mono=True, color=c, weight="bold")
        f.text(338, y + 4, pin, size=11, color=MUTED)
    # the latch
    f.chip(680, 110, 220, 150, "example", "74HCT374", "8-bit register", "-OC (pin 1) to GND", size=13)
    f.wire([(570, 200), (680, 200)], INK, 2.2)
    f.text(576, 192, "-Y2 (13) to CLK (11)", size=11, weight="bold")
    f.wire([(90, 300), (790, 300), (790, 260)], DATA, 3)
    f.text(90, 292, "DATA0-7  (A19-A26)", size=12, mono=True, color=DATA, weight="bold")
    f.text(800, 285, "to D0-D7", size=11.5, color=DATA)
    # the LEDs
    for i in range(8):
        x = 940 + i * 26
        f.circle(x, 185, 9, stroke=CTRL, fill="#fee2e2")
    f.wire([(900, 185), (928, 185)], INK, 2.2)
    f.text(925, 150, "8 LEDs to GND, each", size=11.5, color=MUTED)
    f.text(925, 166, "through 1k: lit = 1", size=11.5, color=MUTED)
    f.lines(90, 350, ["The 138's enables are all on during a write to any port P8-PF: G1 is IO-ADDR3 (high), -G2A is -IO-WR (low), -G2B is",
                      "tied low; IO-ADDR0-2 = 010 selects output -Y2, so only a write to PA pulls -Y2 low. It rises again when -IO-WR ends;",
                      "that rising edge clocks the 374, which holds the byte on the LEDs until the next OUTA PA.",
                      "Power both chips from the header rows: VCC and GND are in pins 2 and 1 of every row."], size=12.5, gap=20)
    f.save(P("example-circuit.svg"))


def example_timing():
    f = Figure(1240, 500, "OUTA PA on the bus, from the microcode loaded in the machine")
    f.title_block("OUTA PA: what the example circuit sees",
                  "Steps 3-8 of the instruction, as the machine runs it. One step is two periods of the 1 MHz clock: 2 us.")
    t = Timing(f, 24, 130, 160, row_h=58, name_w=170)
    t.steps(6, ["3", "4", "5", "6", "7", "8"], 114, 390)
    y, hi, lo = t.signal("IO-ADDR0-3", [(0, 6, "bus")], CTRL)
    f.text(t.X(3), (hi + lo) / 2 + 5, "1010: port PA", size=12, anchor="middle", weight="bold")
    t.signal("-IO-WR", [(0, 3, 1), (3, 4, 0), (4, 6, 1)], CTRL)
    t.signal("-Y2", [(0, 3.1, 1), (3.1, 4.1, 0), (4.1, 6, 1)], INK, note=("one gate later", 3.15))
    y, hi, lo = t.signal("DATA0-7", [(0, 6, "bus")], DATA)
    f.text(t.X(3), (hi + lo) / 2 + 5, "the accumulator", size=12, anchor="middle", weight="bold")
    x = t.X(4.1)
    f.path("M%g,%g L%g,%g" % (x, 114, x, 390), CTRL, 1.6, dash="3 3")
    f.text(x + 6, 408, "-Y2 rises: the 374 takes the byte", size=12, color=CTRL, weight="bold")
    f.text(24, 444, "The port number and the data arrive in step 3, well before -IO-WR falls, and stay until step 8, well after it rises: "
           "the byte is steady when the 374 takes it.", size=12.5)
    t.key(24, 475)
    f.save(P("example-timing.svg"))


if __name__ == "__main__":
    in_the_machine()
    header_map(P("header-map.svg"))
    header_map(P("example-pins.svg"), EXAMPLE, "The pins the example uses",
               "Highlighted: IO-ADDR0-3 (C7-C10), -IO-WR (B26) and DATA0-7 (A19-A26), plus power from any row.")
    example_circuit()
    example_timing()
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.0-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=1, font_px=20)
