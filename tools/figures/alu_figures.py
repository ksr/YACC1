# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/alu-how-it-works.md: the ALU card V3.2 drawn for a hobbyist or a builder who has never
seen the YACC1.

    python3 tools/figures/alu_figures.py      writes docs/cards/images/alu-*.svg and the tinted render

Every fact drawn here is from docs/cards/alu.md, the V3.2 schematic and board
(hardware/cards/alu/kicad/v3.2/alu-v3.2.kicad_pcb), firmware/microcode/ucode-generator2/{CodeGen.h,accumulator.c,branch.c},
the microcode loaded in the machine (`make keephold`, for the worked examples: ADDI $B0, SHL $B6, BRZ $A1) and the
photo media/alu v3.2 top.jpeg (the jumper positions).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(bus="teal", acc="violet", add="orange", logic="yellow", shift="pink", cond="lime", glue="grey")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "alu", "kicad", "v3.2", "alu-v3.2.kicad_pcb")
RENDER = os.path.join(OUT, "alu-v3.2-render-top.png")
P = lambda n: os.path.join(OUT, "alu-" + n)

GROUPS = {
    "bus": ["IC10", "IC11", "RN1", "RN2"],
    "acc": ["IC5", "IC2", "IC3", "IC12", "IC13"],
    "add": ["IC33", "IC34", "IC35", "IC36", "IC37"],
    "logic": ["IC18", "IC19", "IC20", "IC21", "IC22", "IC23", "IC14", "IC15", "IC17", "IC16"],
    "shift": ["IC28", "IC29", "IC30", "IC31", "IC32"],
    "cond": ["IC24", "IC25", "V1", "V2", "IC26"],
    "glue": ["IC1", "IC4", "IC6", "IC7", "IC8", "IC9", "IC27", "JP1", "JP2"],
    "tag": ["SV1", "PWR0"],
}
TAGS = {"PWR0": "PWR", "IC5": "IC5 accumulator", "IC9": "IC9 carry"}
NO_TAG = set()
LEGEND = [("bus", "bus transceivers"), ("acc", "accumulator and load path"), ("add", "adder"),
          ("logic", "AND, OR, XOR, zero"), ("shift", "shift register"), ("cond", "compare and branch test"),
          ("glue", "function select, carry, gates")]

# the function and condition codes (ALU2..0), from docs/cards/alu.md section 2 and CodeGen.h
CODES = [(0, "DATA", "pass the operand", "always true", "BR, BRDEV, BRVR, JSR, RET"),
         (1, "SUB", "AC - operand", "operand < AC", "BRGT"),
         (2, "AND", "AC AND operand", "operand = AC", "BREQ, BRNEQ"),
         (3, "OR", "AC OR operand", "operand > AC", "BRLT"),
         (4, "XOR", "AC XOR operand", "low byte = 0", "BRZ, BRNZ"),
         (5, "SHIFT", "the shift register", "the IN line", "BRINH, BRINL"),
         (6, "ZERO", "0", "all 16 bits = 0", "BR16Z, BR16NZ"),
         (7, "ADD", "AC + operand", "the carry is 1", "BRC")]
AREA_OF = {"DATA": "acc", "SUB": "add", "AND": "logic", "OR": "logic", "XOR": "logic", "SHIFT": "shift",
           "ZERO": "logic", "ADD": "add"}


