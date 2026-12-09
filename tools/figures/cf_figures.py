# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/cf-how-it-works.md: the CompactFlash interface (the CF card v1.0's circuit, built as the
CompactFlash section of the memory card v2.0) drawn for a hobbyist or a builder who has never seen the YACC1.

    python3 tools/figures/cf_figures.py      writes docs/cards/images/cf-*.svg

Every fact drawn here is from docs/cards/cf.md, hardware/cards/memory/kicad/v2.0 (its board file's nets: IC30-IC34, J2, J3,
JP2, RN9, R10-R14, LED1), firmware/monitor/monitor.asm (the driver: cfwait, cfinit, cfread) and the microcode loaded in
the machine (`make loaded`: INP P9 $99, for the read timing).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, Timing, name_areas, AREA, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402
from yacc1_figs import in_the_machine, tinted_render  # noqa: E402

name_areas(decode="grey", strobe="pink", latch="violet", buf="teal", cf="orange", glue="yellow")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
P = lambda n: os.path.join(OUT, "cf-" + n)


def block_diagram():
    f = Figure(1240, 690, "Block diagram of the CompactFlash interface")
    f.title_block("Inside the CompactFlash interface: five chips",
                  "On the memory card v2.0 (IC30-IC34). Green is data, red control, blue the register number DA0-2. "
                  "A name starting with - is active low.")
    f.rect(24, 84, 70, 540, stroke=RULE, fill="#f6f8fa", rx=8)
    f.text(64, 360, "the bus", size=15, anchor="middle", weight="bold", rotate=-90)
    # IC30, the port decoder
    f.chip(165, 110, 195, 75, "decode", "IC30 74LS138", "port decoder", "P8, P9 (IO-ADDR3 high)", size=12)
    f.wire([(94, 147), (165, 147)], CTRL, 2.5)
    f.text(98, 139, "IO-ADDR0-3", size=10, color=CTRL)
    # IC31, the strobe gates
    f.chip(150, 215, 220, 100, "strobe", "IC31 74LS32", "strobe gates", "a port select OR a strobe", size=12)
    f.wire([(250, 185), (250, 215)], CTRL, 2.5)
    f.text(244, 205, "-P8SEL, -P9SEL", size=10.5, color=CTRL, anchor="end")
    f.wire([(94, 255), (150, 255)], CTRL, 2.5)
    f.text(98, 247, "-IO-RD", size=10, color=CTRL)
    f.wire([(94, 290), (150, 290)], CTRL, 2.5)
    f.text(98, 282, "-IO-WR", size=10, color=CTRL)
    # IC32, the register latch
    f.chip(470, 110, 230, 85, "latch", "IC32 74LS175", "the register latch (P8)", "bits 0-2: register; bit 3: reset", size=12)
    f.wire([(94, 92), (585, 92), (585, 110)], DATA, 2.2)
    f.text(126, 86, "DATA0-3 into the latch", size=11, color=DATA)
    f.wire([(370, 230), (400, 230), (400, 150), (470, 150)], CTRL, 2.5)
    f.text(396, 205, "clock: write P8", size=10.5, color=CTRL, anchor="end")
    # -IOR and -IOW: straight from IC31 to J2, with a branch into IC33 and -IOR to IC34's DIR
    f.wire([(370, 270), (840, 270)], CTRL, 2.5)
    f.text(740, 262, "-IOR, -IOW", size=11, color=CTRL, weight="bold")
    f.dot(450, 270, CTRL)
    f.wire([(450, 270), (450, 350), (470, 350)], CTRL, 2.2)
    f.dot(720, 270, CTRL)
    f.wire([(720, 270), (720, 505), (700, 505)], CTRL, 2.2)
    f.text(726, 488, "-IOR: DIR", size=10.5, color=CTRL)
    # IC33, the AND gates
    f.chip(470, 310, 230, 100, "glue", "IC33 74LS08", "AND gates", "enable, reset, ACT LED", size=12)
    f.wire([(520, 195), (520, 310)], CTRL, 2.2)
    f.text(526, 222, "-SRST: bit 3,", size=10.5, color=CTRL)
    f.text(526, 235, "inverted output", size=10.5, color=CTRL)
    # -RESET: clears IC32 and resets the card through IC33
    f.wire([(94, 445), (430, 445), (430, 175), (470, 175)], CTRL, 2.5)
    f.dot(430, 390, CTRL)
    f.wire([(430, 390), (470, 390)], CTRL, 2.2)
    f.text(100, 437, "-RESET", size=11, color=CTRL, weight="bold")
    f.text(437, 168, "clear", size=10, color=CTRL)
    f.wire([(700, 340), (840, 340)], CTRL, 2.5)
    f.text(735, 333, "-CFRESET", size=10.5, color=CTRL)
    # the ACT LED
    f.wire([(650, 410), (650, 432)], CTRL, 2.2)
    f.rect(605, 432, 92, 30, stroke=AREA["cf"][0], fill="#fef9c3", rx=5)
    f.text(651, 452, "ACT LED", size=11, anchor="middle", weight="bold")
    # IC34, the data buffer
    f.chip(470, 490, 230, 95, "buf", "IC34 74LS245", "data buffer", "on only during a P9 access", size=12)
    f.wire([(540, 410), (540, 490)], CTRL, 2.2)
    f.text(548, 446, "-CFOE:", size=10.5, color=CTRL)
    f.text(548, 460, "enable", size=10.5, color=CTRL)
    f.wire([(94, 545), (470, 545)], DATA, 3, arrow="both")
    f.text(110, 537, "DATA0-7", size=12, color=DATA, weight="bold")
    f.wire([(700, 545), (840, 545)], DATA, 3, arrow="both")
    f.text(740, 537, "CF D0-7", size=11, color=DATA, weight="bold")
    f.wire([(700, 150), (840, 150)], ADDR, 3)
    f.text(740, 142, "DA0-2", size=11, color=ADDR, weight="bold")
    # J2, the IDE header
    f.area(840, 110, 200, 475, "cf", rx=8, sw=2)
    f.text(940, 134, "J2: 40-pin IDE", size=13, anchor="middle", weight="bold")
    f.text(940, 152, "header", size=13, anchor="middle", weight="bold")
    f.lines(852, 375, ["-CS0 to ground, -CS1 to", "+5 V: the card takes", "every strobe it gets.",
                       "CSEL to ground: master.", "RN9: 10k pull-ups, D0-7.", "R10-R13: 10k pull-ups on",
                       "IORDY, -PDIAG, -DASP,", "-DMACK. JP2: +5 V to", "pin 20 (left open)."], size=11, gap=16)
    f.wire([(1040, 330), (1080, 330)], INK, 3, arrow="both")
    f.text(1060, 320, "ribbon", size=11, anchor="middle")
    f.area(1080, 230, 140, 200, "off", rx=8)
    f.lines(1150, 270, ["CF-to-IDE", "adapter", "(HX-2118P)", "holding the", "CompactFlash", "card"], size=12.5, anchor="middle", gap=20)
    f.text(1150, 455, "+5 V from J3", size=11.5, anchor="middle", color=MUTED)
    f.text(24, 650, "IC30's outputs Y2-Y7 (ports 10-15) go nowhere; the fourth gate of IC31 and of IC33 is unused, its inputs "
           "tied to ground.", size=12, color=MUTED)
    f.save(P("block-diagram.svg"))


