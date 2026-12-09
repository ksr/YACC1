# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/register-how-it-works.md: the index register card V1.1 drawn for a hobbyist or a builder
who has never seen the YACC1.

    python3 tools/figures/register_figures.py      writes docs/cards/images/register-*.svg and the tinted render

Every fact drawn here is from docs/cards/register.md, the V1.1 schematic and board
(hardware/cards/register/kicad/v1.1/register-v1.1.kicad_pcb), firmware/microcode/ucode-generator2/{main.c,register.c},
the microcode loaded in the machine (`make keephold`; MVIW R4 = $1C, DECR R4 = $5C, LDAVR R7 = $47, INCR R7 = $57) and the photo
media/index register v1.1 top.jpeg (card 0's jumpers).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(r0="violet", r1="orange", r2="yellow", r3="pink", sel="grey", bus="teal")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "register", "kicad", "v1.1", "register-v1.1.kicad_pcb")
RENDER = os.path.join(OUT, "register-v1.1-render-top.png")
P = lambda n: os.path.join(OUT, "register-" + n)

GROUPS = {
    "r0": ["IC3", "IC4", "IC5", "IC6", "IC7", "IC8", "IC41", "IC42", "IC1"],
    "r1": ["IC9", "IC10", "IC11", "IC12", "IC13", "IC14", "IC17", "IC18", "IC15"],
    "r2": ["IC19", "IC20", "IC21", "IC22", "IC23", "IC24", "IC27", "IC28", "IC25"],
    "r3": ["IC29", "IC30", "IC43", "IC44", "IC45", "IC46", "IC49", "IC50", "IC47"],
    "sel": ["IC31", "IC32", "IC33", "IC38", "IC40", "IC34", "IC2", "IC26", "J1", "J2", "J3"],
    "bus": ["IC35", "IC36", "IC37", "RN1", "RN2"],
    "tag": ["PWR0"],
}
TAGS = {"PWR0": "PWR", "J1": "J1 RD", "J2": "J2 LD", "J3": "J3 AD"}
NO_TAG = set()
LEGEND = [("r0", "register 0 (R0 or R4)"), ("r1", "register 1 (R1 or R5)"), ("r2", "register 2 (R2 or R6)"),
          ("r3", "register 3 (R3 or R7)"), ("sel", "card and register select"), ("bus", "data transceivers")]


# ---------------------------------------------------------------------------------------------------------------
def block_diagram():
    f = Figure(1300, 920, "Block diagram of the index register card V1.1")
    f.title_block("Inside the index register card",
                  "Blue is address, green data, red control. Register 0 is drawn in full; the other three are the same.")
    f.rect(24, 100, 70, 790, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(64, 495, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    # the transceivers and ADATA
    f.chip(120, 104, 200, 66, "bus", "IC35, IC36 74HC245", "DATA0-15 = ADATA0-15", "straight", size=12)
    f.chip(120, 186, 200, 66, "bus", "IC37 74HC245", "DATA0-7 = ADATA8-15", "crossed (-HL-SWAP)", size=12)
    f.wire([(94, 137), (120, 137)], DATA, 3, arrow="both")
    f.wire([(94, 219), (120, 219)], DATA, 3, arrow="both")
    f.wire([(320, 137), (340, 137), (340, 290)], DATA, 2.5, arrow=None)
    f.wire([(320, 219), (340, 219)], DATA, 2.5, arrow=None)
    f.dot(340, 219, DATA)
    f.wire([(300, 290), (1250, 290)], DATA, 4, arrow=None)
    f.dot(340, 290, DATA)
    f.text(354, 280, "ADATA0-15: the card's own data bus", size=13, color=DATA, weight="bold")
    # the other three registers, top right
    for i, (k, parts) in enumerate([("r1", "IC9-IC18"), ("r2", "IC19-IC28"), ("r3", "IC29, IC30, IC43-IC50")]):
        x = 560 + i * 232
        f.area(x, 110, 220, 54, k, rx=6)
        f.text(x + 12, 132, "register %d: the same" % (i + 1), size=13, weight="bold")
        f.text(x + 12, 152, parts, size=11.5, color=AREA[k][0])
        f.wire([(x + 110, 164), (x + 110, 290)], DATA, 1.8, arrow="both")
    f.text(560, 196, "each loads from ADATA, reads onto it and drives ADDR0-15, like register 0", size=11.5, color=MUTED)
    # register 0
    f.area(330, 330, 830, 330, "r0", sw=2)
    f.text(346, 354, "Register 0 of this card (R0 on card 0, R4 on card 1)", size=14, weight="bold")
    f.text(940, 645, "four 4-bit counters, chained: carry and borrow ripple from chip to chip", size=11, anchor="end", color=MUTED)
    names = ["IC3", "IC4", "IC5", "IC6"]
    for i in range(4):
        x = 360 + i * 130
        f.rect(x, 400, 115, 70, stroke=AREA["r0"][0], fill=PAPER, rx=5)
        f.text(x + 57, 426, names[i], size=13, anchor="middle", weight="bold")
        f.text(x + 57, 444, "74HC193", size=12, anchor="middle", color=AREA["r0"][0])
        f.text(x + 57, 461, "bits %d-%d" % (i * 4, i * 4 + 3), size=11.5, anchor="middle", color=MUTED)
        if i < 3:
            f.wire([(x + 115, 435), (x + 130, 435)], INK, 1.5)
        f.wire([(x + 28, 290), (x + 28, 400)], DATA, 2.2)            # load inputs from ADATA
        f.wire([(x + 57, 470), (x + 57, 487)], INK, 2, arrow=None)   # outputs down to Q bus
    f.text(792, 318, "load: ADATA0-7 to IC3, IC4; ADATA8-15 to IC5, IC6", size=11.5, color=DATA)
    f.wire([(360, 487), (1120, 487)], INK, 3, arrow=None)
    # read buffers and address buffers
    f.chip(360, 505, 190, 56, "r0", "IC7 74HC244", "read the low byte", size=12)
    f.chip(565, 505, 190, 56, "r0", "IC8 74HC244", "read the high byte", size=12)
    f.chip(790, 505, 330, 56, "r0", "IC41, IC42 74HC244", "drive ADDR0-15 (low, high byte)", size=12)
    for x in (455, 660, 955):
        f.wire([(x, 487), (x, 505)], INK, 2)
    # the read path back to ADATA
    f.wire([(400, 561), (400, 600)], DATA, 2.5, arrow=None)
    f.wire([(605, 561), (605, 600), (315, 600), (315, 290)], DATA, 2.5)
    f.dot(400, 600, DATA)
    f.text(420, 618, "read: onto ADATA", size=11.5, color=DATA)
    # the address out
    f.wire([(955, 561), (955, 690), (94, 690)], ADDR, 3.5)
    f.text(110, 682, "ADDR0-15, out: the address for memory", size=12.5, color=ADDR, weight="bold")
    # the strobe gates
    f.chip(905, 350, 230, 120, "sel", "IC1 74HC32 (count, load)", "IC2 (read, with register 1)",
           "pass a strobe only when this register is picked", size=11.5)
    f.wire([(905, 380), (875, 380), (875, 386)], CTRL, 1.8, arrow=None)
    f.wire([(875, 386), (445, 386)], CTRL, 1.8, arrow=None)
    for i in range(4):
        f.wire([(360 + i * 130 + 85, 386), (360 + i * 130 + 85, 400)], CTRL, 1.8)
    f.text(1135, 492, "", size=10)
    f.wire([(1135, 450), (1150, 450), (1150, 580), (500, 580), (500, 561)], CTRL, 1.8)
    f.wire([(705, 580), (705, 561)], CTRL, 1.8)
    f.text(760, 596, "read enables", size=11, color=CTRL)
    f.text(788, 381, "UP/DN, LD", size=10.5, color=CTRL)
    # select and strobes
    f.wire([(94, 725), (1205, 725), (1205, 410), (1135, 410)], CTRL, 2.5)
    f.text(110, 717, "strobes: -REG-UP, -REG-DN, -REG-LD-LO, -REG-LD-HI, -REG-RD-LO, -REG-RD-HI", size=12, color=CTRL)
    f.chip(120, 760, 460, 120, "sel", "Select: IC31, IC32, IC33, IC38, IC40, IC34", "J1 (RD), J2 (LD), J3 (AD)",
           "which card, which register, which job (section 3)", size=12)
    f.wire([(94, 800), (120, 800)], CTRL, 2.5)
    f.wire([(94, 850), (120, 850)], CTRL, 2.5)
    f.text(590, 800, "", size=10)
    f.wire([(580, 820), (1245, 820), (1245, 440), (1135, 440)], CTRL, 2.5)
    f.wire([(1245, 533), (1120, 533)], CTRL, 2)
    f.lines(600, 812, ["this register picked: to read or count, to load (into IC1, IC2), or for the address (into IC41, IC42)"],
            size=11.5, color=CTRL)
    f.lines(24, 905, ["Into the select logic: the three register numbers, -REG-FUNC-RD, -REG-FUNC-LD, -VMA, -BUS-EN, -HL-SWAP."],
            size=12, color=CTRL)
    f.wire([(230, 760), (230, 252)], CTRL, 1.8, dash="5 4")
    f.text(222, 590, "which transceiver,", size=11, color=CTRL, anchor="end")
    f.text(222, 604, "which direction", size=11, color=CTRL, anchor="end")
    f.save(P("block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
def ids():
    f = Figure(1240, 730, "How the sequencer names a register: three fields, and one number worked through")
    f.title_block("Naming a register: four bits, three jobs",
                  "The sequencer sends three 4-bit register numbers at once. Bits 2-3 pick the card, bits 0-1 the register on it.")
    rows = [("REG-RD-ID0-3", "with -REG-FUNC-RD", "read it onto the data bus, or count it", "IC32A, J1, IC33A"),
            ("REG-LD-ID0-3", "with -REG-FUNC-LD", "load it from the data bus", "IC32B, J2, IC33B"),
            ("ADDR-REG-ID0-3", "with -VMA", "drive the address bus with it", "IC38B, J3, IC38A")]
    for i, (n, q, job, chips) in enumerate(rows):
        y = 92 + i * 56
        f.rect(24, y, 1192, 48, stroke=RULE, fill=PAPER, rx=6)
        f.text(38, y + 21, n, size=13.5, weight="bold", mono=True, color=CTRL)
        f.text(38, y + 39, q, size=11.5, color=MUTED)
        f.text(300, y + 30, job, size=13)
        f.text(1200, y + 30, "decoder, jumper, decoder: " + chips, size=12, anchor="end", color=AREA["sel"][0])
    # the worked number
    y0 = 300
    f.text(24, y0, "One field worked through: REG-RD-ID = 6, on card 1 (jumper J1 on position 1)", size=15, weight="bold")
    bits = [("ID3", "0"), ("ID2", "1"), ("ID1", "1"), ("ID0", "0")]
    for i, (b, v) in enumerate(bits):
        x = 24 + i * 62
        f.rect(x, y0 + 40, 56, 56, stroke=INK, fill="#f3f4f6" if i < 2 else "#ede9fe", rx=5)
        f.text(x + 28, y0 + 76, v, size=22, anchor="middle", weight="bold", mono=True)
        f.text(x + 28, y0 + 32, b, size=11, anchor="middle", color=MUTED)
    f.text(24, y0 + 268, "bits 3-2 = 01: card 1", size=12.5)
    f.text(24, y0 + 288, "bits 1-0 = 10: register 2", size=12.5)
    f.text(24, y0 + 308, "so 6 is R6", size=12.5, weight="bold")
    # IC32A
    f.wire([(80, y0 + 96), (80, y0 + 190), (300, y0 + 190), (300, y0 + 110), (330, y0 + 110)], INK, 2)
    f.chip(330, y0 + 50, 170, 150, "sel", "IC32A", "74HC139", "which card", size=12.5)
    f.wire([(415, y0 + 250), (415, y0 + 200)], CTRL, 2)
    f.lines(415, y0 + 268, ["on while -REG-FUNC-RD", "and -BUS-EN are low (IC31A)"], size=11.5, anchor="middle", color=CTRL)
    outs = ["Y0", "Y1", "Y2", "Y3"]
    for k in range(4):
        yy = y0 + 70 + k * 34
        f.text(492, yy + 4, outs[k], size=11, anchor="end", color=MUTED)
        f.wire([(500, yy), (560, yy)], CTRL if k == 1 else INK, 3 if k == 1 else 1.5, arrow=None)
        f.rect(560, yy - 7, 14, 14, stroke=INK, fill="#d1d5db", rx=2)
        f.rect(596, yy - 7, 14, 14, stroke=INK, fill="#d1d5db", rx=2)
        f.wire([(610, yy), (630, yy)], INK, 1.5, arrow=None)
    f.rect(553, y0 + 70 + 34 - 14, 64, 28, stroke=INK, fill="none", rx=4, sw=2.5)
    f.wire([(630, y0 + 70), (630, y0 + 172)], INK, 2, arrow=None)
    f.text(585, y0 + 58, "J1", size=13, anchor="middle", weight="bold")
    f.lines(585, y0 + 210, ["the cap joins one", "output to -RDSEL"], size=11.5, anchor="middle", color=MUTED)
    f.wire([(630, y0 + 120), (700, y0 + 120)], CTRL, 3)
    f.text(640, y0 + 112, "-RDSEL", size=11.5, color=CTRL, weight="bold")
    # IC33A
    f.chip(700, y0 + 50, 170, 150, "sel", "IC33A", "74HC139", "which register", size=12.5)
    f.wire([(180, y0 + 96), (180, y0 + 230), (785, y0 + 230), (785, y0 + 200)], INK, 2)
    f.text(560, y0 + 248, "bits 1-0", size=11.5, color=MUTED)
    regs = ["-R0-RDSEL", "-R1-RDSEL", "-R2-RDSEL", "-R3-RDSEL"]
    for k in range(4):
        yy = y0 + 70 + k * 34
        f.wire([(870, yy), (960, yy)], CTRL if k == 2 else INK, 3 if k == 2 else 1.5, arrow=None if k != 2 else "end")
        f.text(878, yy - 5, regs[k], size=10.5, color=CTRL if k == 2 else MUTED)
    f.area(960, y0 + 120, 250, 50, "r2", rx=6)
    f.text(974, y0 + 150, "register 2 of card 1 = R6", size=13.5, weight="bold")
    f.lines(24, y0 + 360, ["On card 0 the same number reaches IC32A, but its cap is on position 0: Y0 stays high, so -RDSEL stays high and",
                          "IC33A picks nothing. Each field has its own pair of decoders and its own jumper, so a card has three jumpers;",
                          "all three are set alike, or the card would answer to one number for reading and another for loading."],
            size=12.5, gap=19)
    f.save(P("ids.svg"))


# ---------------------------------------------------------------------------------------------------------------
def pointer():
    f = Figure(1240, 560, "A register as a pointer: LDAVR R7 reads the byte R7 points at, INCR R7 steps it on")
    f.title_block("A register as a pointer: LDAVR R7, then INCR R7",
                  "The microcode loaded in the machine. Card 1's R7 drives the address while memory and the accumulator exchange a byte.")
    # memory strip
    f.text(60, 110, "memory", size=14, weight="bold")
    mem = [("$3000", "$48", "H"), ("$3001", "$69", "i"), ("$3002", "$21", "!"), ("$3003", "$00", "end")]
    for i, (a, v, c) in enumerate(mem):
        y = 124 + i * 48
        hl = i == 1
        f.rect(110, y, 150, 42, stroke=ADDR if hl else INK, fill="#dbeafe" if hl else PAPER, rx=4, sw=2.5 if hl else 1.5)
        f.text(100, y + 27, a, size=12.5, anchor="end", mono=True, color=ADDR if hl else MUTED)
        f.text(140, y + 27, v, size=14, mono=True, weight="bold")
        f.text(200, y + 27, c, size=13, color=MUTED)
    # card 1, R7
    f.area(470, 110, 280, 96, "r3", rx=8)
    f.text(486, 136, "card 1, register 3: R7", size=14, weight="bold")
    f.text(486, 164, "R7 = $3001", size=18, weight="bold", mono=True)
    f.text(486, 190, "IC49, IC50 drive ADDR0-15", size=11.5, color=AREA["r3"][0])
    f.wire([(470, 170), (262, 170)], ADDR, 3.5)
    f.lines(290, 150, ["ADDR0-15 = $3001"], size=12, color=ADDR, weight="bold")
    # ALU
    f.area(470, 260, 280, 80, "r1", rx=8)
    f.text(486, 288, "ALU card: the accumulator", size=14, weight="bold")
    f.text(486, 318, "AC = $69", size=18, weight="bold", mono=True)
    f.wire([(262, 218), (360, 218), (360, 300), (470, 300)], DATA, 3.5)
    f.text(290, 296, "DATA0-7", size=12, color=DATA, weight="bold")
    # card 0
    f.area(470, 380, 280, 70, "r0", rx=8)
    f.text(486, 406, "card 0, register 0: R0, the PC", size=14, weight="bold")
    f.text(486, 432, "off the address bus in these steps", size=12, color=MUTED)
    # the steps
    x = 800
    def table(y, rows, cols, mono_cols=()):
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                f.text(x + cols[c], y + r * 18, cell, size=12, mono=c in mono_cols)
    f.text(x, 120, "LDAVR R7 (load the accumulator via R7), 8 steps", size=13.5, weight="bold")
    table(144, [("0-2", "fetch, with R0 on the address bus; R0 counts up"),
                ("3-7", "ADDR-REG-ID = 7: R7 drives the address;"),
                ("", "-MEM-RD: memory puts $69 on DATA0-7"),
                ("5", "-AC-LD: the accumulator takes it")], (0, 40))
    f.text(x, 240, "INCR R7 (count R7 up), 6 steps", size=13.5, weight="bold")
    table(264, [("0-2", "fetch, as always"),
                ("4", "-REG-FUNC-RD with REG-RD-ID = 7, and -REG-UP:"),
                ("", "R7 counts up to $3002")], (0, 40))
    f.text(x, 342, "The loop that prints a string", size=13.5, weight="bold")
    table(366, [("loop:", "LDAVR R7", "the next character"),
                ("", "BRZ done", "$00 ends the string"),
                ("", "JSR uartout", "print it"),
                ("", "INCR R7", "point at the next one"),
                ("", "BR loop", "")], (0, 48, 160), mono_cols=(0, 1))
    f.text(24, 470, "The string at $3000 is an example.", size=12, color=MUTED)
    f.lines(24, 500, ["R7 is an index register in the plain sense: it holds an address, the program reads memory through it, and",
                      "steps it along with a count. Nothing passes through the ALU to move the pointer."], size=13, gap=19)
    f.save(P("pointer.svg"))


# ---------------------------------------------------------------------------------------------------------------
def paths():
    f = Figure(1240, 470, "The four cases of how the index register card joins the data bus")
    f.title_block("How the card joins the data bus: four cases",
                  "IC34's gates look at whether this card is picked to read (or count), to load, or both, and at -HL-SWAP.")
    cases = [
        ("Straight", ["picked to read or to load", "(one, not both); -HL-SWAP high"],
         [("DATA0-7", "ADATA0-7"), ("DATA8-15", "ADATA8-15")], ["IC35 and IC36 on"]),
        ("Crossed", ["picked to read or to load", "(one, not both); -HL-SWAP low"],
         [("DATA0-7", "ADATA8-15")], ["IC37 on: a register's high byte", "meets DATA0-7"]),
        ("Inside the card", ["picked to read AND to load: a copy", "between two of its own registers"],
         [], ["all three off: the copy runs", "on ADATA, off the bus"]),
        ("Not picked", ["neither"], [], ["all three off: the card", "is off the data bus"]),
    ]
    for i, (title, when, links, note) in enumerate(cases):
        x = 24 + i * 302
        f.rect(x, 90, 288, 340, stroke=RULE, fill=PAPER, rx=10)
        f.text(x + 16, 118, title, size=16, weight="bold")
        f.lines(x + 16, 140, when, size=11.5, color=MUTED, gap=15)
        f.rect(x + 20, 190, 100, 150, stroke=INK, fill="#f6f8fa", rx=6)
        f.text(x + 70, 212, "the bus", size=12, anchor="middle", weight="bold")
        f.area(x + 168, 190, 100, 150, "bus", rx=6)
        f.text(x + 218, 212, "ADATA", size=12, anchor="middle", weight="bold")
        for j, (a_, b_) in enumerate([("DATA0-7", "ADATA0-7"), ("DATA8-15", "ADATA8-15")]):
            f.text(x + 70, 252 + j * 50, a_, size=11.5, anchor="middle")
            f.text(x + 218, 252 + j * 50, b_.replace("ADATA", ""), size=11.5, anchor="middle")
        for a_, b_ in links:
            ya = 248 + (0 if a_ == "DATA0-7" else 50)
            yb = 248 + (0 if b_ == "ADATA0-7" else 50)
            f.wire([(x + 120, ya), (x + 168, yb)], DATA, 3, arrow="both")
        if title == "Inside the card":
            f.text(x + 218, 326, "register to register", size=10.5, anchor="middle", color=DATA, weight="bold")
        f.lines(x + 16, 370, note, size=12, gap=17)
    f.save(P("paths.svg"))


# ---------------------------------------------------------------------------------------------------------------
def load_timing():
    f = Figure(1180, 640, "Loading the high byte of R4: MVIW's steps 3 to 6")
    f.title_block("A load follows the bus while the strobe is low, and keeps what was there at its end",
                  "MVIW R4's steps 3-6. One microcode step = 2 µs at 1 MHz. A name starting with - is active when low.")
    t = Timing(f, 24, 120, 220, row_h=58, name_w=200)
    t.steps(4, ["memory read (step 3)", "set-up (step 4)", "strobe (step 5)", "hold (step 6)"], 104, 530)

    def inside(hi, lo, pieces):
        for a, b, txt in pieces:
            f.text(t.X((a + b) / 2), (hi + lo) / 2 + 5, txt, size=12.5, anchor="middle", mono=True, weight="bold")
    y, hi, lo = t.signal("DATA0-7", [(0, 4, "bus")], DATA)
    inside(hi, lo, [(0, 4, "$20, from memory (-MEM-RD low in all four steps)")])
    t.signal("-HL-SWAP", [(0, 1, 1), (1, 4, 0)], CTRL)
    t.signal("-REG-FUNC-LD", [(0, 1, 1), (1, 4, 0)], CTRL)
    y, hi, lo = t.signal("ADATA8-15", [(0, 1.04, "bus"), (1.04, 4, "bus")], DATA)
    inside(hi, lo, [(0, 1, "$FF, pull-ups"), (1.04, 4, "$20, through IC37")])
    t.signal("-REG-LD-HI", [(0, 2, 1), (2, 3, 0), (3, 4, 1)], CTRL)
    y, hi, lo = t.signal("R4 bits 8-15", [(0, 2.04, "bus"), (2.04, 4, "bus")], INK)
    inside(hi, lo, [(0, 2, "old value"), (2.04, 3, "follows: $20"), (3, 4, "$20, kept")])
    f.wire([(t.X(3), 556), (t.X(3), 470)], CTRL, 2.5)
    f.lines(t.X(3) - 10, 574, ["The strobe's trailing (rising) edge: the counters keep the value on ADATA now."],
            size=13, weight="bold", color=CTRL, anchor="end")
    f.text(24, 600, "-REG-FUNC-LD is low with REG-LD-ID = 4: card 1 is picked to load, register 0 (R4).", size=12, color=MUTED)
    t.key(24, 624)
    f.save(P("load-timing.svg"))


# ---------------------------------------------------------------------------------------------------------------
def counting():
    f = Figure(1240, 600, "How a register counts: four chained counters and the strobe's trailing edge")
    f.title_block("Counting: DECR on a register that holds $2000",
                  "Each 74HC193 counts four bits. A borrow out of one makes the next count down too.")
    vals_before = ["2", "0", "0", "0"]
    vals_after = ["1", "F", "F", "F"]
    for row, (vals, lab) in enumerate([(vals_before, "before: $2000"), (vals_after, "after one count down: $1FFF")]):
        y = 100 + row * 150
        f.text(24, y + 34, lab, size=14, weight="bold")
        for i in range(4):
            x = 300 + i * 160
            f.area(x, y, 130, 56, "r0", rx=6)
            f.text(x + 65, y + 36, vals[i], size=24, anchor="middle", mono=True, weight="bold")
            f.text(x + 65, y - 6, ["IC6 bits 12-15", "IC5 bits 8-11", "IC4 bits 4-7", "IC3 bits 0-3"][i], size=11,
                   anchor="middle", color=MUTED)
        if row == 0:
            for i in range(3):
                xa = 300 + (3 - i) * 160 + 10
                f.wire([(xa, y + 70), (xa - 40, y + 90)], CTRL, 2)
                f.text(xa - 52, y + 108, "borrow", size=11, color=CTRL)
    f.lines(950, 120, ["IC3 counts down from 0", "to F and sends a borrow", "to IC4, which does the", "same, and so on: the",
                       "borrow ripples up until", "a chip does not wrap.", "", "The chips are drawn with",
                       "the high digit on the left,", "as the number is written."], size=12.5, gap=18)
    MARK = "#7c3aed"
    t = Timing(f, 24, 380, 200, row_h=48, name_w=170)
    t.steps(3, ["select (step 4)", "strobe (step 5)", "end (step 6)"], 370, 540)
    t.signal("-REG-FUNC-RD", [(0, 2, 0), (2, 3, 1)], CTRL)
    t.signal("-REG-DN", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL)
    t.signal("IC1 out (DN)", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], INK)
    f.wire([(t.X(2), 556), (t.X(2), 520)], MARK, 2.5)
    f.text(t.X(2) + 8, 556, "count", size=13, weight="bold", color=MARK)
    f.lines(t.X(3) + 16, 400, ["DECR R4 in the machine's microcode. IC1's", "OR gate goes low only while the register is",
                               "picked AND the strobe is low; it rises when", "either goes away, and that rising edge is",
                               "the count. DECR picks the register a step", "before the strobe, INCR in the same step;",
                               "both release select and strobe together."], size=12.5, gap=18)
    f.save(P("counting.svg"))


# ---------------------------------------------------------------------------------------------------------------
def jumpers():
    f = Figure(1240, 400, "The card-select jumpers of the two index register cards")
    f.title_block("Which card is which: J1, J2 and J3",
                  "Three 2 x 4 headers at the bottom corners of the card, drawn here lying down with the 0 end on the left.")
    for c, (title, pos, note) in enumerate([("Card 0: R0-R3", 0, "the photo shows all three on the 0 end (pins 1-2)"),
                                            ("Card 1: R4-R7", 1, "pins 3-4; not photographed")]):
        x0 = 24 + c * 610
        f.rect(x0, 90, 590, 270, stroke=RULE, fill=PAPER, rx=10)
        f.text(x0 + 20, 120, title, size=16, weight="bold")
        f.text(x0 + 20, 140, note, size=12, color=MUTED)
        for j, (n, job) in enumerate([("J1", "RD: read and count"), ("J2", "LD: load"), ("J3", "AD: address")]):
            y = 170 + j * 60
            f.text(x0 + 20, y + 26, n, size=14, weight="bold")
            f.text(x0 + 60, y + 26, job, size=12.5, color=MUTED)
            px = x0 + 260
            f.text(px - 14, y + 26, "0", size=12, anchor="end", weight="bold")
            for k in range(4):
                for r in range(2):
                    f.rect(px + k * 40, y + 6 + r * 18, 14, 14, stroke=INK, fill="#d1d5db", rx=2)
            f.rect(px + pos * 40 - 5, y + 1, 24, 42, stroke=INK, fill="none", rx=4, sw=2.5)
            f.text(px + 4 * 40 + 4, y + 26, "3", size=12, weight="bold")
            f.text(px + 200, y + 26, "position %d" % pos, size=12, color=AREA["sel"][0])
    f.save(P("jumpers.svg"))


def photo():
    """Card 0's photo from media/, smaller and with its metadata left out."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(os.path.join(REPO, "media", "index register v1.1 top.jpeg"))).convert("RGB")
    im.thumbnail((1000, 2000))
    clean = Image.new("RGB", im.size)
    clean.paste(im)
    clean.save(P("v1.1-photo.jpg"), "JPEG", quality=85, optimize=True)


def render():
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v1.1-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=20)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "register")
    block_diagram()
    ids()
    pointer()
    photo()
    paths()
    load_timing()
    counting()
    jumpers()
    if os.path.exists(RENDER):
        render()