# ---------------------------------------------------------------------------------------------------------------
def block_diagram():
    f = Figure(1300, 900, "Block diagram of the ALU card V3.2")
    f.title_block("Inside the ALU card",
                  "Green: data (BDATA, the card's own data bus). Violet: the accumulator's value. Black: a block's result. Red: control.")
    ACV = AREA["acc"][0]
    # the bus
    f.rect(24, 100, 70, 770, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(64, 480, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    # transceivers
    f.chip(120, 106, 170, 74, "bus", "IC10, IC11", "74HC245", "DATA0-15 to BDATA0-15", size=12)
    f.wire([(94, 132), (120, 132)], DATA, 3, arrow="both")
    f.text(97, 124, "DATA", size=10.5, color=DATA)
    f.wire([(94, 168), (120, 168)], CTRL, 2)
    f.lines(124, 198, ["on: -ALU-FUNC and -BUS-EN low", "direction: -AC-RD"], size=10.5, color=CTRL)
    # BDATA, the card's own data bus
    f.wire([(290, 140), (1270, 140)], DATA, 4, arrow=None)
    f.text(1265, 128, "BDATA0-15", size=13, anchor="end", color=DATA, weight="bold")
    # the function blocks: DATA, ADD/SUB, AND, OR, XOR, ZERO, SHIFT
    blocks = [("acc", "IC13", "DATA: pass", True, False), ("add", "IC33-IC37", "ADD / SUB", True, True),
              ("logic", "IC18-IC20", "AND", True, True), ("logic", "IC21-IC23", "OR", True, True),
              ("logic", "IC14, 15, 17", "XOR", True, True), ("logic", "IC16", "ZERO: 0", False, False),
              ("shift", "IC28-IC32", "SHIFT", False, True)]
    bx, bw, by, gap = 340, 118, 300, 10
    # the enable line from IC8 and the accumulator's value, above the blocks
    xe = [bx + i * (bw + gap) for i in range(7)]
    f.wire([(290, 236), (xe[-1] + 16, 236)], CTRL, 2, arrow=None)
    f.text(318, 230, "IC8 switches on one block", size=11, color=CTRL)
    f.wire([(xe[1] + 90, 268), (1250, 268)], ACV, 2.5, arrow=None)
    for i, (k, ref, job, bd, ac) in enumerate(blocks):
        x = xe[i]
        f.chip(x, by, bw, 74, k, ref, job, size=12)
        f.wire([(x + 16, 236), (x + 16, by)], CTRL, 1.6)
        f.dot(x + 16, 236, CTRL)
        if bd:
            f.wire([(x + 59, 140), (x + 59, by)], DATA, 2)
            f.dot(x + 59, 140, DATA)
        if ac:
            f.wire([(x + 100, 268), (x + 100, by)], ACV, 2)
            f.dot(x + 100, 268, ACV)
        f.wire([(x + bw / 2, by + 74), (x + bw / 2, 420)], INK, 2, arrow=None)
    f.wire([(xe[0] + bw / 2, 420), (xe[-1] + bw / 2, 420)], INK, 3, arrow=None)
    f.text(xe[2], 442, "INV-IN0-7: the chosen block's result", size=12, color=INK)
    # the shift register's own controls
    f.text(xe[-1] + bw, 392, "-SR-LD", size=11, anchor="end", color=CTRL, weight="bold")
    # the function select
    f.chip(120, 236, 170, 70, "glue", "IC8 74HC138", "picks one block", "by ALU0-2", size=12)
    f.wire([(94, 290), (120, 290)], CTRL, 2.5)
    f.text(97, 282, "ALU0-3", size=10.5, color=CTRL)
    f.wire([(290, 260), (290, 236)], CTRL, 2, arrow=None)
    f.lines(120, 330, ["ALU0-3 also go to the shift", "register, the carry logic and", "the condition selector"],
            size=10.5, color=CTRL)
    # load path
    f.chip(600, 470, 260, 64, "acc", "IC3 / IC2", "straight / inverted", size=12)
    f.wire([(730, 420), (730, 470)], INK, 3)
    f.dot(730, 420, INK)
    f.wire([(94, 510), (600, 510)], CTRL, 2)
    f.text(110, 502, "-AC-LD-INV: load it inverted", size=11.5, color=CTRL)
    f.chip(600, 580, 260, 70, "acc", "IC5 74HC374", "THE ACCUMULATOR (AC)", size=12)
    f.wire([(730, 534), (730, 580)], INK, 3)
    f.wire([(94, 615), (600, 615)], CTRL, 2)
    f.text(110, 607, "-AC-LD: takes its byte as -AC-LD falls", size=11.5, color=CTRL)
    # AC's value: back to the blocks, and out through IC12
    f.wire([(860, 615), (1250, 615), (1250, 268)], ACV, 3, arrow=None)
    f.text(1240, 600, "ACO-DATA0-7: the accumulator's value, back to the blocks", size=12, anchor="end", color=ACV)
    f.wire([(680, 650), (680, 700), (420, 700)], ACV, 3)
    f.chip(250, 672, 170, 60, "acc", "IC12 74HC244", "AC onto BDATA", size=12)
    f.wire([(305, 672), (305, 140)], DATA, 3)
    f.dot(305, 140, DATA)
    f.wire([(94, 720), (250, 720)], CTRL, 2)
    f.text(110, 750, "-AC-RD: drive the bus", size=11.5, color=CTRL)
    # carry
    f.chip(960, 680, 290, 84, "glue", "IC9A: the carry", "C/SHIFT", "clocked with AC on add, subtract, shift", size=12)
    f.lines(960, 660, ["in: the adder's carry or borrow, OR the", "shift-out bit (IC9B)"], size=11, color=MUTED, gap=14)
    # condition
    f.chip(480, 800, 380, 64, "cond", "IC24, IC25, V1, V2, IC26, IC27", "compare BDATA with AC, test for zero, pick an answer", size=12)
    f.wire([(480, 832), (94, 832)], CTRL, 3)
    f.text(110, 824, "BR-COND, out", size=12, color=CTRL, weight="bold")
    f.wire([(94, 856), (480, 856)], CTRL, 2)
    f.text(110, 876, "IN (the I/O card's switch), in", size=11.5, color=CTRL)
    f.wire([(1270, 140), (1270, 884), (700, 884), (700, 864)], DATA, 2)
    f.text(1260, 878, "BDATA, to the comparators and zero tests", size=11, anchor="end", color=DATA)
    f.wire([(1105, 764), (1105, 832), (860, 832)], INK, 2)
    f.text(1115, 800, "the carry, answer 7", size=11, color=MUTED)
    f.save(P("block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
def codes():
    f = Figure(1300, 620, "The ALU card's eight codes: the function, the condition, and the shift register's move")
    f.title_block("One code, three meanings",
                  "ALU0-2 pick all three at once. Each takes effect only with its own strobe: -AC-LD, BR-TEST (the sequencer's) or -SR-LD.")
    y0 = 96
    cols = [(24, "code"), (100, "function (with -AC-LD)"), (470, "condition (with BR-TEST)"), (780, "shift register (with -SR-LD)"),
            (1050, "jumps and branches")]
    for x, t in cols:
        f.text(x, y0, t, size=13, weight="bold")
    moves = ["hold", "shift towards bit 7", "shift towards bit 0", "load from AC"]
    for i, (c, fn, what, cond, br) in enumerate(CODES):
        y = y0 + 16 + i * 54
        f.circle(48, y + 22, 17, stroke=INK, fill=PAPER, sw=2)
        f.text(48, y + 28, str(c), size=16, anchor="middle", weight="bold", mono=True)
        f.area(100, y, 350, 44, AREA_OF[fn], rx=6)
        f.text(114, y + 28, fn, size=15, weight="bold")
        f.text(200, y + 28, what, size=14)
        f.area(470, y, 290, 44, "cond", rx=6)
        f.text(484, y + 28, cond, size=14)
        f.area(780, y, 250, 44, "shift", rx=6)
        f.text(794, y + 28, moves[c & 3], size=13.5)
        f.text(1050, y + 28, br, size=12, color=MUTED)
    f.lines(24, 552, ["The shift register's move comes from ALU0-1 only. ALU3, a fourth bit, adds the carry into an add (ADDIC, ADDTC) and,",
                      "with ALU2, picks the bit that enters a shift. -AC-LD-INV turns the condition round: BRNZ is BRZ with it low."],
            size=13, gap=19)
    f.save(P("codes.svg"))


# ---------------------------------------------------------------------------------------------------------------
# ---------------------------------------------------------------------------------------------------------------
def load_timing():
    f = Figure(1060, 640, "The accumulator load of ADDI, steps 6 to 8")
    f.title_block("The accumulator takes its byte at the falling edge of -AC-LD",
                  "ADDI's steps 6-8, with $FF in the accumulator. One microcode step = 2 µs at 1 MHz.")
    t = Timing(f, 24, 120, 260, row_h=60, name_w=190)
    t.steps(3, ["set-up (step 6)", "strobe (step 7)", "hold (step 8)"], 104, 520)

    def inside(hi, lo, pieces):
        for a, b, txt in pieces:
            f.text(t.X((a + b) / 2), (hi + lo) / 2 + 5, txt, size=12.5, anchor="middle", mono=True, weight="bold")
    y, hi, lo = t.signal("ALU0-3", [(0, 3, "bus")], CTRL)
    inside(hi, lo, [(0, 3, "7: ADD")])
    y, hi, lo = t.signal("DATA0-7", [(0, 3, "bus")], DATA)
    inside(hi, lo, [(0, 3, "$01, the operand from memory")])
    y, hi, lo = t.signal("INV-IN0-7", [(0, 0.12, "x"), (0.12, 1.08, "bus"), (1.08, 1.2, "x"), (1.2, 3, "bus")], INK)
    inside(hi, lo, [(0.12, 1.08, "$00"), (1.2, 3, "$01: the new AC + $01, ignored")])
    t.signal("-AC-LD", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL)
    y, hi, lo = t.signal("AC (IC5)", [(0, 1.02, "bus"), (1.02, 3, "bus")], INK)
    inside(hi, lo, [(0, 1, "$FF"), (1, 3, "$00")])
    y, hi, lo = t.signal("carry", [(0, 1.02, "bus"), (1.02, 3, "bus")], INK)
    inside(hi, lo, [(0, 1, "old"), (1, 3, "1")])
    f.wire([(t.X(1), 530), (t.X(1), 470)], CTRL, 2.5)
    f.lines(t.X(1) + 10, 548, ["The falling edge of -AC-LD: the accumulator and the carry take their",
                               "new values here, from what the adder settled on during step 6."], size=13, weight="bold", color=CTRL)
    t.key(24, 620)
    f.save(P("load-timing.svg"))


# ---------------------------------------------------------------------------------------------------------------
def shift_example():
    f = Figure(1240, 540, "SHL: the accumulator shifted one place towards bit 7, through the shift register")
    f.title_block("Shifting: SHL with $96 in the accumulator",
                  "Three moves, from the microcode loaded in the machine: load the shift register, shift it once, read it back.")

    def byte(x, y, bits, label, kind, carry=None, hl=(), names=False):
        f.text(x - 12, y + 28, label, size=13, anchor="end", weight="bold")
        for i, b in enumerate(bits):           # bit 7 first, on the left
            bx = x + i * 52
            f.area(bx, y, 46, 42, kind, rx=4) if (7 - i) not in hl else f.rect(bx, y, 46, 42, stroke=CTRL, fill="#fee2e2", rx=4, sw=2.5)
            f.text(bx + 23, y + 28, str(b), size=18, anchor="middle", mono=True, weight="bold")
            if names: f.text(bx + 23, y - 6, "bit %d" % (7 - i), size=10, anchor="middle", color=MUTED)
        if carry is not None:
            cx = x + 8 * 52 + 40
            f.area(cx, y, 60, 42, "glue", rx=4)
            f.text(cx + 30, y + 28, str(carry), size=18, anchor="middle", mono=True, weight="bold")
            f.text(cx + 30, y - 6, carry_label, size=10, anchor="middle", color=MUTED)

    v = [1, 0, 0, 1, 0, 1, 1, 0]                 # $96
    s = [0, 0, 1, 0, 1, 1, 0, 0]                 # $2C
    x0 = 250
    carry_label = "shift-out"
    rows = [
        (100, "AC", v, "acc", None, "before: AC = $96"),
        (190, "shift reg.", v, "shift", 0, ""),
        (280, "shift reg.", s, "shift", 1, "steps 6-8: code 1, -SR-LD: every bit moves one place up; 0 comes in at bit 0, bit 7 goes to shift-out"),
    ]
    for y, lab, bits, k, c, note in rows:
        byte(x0, y, bits, lab, k, c, hl=(0,) if y == 280 else (), names=y == 100)
        f.text(x0 + 8 * 52 + 120, y + 28, note if len(note) < 60 else "", size=12.5)
    f.lines(x0 + 8 * 52 + 120, 206, ["steps 3-5: code 3 and -SR-LD: the register", "loads from AC; the shift-out bit takes 0"],
            size=12.5, gap=17)
    f.lines(x0 + 8 * 52 + 120, 296, ["steps 6-8: code 1 and -SR-LD: each bit", "moves one place up; 0 comes in at bit 0;",
                                     "bit 7 goes to the shift-out bit"], size=12.5, gap=17)
    carry_label = "carry"
    byte(x0, 400, s, "AC", "acc", 1)
    f.lines(x0 + 8 * 52 + 120, 416, ["steps 9-12: code 5 (SHIFT) and -AC-LD:", "the accumulator takes the register,",
                                     "and the carry takes the shift-out bit"], size=12.5, gap=17)
    for i in range(7):
        f.wire([(x0 + i * 52 + 23 + 52, 232), (x0 + i * 52 + 23, 280)], INK, 1.5)
    # bit 7 to the shift-out bit, 0 into bit 0, the register to AC, shift-out to the carry
    f.wire([(x0 + 23, 232), (x0 + 23, 256), (x0 + 8 * 52 + 20, 256), (x0 + 8 * 52 + 20, 301),
            (x0 + 8 * 52 + 40, 301)], CTRL, 1.8)
    f.text(x0 + 8 * 52 + 26, 250, "bit 7 out", size=10.5, color=CTRL)
    f.wire([(x0 + 7 * 52 + 23, 262), (x0 + 7 * 52 + 23, 280)], CTRL, 1.8)
    f.text(x0 + 7 * 52 + 29, 274, "0 in", size=10.5, color=CTRL)
    f.text(x0 + 7 * 52 + 23, 338, "the new bit", size=10, anchor="middle", color=CTRL)
    f.wire([(x0 + 4 * 52, 322), (x0 + 4 * 52, 400)], INK, 2)
    f.wire([(x0 + 8 * 52 + 90, 322), (x0 + 8 * 52 + 90, 400)], INK, 2)
    f.lines(24, 500, ["Result: AC = $2C (twice $96, without its top bit), carry = 1."], size=13, gap=20)
    f.save(P("shift-example.svg"))


# ---------------------------------------------------------------------------------------------------------------
def condition():
    f = Figure(1240, 560, "How the ALU card answers the branch question on BR-COND")
    f.title_block("The branch test: eight answers, one chosen",
                  "IC26 (a 74HC251, an 8-to-1 selector) picks one input by ALU0-2; an XOR gate turns it round when -AC-LD-INV is low.")
    ins = ["0:  always 1 (VCC)", "1:  operand < AC", "2:  operand = AC", "3:  operand > AC", "4:  BDATA0-7 = 0",
           "5:  IN (the input line)", "6:  BDATA0-15 = 0", "7:  the carry"]
    srcs = ["", "IC24, IC25 compare", "IC24, IC25 compare", "IC24, IC25 compare", "V2 (a 4078)", "bus pin C26",
            "V1, V2 and IC6", "IC9"]
    for i, (t_, s_) in enumerate(zip(ins, srcs)):
        y = 100 + i * 50
        f.area(250, y, 280, 38, "cond", rx=5)
        f.text(262, y + 25, t_, size=13.5, mono=False)
        f.text(240, y + 25, s_, size=12, anchor="end", color=MUTED)
        f.wire([(530, y + 19), (640, y + 19)], INK, 1.8)
    f.rect(640, 100, 120, 388, stroke=AREA["cond"][0], fill=AREA["cond"][1], rx=8, sw=2)
    f.lines(700, 270, ["IC26", "picks", "one"], size=14, anchor="middle", weight="bold")
    f.wire([(700, 520), (700, 488)], CTRL, 2.5)
    f.text(710, 520, "ALU0-2", size=12, color=CTRL)
    f.wire([(760, 294), (860, 294)], INK, 2.5)
    f.rect(860, 260, 90, 68, stroke=AREA["glue"][0], fill=AREA["glue"][1], rx=8, sw=2)
    f.lines(905, 290, ["IC27", "XOR"], size=13, anchor="middle", weight="bold")
    f.wire([(905, 380), (905, 328)], CTRL, 2.5)
    f.lines(905, 398, ["-AC-LD-INV", "(inverted by IC1)"], size=12, anchor="middle", color=CTRL)
    f.wire([(950, 294), (1060, 294)], CTRL, 3)
    f.lines(1070, 290, ["BR-COND", "to the sequencer", "(bus pin C24)"], size=13, color=CTRL)
    f.lines(800, 470, ["BRZ: code 4, and -AC-RD: IC12 puts AC on BDATA,", "where V2 tests it for 0 (and IC10 passes it to the bus).",
                       "BRNZ: the same with -AC-LD-INV low."], size=12.5, gap=18)
    f.save(P("condition.svg"))


# ---------------------------------------------------------------------------------------------------------------
def jumpers():
    f = Figure(1240, 470, "The jumpers and headers of the ALU card")
    f.title_block("Jumpers, headers and the LED",
                  "Positions as the photo of the card shows them (the cap drawn as an outline over two pins).")
    rows = [
        ("glue", "JP2", "3 pins", "the carry's clock: 2-3 (AC-LD) with the accumulator; 1-2 (-AC-LD) at the strobe's end",
         "photo: pins 2-3 (AC-LD)"),
        ("glue", "JP1", "3 pins", "the condition selector's enable: 1-2 (-ALU-FUNC) only with -ALU-FUNC low; 2-3 (GND) always",
         "photo: pins 1-2 (-ALU-FUNC)"),
        ("bus", "RN1, RN2", "sockets", "10k x 8 pull-ups on BDATA0-7 and BDATA8-15",
         "photo: sockets empty"),
        ("acc", "SV1", "2 x 5 header", "the accumulator (pins 1-8), the carry (9) and GND (10), for a logic analyser or lights",
         "photo: an LED and a resistor on one pin"),
        ("glue", "PWR", "LED", "power, through R1 (330)", ""),
    ]
    for i, (k, n, kind, what, photo) in enumerate(rows):
        y = 90 + i * 66
        f.area(24, y, 150, 50, k, rx=6)
        f.text(36, y + 22, n, size=14, weight="bold")
        f.text(36, y + 40, kind, size=11.5, color=AREA[k][0], italic=True)
        f.text(190, y + 22, what, size=13)
        f.text(190, y + 42, photo, size=12.5, color=CTRL if photo else MUTED, weight="bold")
        cap = {"JP2": (1, ["-AC-LD", "", "AC-LD"]), "JP1": (0, ["-ALU-FUNC", "", "GND"])}.get(n)
        if cap:
            first, names = cap
            px = 1000
            for k in range(3):
                f.rect(px + k * 40, y + 12, 24, 24, stroke=INK, fill="#d1d5db", rx=3)
                f.text(px + k * 40 + 12, y + 29, str(k + 1), size=11, anchor="middle", weight="bold")
            f.rect(px + first * 40 - 6, y + 6, 76, 36, stroke=INK, fill="none", rx=5, sw=2.5)
            f.text(px - 14, y + 29, names[0], size=11, anchor="end", color=MUTED)
            f.text(px + 124, y + 29, names[2], size=11, color=MUTED)
    f.save(P("jumpers.svg"))


def photo():
    """The card's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "alu v3.2 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size)
    clean.paste(im)
    clean.save(P("v3.2-photo.jpg"), "JPEG", quality=85, optimize=True)


def render():
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v3.2-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=20)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "alu")
    block_diagram()
    codes()
    photo()
    load_timing()
    shift_example()
    condition()
    jumpers()
    if os.path.exists(RENDER):
        render()
