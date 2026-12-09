# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""The figures of docs/cards/memory-how-it-works.md: the memory card v2.0 drawn for a hobbyist or a builder who has
never seen the YACC1.

    python3 tools/figures/memory_figures.py          writes docs/cards/images/memory-*.svg and the tinted render

Every fact drawn here is from docs/cards/memory.md, docs/cards/memory-v2.md, docs/system/ARCHITECTURE.md,
docs/system/BUS.md, docs/isa/LDTI.json (the read cycle) and the v2.0 board
(hardware/cards/memory/kicad/v2.0/memory-v2.0.kicad_pcb: the nets and the part positions are read from it).
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardfig import Figure, name_areas, Timing, AREA, RENDER as RENDER_LINE, ADDR, DATA, CTRL, INK, MUTED, RULE, PAPER  # noqa: E402

from yacc1_figs import in_the_machine as yacc1_in_the_machine  # noqa: E402

# the memory card's areas and their colours (the key of the page's first table)
name_areas(ram="teal", rom="yellow", map="violet", boot="orange", tmp="pink", cf="brown", glue="grey")

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs", "cards", "images")
PCB = os.path.join(REPO, "hardware", "cards", "memory", "kicad", "v2.0", "memory-v2.0.kicad_pcb")
RENDER = os.path.join(OUT, "memory-v2.0-render-top.png")

# the upper half as jumpered in the machine (docs/system/MACHINE.md, checked with the bus tester 2026-11-09)
BLOCKS = {0x8: "ram", 0x9: "ram", 0xA: "ram", 0xB: "ram", 0xC: "ram", 0xD: None, 0xE: "rom", 0xF: "rom"}
LIGHTBLUE = "#dbeafe"


def block(f, x, y, w, h, kind):
    """One block of a memory map: an area colour, or a dashed white box for another card."""
    if kind: f.area(x, y, w, h, kind, rx=0)
    else: f.rect(x, y, w, h, stroke=MUTED, fill="#ffffff", rx=0, dash="5 4")


# ---------------------------------------------------------------------------------------------------------------
def in_the_machine():
    """The YACC1's cards on the bus, the memory card marked (the drawing shared by every card's page)."""
    yacc1_in_the_machine(os.path.join(OUT, "memory-in-the-machine.svg"), "memory")


# ---------------------------------------------------------------------------------------------------------------
def memory_map():
    f = Figure(880, 740, "The 64K memory map of the YACC1, with the memory card's jumpers as set in the machine")
    f.title_block("The 64K address space, with the jumpers as set in the machine",
                  "Each 4K block of the upper half is given to the RAM, given to the ROM, or left for another card")
    x, w, top, bot = 170, 200, 96, 680
    k = (bot - top) / 16.0

    def Y(addr): return bot - addr / 0x1000 * k

    f.area(x, Y(0x8000), w, Y(0) - Y(0x8000), "ram", rx=0)
    f.text(x + w / 2, Y(0x4000) - 8, "LOW RAM", size=17, anchor="middle", weight="bold", color=AREA["ram"][0])
    f.text(x + w / 2, Y(0x4000) + 14, "IC1  62256  (32K)", size=14, anchor="middle")
    f.text(x + w / 2, Y(0x4000) + 34, "always selected when bit 15 = 0", size=12, anchor="middle", color=MUTED, italic=True)
    names = {0xF: ("ROM: the monitor", "IC13 bytes $1000-$1FFF"), 0xE: ("ROM: BASIC", "IC13 bytes $0000-$0FFF"),
             0xD: ("not on this card", "the video card answers here")}
    for b in range(8, 16):
        kind = BLOCKS[b]
        y0 = Y((b + 1) * 0x1000)
        block(f, x, y0, w, k, kind)
        label, sub = names.get(b, ("HIGH RAM", "IC2 bytes $%04X-$%04X" % ((b - 8) * 0x1000, (b - 8) * 0x1000 + 0xFFF)))
        f.text(x + w / 2, y0 + k / 2 - 1, label, size=13, anchor="middle", weight="bold",
               color=AREA[kind][0] if kind else MUTED)
        f.text(x + w / 2, y0 + k / 2 + 14, sub, size=11, anchor="middle", color=INK if kind else MUTED)
    f.rect(x, top, w, bot - top, stroke=INK, sw=2, rx=0)
    f.path("M%g,%g L%g,%g" % (x - 10, Y(0x8000), x + w + 10, Y(0x8000)), INK, 2.5)
    for a in [0x0000] + [b * 0x1000 for b in range(8, 16)]:
        f.text(x - 14, Y(a) + 5, "$%04X" % a, size=13, anchor="end", mono=True)
    f.text(x - 14, top + 5, "$FFFF", size=13, anchor="end", mono=True)
    f.text(x - 14, Y(0x4000) + 5, "addresses", size=11, anchor="end", color=MUTED)
    f.text(x - 14, Y(0x4000) + 19, "mark the start", size=11, anchor="end", color=MUTED)
    f.text(x - 14, Y(0x4000) + 33, "of each block", size=11, anchor="end", color=MUTED)
    jx = x + w + 40
    f.text(jx, top - 14, "U$1 jumper", size=13, weight="bold", color=AREA["map"][0])
    for b in range(8, 16):
        kind = BLOCKS[b]
        yc = Y(b * 0x1000) - k / 2
        f.text(jx, yc + 5, {"ram": "to RAM", "rom": "to ROM", None: "not fitted"}[kind], size=13,
               color=AREA[kind][0] if kind else MUTED, weight="bold")
    f.text(jx, Y(0x4000) - 4, "no jumper", size=13, color=MUTED, weight="bold")
    f.text(jx, Y(0x4000) + 12, "position exists", size=12, color=MUTED)
    nx = jx + 120
    f.text(nx, top - 14, "In the machine", size=13, weight="bold")
    f.lines(nx, Y(0x10000) + 16, ["the monitor: the start-up program", "and the routines programs call"], size=12)
    f.lines(nx, Y(0xF000) + 22, ["ROM BASIC"], size=12)
    f.lines(nx, Y(0xE000) + 16, ["the video card's screen RAM", "and its 6845 display chip"], size=12, color=MUTED)
    # a bracket over the five RAM blocks
    by0, by1 = Y(0xD000) + 4, Y(0x8000) - 4
    f.path("M%g,%g L%g,%g L%g,%g L%g,%g" % (nx - 10, by0, nx - 4, by0, nx - 4, by1, nx - 10, by1), INK, 1.5)
    f.lines(nx + 4, (by0 + by1) / 2 - 18, ["20K for programs and data", "(IC2 is 32K; its last 12K",
                                           "are never selected)"], size=12)
    # low RAM, placed at the addresses it describes
    for a, t in [(0x0C00, "$0C00-$0FFF  the monitor's stack and variables"), (0x1000, "$1000  Y1/OS, the disk operating system"),
                 (0x5000, "$5000  programs (up to $CFFF)")]:
        yy = Y(a)
        f.path("M%g,%g L%g,%g" % (x + w, yy, nx - 10, yy), MUTED, 1, dash="3 3")
        f.text(nx, yy + {0x0C00: 14, 0x1000: -6}.get(a, 4), t, size=12)
    f.text(nx, Y(0x6000), "(the Memory map page has the details)", size=12, color=MUTED)
    f.legend(24, 724, [("ram", "RAM"), ("rom", "ROM (28C64)"), ("off", "answered by another card")], size=13)
    f.save(os.path.join(OUT, "memory-map.svg"))