def ports():
    f = Figure(1240, 520, "The two ports of the CompactFlash interface")
    f.title_block("Two ports: choose a register on P8, read or write it on P9",
                  "In True IDE mode a CompactFlash card is an IDE disk with eight registers, the ATA task file.")
    x0, y0 = 40, 110
    f.text(x0, y0 - 12, "The byte written to P8 (IC32)", size=14, weight="bold")
    bits = [("7-4", "ignored", "off"), ("3", "SRST", "latch"), ("2", "DA2", "latch"), ("1", "DA1", "latch"), ("0", "DA0", "latch")]
    xs = x0
    for b, n, k in bits:
        w = 150 if b == "7-4" else 100
        f.area(xs, y0, w - 6, 60, k, rx=5)
        f.text(xs + (w - 6) / 2, y0 + 24, "bit " + b, size=12, anchor="middle", color=MUTED)
        f.text(xs + (w - 6) / 2, y0 + 46, n, size=12.5, anchor="middle", weight="bold", mono=True)
        xs += w
    f.lines(x0, 220, ["DA0-2: the register number, 0-7.",
                      "SRST = 1 holds the card in reset (IC33 makes -CFRESET",
                      "from the latch's inverted output). The ROM never sets it.",
                      "The bus's -RESET clears the latch: register 0, reset off."], size=12.5, gap=20)
    f.text(x0, 340, "Example", size=14, weight="bold")
    for i, (ins, what) in enumerate([("OUTI P8,7", "choose register 7, status"), ("INP P9", "the status byte into the accumulator"),
                                     ("OUTI P8,0", "choose register 0, data"), ("INP P9", "one byte of the sector; again for the next")]):
        f.text(x0, 366 + i * 21, ins, size=12.5, mono=True)
        f.text(x0 + 100, 366 + i * 21, what, size=12.5)
    regs = [("0", "data: 512 bytes of a sector, one byte per access"), ("1", "error (read) / features (write)"),
            ("2", "sector count"), ("3", "LBA bits 0-7"), ("4", "LBA bits 8-15"), ("5", "LBA bits 16-23"),
            ("6", "drive and head: $E0 = LBA mode, master"), ("7", "status (read) / command (write)")]
    tx = 640
    f.text(tx, 98, "The register number, and what P9 then reaches", size=14, weight="bold")
    for i, (r, t) in enumerate(regs):
        y = 112 + i * 40
        f.area(tx, y, 570, 34, "off", rx=5)
        f.text(tx + 20, y + 23, r, size=14, mono=True, weight="bold")
        f.text(tx + 60, y + 23, t, size=13)
    f.text(tx, 460, "Status bits: 7 BSY (busy), 6 DRDY (ready), 3 DRQ (data request), 0 ERR (error).", size=12.5)
    f.save(P("ports.svg"))


