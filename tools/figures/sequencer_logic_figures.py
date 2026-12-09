# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/sequencer-logic-how-it-works.md: the sequencer logic card v2.1 drawn for a hobbyist or a
builder who has never seen the YACC1.

    python3 tools/figures/sequencer_logic_figures.py      writes docs/cards/images/sequencer-logic-*.svg and the
                                                           tinted render

Every fact drawn here is from docs/cards/sequencer-logic.md, docs/system/MICROCODE.md (the control word and the
sequencing rules), docs/system/ARCHITECTURE.md, firmware/microcode/yaccsignaldata2.h (the bit map), docs/isa/BRZ.json
(the worked example) and the v2.1 board (hardware/cards/sequencer-logic/kicad/v2.1/sequencer-logic-v2.1.kicad_pcb).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render  # noqa: E402

# the card's areas and their colours (the key of the page's first table)
name_areas(clock="orange", ir="violet", pipe="pink", sel="lime", vec="yellow", panel="teal", glue="grey")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "sequencer-logic", "kicad", "v2.1", "sequencer-logic-v2.1.kicad_pcb")
RENDER = os.path.join(OUT, "sequencer-logic-v2.1-render-top.png")
P = lambda n: os.path.join(OUT, "sequencer-logic-" + n)

GROUPS = {
    "clock": ["QG1", "IC38", "IC33", "IC34", "IC35"],
    "ir": ["IC1", "IC2", "IC8", "IC9", "IC15"],
    "pipe": ["IC7", "IC12", "IC14", "IC16", "IC17", "IC19", "IC20", "IC28"],
    "sel": ["IC6", "IC4", "IC5", "IC18", "IC11"],
    "vec": ["IC13", "IC21", "IC3", "IC10"],
    "panel": ["RESET0", "SS/WAIT0", "STEP-CLK0", "HALT0", "CONT0", "SS-SEL0", "JP4", "R3", "R4", "R6", "R7", "R8",
              "R9", "R10", "R11", ".0", "PWR0", "R1", "R2"],
    "glue": ["IC22", "IC23", "IC24", "IC25", "IC26", "IC27", "IC29", "IC30", "IC31", "IC32", "IC36", "IC37", "JP3",
             "-INT-PULLUP0", "R5", "JP2"],
    "tag": ["SV1", "SV2", "JP1", "X1"],
}
TAGS = {"QG1": "QG1 clock", "RESET0": "RUN-RESET", "SS/WAIT0": "SS/WAIT", "STEP-CLK0": "STEP-CLK", "HALT0": "HALT",
        "CONT0": "CONT", "SS-SEL0": "SS-SEL", ".0": "OUT LED", "PWR0": "PWR", "-INT-PULLUP0": "-INT-PULLUP",
        "SV1": "SV1", "SV2": "SV2", "JP1": "JP1", "JP3": "JP3", "X1": "X1: the bus connector"}
NO_TAG = {"R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11"}
LEGEND = [("clock", "clock and step counter"), ("ir", "instruction register"), ("pipe", "pipeline"),
          ("sel", "operand and register selects"), ("vec", "branch and interrupt registers"), ("panel", "front panel"),
          ("glue", "latches and gates")]


def stub(f, x, y, label, color, side="left", length=34, size=12, arrow="end"):
    if side == "left":
        f.wire([(x - length, y), (x, y)], color, 2, arrow)
        f.text(x - length - 4, y + 4, label, size=size, anchor="end", color=color)
    else:
        f.wire([(x, y), (x + length, y)], color, 2, arrow)
        f.text(x + length + 4, y + 4, label, size=size, color=color)