# ---------------------------------------------------------------------------------------------------------------
def boot_remap():
    f = Figure(920, 640, "What the CPU sees just after reset, and after the first access at $8000 or above")
    f.title_block("Two maps: just after reset, and after the first access at $8000 or above",
                  "IC12 (74LS74) holds FORCE-ROM. While it is set, IC11 (74LS157) forces address bits 12-15 to 1111.")
    top, bot = 120, 584
    k = (bot - top) / 16.0

    def Y(a): return bot - a / 0x1000 * k

    x1, w = 120, 210
    f.text(x1 + w / 2, top - 22, "Just after reset", size=16, weight="bold", anchor="middle", color=AREA["boot"][0])
    f.text(x1 + w / 2, top - 6, "FORCE-ROM = 1", size=13, anchor="middle", mono=True, color=AREA["boot"][0])
    f.area(x1, top, w, bot - top, "rom", rx=0)
    for b in range(1, 16):
        f.path("M%g,%g L%g,%g" % (x1, Y(b * 0x1000), x1 + w, Y(b * 0x1000)), AREA["rom"][0], 0.8, dash="3 4")
    f.lines(x1 + w / 2, Y(0x8000) - 20, ["every address", "reads the ROM's", "$F000-$FFFF"], size=16, anchor="middle",
            weight="bold", color=AREA["rom"][0], gap=22)
    for b in range(16):
        f.text(x1 - 10, Y(b * 0x1000) + 5, "$%X000" % b, size=12, anchor="end", mono=True)
    f.rect(x1, top, w, bot - top, stroke=AREA["boot"][0], sw=2.5, rx=0)
    f.text(x1 + w + 12, Y(0) - 14, "fetch $0000", size=12, mono=True)
    f.text(x1 + w + 12, Y(0) + 1, "gets ROM $F000", size=12, mono=True, color=AREA["rom"][0])

    x2 = 620
    f.text(x2 + w / 2, top - 22, "The normal map", size=16, weight="bold", anchor="middle")
    f.text(x2 + w / 2, top - 6, "FORCE-ROM = 0", size=13, anchor="middle", mono=True)
    f.area(x2, Y(0x8000), w, Y(0) - Y(0x8000), "ram", rx=0)
    f.text(x2 + w / 2, Y(0x4000) + 5, "LOW RAM  IC1", size=14, anchor="middle", weight="bold", color=AREA["ram"][0])
    for b in range(8, 16):
        kind = BLOCKS[b]
        y0 = Y((b + 1) * 0x1000)
        block(f, x2, y0, w, k, kind)
        lab = {"ram": "HIGH RAM  IC2", "rom": "ROM  IC13", None: "the video card"}[kind]
        f.text(x2 + w / 2, y0 + k / 2 + 5, lab, size=12, anchor="middle", color=AREA[kind][0] if kind else MUTED,
               weight="bold")
    for b in range(16):
        f.text(x2 + w + 10, Y(b * 0x1000) + 5, "$%X000" % b, size=12, mono=True)
    f.rect(x2, top, w, bot - top, stroke=INK, sw=2, rx=0)

    ax = (x1 + w + x2) / 2
    ya = Y(0xF000) - k / 2
    f.wire([(x1 + w + 40, ya), (x2 - 14, ya)], AREA["boot"][0], 3)
    f.lines(ax, ya - 62, ["the branch fetched at $0000", "jumps to $F003, the first", "address with bit 15 = 1"],
            size=12, anchor="middle")
    f.lines(ax, ya + 24, ["that bus cycle clocks IC12:", "FORCE-ROM = 0", "until the next reset"],
            size=12, anchor="middle", color=AREA["boot"][0])
    f.lines(ax, Y(0x6000), ["Why: after reset the CPU", "starts at $0000, but the", "monitor is at $F000. During",
                            "the first instruction", "every address reads the ROM."], size=13, anchor="middle",
            color=MUTED, italic=True)
    f.legend(24, 622, [("rom", "ROM"), ("ram", "RAM"), ("off", "answered by another card")], size=13)
    f.text(560, 622, "addresses mark the start of each block", size=12, color=MUTED)
    f.save(os.path.join(OUT, "memory-boot-remap.svg"))