def sector_read():
    f = Figure(1240, 430, "Reading one sector from the CompactFlash card: the ROM's cfread")
    f.title_block("Following the ROM's cfread: one 512-byte sector in five stages",
                  "\"P8 <- 7\" means: write 7 to port P8. Under each stage, the register number the latch holds.")
    boxes = [
        ("1", "Wait", ["P8 <- 7 (status);", "INP P9 until BSY", "is 0. Limited to", "65,536 tries."], "7"),
        ("2", "The address", ["P8 <- 3, 4, 5 and", "P9 <- the LBA bytes;", "P8 <- 6, P9 <- $E0;", "P8 <- 2, P9 <- 1."], "3, 4, 5, 6, 2"),
        ("3", "The command", ["P8 <- 7, P9 <- $20:", "READ SECTORS. The", "card reads the", "sector into its store."], "7"),
        ("4", "Wait for data", ["INP P9 (status)", "until DRQ (bit 3)", "is 1: 512 bytes", "are waiting. Limited", "in the same way."], "7"),
        ("5", "The data", ["P8 <- 0 once; then", "INP P9, store, count:", "512 times."], "0"),
    ]
    pw, gap, x0, top = 228, 14, 24, 90
    for i, (n, t, rows, latch) in enumerate(boxes):
        x = x0 + i * (pw + gap)
        s, fill = AREA["off"]
        f.rect(x, top, pw, 190, stroke=s, fill=fill, rx=10, sw=2)
        f.badge(x + 22, top + 26, n, INK)
        f.text(x + 42, top + 31, t, size=15, weight="bold")
        f.lines(x + 16, top + 70, rows, size=13, gap=21, mono=False)
        f.area(x, top + 204, pw, 40, "latch", rx=6)
        f.text(x + pw / 2, top + 230, "latch: " + latch, size=13, anchor="middle", weight="bold", mono=True)
        if i < 4:
            f.wire([(x + pw, top + 110), (x + pw + gap, top + 110)], INK, 2)
    f.lines(24, 380, ["With no card fitted every register reads $FF, so BSY never clears: the wait gives up and cfread reports an error.",
                      "Writing (cfwrite) is the same with WRITE SECTORS ($30) and 512 x (fetch a byte, OUTA P9)."], size=13, gap=20)
    f.save(P("sector-read.svg"))