# ---------------------------------------------------------------------------------------------------------------
def block_diagram():
    """Every line has a channel of its own: no line runs through a label, and a crossing of two red lines never
    looks like a join (the dots are the joins)."""
    f = Figure(1240, 980, "Block diagram of the sequencer logic card v2.1")
    f.title_block("The sequencer logic card v2.1: block diagram",
                  "The bus connector on the left; the sequencer memory card, plugged on through SV1, SV2 and JP1, on the right. "
                  "Left out: the OUT latch.")
    f.rect(24, 92, 52, 820, stroke=MUTED, fill="#f3f4f6", rx=4)
    f.text(56, 500, "the bus connector (X1, 96 pins)", size=14, anchor="middle", weight="bold", rotate=-90)
    f.rect(1010, 92, 206, 360, stroke=AREA["off"][0], fill=PAPER, rx=6, dash="6 4", sw=2)
    f.lines(1113, 122, [("Sequencer memory", {"weight": "bold"}), ("card", {"weight": "bold"}), "", "256 records",
                        "x 64 steps", "x 8 bytes", "", "the 14-bit address", "picks one word of", "64 control bits"],
            size=13, anchor="middle")

    # ---- row A: clock gate, counter, CADDR0-5 ----
    f.chip(120, 100, 170, 80, "clock", "QG1, IC38", "1 MHz, 74HC08", "oscillator and clock gate", size=13)
    f.chip(340, 100, 150, 80, "clock", "IC33, IC34", "74HC193 x 2", "step counter", size=13)
    f.wire([(290, 140), (340, 140)], CTRL, 2.5)
    f.chip(560, 100, 130, 80, "clock", "IC35", "74HC244", "buffer", size=13)
    f.wire([(490, 140), (560, 140)], ADDR, 3)
    f.wire([(690, 140), (1010, 140)], ADDR, 4)
    f.text(860, 132, "CADDR0-5: the step number", size=12, color=ADDR, weight="bold", anchor="middle")

    # ---- row B: front panel, halt latch ----
    f.chip(120, 214, 170, 74, "panel", "front panel", "3 toggles, 2 buttons", None, size=13)
    f.wire([(205, 214), (205, 180)], CTRL, 2)
    f.text(198, 197, "RUN, FREERUN,", size=10.5, color=CTRL, anchor="end")
    f.text(198, 209, "step clock", size=10.5, color=CTRL, anchor="end")
    f.wire([(120, 268), (76, 268)], CTRL, 2.5)
    f.text(82, 292, "-RESET", size=12, color=CTRL, weight="bold")
    f.chip(340, 220, 150, 62, "glue", "IC23B", None, "halt latch", size=13)
    f.wire([(290, 262), (340, 262)], CTRL, 2)
    f.text(296, 278, "HALT, CONT", size=10, color=CTRL)
    f.wire([(340, 236), (305, 236), (305, 166), (290, 166)], CTRL, 2)

    # ---- row C: the instruction register, CADDR6-13 ----
    f.wire([(76, 357), (140, 357)], DATA, 3)
    f.text(80, 349, "DATA0-7", size=11, color=DATA, weight="bold")
    f.chip(140, 320, 150, 74, "ir", "IC2 / IC1", "74HC244 x 2", "the byte, or $FF", size=13)
    f.chip(340, 320, 150, 74, "ir", "IC8, IC9", "74HC175 x 2", "instruction register", size=13)
    f.wire([(290, 357), (340, 357)], DATA, 3)
    f.chip(560, 320, 130, 74, "ir", "IC15", "74HC244", "buffer", size=13)
    f.wire([(490, 357), (560, 357)], ADDR, 3)
    f.wire([(690, 357), (1010, 357)], ADDR, 4)
    f.text(900, 349, "CADDR6-13: the opcode", size=12, color=ADDR, weight="bold", anchor="middle")

    # ---- -BUS-EN: from READY, to the pipeline and the two CADDR buffers ----
    f.chip(850, 226, 100, 56, "glue", "IC36", "74HC04", None, size=12)
    f.wire([(1010, 254), (950, 254)], CTRL, 2)
    f.text(1016, 246, "READY", size=11, color=CTRL, weight="bold")
    f.wire([(850, 254), (800, 254), (800, 520)], CTRL, 2.5)
    f.text(808, 470, "-BUS-EN", size=12, color=CTRL, weight="bold")
    f.text(808, 486, "(also bus pin C28)", size=10.5, color=CTRL)
    f.wire([(800, 296), (625, 296), (625, 180)], CTRL, 2)
    f.wire([(625, 296), (625, 320)], CTRL, 2)
    f.dot(800, 296, CTRL); f.dot(625, 296, CTRL)
    f.text(660, 290, "high: buffers off", size=10.5, color=CTRL)

    # ---- the pipeline and its four on-card lines ----
    f.chip(440, 520, 520, 92, "pipe", "IC7, IC12, IC14, IC16, IC17, IC19, IC20, IC28", "74HC374 x 8",
           "the pipeline: holds one control word", size=13)
    f.wire([(1113, 452), (1113, 566), (960, 566)], CTRL, 5)
    f.text(1121, 510, "64 bits", size=12, color=CTRL, weight="bold")
    f.wire([(600, 180), (600, 200), (530, 200), (530, 520)], CTRL, 2)          # CNT-CLK
    f.text(536, 460, "CNT-CLK", size=11, color=CTRL, weight="bold")
    f.text(536, 474, "(count bit 0)", size=10, color=CTRL)
    f.wire([(505, 520), (505, 195), (470, 195), (470, 180)], CTRL, 2)          # UCODE-COUNT-RESET
    f.text(498, 306, "UCODE-COUNT-RESET: clears the counter", size=10.5, color=CTRL, anchor="end")
    f.wire([(465, 520), (465, 394)], CTRL, 2)                                  # LD-INS-REG
    f.text(458, 430, "LD-INS-REG", size=10.5, color=CTRL, anchor="end")
    f.wire([(440, 596), (76, 596)], CTRL, 5)
    f.text(82, 588, "31 control lines straight to the bus", size=12, color=CTRL, weight="bold")

    # ---- interrupt latches ----
    f.chip(140, 420, 150, 60, "glue", "IC22, IC23A", None, "interrupt latches", size=12)
    f.wire([(76, 450), (140, 450)], CTRL, 2)
    f.text(80, 442, "-INT", size=11, color=CTRL)
    f.wire([(215, 420), (215, 394)], CTRL, 2)
    f.text(222, 412, "DO-INT", size=10.5, color=CTRL)
    f.wire([(440, 556), (250, 556), (250, 480)], CTRL, 2)
    f.text(258, 548, "INT-EN, INT-START", size=10.5, color=CTRL)

    # ---- branch and interrupt registers ----
    f.chip(300, 660, 170, 80, "vec", "IC13, IC21; IC3, IC10", "74HC374 x 4", "branch and interrupt registers", size=12)
    f.wire([(76, 680), (300, 680)], DATA, 2)
    f.text(82, 674, "DATA0-7: one byte at a time", size=11, color=DATA)
    f.wire([(300, 722), (76, 722)], DATA, 3)
    f.text(82, 716, "DATA0-15: the whole address", size=11, color=DATA, weight="bold")
    f.wire([(500, 612), (500, 700), (470, 700)], CTRL, 2)
    f.text(474, 716, "load, drive", size=10, color=CTRL)

    # ---- operand byte and register selects ----
    f.chip(300, 770, 260, 80, "sel", "IC6; IC4, IC5, IC18, IC11", "74HC374; 74HC244 x 4", "operand byte and register selects",
           size=12)
    f.wire([(540, 612), (540, 770)], CTRL, 2)
    f.text(548, 640, "register numbers,", size=10.5, color=CTRL)
    f.text(548, 654, "OPERAND-CLK, -2-BYTE-", size=10.5, color=CTRL)
    f.text(548, 668, "OPERAND-SEL", size=10.5, color=CTRL)
    f.wire([(76, 788), (300, 788)], DATA, 2)
    f.text(82, 782, "DATA0-7: the operand byte", size=11, color=DATA)
    f.wire([(300, 832), (76, 832)], CTRL, 3)
    f.text(82, 826, "REG-RD-ID, REG-LD-ID, ADDR-REG-ID", size=11, color=CTRL, weight="bold")

    # ---- branch latch and PC-load gate ----
    f.chip(660, 770, 260, 80, "glue", "IC24-IC27, IC30, IC31, IC37", None, "branch latch and PC-load gate", size=12)
    f.wire([(560, 812), (660, 812)], CTRL, 2)
    f.text(566, 804, "REG-LD-ID", size=10, color=CTRL)
    f.wire([(790, 612), (790, 770)], CTRL, 2)
    f.text(798, 690, "BR-TEST, REG-LD-LO,", size=10.5, color=CTRL)
    f.text(798, 704, "REG-LD-HI, UCODE-COUNT-RESET", size=10.5, color=CTRL)
    f.wire([(76, 872), (700, 872), (700, 850)], CTRL, 2)
    f.text(82, 866, "BR-COND (from the ALU)", size=11, color=CTRL)
    f.wire([(860, 850), (860, 896), (76, 896)], CTRL, 2.5)
    f.text(82, 890, "-REG-LD-LO, -REG-LD-HI (through the PC-load gate)", size=11, color=CTRL, weight="bold")

    f.legend(24, 950, [("wire", ADDR, "address (here CADDR)"), ("wire", DATA, "data"), ("wire", CTRL, "control")],
             size=12)
    f.legend(24, 972, [("clock", "clock and counter"), ("ir", "instruction register"), ("pipe", "pipeline"),
                       ("sel", "operand and register selects"), ("vec", "branch and interrupt registers"),
                       ("panel", "front panel"), ("glue", "latches and gates")], size=12)
    f.save(P("block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
# the control word: byte, bit -> name (firmware/microcode/yaccsignaldata2.h; byte = (chip - 1) * 2 + port)
WORD = [
    ["-REG-FUNC-RD", "-REG-FUNC-LD", "REG-RD-ID0", "REG-RD-ID1", "REG-RD-ID2", "REG-RD-ID3", "REG-LD-ID0", "REG-LD-ID1"],
    ["REG-LD-ID2", "REG-LD-ID3", "-REG-RD-LO", "REG-LD-LO", "-REG-RD-HI", "REG-LD-HI", "-REG-DN", "-REG-UP"],
    ["-MEM-RD", "-MEM-WR", "-IO-RD", "-IO-WR", "-TMP-REG-RD0", "-TMP-REG-LD0", "-TMP-REG-RD1", "-TMP-REG-LD1"],
    ["ADDR-REG-ID0", "ADDR-REG-ID1", "ADDR-REG-ID2", "ADDR-REG-ID3", "IOADDR0", "IOADDR1", "IOADDR2", "IOADDR3"],
    ["-IO-ADDR-LD", "-VMA", "-ALU-FUNC", "ALU0", "ALU1", "ALU2", "ALU3", "-AC-LD-INV"],
    ["-AC-RD", "-AC-LD", "-SR-LD", "BR-TEST", "-HL-SWAP", "SOFT-HALT", "OUT-OFF", "OUT-ON"],
    ["-INTA", "-SRC-ADDR", "INT-LD-HI", "INT-START", "INT-EN", "LD-INS-REG", "UCODE-COUNT-RESET", "OPERAND-CLK"],
    ["-BRANCH-RD", "BRANCH-LD-LO", "SPARE3", "BRANCH-LD-HI", "-INT-JMP", "INT-LD-LO", "-2-BYTE-OPERAND-SEL", "-DEST-ADDR"],
]
# the bits that this card uses or passes through its own logic, by area; every other bit goes straight to the bus
ON_CARD = {
    "ir": {"LD-INS-REG"},
    "clock": {"UCODE-COUNT-RESET"},
    "sel": {"REG-RD-ID0", "REG-RD-ID1", "REG-RD-ID2", "REG-RD-ID3", "REG-LD-ID0", "REG-LD-ID1", "REG-LD-ID2",
            "REG-LD-ID3", "ADDR-REG-ID0", "ADDR-REG-ID1", "ADDR-REG-ID2", "ADDR-REG-ID3", "OPERAND-CLK",
            "-2-BYTE-OPERAND-SEL", "-SRC-ADDR", "-DEST-ADDR"},
    "vec": {"-BRANCH-RD", "BRANCH-LD-LO", "BRANCH-LD-HI", "-INT-JMP", "INT-LD-LO", "INT-LD-HI"},
    "glue": {"REG-LD-LO", "REG-LD-HI", "BR-TEST", "SOFT-HALT", "OUT-OFF", "OUT-ON", "INT-EN", "INT-START", "SPARE3"},
}
BYTE_JOB = ["which registers are read and loaded", "register strobes: load, read, count",
            "memory, I/O and TMP strobes", "address register; I/O port number",
            "port latch, valid address, ALU code", "accumulator, branch test, swap, halt, OUT",
            "interrupt, end of record, operand", "branch and interrupt registers, operand"]


def control_word():
    f = Figure(1240, 740, "The control-store address and the 64-bit control word")
    f.title_block("What the sequencer reads: one control word per step",
                  "The address picks the instruction's record and the step in it; the word says what every line does in that step.")
    # the address: bit 13 on the left, as the word's bits below (bit 7 on the left)
    y, cw = 92, 40
    f.text(24, y + 26, "The address", size=15, weight="bold")
    x0 = 160
    for i in range(14):
        bit = 13 - i
        x = x0 + i * cw + (14 if i >= 8 else 0)
        kind = "ir" if bit >= 6 else "clock"
        f.area(x, y, cw - 4, 36, kind, rx=4)
        f.text(x + (cw - 4) / 2, y + 23, str(bit), size=13, anchor="middle", mono=True)
    f.text(x0 + 4 * cw, y + 58, "CADDR6-13: the opcode, from the instruction register", size=12, anchor="middle",
           color=AREA["ir"][0])
    f.text(x0 + 8 * cw + 14 + 3 * cw, y + 58, "CADDR0-5: the step number, from the counter", size=12, anchor="middle",
           color=AREA["clock"][0])
    f.lines(x0 + 14 * cw + 40, y + 10, ["256 opcodes x 64 steps = 16,384 words", "of 8 bytes each: 128K in all.",
                                        "Example: opcode $A1 (BRZ), step 9", "is address $A1 x 64 + 9 = $2849."],
            size=12)
    # the word
    top, rh, bw, lx = 214, 54, 118, 262
    f.text(24, top - 22, "The control word: 8 bytes, 64 bits", size=15, weight="bold")
    for i in range(8):
        f.text(lx + i * (bw + 4) + bw / 2, top - 6, "bit %d" % (7 - i), size=11.5, anchor="middle", color=MUTED,
               weight="bold")
    for b, names in enumerate(WORD):
        yy = top + b * rh
        f.text(24, yy + 20, "byte %d" % b, size=13, weight="bold", mono=True)
        f.text(24, yy + 38, BYTE_JOB[b], size=10.5, color=MUTED)
        for i, n in enumerate(reversed(names)):
            x = lx + i * (bw + 4)
            kind = next((k for k, s_ in ON_CARD.items() if n in s_), None)
            if kind:
                f.area(x, yy, bw, rh - 8, kind, rx=4)
            else:
                f.rect(x, yy, bw, rh - 8, stroke=CTRL, fill=PAPER, rx=4, sw=1.3)
            f.text(x + bw / 2, yy + 28, n, size=10.5 if len(n) < 17 else 9, anchor="middle", mono=True,
                   color=CTRL if not kind else INK)
    ly = top + 8 * rh + 22
    f.rect(24, ly - 14, 22, 16, stroke=CTRL, fill=PAPER, rx=3)
    f.text(52, ly, "goes straight from the pipeline to the bus (31 bits)", size=12)
    f.legend(440, ly, [("ir", "instruction register"), ("clock", "step counter"), ("sel", "operand and selects"),
                       ("vec", "branch and interrupt"), ("glue", "latches and gates")], size=12)
    f.lines(24, ly + 26, [
        "A coloured bit (33 in all) is used on this card, or passes through its logic on its way to the bus. A name with a leading - is",
        "active low. REG-LD-LO and REG-LD-HI are active high here; the PC-load gate turns them into the bus strobes -REG-LD-LO and -REG-LD-HI."],
        size=12, color=MUTED, gap=17)
    f.save(P("control-word.svg"))


# ---------------------------------------------------------------------------------------------------------------
def step_timing():
    f = Figure(1100, 560, "Timing of the step counter and the pipeline")
    f.title_block("One step is two clock periods",
                  "The counter gives the sequencer memory card the next step's address; the pipeline puts that step's word on "
                  "the bus one clock period later.")
    t = Timing(f, 24, 110, 130, row_h=56, name_w=270)
    t.steps(6, ["", "", "", "", "", ""], 92, 470)
    for i in range(6):
        f.text(t.X(i) + 65, 86, "period %d" % (i + 1), size=12, anchor="middle", color=MUTED)
    clk = []
    for i in range(6):
        clk += [(i, i + 0.5, 1), (i + 0.5, i + 1, 0)]
    t.signal("clock", clk, INK)
    y, hi, lo = t.signal("count (IC33, IC34)", [(i, i + 1, "bus") for i in range(6)], INK)
    for i in range(6):
        f.text(t.X(i + 0.5), (hi + lo) / 2 + 5, str(4 + i), size=13, anchor="middle", mono=True)
    t.signal("CNT-CLK (count bit 0)", [(0, 1, 0), (1, 2, 1), (2, 3, 0), (3, 4, 1), (4, 5, 0), (5, 6, 1)], CTRL)
    y, hi, lo = t.signal("CADDR0-5: address of step", [(0, 2, "bus"), (2, 4, "bus"), (4, 6, "bus")], ADDR)
    for i, s_ in enumerate((2, 3, 4)):
        f.text(t.X(2 * i + 1), (hi + lo) / 2 + 5, "step %d" % s_, size=13, anchor="middle")
    y, hi, lo = t.signal("word from the sequencer memory", [(0, 0.15, "x"), (0.15, 2, "bus"), (2, 2.15, "x"), (2.15, 4, "bus"),
                                                            (4, 4.15, "x"), (4.15, 6, "bus")], INK)
    for i, s_ in enumerate((2, 3, 4)):
        f.text(t.X(2 * i + 1.08), (hi + lo) / 2 + 5, "word %d" % s_, size=13, anchor="middle")
    y, hi, lo = t.signal("step on the bus (pipeline)", [(0, 1, "bus"), (1, 3, "bus"), (3, 5, "bus"), (5, 6, "bus")], CTRL,
                         label_color=INK)
    for x_, s_ in ((0.5, 1), (2, 2), (4, 3), (5.5, 4)):
        f.text(t.X(x_), (hi + lo) / 2 + 5, "step %d" % s_, size=13, anchor="middle", weight="bold")
    ay = 488
    f.wire([(t.X(2), ay), (t.X(3), ay)], INK, 1.6, arrow="both")
    f.text(t.X(2.5), ay + 18, "one clock period: the sequencer memory card finds word 3", size=11, anchor="middle")
    f.wire([(t.X(3), 418), (t.X(3), 446)], CTRL, 2)
    f.lines(t.X(3) + 12, 450, ["CNT-CLK rises: the pipeline takes", "word 3, and step 3 begins on the bus"],
            size=12, color=CTRL, weight="bold", gap=15)
    f.lines(24, 452, ["1 MHz clock: one clock period is", "1 µs, one step 2 µs. The same step",
                      "number: on CADDR first, on the", "bus one period later. Not to scale."], size=11.5, color=MUTED, gap=15)
    t.key(24, 542)
    f.save(P("step-timing.svg"))


# ---------------------------------------------------------------------------------------------------------------
def fetch():
    """One fetch across the machine: steps 0-2 of every record (the microcode loaded in the machine)."""
    f = Figure(1240, 620, "One fetch across the machine")
    f.title_block("One fetch, followed across the machine: steps 0, 1 and 2 of every record",
                  "What each card does because of the lines this card drives. Example: the PC holds $1000 and the byte there is $A1 (BRZ).")
    cols = [("step 0", "Read", "ir"), ("step 1", "Take the byte", "ir"), ("step 2", "Count", "ir")]
    rows = [
        ("Sequencer logic (this card)",
         [["ADDR-REG-ID = 0: R0", "drives the address.", "-MEM-RD low: read."],
          ["LD-INS-REG rises: the", "instruction register", "takes $A1. -MEM-RD", "stays low (hold)."],
          ["-REG-FUNC-RD and", "-REG-UP, register 0:", "count R0 up."]]),
        ("Index registers",
         [["R0 puts $1000 on", "ADDR0-15."], ["R0 still drives $1000."], ["R0 counts to $1001: the", "next byte's address."]]),
        ("Memory card (RAM, ROM)",
         [["puts the byte at $1000,", "$A1, on DATA0-7."], ["still drives $A1."], ["lets go of the data", "lines."]]),
        ("Sequencer memory card",
         [["looks up step 1's word", "of the record now in", "the instruction register:", "the old opcode's."],
          ["looks up step 2's word:", "from now on, the record", "of $A1 (BRZ)."], ["looks up step 3's word", "of BRZ."]]),
    ]
    x0, cw, top, rh = 250, 318, 84, 104
    for j, (st, head, k) in enumerate(cols):
        x = x0 + j * (cw + 8)
        f.text(x + 12, top + 2, st, size=13, color=MUTED, weight="bold")
        f.text(x + 70, top + 2, head, size=15, weight="bold")
    for i, (name, cells) in enumerate(rows):
        y = top + 16 + i * rh
        f.lines(24, y + 30, name.replace(" (", "\n(").split("\n"), size=13.5, weight="bold", gap=18)
        for j, rows_ in enumerate(cells):
            x = x0 + j * (cw + 8)
            kind = "pipe" if i == 0 else "off"
            f.area(x, y, cw, rh - 10, kind, rx=6)
            f.lines(x + 12, y + 22, rows_, size=12.5, gap=17)
    f.lines(24, top + 16 + 4 * rh + 22, [
        "The instruction register changes at the start of step 1, but the sequencer memory card looked up step 1's word one",
        "clock period earlier, with the old opcode. So steps 0 and 1 come from the previous instruction's record. The microcode",
        "is written so that steps 0-2 are the same in every record: it does not matter which record they come from."],
        size=12.5, gap=18)
    f.save(P("fetch.svg"))


# ---------------------------------------------------------------------------------------------------------------
def startup():
    f = Figure(1240, 400, "Starting the YACC1")
    f.title_block("Starting the machine", "From power-on to the first instruction. The times are from the sequencer memory card's loader.")
    stages = [
        ("glue", "1", "Power on", ["The loader on the", "sequencer memory", "card starts. READY", "is low, -BUS-EN high:", "this card's drivers", "are off."]),
        ("glue", "2", "Copy and check", ["The loader copies the", "microcode from its", "EEPROM into its RAM", "and checks it: about", "54 s. The LOADING", "LED flickers."]),
        ("clock", "3", "READY", ["The READY LED lights.", "-BUS-EN goes low:", "the pipeline drives", "the bus."]),
        ("panel", "4", "RESET, then RUN", ["Nothing resets the", "machine by itself:", "with FREERUN set,", "move RUN-RESET to", "RESET, then to RUN."]),
        ("pipe", "5", "Record $00", ["The instruction", "register holds $00:", "record START runs", "and fetches from", "$0000, where the", "memory card shows", "its ROM."]),
        ("ir", "6", "The monitor", ["The ROM's first", "instruction jumps to", "the monitor, which", "prints its banner on", "the console."]),
    ]
    pw, gap, x0, top = 190, 14, 24, 78
    for i, (k, n, t_, rows) in enumerate(stages):
        x = x0 + i * (pw + gap)
        s_, fill = AREA[k]
        f.rect(x, top, pw, 280, stroke=s_, fill=fill, rx=10, sw=2)
        f.badge(x + 22, top + 26, n, s_)
        f.text(x + 42, top + 31, t_, size=14.5, weight="bold", color=s_)
        f.lines(x + 14, top + 66, rows, size=12.5, gap=19)
        if i < len(stages) - 1:
            f.wire([(x + pw, top + 140), (x + pw + gap, top + 140)], INK, 2)
    f.text(24, 386, "If the check finds a difference, the FAULT LED blinks and READY never comes: the machine cannot start on a bad copy.",
           size=12.5)
    f.save(P("startup.svg"))


# ---------------------------------------------------------------------------------------------------------------
def brz_example():
    """BRZ $1234 in six panels, decoded from the microcode loaded in the machine (18 steps)."""
    f = Figure(1240, 470, "One instruction through the sequencer: BRZ, branch if the accumulator is zero")
    f.title_block("Following one instruction: BRZ $1234 (branch if the accumulator is zero)",
                  "The eighteen steps of BRZ in the microcode the machine runs. Each panel names the lines the pipeline drives.")
    panels = [
        ("ir", "steps 0-2", "Fetch", ["-MEM-RD: memory", "drives $A1.", "LD-INS-REG: into the", "instruction register.",
                                       "-REG-UP: the PC", "counts up by 1."], "PC: $1001"),
        ("vec", "steps 3-5", "High byte", ["-MEM-RD: memory", "drives $12.", "BRANCH-LD-HI: into", "the branch register.",
                                           "-REG-UP: the PC", "counts up by 1."], "PC: $1002"),
        ("vec", "steps 6-9", "Low byte", ["-MEM-RD: memory", "drives $34.", "BRANCH-LD-LO: into", "the branch register,",
                                          "which now holds", "$1234. -REG-UP."], "PC: $1003"),
        ("glue", "steps 10-12", "The test", ["-AC-RD: the", "accumulator on the", "bus; ALU code 4:", "\"is it zero?\"",
                                             "BR-TEST (step 11):", "the latch is set if so."], "PC: $1003"),
        ("glue", "steps 13-16", "The jump", ["-BRANCH-RD: $1234", "on DATA0-15.", "The two load strobes", "(step 15) reach R0",
                                             "only if the latch", "is set."], "PC: $1234, or $1003"),
        ("clock", "step 17", "The end", ["UCODE-COUNT-RESET:", "the counter goes back", "to step 0, and the", "latch is cleared.",
                                         "The next fetch reads", "at the PC."], ""),
    ]
    pw, gap, x0, top = 190, 14, 24, 74
    for i, (kind, steps, head, rows, pc) in enumerate(panels):
        x = x0 + i * (pw + gap)
        s_, fill = AREA[kind]
        f.rect(x, top, pw, 300, stroke=s_, fill=fill, sw=2, rx=10)
        f.badge(x + 22, top + 26, i + 1, s_)
        f.text(x + 42, top + 32, head, size=16, weight="bold", color=INK)
        f.text(x + 14, top + 58, steps, size=12, color=MUTED, weight="bold")
        f.lines(x + 14, top + 88, rows, size=12.5, gap=19)
        if pc:
            f.rect(x + 10, top + 250, pw - 20, 34, stroke=s_, fill=PAPER, rx=6, sw=1)
            f.text(x + pw / 2, top + 272, pc, size=13, anchor="middle", mono=True, weight="bold")
        if i < len(panels) - 1:
            f.wire([(x + pw + 1, top + 150), (x + pw + gap - 1, top + 150)], INK, 2.5)
    # the three bytes in memory
    my = 404
    f.text(24, my + 22, "In memory:", size=13, weight="bold")
    for j, (a_, v) in enumerate((("$1000", "$A1"), ("$1001", "$12"), ("$1002", "$34"), ("$1003", "next"))):
        x = 130 + j * 120
        f.rect(x, my, 110, 34, stroke=INK, fill=PAPER if j < 3 else "#f3f4f6", rx=4)
        f.text(x + 55, my + 22, a_ + ": " + v, size=12.5, anchor="middle", mono=True)
    f.text(640, my + 22, "The PC after each panel is in its white box. $1234 is an example address.", size=12, color=MUTED)
    f.text(640, my + 42, "Each panel's colour shows which area of the card does the work.", size=12, color=MUTED)
    f.save(P("brz-example.svg"))


# ---------------------------------------------------------------------------------------------------------------
def branch_gate():
    f = Figure(1180, 500, "The branch latch and the PC-load gate")
    f.title_block("How a branch is taken or skipped",
                  "Every load of R0 (the program counter) must pass a gate. The gate opens only after a successful branch test.")

    def box(x, y, w, h, kind, rows, size=13):
        s_, fill = AREA[kind]
        f.rect(x, y, w, h, stroke=s_, fill=fill, sw=1.8, rx=8)
        f.lines(x + w / 2, y + h / 2 - (len(rows) - 1) * size * 0.65 + 5, rows, size=size, anchor="middle")

    stub(f, 340, 140, "BR-COND from the ALU card: 1 = yes", CTRL, length=40)
    stub(f, 340, 172, "BR-TEST from the pipeline", CTRL, length=40)
    box(340, 106, 210, 100, "glue", [("Branch latch", {"weight": "bold"}), "set when BR-TEST and", "BR-COND are both 1;",
                                      "stays set"])
    f.wire([(440, 250), (440, 206)], CTRL, 2)
    f.text(432, 262, "UCODE-COUNT-RESET clears it at the end of every instruction", size=12, color=CTRL, anchor="end")
    stub(f, 340, 340, "REG-LD-ID0-3: which register is loaded", CTRL, length=40)
    box(340, 306, 210, 70, "glue", [("Is it R0?", {"weight": "bold"}), "(all four bits 0)"])
    f.wire([(550, 157), (660, 157), (660, 230), (700, 230)], CTRL, 2)
    f.text(558, 150, "branch taken", size=12, color=CTRL)
    f.wire([(550, 340), (660, 340), (660, 268), (700, 268)], CTRL, 2)
    f.text(558, 334, "the register is R0", size=12, color=CTRL)
    box(700, 196, 210, 108, "glue", [("PC-load gate", {"weight": "bold"}), "passes the strobes if the",
                                     "register is not R0, or", "if the branch was taken"], size=12)
    f.wire([(805, 400), (805, 304)], CTRL, 2)
    f.lines(813, 400, ["REG-LD-LO, REG-LD-HI", "from the pipeline (active high)"], size=12, color=CTRL, gap=15)
    f.wire([(910, 250), (960, 250)], CTRL, 3)
    f.lines(968, 238, [("-REG-LD-LO, -REG-LD-HI", {"weight": "bold"}), "to the register cards", "(active low: the gate", "also inverts them)"],
            size=12, color=CTRL, gap=15)
    f.text(24, 448, "pass = (register is not R0) OR (branch taken)", size=13, mono=True)
    f.text(24, 476, "A branch not taken runs exactly the same steps: the gate blocks its load of R0.", size=13, weight="bold")
    f.save(P("branch-gate.svg"))


# ---------------------------------------------------------------------------------------------------------------
def front_panel():
    f = Figure(1240, 600, "The front panel and the jumpers of the sequencer logic card")
    f.title_block("The front panel and the jumpers",
                  "Along the top edge of the card standing in the bus, left to right as on the card. Names as the card's lettering gives them.")
    s_, fill = AREA["panel"]
    items = [
        ("STEP-CLK", "toggle", None, ["each flip is one", "clock edge; over", "and back is one", "clock period (half", "a step)"]),
        ("SS/WAIT-FREERUN", "toggle", ("SS/WAIT", "FREERUN"), ["FREERUN: the", "oscillator is the", "clock. SS/WAIT:", "single step"]),
        ("RUN-RESET", "toggle", ("RUN", "RESET"), ["RESET: the machine", "is held still.", "RUN: released; it", "starts at $0000"]),
        ("OUT", "LED", None, ["lit by the ON", "instruction, put", "out by OFF"]),
        ("SS-SEL", "jumper", ("EXT", "INT"), ["INT (internal):", "the STEP-CLK", "toggle. EXT: a", "clock on JP4"]),
        ("JP4", "header", None, ["GND, CLK-RESET", "(= UCODE-COUNT-", "RESET), CLK, GND:", "for an external", "stepper"]),
        ("CONT", "button", None, ["start the clock", "again after a", "halt"]),
        ("HALT", "button", None, ["stop at the end", "of the current", "instruction"]),
        ("PWR", "LED", None, ["power"]),
    ]
    x, y, w, gap = 24, 90, 126, 8
    for name, kind, ends, rows in items:
        f.rect(x, y, w, 270, stroke=s_, fill=fill, rx=8, sw=1.6)
        f.text(x + w / 2, y + 24, name, size=12 if len(name) < 14 else 10.5, anchor="middle", weight="bold")
        f.text(x + w / 2, y + 42, kind, size=11, anchor="middle", color=s_, italic=True)
        cx = x + w / 2
        if kind == "toggle":
            f.rect(cx - 30, y + 66, 60, 34, stroke=INK, fill="#ffffff", rx=4)
            f.path("M%g,%g L%g,%g" % (cx, y + 92, cx, y + 58), INK, 5)
            f.circle(cx, y + 56, 5, stroke=INK, fill="#9ca3af")
            if ends:
                f.text(cx - 4, y + 118, ends[0], size=10, color=INK, anchor="end")
                f.text(cx + 4, y + 118, ends[1], size=10, color=INK)
        elif kind == "LED":
            f.circle(cx, y + 80, 16, stroke=INK, fill="#ef4444")
        elif kind == "button":
            f.rect(cx - 18, y + 62, 36, 36, stroke=INK, fill="#e5e7eb", rx=3)
            f.circle(cx, y + 80, 9, stroke=INK, fill="#9ca3af")
        else:
            n = 3 if name == "SS-SEL" else 4
            for k in range(n):
                f.rect(cx - n * 9 + k * 18 + 1, y + 72, 16, 16, stroke=INK, fill="#9ca3af", rx=2)
            if ends:
                f.text(cx - 34, y + 110, ends[0], size=10)
                f.text(cx + 34, y + 110, ends[1], size=10, anchor="end")
        f.lines(x + 10, y + 150, rows, size=11.5, gap=16)
        x += w + gap
    f.text(24, 382, "The card's lettering names the two sides of each toggle; which way the lever points for each is not recorded.",
           size=12, color=MUTED)
    jy = 418
    f.text(24, jy, "Jumpers and headers elsewhere on the card", size=15, weight="bold")
    g = AREA["glue"]
    rows = [
        ("JP3 LEVEL / EDGE", "how -INT is sensed: by its level (while it is low) or by its edge (when it goes high again)."),
        ("-INT-PULLUP", "fitted, a 10k resistor that holds -INT high while nothing pulls it low."),
        ("JP2 SPARE3 / CPU-RESET", "must stay open. Fitted, it would hold the sequencer memory card's microcontroller in reset."),
        ("SV1, SV2, JP1", "the sequencer memory card plugs on here."),
    ]
    for i, (n, t_) in enumerate(rows):
        yy = jy + 22 + i * 40
        f.rect(24, yy, 230, 30, stroke=g[0], fill=g[1] if i < 3 else PAPER, rx=6, dash=None if i < 3 else "5 4")
        f.text(36, yy + 20, n, size=12, weight="bold")
        f.text(268, yy + 20, t_, size=12)
    f.save(P("front-panel.svg"))


# ---------------------------------------------------------------------------------------------------------------
def interrupt():
    """Record $FF, decoded from the microcode loaded in the machine (26 steps)."""
    f = Figure(1240, 470, "An interrupt through the sequencer: record $FF")
    f.title_block("An interrupt: record $FF",
                  "Taken at the next fetch while a request is waiting and interrupts are enabled. 26 steps in the microcode the machine runs.")
    panels = [
        ("ir", "steps 0-2", "Fetch, changed", ["The fetch runs as", "always, but IC1 puts", "$FF into the", "instruction register,", "not the byte read."]),
        ("glue", "step 3", "Acknowledge", ["INT-START clears the", "request and the", "enable: no second", "interrupt until IRET."]),
        ("sel", "steps 5-6", "Undo the count", ["-REG-DN, register 0:", "the PC counts back to", "the byte that was not", "taken, so it is fetched", "again later."]),
        ("vec", "steps 7-19", "Save the PC", ["The PC's high byte,", "then its low byte, is", "written at the address", "in R1, the stack", "pointer; R1 counts", "down after each."]),
        ("vec", "steps 21-25", "Jump", ["-INT-JMP: the", "interrupt address", "(set by IADDR) on", "DATA0-15; ALU code 0", "and BR-TEST open the", "gate; R0 loads it."]),
    ]
    pw, gap, x0, top = 228, 14, 24, 74
    for i, (k, st, head, rows) in enumerate(panels):
        x = x0 + i * (pw + gap)
        s_, fill = AREA[k]
        f.rect(x, top, pw, 300, stroke=s_, fill=fill, rx=10, sw=2)
        f.badge(x + 22, top + 26, i + 1, s_)
        f.text(x + 42, top + 32, head, size=15.5, weight="bold")
        f.text(x + 14, top + 58, st, size=12, color=MUTED, weight="bold")
        f.lines(x + 14, top + 90, rows, size=12.5, gap=19)
        if i < len(panels) - 1:
            f.wire([(x + pw + 1, top + 150), (x + pw + gap - 1, top + 150)], INK, 2.5)
    f.lines(24, 404, ["The routine at the interrupt address ends with IRET, which takes the PC back from the stack and enables interrupts",
                      "again. The steps between the strobes hold the lines steady."], size=12.5, gap=18)
    f.save(P("interrupt.svg"))


def render():
    tinted_render(RENDER, PCB, GROUPS, LEGEND, P("v2.1-render-tinted.png"), tags=TAGS, no_tag=NO_TAG, cols=2, font_px=18)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "seqlogic")
    block_diagram()
    control_word()
    step_timing()
    fetch()
    startup()
    brz_example()
    branch_gate()
    front_panel()
    interrupt()
    if os.path.exists(RENDER):
        render()