# ---------------------------------------------------------------------------------------------------------------
def stub(f, x, y, label, color, side="left", length=34, arrow="end", size=12):
    """A short wire into a box with the signal's name on it (instead of a long wire across the drawing)."""
    if side == "left":
        f.wire([(x - length, y), (x, y)], color, 2, arrow)
        f.text(x - length - 4, y + 4, label, size=size, anchor="end", color=color)
    else:
        f.wire([(x, y), (x + length, y)], color, 2, arrow)
        f.text(x + length + 4, y + 4, label, size=size, color=color)


def block_diagram():
    f = Figure(1220, 900, "Block diagram of the memory card v2.0: address path, data path and control signals")
    f.title_block("The memory card v2.0: block diagram",
                  "Signals flow left to right from the bus connector. Chip types as printed on the board.")
    f.rect(24, 100, 52, 740, stroke=MUTED, fill="#f3f4f6", rx=4)
    f.text(56, 470, "X1: the bus connector, 96 pins", size=14, anchor="middle", weight="bold", rotate=-90)

    # ---- address path ----
    f.chip(150, 112, 110, 70, "glue", "IC8, IC9", "74LS244 x2", "address buffers")
    f.wire([(76, 140), (150, 140)], ADDR, 4)
    f.text(82, 132, "ADDR0-15", size=12, color=ADDR, weight="bold")
    # bits 0-11: straight to the chips
    f.wire([(260, 124), (276, 124), (276, 104), (975, 104)], ADDR, 4, arrow=None)
    f.text(300, 98, "BADDR0-11: straight from the buffers to the chips", size=12, color=ADDR, weight="bold")
    # bits 12-15 through the boot mux
    f.chip(300, 136, 130, 70, "boot", "IC11", "74LS157", "the boot mux")
    f.wire([(260, 165), (300, 165)], ADDR, 3)
    f.text(264, 158, "12-15", size=11, color=ADDR)
    # mapped 12-14: to IC7 and up to the chips
    f.wire([(430, 152), (490, 152)], ADDR, 3)
    f.wire([(450, 152), (450, 84), (975, 84)], ADDR, 3, arrow=None)
    f.dot(450, 152, ADDR)
    f.text(470, 78, "BADDR12-14 (mapped, from the boot mux)", size=12, color=ADDR, weight="bold")
    f.text(456, 146, "12-14", size=11, color=ADDR)
    # mapped 15: to IC7's G1 and to the low-RAM select
    f.wire([(430, 192), (490, 192)], ADDR, 2.5)
    f.wire([(466, 192), (466, 328), (490, 328)], ADDR, 2.5)
    f.dot(466, 192, ADDR)
    f.text(459, 298, "BADDR15 (mapped)", size=11, color=ADDR, weight="bold", anchor="middle", rotate=-90)
    # the chips' address bus
    f.wire([(975, 84), (975, 345)], ADDR, 4, arrow=None)
    f.dot(975, 104, ADDR, 5)
    for y in (140, 240, 340):
        f.wire([(975, y), (1010, y)], ADDR, 3)
    f.text(983, 76, "chip pins A0-A14", size=11, color=ADDR)
    # FORCE-ROM flip-flop and its clock
    f.chip(300, 252, 130, 66, "boot", "IC12", "74LS74", "FORCE-ROM flip-flop")
    f.wire([(365, 252), (365, 206)], CTRL, 2.5)
    f.text(372, 228, "FORCE-ROM", size=11, color=CTRL, weight="bold")
    f.text(372, 241, "1: bits 12-15 = 1111", size=10, color=CTRL)
    f.wire([(76, 285), (300, 285)], CTRL, 2)
    f.text(124, 278, "-RESET: sets FORCE-ROM", size=12, color=CTRL)
    f.chip(300, 362, 130, 112, "boot", "IC3, IC10", "74LS32, 74ALS00", None, size=13)
    f.text(365, 448, "ADDR15 = 1 and", size=11, anchor="middle", color=MUTED)
    f.text(365, 462, "-VMA, -BUS-EN low", size=11, anchor="middle", color=MUTED)
    f.wire([(365, 362), (365, 318)], CTRL, 2.5)
    f.text(358, 346, "clock: clears FORCE-ROM", size=11, color=CTRL, anchor="end")
    f.wire([(104, 140), (104, 376), (300, 376)], ADDR, 2)
    f.dot(104, 140, ADDR)
    f.text(112, 369, "ADDR15 (raw: before the mux)", size=12, color=ADDR)
    f.wire([(104, 376), (104, 398)], ADDR, 2, arrow=None)
    f.rect(97, 398, 14, 30, stroke=INK, fill=PAPER, rx=1)
    f.path("M104,428 L104,438 M94,438 L114,438 M98,443 L110,443 M102,448 L106,448", INK, 1.6)
    f.text(118, 414, "R15 470 Ω", size=12, weight="bold")
    f.text(118, 428, "holds ADDR15 low when", size=11, color=MUTED)
    f.text(118, 441, "nothing drives it", size=11, color=MUTED)
    stub(f, 300, 400, "-VMA, -BUS-EN", CTRL, length=60)

    # ---- block decode ----
    f.chip(490, 120, 120, 112, "map", "IC7", "74LS138", "3-to-8 decoder")
    f.text(494, 146, "A-C", size=10, color=ADDR)
    f.text(494, 188, "G1", size=10, color=ADDR)
    f.text(496, 250, "enables: G1 = BADDR15,", size=11, color=MUTED)
    f.text(496, 263, "G2A = -VMA, G2B = JP1", size=11, color=MUTED)
    f.wire([(610, 176), (650, 176)], CTRL, 4)
    f.text(612, 168, "Y0-Y7", size=11, color=CTRL, weight="bold")
    f.area(650, 112, 130, 136, "map")
    f.text(715, 130, "U$1: 3 x 8 jumpers", size=12, anchor="middle", weight="bold")
    for i in range(8):
        y = 146 + i * 12
        for c in (670, 715, 760):
            f.dot(c, y, INK, 2.6)
        kind = BLOCKS[0xF - i]
        if kind == "rom": f.rect(666, y - 5, 53, 10, stroke=AREA["rom"][0], fill=AREA["rom"][1], rx=4, sw=1.5)
        if kind == "ram": f.rect(711, y - 5, 53, 10, stroke=AREA["ram"][0], fill=AREA["ram"][1], rx=4, sw=1.5)
    f.text(670, 243, "ROM", size=10, anchor="middle", color=AREA["rom"][0], weight="bold")
    f.text(760, 243, "RAM", size=10, anchor="middle", color=AREA["ram"][0], weight="bold")
    f.text(654, 266, "RN7, RN8 pull every ROM and", size=11, color=MUTED)
    f.text(654, 279, "RAM pin up: no jumper, no select", size=11, color=MUTED)
    f.chip(812, 112, 112, 58, "rom", "IC18 74ALS30", "+ IC6 inverter", None, size=12)
    f.chip(812, 196, 112, 58, "ram", "IC4 74ALS30", "+ IC6 inverter", None, size=12)
    f.wire([(780, 141), (812, 141)], CTRL, 4)
    f.wire([(780, 225), (812, 225)], CTRL, 4)
    # the chips
    f.chip(1010, 112, 140, 76, "rom", "IC13", "28C64 EEPROM 8K", "the ROM")
    f.chip(1010, 212, 140, 76, "ram", "IC2", "62256 RAM 32K", "high RAM")
    f.chip(1010, 312, 140, 76, "ram", "IC1", "62256 RAM 32K", "low RAM")
    f.wire([(924, 141), (940, 141), (940, 164), (1010, 164)], CTRL, 2.5)
    f.text(944, 159, "-ROM-CS", size=10, color=CTRL, weight="bold")
    f.wire([(924, 225), (940, 225), (940, 264), (1010, 264)], CTRL, 2.5)
    f.text(944, 259, "-HI-RAM", size=10, color=CTRL, weight="bold")
    # low RAM select
    f.chip(490, 304, 130, 66, "glue", "IC14, IC10", "74LS04, 74ALS00", "low-RAM select", size=13)
    stub(f, 490, 352, "-VMA", CTRL, length=20, size=11)
    f.wire([(620, 337), (940, 337), (940, 364), (1010, 364)], CTRL, 2.5)
    f.text(630, 330, "-LO-RAM", size=11, color=CTRL, weight="bold")
    f.text(626, 356, "low when BADDR15 = 0 and -VMA low", size=11, color=MUTED)

    # ---- data path ----
    f.chip(490, 470, 130, 70, "glue", "IC5", "74LS245", "data transceiver")
    f.wire([(76, 505), (490, 505)], DATA, 4, arrow="both")
    f.text(82, 497, "DATA0-7", size=12, color=DATA, weight="bold")
    f.wire([(620, 505), (1180, 505), (1180, 150)], DATA, 4, arrow=None)
    f.text(660, 497, "BDATA0-7: the three chips' data pins", size=12, color=DATA, weight="bold")
    for y in (150, 250, 350):
        f.wire([(1180, y), (1150, y)], DATA, 3, arrow="both")
    f.text(630, 528, "direction = -MEM-RD", size=11, color=MUTED)
    f.text(630, 541, "(low: the chips drive the bus)", size=11, color=MUTED)
    f.chip(720, 580, 130, 62, "glue", "IC15", "74ALS11", "AND of the 3 selects")
    f.wire([(720, 611), (555, 611), (555, 540)], CTRL, 2.5)
    f.text(566, 630, "enable: on only while one of", size=11, color=CTRL)
    f.text(566, 643, "this card's chips is selected", size=11, color=CTRL)
    stub(f, 850, 611, "-LO-RAM, -HI-RAM, -ROM-CS", CTRL, side="right", length=26, arrow=None, size=11)

    # ---- strobes ----
    f.chip(300, 580, 130, 70, "glue", "IC6", "74LS04", "two inverters each")
    f.wire([(76, 600), (300, 600)], CTRL, 2)
    f.text(82, 593, "-MEM-RD", size=12, color=CTRL, weight="bold")
    f.wire([(76, 632), (300, 632)], CTRL, 2)
    f.text(82, 625, "-MEM-WR", size=12, color=CTRL, weight="bold")
    f.text(300, 668, "-OE of IC1, IC2, IC13", size=11, color=CTRL)
    f.text(300, 682, "-WE of IC1, IC2; of IC13 through JP3", size=11, color=CTRL)
    f.area(880, 668, 180, 50, "rom")
    f.text(970, 688, "JP3 on 2-3: PROTECT", size=12, anchor="middle", weight="bold")
    f.text(970, 706, "IC13's -WE held high", size=11, anchor="middle")
    f.wire([(500, 678), (880, 692)], CTRL, 2, dash="4 3")

    # ---- TMP registers ----
    f.wire([(76, 742), (620, 742)], CTRL, 2, arrow=None)
    f.text(82, 735, "-TMP-REG-LD0/1, -RD0/1", size=12, color=CTRL, weight="bold")
    f.wire([(390, 742), (390, 760)], CTRL, 2)
    f.wire([(600, 742), (600, 760)], CTRL, 2)
    f.chip(300, 760, 180, 60, "tmp", "TMP0 = IC26 + IC27", "74LS374 x2", "16 bits", size=13)
    f.chip(510, 760, 180, 60, "tmp", "TMP1 = IC28 + IC29", "74LS374 x2", "16 bits", size=13)
    f.wire([(76, 840), (620, 840)], DATA, 4, arrow=None)
    f.text(82, 833, "DATA0-15", size=12, color=DATA, weight="bold")
    for xx in (390, 600):
        f.wire([(xx, 840), (xx, 820)], DATA, 3, arrow=None)
        f.dot(xx, 840, DATA, 5)
    f.text(710, 784, "the microcode's scratch registers:", size=11, color=MUTED)
    f.text(710, 797, "not part of the memory", size=11, color=MUTED)

    # ---- CompactFlash ----
    f.area(890, 748, 300, 90, "cf", dash="6 4")
    f.text(1040, 772, "CompactFlash section  IC30-IC34", size=13, anchor="middle", weight="bold")
    f.text(1040, 790, "I/O ports P8 and P9, its own 74LS245 to DATA0-7", size=11, anchor="middle")
    f.text(1040, 806, "J2 and a ribbon to the CF-to-IDE adapter", size=11, anchor="middle")
    f.text(1040, 822, "(the CompactFlash page)", size=11, anchor="middle", color=MUTED)

    f.legend(24, 884, [("wire", ADDR, "address"), ("wire", DATA, "data"), ("wire", CTRL, "control and selects"),
                       ("boot", "boot remap"), ("map", "block map"), ("ram", "RAM"), ("rom", "ROM"),
                       ("tmp", "TMP"), ("glue", "buffers, glue"), ("cf", "CompactFlash")], size=12)
    f.save(os.path.join(OUT, "memory-block-diagram.svg"))