def read_timing():
    f = Figure(1270, 660, "The timing of a read from the CompactFlash card: INP P9 in the machine's microcode")
    f.title_block("A read of P9: INP P9, steps 2 to 8 of its 9 (0-8)",
                  "From the microcode loaded in the machine. One step = 2 µs at 1 MHz. The latch already holds the register number. "
                  "Gate delays (about 10 ns) are drawn far larger than they are.")
    t = Timing(f, 24, 120, 125, row_h=56, name_w=210)
    t.steps(8, ["step 2", "step 3", "step 4", "step 5", "step 6", "step 7", "step 8", "next"], 104, 540)
    y, hi, lo = t.signal("IO-ADDR0-3", [(0, 1, "bus"), (1, 7, "bus"), (7, 8, "bus")], CTRL)
    f.text(t.X(0.5), (hi + lo) / 2 + 5, "0", size=12, anchor="middle")
    f.text(t.X(4), (hi + lo) / 2 + 5, "9: P9", size=12, anchor="middle", weight="bold")
    f.text(t.X(7.5), (hi + lo) / 2 + 5, "0", size=12, anchor="middle")
    t.signal("-P9SEL", [(0, 1.08, 1), (1.08, 7.04, 0), (7.04, 8, 1)], CTRL, note=("IC30's output for P9", 1.15))
    t.signal("-IO-RD", [(0, 3, 1), (3, 7, 0), (7, 8, 1)], CTRL)
    t.signal("-IOR (to the card)", [(0, 3.05, 1), (3.05, 7.05, 0), (7.05, 8, 1)], CTRL, note=("IC31: OR of the two", 3.15))
    t.signal("-CFOE (buffer on)", [(0, 3.1, 1), (3.1, 7.1, 0), (7.1, 8, 1)], CTRL, note=("IC34's enable, from IC33", 3.15))
    y, hi, lo = t.signal("DATA0-7", [(0, 3, "z"), (3, 3.3, "x"), (3.3, 7.1, "bus"), (7.1, 8, "z")], DATA)
    f.text(t.X(5.2), (hi + lo) / 2 + 5, "the card's byte", size=12, anchor="middle", weight="bold")
    t.signal("-AC-LD", [(0, 4, 1), (4, 5, 0), (5, 8, 1)], CTRL, note=("on the ALU card", 5.1))
    y, hi, lo = t.signal("accumulator", [(0, 4.02, "bus"), (4.02, 8, "bus")], INK)
    f.text(t.X(2), (hi + lo) / 2 + 5, "old value", size=12, anchor="middle")
    f.text(t.X(6), (hi + lo) / 2 + 5, "the byte from the card", size=12, anchor="middle", weight="bold")
    f.lines(t.X(0) - 210, 572, ["The accumulator takes the byte as -AC-LD falls, at the start of step 6, a whole step after the byte appeared.",
                                "At the end of step 8 the port number and -IO-RD end together; -IOR rises once, and that edge moves the card on",
                                "to the next byte of the sector."],
            size=13, weight="bold", gap=19)
    t.key(24, 645)
    f.save(P("read-timing.svg"))