# ---------------------------------------------------------------------------------------------------------------
def boot_sequence():
    f = Figure(1180, 470, "The start-up sequence of the memory card, step by step")
    f.title_block("Start-up: how the monitor gets control", "Five steps from the reset button to the normal memory map")
    steps = [
        ("Reset", "1", "$0000", "-", "-",
         ["-RESET sets IC12:", "FORCE-ROM = 1.", "The CPU will start", "at address $0000."]),
        ("First fetch", "1", "$0000", "$F000", "ROM byte $1000",
         ["IC11 forces bits 12-15", "to 1111, so the ROM's", "$F000 answers with", "the opcode of BR",
          "(branch)."]),
        ("The address", "1", "$0001-2", "$F001-2", "ROM $1001-2",
         ["The next two bytes", "come the same way:", "the branch target,", "$F003."]),
        ("The jump", "1 → 0", "$F003", "$F003", "ROM byte $1003",
         ["Bit 15 = 1 for the", "first time: IC3 and", "IC10 clock IC12, and", "FORCE-ROM = 0. Nothing",
          "visible changes: $F003", "is ROM in both maps."]),
        ("The normal map", "0", "any", "the same", "the map's chip",
         ["$0000-$7FFF is RAM", "again. The monitor", "carries on from", "$F003 in the ROM."]),
    ]
    pw, gap, x0, y0 = 214, 14, 24, 72
    for i, (title, fr, pc, seen, chip, words) in enumerate(steps):
        x = x0 + i * (pw + gap)
        kind = "boot" if i < 4 else "glue"
        f.area(x, y0, pw, 350, kind, rx=8)
        col = AREA[kind][0] if i < 4 else INK
        f.badge(x + 24, y0 + 26, i + 1, col)
        f.text(x + 46, y0 + 32, title, size=16, weight="bold", color=col)
        rows = [("FORCE-ROM", fr), ("CPU address", pc), ("chips see", seen), ("answers", chip)]
        for j, (k, v) in enumerate(rows):
            yy = y0 + 66 + j * 34
            f.rect(x + 10, yy - 18, pw - 20, 28, stroke=RULE, fill=PAPER, rx=4, sw=1)
            f.text(x + 16, yy + 1, k, size=11, color=MUTED)
            f.text(x + pw - 16, yy + 1, v, size=12, anchor="end", mono=True, weight="bold",
                   color=AREA["rom"][0] if v.startswith("ROM") else INK)
        f.lines(x + 14, y0 + 222, words, size=13, gap=19)
        if i < 4:
            f.wire([(x + pw + 1, y0 + 165), (x + pw + gap - 1, y0 + 165)], INK, 2)
    f.text(24, 446, "\"ROM byte\" is the byte's place inside the 8K chip. The monitor's first instruction, at $F000, is BR $F003:",
           size=12, color=MUTED)
    f.text(24, 462, "one opcode byte and a two-byte address.", size=12, color=MUTED)
    f.save(os.path.join(OUT, "memory-boot-sequence.svg"))


# ---------------------------------------------------------------------------------------------------------------
def jumpers():
    f = Figure(1000, 620, "The jumpers of the memory card v2.0 as set in the machine")
    f.title_block("The jumpers as set in the machine",
                  "U$1 is drawn as it sits on the card standing in the bus. JP1 and JP3 are drawn on their own.")
    cx = {"rom": 200, "sel": 250, "ram": 300}
    top, pitch = 130, 46
    PIN = "#9ca3af"
    f.rect(170, top - 30, 160, 8 * pitch + 14, stroke=INK, fill="#f6f8fa", rx=6)
    f.area(130, top - 22, 22, 8 * pitch - 4, "glue", rx=4)
    f.area(348, top - 22, 22, 8 * pitch - 4, "glue", rx=4)
    f.text(141, top + 8 * pitch + 12, "RN7", size=12, anchor="middle", weight="bold")
    f.text(359, top + 8 * pitch + 12, "RN8", size=12, anchor="middle", weight="bold")
    f.text(cx["rom"], top - 40, "ROM", size=13, anchor="middle", weight="bold", color=AREA["rom"][0])
    f.text(cx["ram"], top - 40, "RAM", size=13, anchor="middle", weight="bold", color=AREA["ram"][0])
    f.text(cx["sel"], top - 40, "IC7", size=13, anchor="middle", weight="bold", color=AREA["map"][0])
    for i in range(8):
        b = 0xF - i
        y = top + i * pitch
        for c in cx.values():
            f.rect(c - 7, y - 7, 14, 14, stroke=INK, fill=PIN, rx=2, sw=1)
        kind = BLOCKS[b]
        if kind:
            a, z = (cx["rom"], cx["sel"]) if kind == "rom" else (cx["sel"], cx["ram"])
            f.rect(a - 14, y - 12, z - a + 28, 24, stroke="#111", fill="#222", rx=6, sw=1)
            f.text((a + z) / 2, y + 4, "jumper", size=10, anchor="middle", color="#fff")
        f.text(112, y + 5, "$%X000" % b, size=14, anchor="end", mono=True, weight="bold",
               color=AREA[kind][0] if kind else MUTED)
        res = {"rom": "ROM", "ram": "high RAM", None: "nothing: left for the video card"}[kind]
        f.text(392, y + 5, res, size=13, weight="bold", color=AREA[kind][0] if kind else MUTED)
    f.text(250, top + 8 * pitch + 30, "the board's lettering: 0XF000 at the top, 0X8000 at the bottom", size=11,
           anchor="middle", color=MUTED)
    f.lines(30, top + 8 * pitch + 56, ["ROM column: each pin pulled up by RN7, into IC18",
                                       "IC7 column: IC7's eight outputs, one per block",
                                       "RAM column: each pin pulled up by RN8, into IC4"], size=12, gap=17)

    def header(x, y, title, pins, fitted, notes, kind, h=190):
        f.area(x, y, 320, h, kind)
        f.text(x + 14, y + 26, title, size=15, weight="bold")
        for i, p in enumerate(pins):
            px = x + 50 + i * 80
            f.rect(px - 8, y + 50, 16, 16, stroke=INK, fill=PIN, rx=2, sw=1)
            f.text(px, y + 86, str(i + 1), size=12, anchor="middle", weight="bold")
            f.text(px, y + 102, p, size=11, anchor="middle", color=MUTED)
        if fitted:
            a, z = fitted
            f.rect(x + 50 + (a - 1) * 80 - 16, y + 45, (z - a) * 80 + 32, 26, stroke="#111", fill="#222", rx=6)
            f.text(x + 50 + ((a + z) / 2 - 1) * 80, y + 62, "jumper", size=10, anchor="middle", color="#fff")
        f.lines(x + 14, y + 126, notes, size=12, gap=16)

    header(640, 96, "JP1: enables the upper-half decoder", ["-BUS-EN", "IC7 G2B", "GND"], None,
           ["1-2: decode only while -BUS-EN is low", "2-3: decode always", "open: nothing from $8000 up is selected",
            ("A jumper is fitted; its position is not recorded.", {"color": MUTED, "italic": True})], "map", h=200)
    f.text(800, 316, "on the card: bottom left, beside the bus connector", size=11, anchor="middle", color=MUTED)
    header(640, 336, "JP3: write-protects the ROM", ["IC6 -WE", "IC13 -WE", "VCC"], (2, 3),
           ["2-3 PROTECT (fitted): the ROM can only be read", "1-2 WRITE: writes reach the ROM (not used:",
            "the ROM is programmed in a separate programmer)"], "rom")
    f.text(800, 546, "on the card: just below U$1", size=11, anchor="middle", color=MUTED)
    f.save(os.path.join(OUT, "memory-jumpers.svg"))