def mounting():
    f = Figure(1240, 470, "How the CompactFlash adapter is mounted on the memory card v2.0")
    f.title_block("The adapter on its standoffs, parallel to the memory card",
                  "Seen from the side, the memory card standing in the backplane. Not to scale.")
    # the memory card, edge on, standing: drawn as a tall thin bar
    f.rect(140, 90, 22, 330, stroke=INK, fill="#d1fae5", rx=3)
    f.text(130, 250, "memory card v2.0", size=12, anchor="end")
    f.rect(120, 410, 60, 30, stroke=INK, fill="#e5e7eb", rx=3)
    f.text(130, 458, "bus connector", size=11.5, color=MUTED)
    # the chips under the adapter
    f.rect(162, 150, 26, 70, stroke=INK, fill="#e5e7eb", rx=2)
    f.text(130, 190, "IC31-IC34", size=11.5, anchor="end")
    # standoffs
    for y in (118, 236):
        f.rect(162, y, 70, 12, stroke=INK, fill="#cbd5e1", rx=2)
    # the adapter
    f.area(232, 100, 18, 160, "cf", rx=3)
    f.rect(250, 100, 26, 50, stroke=INK, fill="#fde68a", rx=2)
    f.text(286, 116, "the CompactFlash card in the adapter's slot,", size=11.5)
    f.text(286, 130, "at the memory card's top edge", size=11.5)
    f.text(262, 200, "CF-to-IDE adapter", size=12, weight="bold")
    # dimensions
    f.wire([(162, 84), (232, 84)], MUTED, 1.2, arrow="both")
    f.text(197, 78, "15 mm", size=11, anchor="middle", color=MUTED)
    # ribbon and J2, J3
    f.rect(162, 280, 14, 36, stroke=INK, fill="#fed7aa", rx=2)
    f.text(130, 302, "J2 (IDE)", size=11.5, anchor="end")
    f.path("M176,298 C260,298 260,262 245,260", INK, 2.5)
    f.text(300, 300, "40-wire ribbon, pin 1 to pin 1", size=11.5)
    f.rect(162, 336, 14, 22, stroke=INK, fill="#fed7aa", rx=2)
    f.text(130, 352, "J3 (+5 V)", size=11.5, anchor="end")
    f.path("M176,347 C300,347 300,262 250,250", INK, 1.6, dash="5,4")
    f.text(300, 340, "power cable to the adapter's pads", size=11.5)
    # the next slot
    f.rect(520, 90, 22, 330, stroke=MUTED, fill="none", rx=3, dash="6,5")
    f.text(552, 250, "the next backplane slot on this side stays empty:", size=12, color=MUTED)
    f.text(552, 268, "adapter, plug and ribbon reach 35-44 mm out", size=12, color=MUTED)
    f.lines(620, 360, ["The adapter's jumper is set to master; on slave every register reads $FF.",
                       "JP2 is left open: this adapter takes +5 V from J3, not from IDE pin 20."], size=13, gap=21)
    f.save(P("mounting.svg"))


def render():
    """The memory card v2.0 render with only the CompactFlash interface's parts tinted, in the block diagram's colours."""
    pcb = os.path.join(REPO, "hardware", "cards", "memory", "kicad", "v2.0", "memory-v2.0.kicad_pcb")
    groups = {"decode": ["IC30"], "strobe": ["IC31"], "latch": ["IC32"], "glue": ["IC33"], "buf": ["IC34"],
              "cf": ["J2", "RN9", "J3", "JP2", "R10", "R11", "R12", "R13", "R14", "LED1"]}
    legend = [("decode", "IC30 port decoder"), ("strobe", "IC31 strobe gates"), ("latch", "IC32 register latch"),
              ("glue", "IC33 AND gates"), ("buf", "IC34 data buffer"), ("cf", "J2, J3, JP2, RN9, R10-R14, ACT LED")]
    tinted_render(os.path.join(OUT, "memory-v2.0-render-top.png"), pcb, groups, legend, P("v2.0-render-tinted.png"),
                  tags={"LED1": "ACT"}, cols=2, turn=90)


if __name__ == "__main__":
    in_the_machine(P("in-the-machine.svg"), "memory", title="Where the CompactFlash interface sits: on the memory card")
    block_diagram()
    ports()
    sector_read()
    read_timing()
    mounting()
    render()