# ---------------------------------------------------------------------------------------------------------------
def address_walk():
    f = Figure(1100, 480, "Three addresses followed through the memory card's address decoding")
    f.title_block("Following an address",
                  "Bit 15 picks the half. In the upper half, bits 14-12 pick a 4K block, and its jumper picks the chip.")
    ex = [(0x2345, "ram", ["Bit 15 = 0: the lower half.", "Low RAM is selected; no jumper is involved."],
           "IC1 (low RAM) byte $2345", "IC1 gets bits 0-14"),
          (0xC123, "ram", ["Bit 15 = 1; bits 14-12 = 100: IC7 output Y4.", "The $C000 jumper is set to RAM: IC2."],
           "IC2 (high RAM) byte $4123", "IC2 gets bits 0-14: $C123 → $4123"),
          (0xF003, "rom", ["Bit 15 = 1; bits 14-12 = 111: IC7 output Y7.", "The $F000 jumper is set to ROM: IC13."],
           "IC13 (ROM) byte $1003", "IC13 gets bits 0-12: $F003 → $1003")]
    for r, (a, kind, why, res, note) in enumerate(ex):
        y = 92 + r * 122
        f.text(24, y + 30, "$%04X" % a, size=20, mono=True, weight="bold")
        upper = a >= 0x8000
        for i in range(16):
            bit = (a >> (15 - i)) & 1
            x = 120 + i * 26 + (i // 4) * 6
            grp = "half" if i == 0 else ("block" if i < 4 and upper else "rest")
            fill = {"half": LIGHTBLUE, "block": AREA["map"][1], "rest": "#f3f4f6"}[grp]
            stroke = {"half": ADDR, "block": AREA["map"][0], "rest": "#9ca3af"}[grp]
            f.rect(x, y + 8, 24, 30, stroke=stroke, fill=fill, rx=3, sw=1.8)
            f.text(x + 12, y + 29, str(bit), size=15, anchor="middle", mono=True, weight="bold")
            if r == 0:
                f.text(x + 12, y + 1, str(15 - i), size=11, anchor="middle", color=INK)
        f.wire([(560, y + 23), (600, y + 23)], INK, 2)
        f.lines(610, y + 18, why, size=13, gap=18)
        f.area(610, y + 52, 290, 30, kind, rx=6)
        f.text(620, y + 72, "→ " + res, size=14, weight="bold", color=AREA[kind][0])
        f.text(910, y + 72, note, size=11, color=MUTED)
    f.text(120, 78, "bit", size=11, anchor="end", color=MUTED)
    for i, (fill, stroke, t) in enumerate([(LIGHTBLUE, ADDR, "bit 15: which half"),
                                           (AREA["map"][1], AREA["map"][0], "bits 14-12 in the upper half: which 4K block"),
                                           ("#f3f4f6", "#9ca3af", "the other bits")]):
        x = 120 + [0, 190, 540][i]
        f.rect(x, 449, 22, 16, stroke=stroke, fill=fill, rx=3)
        f.text(x + 28, 462, t, size=12)
    f.save(os.path.join(OUT, "memory-address-walk.svg"))


# ---------------------------------------------------------------------------------------------------------------
def timing(write):
    if write:
        f = Figure(1060, 560, "A memory write cycle on the YACC1 bus, three microcode steps")
        f.title_block("A memory write: set-up, strobe, hold",
                      "One microcode step = two clock periods = 2 µs at 1 MHz. A name starting with - is active when low.")
        t = Timing(f, 24, 120, 260, row_h=52, name_w=190)
        t.steps(3, ["set-up step", "strobe step", "hold step"], 104, 460)
        t.signal("ADDR0-15", [(0, 3, "bus")], ADDR)
        t.signal("chip select", [(0, 0.12, 1), (0.12, 3, 0)], CTRL, note=("made on this card from the address", 0.15))
        t.signal("DATA0-7", [(0, 0.1, "x"), (0.1, 3, "bus")], DATA,
                 note=("the source (a register or the accumulator) drives it from the set-up step on", 0.15))
        t.signal("-MEM-WR", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL)
        t.signal("chip -WE", [(0, 1.02, 1), (1.02, 2.02, 0), (2.02, 3, 1)], CTRL,
                 note=("-MEM-WR through IC6's two inverters", 1.05))
        t.signal("-MEM-RD", [(0, 3, 1)], CTRL, note=("high all the time: IC5 passes the bus to the chips", 0.15))
        f.wire([(t.X(2.02), 470), (t.X(2.02), 426)], CTRL, 2.5)
        f.lines(t.X(2.02) + 8, 486, ["the RAM takes the byte here:", "the rising edge of -WE"], size=13, weight="bold",
                color=CTRL)
        t.key(24, 536)
        f.save(os.path.join(OUT, "memory-write-cycle.svg"))
    else:
        f = Figure(1060, 600, "A memory read cycle on the YACC1 bus, as the microcode does it")
        f.title_block("A memory read, as the microcode does it",
                      "One microcode step = two clock periods = 2 µs at 1 MHz. A name starting with - is active when low.")
        t = Timing(f, 24, 120, 260, row_h=52, name_w=190)
        t.steps(3, ["read step", "load step", "after-load step"], 104, 470)
        t.signal("ADDR0-15", [(0, 0.08, "x"), (0.08, 3, "bus")], ADDR)
        t.signal("chip select", [(0, 0.12, 1), (0.12, 3, 0)], CTRL, note=("made on this card from the address", 0.15))
        t.signal("-MEM-RD", [(0, 3, 0)], CTRL, note=("low for all three steps", 0.05))
        t.signal("DATA0-7", [(0, 0.3, "x"), (0.3, 3, "bus")], DATA,
                 note=("valid ~150-250 ns after address and -MEM-RD; held while -MEM-RD stays low", 0.32))
        t.signal("-TMP-REG-LD0", [(0, 1, 1), (1, 2, 0), (2, 3, 1)], CTRL, note=("the register's load strobe", 1.05))
        f.wire([(t.X(1), 470), (t.X(1), 386)], CTRL, 2.5)
        f.lines(t.X(1) + 8, 490, ["TMP0 takes the byte here, at the leading", "(falling) edge of its strobe. -MEM-RD is",
                                  "still low, so the byte is still on the bus."], size=13, weight="bold", color=CTRL)
        f.text(24, 556, "Drawn from the LDTI instruction's record in the microcode loaded in the machine (make keephold); the fetch is alike.",
               size=12, color=MUTED)
        t.key(24, 584)
        f.save(os.path.join(OUT, "memory-read-cycle.svg"))


# ---------------------------------------------------------------------------------------------------------------
GROUPS = {
    "ram": ["IC1", "IC2"],
    "rom": ["IC13", "JP3"],
    "map": ["U$1", "RN7", "RN8", "IC7", "IC4", "IC18", "JP1"],
    "boot": ["IC11", "IC12", "IC10", "IC3", "R15"],
    "tmp": ["IC26", "IC27", "IC28", "IC29"],
    "cf": ["IC30", "IC31", "IC32", "IC33", "IC34", "J2", "J3", "RN9", "R10", "R11", "R12", "R13", "R14", "JP2", "LED1"],
    "glue": ["IC5", "IC6", "IC14", "IC15", "IC8", "IC9", "RN5", "RN6"],
}
TAG = {"IC1": "IC1 low RAM", "IC2": "IC2 high RAM", "IC13": "IC13 ROM", "LED1": "ACT"}
NO_TAG = {"R10", "R11", "R12", "R13", "R14"}


def pad_boxes():
    """Each footprint's pads as absolute board coordinates (mm): {ref: (xmin, ymin, xmax, ymax)}."""
    import math
    s = open(PCB, encoding="utf-8").read()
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


def tinted_render():
    """The v2.0 KiCad render with each area of the card outlined and tinted in its colour, every part tagged."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(RENDER).convert("RGBA")
    # board mm -> render pixels: the render is drawn with the bus connector down (board x up the picture,
    # board y across it); fitted on the centres of IC13, IC2 and IC9
    def P(bx, by): return 34.5 + 9.727 * by, 2040.0 - 9.805 * bx
    boxes = pad_boxes()
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    tags = []
    for kind, refs in GROUPS.items():
        line = RENDER_LINE[kind]
        for ref in refs:
            x0, y0, x1, y1 = boxes[ref]
            (ax, ay), (bx, by) = P(x0 - 1.2, y0 - 1.2), P(x1 + 1.2, y1 + 1.2)
            l, r_, t, b = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
            d.rounded_rectangle([l, t, r_, b], 8, fill=hexrgb(line) + (80,), outline=hexrgb(line) + (255,), width=5)
            if ref not in NO_TAG: tags.append(((l + r_) / 2, b, TAG.get(ref, ref), line, r_ - l < 40))
    im = Image.alpha_composite(im, over)
    d = ImageDraw.Draw(im)
    for cx, by, text, line, narrow in tags:
        w = d.textlength(text, font=font)
        if narrow: by += 34                                       # a thin part: the tag goes under it
        box = [cx - w / 2 - 6, by - 32, cx + w / 2 + 6, by - 4]
        d.rounded_rectangle(box, 5, fill=(255, 255, 255, 240), outline=hexrgb(line) + (255,), width=3)
        d.text((cx - w / 2, by - 31), text, font=font, fill=(31, 35, 40, 255))
    bbox = im.convert("RGB").point(lambda v: 255 if v > 12 else 0).getbbox()
    im = im.crop((bbox[0] - 10, bbox[1] - 10, bbox[2] + 10, bbox[3] + 10))
    legend = [("ram", "RAM"), ("rom", "ROM and JP3"), ("map", "block map and JP1"), ("boot", "boot remap"),
              ("tmp", "TMP registers"), ("glue", "buffers and glue"), ("cf", "CompactFlash")]
    cols, lh = 4, 46
    sheet = Image.new("RGBA", (im.width, im.height + 20 + lh * ((len(legend) + cols - 1) // cols) + 10), (255, 255, 255, 255))
    sheet.paste(im, (0, 0))
    d = ImageDraw.Draw(sheet)
    lf = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    for i, (k, t) in enumerate(legend):
        x = 24 + (i % cols) * (im.width - 24) / cols
        y = im.height + 22 + (i // cols) * lh
        d.rounded_rectangle([x, y, x + 30, y + 26], 5, fill=hexrgb(AREA[k][1]), outline=hexrgb(AREA[k][0]), width=4)
        d.text((x + 40, y), t, font=lf, fill=(31, 35, 40, 255))
    sheet = sheet.convert("RGB")
    sheet.thumbnail((1000, 2000))
    clean = Image.new("RGB", sheet.size)                 # a fresh image: no text chunks or other metadata
    clean.putdata(list(sheet.getdata()))
    clean.save(os.path.join(OUT, "memory-v2.0-render-tinted.png"), optimize=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    in_the_machine()
    memory_map()
    boot_remap()
    block_diagram()
    boot_sequence()
    jumpers()
    address_walk()
    timing(False)
    timing(True)
    tinted_render()
