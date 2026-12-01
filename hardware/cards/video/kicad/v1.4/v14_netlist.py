# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""v14_netlist.py - the YACC1 video card V1.4: THE single source of its circuit (2026-11-30).

The card: the V1.3 card (../v1.3: the 6845 and the IDT7134 in the $D000 block, the DOTS jumper, 80 x 24 or 64 x 24 on a
TV-rate monitor, the latch at $D801) with the V4.0 card's PS/2 section for one keyboard, on the I/O ports PD / PE.
The design note is README.md beside this file (section 6: what was decided). Plain Python data, no KiCad import;
gen_v14.py reads it for the schematic and the board.

The V1.3 part is V13_NETS below: every net of ../v1.3/reports/netlist.net (the converted Eagle schematic's netlist as
exported on 2026-10-22) with more than one pin, written out with its own net names (the Eagle N$ names included) and
pin numbers. The two-pin parts whose pins are names there are numbered here as their KiCad symbols number them: C16 +
= 1, - = 2; the LED K = 1, A = 2. V1.3's reference designators are kept but two: the RCA jack U$3 is J3 and the
power LED PWR0 is LED1 (2026-11-30; read_v13() maps them); the new parts have numbers V1.3 does not use.
Changed in the V1.3 part (CHANGES, and v13_compare() proves that nothing else differs):
  * the $D801 latch's bit 3 says "a keyboard on PD / PE": IC2 4D (pin 8, net N$12, JP1 pin 6 on V1.3) to GND. V1.3
    tied bit 2 low the same way (its card ID); bit 0 reads the DOTS jumper;
  * JP1 removed (2026-11-30): the latch's free inputs, bit 1 (IC2 pin 4) and bits 4-7 (pins 13, 14, 17, 18), went to
    the 2x7 header for nothing to read; they are tied to VCC (a 74LS input straight to VCC, as the latch's LE, pin 11,
    already is), so they read 1 as they did with JP1 bare. JP1 is V13_REMOVED: v13_compare() allows its pins to be gone;
  * the DB9's two shell tags X2 G1 / G2 on GND (V1.3's Eagle symbol had no pins for them; as on the V2.0 design);
  * a bypass capacitor for IC2 (C30): V1.3 has fourteen 100 nF for its fifteen ICs;
  * the latch IC2 drives the bus only in a read (2026-11-30; the V1 card's review, finding 6.4): its -OC (pin 1) is
    LATCHOE# = N$16 OR -MEM-RD (IC30/D, the decode's spare OR gate). N$16 stays as V1.3 has it - IC27/E's open
    collector (the window's odd addresses, decoded from the address and -VMA alone) with R13's pull-up - and is now
    the OR gate's input. On V1.3 N$16 went to the latch itself: the latch drove DATA in a write to its addresses and,
    for a moment, whenever the address bus passed through them.
Added (the V4.0 card's section, ../v4.0/v40_netlist.py, its nets and their names; firmware embedded/video-ps2):
  the decode     IC29 74LS138: A-C = IO-ADDR0-2, G1 = IO-ADDR3, -G2A / -G2B low: Y5 = PSEL_D# (port PD), Y6 = PSEL_E#
                 (port PE). IC30 74LS32: PSTOE# = PSEL_D# OR -IO-RD (IN PD: the status), CMDCK = PSEL_D# OR -IO-WR
                 (OUT PD: the command latch's clock, BUSY set), PDOE# = PSEL_E# OR -IO-RD (IN PE: the data latch's
                 enable; FULL cleared). The fourth OR gate is the latch's -OC (above).
  the section    IC31 ATmega328P (16 MHz, Y1), IC32 74LS374 the data latch, IC33 74HCT374 the command latch, IC34
                 74LS244 the status (bit 0 FULL, 1 SRC, 2 BUSY, 3-7 zero), IC35 74HCT74 FULL and BUSY, IC36 74HCT08
                 (INTREQ AND FULL; the -RESET buffer; FULL's clear = IN PE or -RESET; one gate spare), IC37 7416 (open
                 collector: the ATmega's reset from the bus -RESET, and -INT through the INT-EN jumper JP3).
  the keyboard   J2, a Mini-DIN-6 (Same Sky MD-60SM), its +5 V through F1 (0.5 A PTC); the clock and data lines'
                 pull-ups R21 / R22. No mouse jack: the mouse lines (IC31 pins 5 and 11) keep their pull-ups R23 / R24
                 so that INT1 and its data pin never float, and the firmware's mouse reset at start gets no answer.
  FTDI           J4: GND CTS VCC(not connected) TXD RXD DTR, the bootloader and a debug console; C43 the DTR reset.
The bus pins this adds (unused on V1.3): IO-ADDR0-3 (X1 C7-C10), -IO-RD (B25), -IO-WR (B26), -INT (C13).

check() proves the wiring complete (every pin on a net or listed as open, no net with one pin, no two outputs on a net,
an output on every net of ICs, a capacitor for every IC), v13_compare() the V1.3 part pin for pin against V1.3's
netlist, and key_check() the PS/2 section's and the decode's connections, written from the design note (KEY, which
gen_v14.py verify also checks on the schematic's netlist and the board's pads). Pin numbers are the physical DIP pins.
`python3 v14_netlist.py` runs all three.
"""
import os
import re

CARD = "YACC1 video card"
REV = "V1.4"
DATE = "2026-11-30"
HERE = os.path.dirname(os.path.abspath(__file__))
V13_NETLIST = os.path.join(HERE, "..", "v1.3", "reports", "netlist.net")

DIP = {n: "Package_DIP:DIP-%d_W7.62mm" % n for n in (14, 16, 20, 28)}
DIPW = {n: "Package_DIP:DIP-%d_W15.24mm" % n for n in (24, 40, 48)}
FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
FP_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm"            # 0.1-inch leads: the rule for every bypass capacitor
FP_H = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"
LOCAL = "video-v1.4-local"
BUSLIB = "blank-card-v3.2-eagle"

# ---- parts: reference -> (value, symbol lib:name, footprint lib:name, note) ------------------------------------------
PARTS = {
    "X1":   ("DIN41612 96", BUSLIB + ":FABC96R", BUSLIB + ":FABC96R", "bus connector (blank V3.2 card)"),
    # --- the V1.3 card (its references, its circuit)
    "IC1":  ("74ALS08", "74xx:74LS08", DIP[14], "E = the strobes' XOR AND VCC; BOARDSEL AND ADDR11; the latch's and the 6845's selects"),
    "IC2":  ("74LS373", "74xx:74LS373", DIP[20], "the latch at $D801: bit 0 DOTS, 2 = 0 (V1.3), 3 = 0 (the keyboard); 1 and 4-7 = 1 (VCC)"),
    "IC15": ("IDT7134", LOCAL + ":IDT7134", DIPW[48], "text RAM, dual port: CPU $D000-$D7FF / the 6845"),
    "IC17": ("HD68B45SP", "GPU:MC6845", DIPW[40], "CRTC at $D800 / $D802 (RS = ADDR1)"),
    "IC18": ("74S85", "74xx:74LS85", DIP[16], "board select: ADDR15..12 = SV3 (the $D000 block)"),
    "IC19": ("74LS00", "74xx:74LS00", DIP[14], "the 6845's -CS, the text RAM's -CER, CHARCLOCK, the video gate"),
    "IC20": ("74LS04", "74xx:74LS04", DIP[14], "the crystal oscillator, its buffers, NOT ADDR11, VMA"),
    "IC21": ("74LS90", "74xx:74LS90", DIP[14], "the crystal / 2 (SV4 2-3)"),
    "IC22": ("74LS175", "74xx:74LS175", DIP[16], "the cursor and DE delays"),
    "IC23": ("74LS174", "74xx:74LS174", DIP[16], "character code latch"),
    "IC24": ("74LS166", "74xx:74LS166", DIP[16], "dot shifter"),
    "IC25": ("2732", LOCAL + ":EPROM_2732", DIPW[24], "character generator: the 8-dot font at $000, the 6-dot at $400 (A10 = DOTS)"),
    "IC26": ("74LS86", "74xx:74LS86", DIP[14], "the cursor's XORs, E = -MEM-RD XOR -MEM-WR"),
    "IC27": ("7416", "74xx:74LS05", DIP[14], "open collector: video, the syncs to the sync node, the latch's -OE, IC1's input"),
    "IC28": ("74F163A", "74xx:74LS161", DIP[16], "dot counter: loads 8 or 10 on its carry (DOTS), 8 or 6 dots"),
    "Q2":   ("12MHz", "Device:Crystal", "Crystal:Crystal_HC49-U_Vertical", "dot clock crystal"),
    "R8":   ("1k", "Device:R", FP_R, "oscillator bias"),
    "R9":   ("1k", "Device:R", FP_R, "oscillator feedback"),
    "R10":  ("1k", "Device:R", FP_R, "the counters' enables and clears high"),
    "R11":  ("33", "Device:R", FP_R, "video to the sync node"),
    "R12":  ("270", "Device:R", FP_R, "sync node pull-up"),
    "R13":  ("4.7k", "Device:R", FP_R, "the latch's -OE pull-up (N$16)"),
    "R14":  ("4.7k", "Device:R", FP_R, "IC27 pin 8's pull-up (N$5)"),
    "R15":  ("4.7k", "Device:R", FP_R, "DOTS pull-up"),
    "R2":   ("330", "Device:R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "PWR LED"),
    "LED1": ("PWR", "Device:LED", "LED_THT:LED_D5.0mm", "power"),
    "RN2":  ("10k x4", "Device:R_Network04", "Resistor_THT:R_Array_SIP5", "SV3 pull-ups"),
    "SV3":  ("BLOCK", "Connector_Generic:Conn_02x04_Odd_Even", "Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical",
             "fitted = 0: 5-6 only = the $D000 block"),
    "SV4":  ("DOTCLK", "Connector_Generic:Conn_01x03", FP_H % 3, "1-2: the crystal, 2-3: half of it"),
    "JP2":  ("DOTS", "Connector_Generic:Conn_01x02", FP_H % 2, "fitted: 8 dots (64 x 24), open: 6 (80 x 24)"),
    "X2":   ("TTL 5151", LOCAL + ":DE9_SHIELD", LOCAL + ":F09HP", "TTL video: 7 video, 8 HSYNC, 9 VSYNC, 1 GND"),
    "J3":  ("COMPOSITE", LOCAL + ":RCA", LOCAL + ":RCA", "composite: video and sync"),
    "C16":  ("47u 16V", "Device:C_Polarized", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "bulk"),
    # --- the port decode (as the V4.0's, PD and PE only)
    "IC29": ("74LS138", "74xx:74LS138", DIP[16], "port decode: Y5 = PD, Y6 = PE (IO-ADDR3 = 1)"),
    "IC30": ("74LS32", "74xx:74LS32", DIP[14], "the PD and PE strobes: the status, the command, the data; the latch's -OC"),
    # --- PS/2 (the V4.0 card's section; embedded/video-ps2)
    "IC31": ("ATmega328P-P", "MCU_Microchip_ATmega:ATmega48PV-10P", DIP[28], "PS/2 controller (embedded/video-ps2)"),
    "IC32": ("74LS374", "74xx:74LS374", DIP[20], "PS/2 data latch (IN PE)"),
    "IC33": ("74HCT374", "74xx:74LS374", DIP[20], "PS/2 command latch (OUT PD)"),
    "IC34": ("74LS244", "74xx:74LS244", DIP[20], "PS/2 status (IN PD): FULL, SRC, BUSY"),
    "IC35": ("74HCT74", "74xx:74LS74", DIP[14], "FULL and BUSY flags"),
    "IC36": ("74HCT08", "74xx:74LS08", DIP[14], "INTREQ AND FULL; the -RESET buffer for IC37; FULL's clear"),
    "IC37": ("7416", "74xx:74LS05", DIP[14], "open collector: the ATmega's reset, -INT"),
    "Y1":   ("16MHz", "Device:Crystal", "Crystal:Crystal_HC49-U_Vertical", "ATmega clock"),
    "J2":   ("KEYBOARD", LOCAL + ":MINIDIN6", LOCAL + ":MiniDIN6_MD-60SM", "PS/2 keyboard (Same Sky MD-60SM)"),
    "F1":   ("0.5A PTC", "Device:Polyfuse", "Fuse:Fuse_Bourns_MF-RHT050", "PS/2 +5 V (J2 pin 4), resettable"),
    "J4":   ("FTDI", "Connector_Generic:Conn_01x06", FP_H % 6, "GND CTS VCC(nc) TXD RXD DTR: bootloader, console"),
    "JP3":  ("INT-EN", "Connector_Generic:Conn_01x02", FP_H % 2, "fitted: the card may drive -INT (polled: left off)"),
    "R16":  ("10k", "Device:R", FP_R, "ATmega reset pull-up"),
    "R17":  ("4.7k", "Device:R", FP_R, "RESETH pull-up (bus -RESET to MRST through IC37)"),
    "R18":  ("10k", "Device:R", FP_R, "LDDATA pull-up (idle high through the ATmega's reset)"),
    "R19":  ("10k", "Device:R", FP_R, "RDCMD pull-up"),
    "R20":  ("10k", "Device:R", FP_R, "INTREQ pull-down (an HCT input, the ATmega's pin floats in reset)"),
    "R21":  ("4.7k", "Device:R", FP_R, "keyboard clock pull-up"),
    "R22":  ("4.7k", "Device:R", FP_R, "keyboard data pull-up"),
    "R23":  ("4.7k", "Device:R", FP_R, "mouse clock pull-up (no jack: holds INT1 high)"),
    "R24":  ("4.7k", "Device:R", FP_R, "mouse data pull-up (no jack)"),
    "C41":  ("22p", "Device:C", FP_C, "Y1 load"),
    "C42":  ("22p", "Device:C", FP_C, "Y1 load"),
    "C43":  ("100n", "Device:C", FP_C, "FTDI DTR auto-reset"),
}
# one 100 nF beside each IC: V1.3's fourteen (their references, as the V2.0 design paired them), C30 for IC2 (V1.3 had
# none for it), C31-C39 for the new ICs, C40 at the ATmega's AVCC
DECOUPLE = {"C3": "IC1", "C17": "IC15", "C18": "IC17", "C19": "IC18", "C20": "IC19", "C21": "IC20", "C22": "IC21",
            "C23": "IC22", "C24": "IC23", "C25": "IC24", "C26": "IC25", "C27": "IC26", "C28": "IC27", "C29": "IC28",
            "C30": "IC2"}
for _n in range(29, 38):
    DECOUPLE["C%d" % (_n + 2)] = "IC%d" % _n
DECOUPLE["C40"] = "IC31"                                                  # the ATmega's AVCC
for _cap, _ic in DECOUPLE.items():
    PARTS[_cap] = ("100n", "Device:C", FP_C, "%s decoupling" % _ic)
NIC = 24
V13_PARTS = {"X1", "IC1", "IC2", "IC15", "IC17", "IC18", "IC19", "IC20", "IC21", "IC22", "IC23", "IC24", "IC25", "IC26",
             "IC27", "IC28", "Q2", "R2", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "LED1", "RN2", "SV3",
             "SV4", "JP2", "X2", "J3", "C16", "C3"} | {"C%d" % n for n in range(17, 30)}
V13_REMOVED = {"JP1"}            # V1.3's parts not on V1.4 (2026-11-30: JP1, the latch's free inputs; IC2's pins on VCC)

# every pin a part has, for check(): DIP pins by number, the others by name
PINS = {"X1": ["%s%d" % (r, n) for r in "ABC" for n in range(1, 33)],
        "X2": [str(n) for n in range(1, 10)] + ["G1", "G2"], "J3": ["C1", "S1", "S2", "S3"],
        "J2": ["1", "2", "3", "4", "5", "6", "S"], "RN2": [str(n) for n in range(1, 6)],
        "SV3": [str(n) for n in range(1, 9)]}
for _ref, (_val, _sym, _fp, _note) in PARTS.items():
    if _ref in PINS: continue
    if _ref.startswith("IC"): PINS[_ref] = [str(n) for n in range(1, int(_fp.split("DIP-")[1].split("_")[0]) + 1)]
    elif _ref.startswith(("SV", "JP", "J4")): PINS[_ref] = [str(n) for n in range(1, int(_fp.split("_1x")[1][:2]) + 1)]
    else: PINS[_ref] = ["1", "2"]                                          # R, C, crystals, the LED, the fuse

NETS = {}


def c(net, *pins):
    """connect pins ("REF.PIN") to net"""
    for p in pins:
        ref, pin = p.rsplit(".", 1)
        NETS.setdefault(net, []).append((ref, pin))


# ---- the V1.3 card: every net of ../v1.3/reports/netlist.net with two pins or more, as exported (generated from it
# on 2026-11-30; v13_compare() checks it against that file) -----------------------------------------------------------
V13_NETS = [
    ("-MEM-RD", "IC15.43", "IC26.9", "X1.B23"),
    ("-MEM-WR", "IC15.46", "IC17.22", "IC26.10", "X1.B24"),
    ("-RESET", "IC17.2", "X1.C30"),
    ("-VMA", "IC20.13", "X1.C12"),
    ("ADDR0", "IC1.10", "IC15.42", "IC27.9", "X1.A3"),
    ("ADDR1", "IC15.41", "IC17.24", "X1.A4"),
    ("ADDR2", "IC15.40", "X1.A5"),
    ("ADDR3", "IC15.39", "X1.A6"),
    ("ADDR4", "IC15.38", "X1.A7"),
    ("ADDR5", "IC15.37", "X1.A8"),
    ("ADDR6", "IC15.36", "X1.A9"),
    ("ADDR7", "IC15.35", "X1.A10"),
    ("ADDR8", "IC15.34", "X1.A11"),
    ("ADDR9", "IC15.33", "X1.A12"),
    ("ADDR10", "IC15.44", "X1.A13"),
    ("ADDR11", "IC1.5", "IC1.12", "IC20.11", "X1.A14"),
    ("ADDR12", "IC18.9", "X1.A15"),
    ("ADDR13", "IC18.11", "X1.A16"),
    ("ADDR14", "IC18.14", "X1.A17"),
    ("ADDR15", "IC18.1", "X1.A18"),
    ("BOARDSEL", "IC1.4", "IC18.6", "IC19.1", "IC19.4"),
    ("CG0", "IC24.2", "IC25.9"),
    ("CG1", "IC24.3", "IC25.10"),
    ("CG2", "IC24.4", "IC25.11"),
    ("CHARCLOCK", "IC19.8", "IC22.9", "IC23.9", "IC24.15", "IC28.9"),
    ("CLK", "IC1.3", "IC17.23"),
    ("CRTCCLOCK", "IC17.21", "IC28.12"),
    ("DATA0", "IC2.2", "IC15.25", "IC17.33", "X1.A19"),
    ("DATA1", "IC2.5", "IC15.26", "IC17.32", "X1.A20"),
    ("DATA2", "IC2.6", "IC15.27", "IC17.31", "X1.A21"),
    ("DATA3", "IC2.9", "IC15.28", "IC17.30", "X1.A22"),
    ("DATA4", "IC2.12", "IC15.29", "IC17.29", "X1.A23"),
    ("DATA5", "IC2.15", "IC15.30", "IC17.28", "X1.A24"),
    ("DATA6", "IC2.16", "IC15.31", "IC17.27", "X1.A25"),
    ("DATA7", "IC2.19", "IC15.32", "IC17.26", "X1.A26"),
    ("DOTCLOCK", "IC24.7", "IC28.2", "SV4.2"),
    ("DOTS", "IC2.3", "IC25.19", "IC28.4", "JP2.1", "R15.2"),
    ("GND", "C3.2", "C16.2", "C17.2", "C18.2", "C19.2", "C20.2", "C21.2", "C22.2", "C23.2", "C24.2", "C25.2", "C26.2",
            "C27.2", "C28.2", "C29.2", "IC1.7", "IC2.7", "IC2.10", "IC15.1", "IC15.5", "IC15.24", "IC15.45", "IC17.1",
            "IC17.3", "IC18.2", "IC18.4", "IC18.8", "IC19.7", "IC20.7", "IC21.2", "IC21.3", "IC21.6", "IC21.7",
            "IC21.10", "IC22.8", "IC23.8", "IC24.1", "IC24.6", "IC24.8", "IC25.12", "IC25.18", "IC25.20", "IC25.21",
            "IC25.22", "IC26.7", "IC26.12", "IC26.13", "IC27.7", "IC28.3", "IC28.5", "IC28.8", "JP1.5", "JP2.2",
            "LED1.1", "SV3.2", "SV3.4", "SV3.6", "SV3.8", "J3.S1", "J3.S2", "J3.S3", "X1.A1", "X1.A32", "X1.B1",
            "X1.B32", "X1.C1", "X1.C32", "X2.1"),
    ("N$1", "IC1.1", "IC26.8", "IC27.13"),
    ("N$2", "IC1.11", "IC19.2"),
    ("N$5", "IC1.13", "IC27.8", "R14.1"),
    ("N$6", "IC1.8", "IC27.11"),
    ("N$7", "IC2.18", "JP1.14"),
    ("N$8", "IC2.17", "JP1.12"),
    ("N$9", "IC2.14", "JP1.10"),
    ("N$10", "IC2.13", "JP1.8"),
    ("N$11", "LED1.2", "R2.1"),
    ("N$12", "IC2.8", "JP1.6"),
    ("N$14", "IC2.4", "JP1.2"),
    ("N$16", "IC2.1", "IC27.10", "R13.1"),
    ("N$17", "IC1.6", "IC1.9"),
    ("N$48", "IC18.10", "RN2.2", "SV3.7"),
    ("N$49", "IC18.12", "RN2.3", "SV3.5"),
    ("N$50", "IC18.13", "RN2.4", "SV3.3"),
    ("N$51", "IC18.15", "RN2.5", "SV3.1"),
    ("N$52", "IC15.47", "IC19.6"),
    ("N$54", "IC20.1", "Q2.1", "R8.1"),
    ("N$55", "IC20.4", "IC20.5", "Q2.2", "R9.2"),
    ("N$56", "IC20.2", "IC20.3", "R8.2", "R9.1"),
    ("N$57", "IC20.6", "IC21.14", "SV4.1"),
    ("N$58", "IC20.9", "IC21.1", "IC21.12"),
    ("N$59", "IC20.8", "SV4.3"),
    ("N$61", "IC22.2", "IC22.5"),
    ("N$62", "IC24.5", "IC25.13"),
    ("N$63", "IC24.10", "IC25.14"),
    ("N$64", "IC24.11", "IC25.15"),
    ("N$65", "IC24.12", "IC25.16"),
    ("N$66", "IC24.14", "IC25.17"),
    ("N$67", "IC23.2", "IC25.23"),
    ("N$68", "IC23.5", "IC25.1"),
    ("N$69", "IC23.7", "IC25.2"),
    ("N$70", "IC23.10", "IC25.3"),
    ("N$71", "IC23.12", "IC25.4"),
    ("N$72", "IC23.15", "IC25.5"),
    ("N$73", "IC22.1", "IC23.1", "IC24.9", "IC28.7", "IC28.10", "R10.1"),
    ("N$74", "IC17.19", "IC26.1"),
    ("N$75", "IC22.4", "IC26.3"),
    ("N$76", "IC22.7", "IC26.4"),
    ("N$77", "IC24.13", "IC26.5"),
    ("N$78", "IC22.10", "IC22.13"),
    ("N$79", "IC17.18", "IC22.12"),
    ("N$80", "IC19.12", "IC26.6"),
    ("N$81", "IC19.13", "IC22.15"),
    ("N$82", "IC17.40", "IC27.3", "X2.9"),
    ("N$83", "IC17.39", "IC27.5", "X2.8"),
    ("N$84", "IC19.11", "IC27.1"),
    ("N$85", "IC27.4", "IC27.6", "R11.1", "R12.2", "J3.C1"),
    ("N$86", "IC27.2", "R11.2", "X2.7"),
    ("N$87", "IC19.5", "IC20.10"),
    ("N$89", "IC18.3", "IC20.12"),
    ("N$91", "IC17.25", "IC19.3"),
    ("RCO", "IC19.9", "IC19.10", "IC28.15"),
    ("VADDR0", "IC15.6", "IC17.4"),
    ("VADDR1", "IC15.7", "IC17.5"),
    ("VADDR2", "IC15.8", "IC17.6"),
    ("VADDR3", "IC15.9", "IC17.7"),
    ("VADDR4", "IC15.10", "IC17.8"),
    ("VADDR5", "IC15.11", "IC17.9"),
    ("VADDR6", "IC15.12", "IC17.10"),
    ("VADDR7", "IC15.13", "IC17.11"),
    ("VADDR8", "IC15.14", "IC17.12"),
    ("VADDR9", "IC15.15", "IC17.13"),
    ("VADDR10", "IC15.4", "IC17.14"),
    ("VADDR11", "IC15.3", "IC17.15"),
    ("VCC", "C3.1", "C16.1", "C17.1", "C18.1", "C19.1", "C20.1", "C21.1", "C22.1", "C23.1", "C24.1", "C25.1", "C26.1",
            "C27.1", "C28.1", "C29.1", "IC1.2", "IC1.14", "IC2.11", "IC2.20", "IC15.2", "IC15.48", "IC17.20",
            "IC18.16", "IC19.14", "IC20.14", "IC21.5", "IC22.16", "IC23.16", "IC24.16", "IC25.24", "IC26.14",
            "IC27.14", "IC28.1", "IC28.6", "IC28.16", "JP1.3", "R2.2", "R10.2", "R12.1", "R13.2", "R14.2", "R15.1",
            "RN2.1", "X1.A2", "X1.A31", "X1.B2", "X1.B31", "X1.C2", "X1.C31"),
    ("VDATA0", "IC15.16", "IC23.14"),
    ("VDATA1", "IC15.17", "IC23.13"),
    ("VDATA2", "IC15.18", "IC23.11"),
    ("VDATA3", "IC15.19", "IC23.6"),
    ("VDATA4", "IC15.20", "IC23.4"),
    ("VDATA5", "IC15.21", "IC23.3"),
    ("VDATA7", "IC15.23", "IC26.2"),
    ("VROWS0", "IC17.38", "IC25.8"),
    ("VROWS1", "IC17.37", "IC25.7"),
    ("VROWS2", "IC17.36", "IC25.6"),
]
# V1.3's pins left open (its "unconnected-" nets); its bus pins of one pin each are open too (_X1_USED, below)
V13_OPEN = {"IC15": [22], "IC17": [16, 17, 34, 35], "IC18": [5, 7], "IC21": [8, 9, 11], "IC22": [3, 6, 11, 14],
            "IC26": [11], "IC27": [12], "IC28": [11, 13, 14], "X2": [2, 3, 4, 5, 6]}

# ---- the changes to the V1.3 part (the only differences v13_compare() allows) -----------------------------------------
# (ref, pin): (V1.3's net, V1.4's net; None = open)
CHANGES = {
    ("IC2", "8"): ("N$12", "GND"),            # the latch's bit 3 = 0: a keyboard on PD / PE
    ("IC2", "4"): ("N$14", "VCC"),            # 2026-11-30, JP1 removed: the latch's free inputs, bit 1 and bits 4-7,
    ("IC2", "13"): ("N$10", "VCC"),           # read 1 as they did with JP1 bare
    ("IC2", "14"): ("N$9", "VCC"),
    ("IC2", "17"): ("N$8", "VCC"),
    ("IC2", "18"): ("N$7", "VCC"),
    ("X2", "G1"): (None, "GND"),              # the DB9's shell tags (no pins on V1.3's Eagle symbol)
    ("X2", "G2"): (None, "GND"),
    ("IC2", "1"): ("N$16", "LATCHOE#"),       # the latch's -OC: N$16 OR -MEM-RD (IC30/D), on in a read only
}
# pins V1.3's Eagle symbols did not draw: open here, as they were there (the 74LS90's two NC pins)
V13_UNDRAWN = {("IC21", "4"), ("IC21", "13")}

for _net, *_pins in V13_NETS:
    _pins = [p for p in _pins if tuple(p.rsplit(".", 1)) not in CHANGES and p.rsplit(".", 1)[0] not in V13_REMOVED]
    if _pins and (len(_pins) > 1 or _net not in ("N$12",)):
        c(_net, *_pins)
for (_ref, _pin), (_old, _new) in CHANGES.items():
    if _new: c(_new, "%s.%s" % (_ref, _pin))

# ---- power for the new parts ------------------------------------------------------------------------------------------
POWER_PINS = {"IC31": ((7, 20), (8, 22))}                                  # ref -> (VCC pins, GND pins)
for _ref in sorted(PARTS):
    if _ref.startswith("IC") and _ref not in V13_PARTS and _ref not in POWER_PINS:
        _n = len(PINS[_ref])
        POWER_PINS[_ref] = ((_n,), (_n // 2,))                             # the corner pins of every other DIP here
for _ref, (_vcc, _gnd) in POWER_PINS.items():
    c("VCC", *["%s.%d" % (_ref, p) for p in _vcc]); c("GND", *["%s.%d" % (_ref, p) for p in _gnd])
for _cap, _ic in DECOUPLE.items():
    if _cap not in V13_PARTS:
        c("VCC", _cap + ".1"); c("GND", _cap + ".2")
# the V1.3 ICs' power pins (in V13_NETS), for the schematic's notes and the placement: (VCC pins, GND pins)
POWER_PINS.update({"IC1": ((14,), (7,)), "IC2": ((20,), (10,)), "IC15": ((48,), (24,)), "IC17": ((20,), (1,)),
                   "IC18": ((16,), (8,)), "IC19": ((14,), (7,)), "IC20": ((14,), (7,)), "IC21": ((5,), (10,)),
                   "IC22": ((16,), (8,)), "IC23": ((16,), (8,)), "IC24": ((16,), (8,)), "IC25": ((24,), (12,)),
                   "IC26": ((14,), (7,)), "IC27": ((14,), (7,)), "IC28": ((16,), (8,))})

# ---- the port decode: IC29 74LS138, IC30 74LS32 (the V4.0's IC2 / IC3 / IC4, PD and PE only) ---------------------------
c("IO-ADDR0", "X1.C7", "IC29.1"); c("IO-ADDR1", "X1.C8", "IC29.2"); c("IO-ADDR2", "X1.C9", "IC29.3")
c("IO-ADDR3", "X1.C10", "IC29.6")
c("GND", "IC29.4", "IC29.5")                                               # -G2A, -G2B low; G1 = IO-ADDR3
c("-IO-RD", "X1.B25"); c("-IO-WR", "X1.B26"); c("-INT", "X1.C13")
c("PSEL_D#", "IC29.10", "IC30.1", "IC30.4"); c("PSEL_E#", "IC29.9", "IC30.9")
c("-IO-RD", "IC30.2", "IC30.10"); c("-IO-WR", "IC30.5")
c("PSTOE#", "IC30.3", "IC34.1", "IC34.19")                                 # IN PD: the status onto the bus
c("CMDCK", "IC30.6", "IC33.11", "IC35.11")                                 # OUT PD: the command latched, BUSY set
c("PDOE#", "IC30.8", "IC32.1", "IC36.12")                                  # IN PE: the data onto the bus, FULL cleared
c("N$16", "IC30.12"); c("-MEM-RD", "IC30.13")                             # the $D801 latch's -OC: the decode OR -MEM-RD
c("LATCHOE#", "IC30.11")                                                   # (IC2 pin 1, CHANGES)

# ---- PS/2: IC31 ATmega328P, latches IC32 / IC33, status IC34, flags IC35, IC36, IC37 (the V4.0's nets) ----------------
c("MRST", "IC31.1", "R16.1", "C43.2", "IC37.12"); c("VCC", "R16.2")
c("-RESET", "IC36.9", "IC36.13"); c("VCC", "IC36.10"); c("RESETB", "IC36.8", "IC37.11")
c("RESETH", "IC37.10", "R17.1", "IC37.13"); c("VCC", "R17.2")
c("FTX", "IC31.2", "J4.4"); c("FRX", "IC31.3", "J4.5"); c("FDTR", "J4.6", "C43.1"); c("GND", "J4.1", "J4.2")
c("KCLK", "IC31.4", "R21.1", "J2.5"); c("MCLK", "IC31.5", "R23.1")
c("KDAT", "IC31.6", "R22.1", "J2.1"); c("MDAT", "IC31.11", "R24.1")
c("VCC", "R21.2", "R22.2", "R23.2", "R24.2", "F1.1"); c("PS2VCC", "F1.2", "J2.4")
c("GND", "J2.3", "J2.S")
c("XT1", "IC31.9", "Y1.1", "C41.1"); c("XT2", "IC31.10", "Y1.2", "C42.1"); c("GND", "C41.2", "C42.2")
c("LDDATA", "IC31.12", "IC32.11", "IC35.3", "R18.1"); c("RDCMD", "IC31.13", "IC33.1", "IC35.13", "R19.1")
c("VCC", "R18.2", "R19.2")
for _i, _pin in enumerate((23, 24, 25, 26, 27, 28, 14, 15)):
    c("MD%d" % _i, "IC31.%d" % _pin)
Q374 = ((3, 2), (4, 5), (7, 6), (8, 9), (13, 12), (14, 15), (17, 16), (18, 19))       # (D, Q) bits 0..7
Y244 = ((2, 18), (4, 16), (6, 14), (8, 12), (11, 9), (13, 7), (15, 5), (17, 3))       # (A, Y) bits 0..7
for _i, (_d, _q) in enumerate(Q374):
    c("MD%d" % _i, "IC32.%d" % _d, "IC33.%d" % _q); c("DATA%d" % _i, "IC32.%d" % _q, "IC33.%d" % _d)
c("FULL", "IC31.16", "IC35.5", "IC34.2", "IC36.5"); c("SRC", "IC31.19", "IC34.4")
c("INTREQ", "IC31.18", "IC36.4", "R20.1"); c("GND", "R20.2"); c("INTG", "IC36.6", "IC37.9")
c("BUSY", "IC31.17", "IC35.9", "IC34.6")
for _i, (_a, _y) in enumerate(Y244):
    c("DATA%d" % _i, "IC34.%d" % _y)
c("GND", "IC34.8", "IC34.11", "IC34.13", "IC34.15", "IC34.17")             # status bits 3-7 = 0
c("VCC", "IC35.2", "IC35.4", "IC35.12", "IC35.10")                         # D high, -PRE high
c("FULLCLR#", "IC36.11", "IC35.1")                                         # IN PE or -RESET clears FULL
c("INTOC", "IC37.8", "JP3.1"); c("-INT", "JP3.2")
c("GND", "IC36.1", "IC36.2")                                               # the spare AND gate
c("GND", "IC37.1", "IC37.3", "IC37.5")                                     # three spare open-collector inverters

# ---- pins left open ----------------------------------------------------------------------------------------------------
NO_CONNECT = {r: list(ps) for r, ps in V13_OPEN.items()}
NO_CONNECT["IC21"] = NO_CONNECT["IC21"] + [4, 13]
NO_CONNECT.update({"IC29": [15, 14, 13, 12, 11, 7], "IC31": [21], "IC35": [6, 8], "IC36": [3],
                   "IC37": [2, 4, 6], "J4": [3], "J2": [2, 6]})
_X1_USED = {p for net, pins in NETS.items() if len(pins) > 1 for r, p in pins if r == "X1"}
NO_CONNECT["X1"] = [p for p in PINS["X1"] if p not in _X1_USED]
NO_CONNECT = {r: [str(p) for p in ps] for r, ps in NO_CONNECT.items()}

# outputs that drive a net (for check(): no two on one net). The bus and MD are shared by three-state parts enabled at
# different times; -INT and the sync node N$85 by open collectors (IC27's two syncs and the video's R11): left out
SHARED = ("DATA", "MD", "-INT", "N$85")
_Q374 = tuple(q for d, q in Q374)
_Y244 = tuple(y for a, y in Y244)
_GATE4 = (3, 6, 8, 11)
OUTPUTS = {"IC1": _GATE4, "IC2": _Q374, "IC15": tuple(range(16, 24)) + tuple(range(25, 33)),
           "IC17": tuple(range(4, 20)) + tuple(range(26, 41)), "IC18": (5, 6, 7), "IC19": _GATE4,
           "IC20": (2, 4, 6, 8, 10, 12), "IC21": (8, 9, 11, 12), "IC22": (2, 3, 6, 7, 10, 11, 14, 15),
           "IC23": (2, 5, 7, 10, 12, 15), "IC24": (13,), "IC25": (9, 10, 11, 13, 14, 15, 16, 17), "IC26": _GATE4,
           "IC27": (2, 4, 6, 8, 10, 12), "IC28": (11, 12, 13, 14, 15),
           "IC29": (15, 14, 13, 12, 11, 10, 9, 7), "IC30": _GATE4, "IC32": _Q374, "IC33": _Q374, "IC34": _Y244,
           "IC35": (5, 6, 9, 8), "IC36": _GATE4, "IC37": (2, 4, 6, 8, 10, 12)}
# (the 6845's data pins 26-33 and the RAM's right port are outputs only while read: they are on the shared bus)

# ---- the key connections of the decode and the PS/2 section, written from the design note (README.md sections 1-2)
# and the V4.0's (not from the c() calls above): checked here against NETS and by gen_v14.py verify on the board ------
KEY = [
    # the decode: IO-ADDR0-2 on A-C, IO-ADDR3 on G1, -G2A / -G2B low; Y5 = PD, Y6 = PE
    ("X1", "C7", "IO-ADDR0"), ("X1", "C8", "IO-ADDR1"), ("X1", "C9", "IO-ADDR2"), ("X1", "C10", "IO-ADDR3"),
    ("X1", "B25", "-IO-RD"), ("X1", "B26", "-IO-WR"), ("X1", "C13", "-INT"), ("X1", "C30", "-RESET"),
    ("IC29", "1", "IO-ADDR0"), ("IC29", "2", "IO-ADDR1"), ("IC29", "3", "IO-ADDR2"), ("IC29", "6", "IO-ADDR3"),
    ("IC29", "4", "GND"), ("IC29", "5", "GND"), ("IC29", "10", "PSEL_D#"), ("IC29", "9", "PSEL_E#"),
    ("IC30", "1", "PSEL_D#"), ("IC30", "2", "-IO-RD"), ("IC30", "3", "PSTOE#"),
    ("IC30", "4", "PSEL_D#"), ("IC30", "5", "-IO-WR"), ("IC30", "6", "CMDCK"),
    ("IC30", "9", "PSEL_E#"), ("IC30", "10", "-IO-RD"), ("IC30", "8", "PDOE#"),
    # IN PD: the status IC34 (bit 0 FULL, 1 SRC, 2 BUSY, 3-7 = 0)
    ("IC34", "1", "PSTOE#"), ("IC34", "19", "PSTOE#"), ("IC34", "2", "FULL"), ("IC34", "18", "DATA0"),
    ("IC34", "4", "SRC"), ("IC34", "16", "DATA1"), ("IC34", "6", "BUSY"), ("IC34", "14", "DATA2"),
    ("IC34", "8", "GND"), ("IC34", "12", "DATA3"), ("IC34", "17", "GND"), ("IC34", "3", "DATA7"),
    # OUT PD: the command latch IC33 (DATA in, MD out, enabled by RDCMD) and BUSY's set
    ("IC33", "11", "CMDCK"), ("IC33", "3", "DATA0"), ("IC33", "18", "DATA7"), ("IC33", "2", "MD0"), ("IC33", "19", "MD7"),
    ("IC33", "1", "RDCMD"), ("IC35", "11", "CMDCK"), ("IC35", "12", "VCC"), ("IC35", "13", "RDCMD"), ("IC35", "9", "BUSY"),
    # IN PE: the data latch IC32 (MD in, DATA out), FULL's set by LDDATA and clear by IN PE or -RESET
    ("IC32", "1", "PDOE#"), ("IC32", "11", "LDDATA"), ("IC32", "3", "MD0"), ("IC32", "18", "MD7"),
    ("IC32", "2", "DATA0"), ("IC32", "19", "DATA7"), ("IC35", "3", "LDDATA"), ("IC35", "2", "VCC"), ("IC35", "5", "FULL"),
    ("IC36", "12", "PDOE#"), ("IC36", "13", "-RESET"), ("IC36", "11", "FULLCLR#"), ("IC35", "1", "FULLCLR#"),
    # the ATmega: the PS/2 lines, the handshake, the data lines, the crystal, the FTDI header
    ("IC31", "1", "MRST"), ("IC31", "2", "FTX"), ("IC31", "3", "FRX"), ("IC31", "4", "KCLK"), ("IC31", "5", "MCLK"),
    ("IC31", "6", "KDAT"), ("IC31", "11", "MDAT"), ("IC31", "12", "LDDATA"), ("IC31", "13", "RDCMD"),
    ("IC31", "16", "FULL"), ("IC31", "17", "BUSY"), ("IC31", "18", "INTREQ"), ("IC31", "19", "SRC"),
    ("IC31", "23", "MD0"), ("IC31", "28", "MD5"), ("IC31", "14", "MD6"), ("IC31", "15", "MD7"),
    ("IC31", "9", "XT1"), ("IC31", "10", "XT2"), ("Y1", "1", "XT1"), ("Y1", "2", "XT2"),
    ("IC31", "7", "VCC"), ("IC31", "20", "VCC"), ("IC31", "8", "GND"), ("IC31", "22", "GND"),
    ("J4", "1", "GND"), ("J4", "2", "GND"), ("J4", "4", "FTX"), ("J4", "5", "FRX"), ("J4", "6", "FDTR"),
    ("C43", "1", "FDTR"), ("C43", "2", "MRST"), ("R16", "1", "MRST"), ("R16", "2", "VCC"),
    # the pull-ups: LDDATA, RDCMD, INTREQ down, the keyboard's and the mouse's lines (no mouse jack)
    ("R18", "1", "LDDATA"), ("R19", "1", "RDCMD"), ("R20", "1", "INTREQ"), ("R20", "2", "GND"),
    ("R21", "1", "KCLK"), ("R22", "1", "KDAT"), ("R23", "1", "MCLK"), ("R24", "1", "MDAT"),
    # -INT = INTREQ AND FULL, open collector, through INT-EN; the bus -RESET to MRST through IC36/C and IC37
    ("IC36", "4", "INTREQ"), ("IC36", "5", "FULL"), ("IC36", "6", "INTG"), ("IC37", "9", "INTG"), ("IC37", "8", "INTOC"),
    ("JP3", "1", "INTOC"), ("JP3", "2", "-INT"),
    ("IC36", "9", "-RESET"), ("IC36", "10", "VCC"), ("IC36", "8", "RESETB"), ("IC37", "11", "RESETB"),
    ("IC37", "10", "RESETH"), ("R17", "1", "RESETH"), ("IC37", "13", "RESETH"), ("IC37", "12", "MRST"),
    # the keyboard jack
    ("J2", "5", "KCLK"), ("J2", "1", "KDAT"), ("J2", "3", "GND"), ("J2", "4", "PS2VCC"), ("J2", "S", "GND"),
    ("F1", "1", "VCC"), ("F1", "2", "PS2VCC"),
    # the latch's bit 3 = 0 (the keyboard), bit 2 = 0 (V1.3 and later), bit 0 = DOTS
    ("IC30", "12", "N$16"), ("IC30", "13", "-MEM-RD"), ("IC30", "11", "LATCHOE#"), ("IC2", "1", "LATCHOE#"),
    ("IC27", "10", "N$16"), ("R13", "1", "N$16"),
    ("IC2", "8", "GND"), ("IC2", "7", "GND"), ("IC2", "3", "DOTS"), ("IC2", "9", "DATA3"), ("IC2", "11", "VCC"),
]

# ---- what to buy: the parts whose exact type matters (for the bill of materials) --------------------------------------
BUY = {
    "IC17": "HD68B45SP (Hitachi), the 2 MHz (B) grade as on the V4.0: the 6-dot mode gives the 6845's clock 167 ns low "
            "(../v1.3/README.md, 'The 6845's clock in 6-dot mode'), and a CPU faster than 1 MHz needs the B grade's E",
    "IC15": "IDT7134 SA or LA, 55 ns, DIP-48; or the V1.0 card's chip",
    "IC25": "2732 EPROM (MBM2732A, 450 ns, or a 2732A-25) burned with firmware/video/chargen-v13.bin; a faster part "
            "gives the 6-dot mode's 500 ns a character more room",
    "IC28": "74F163A or 74ALS163B (the V2.0 design's review R3-1: CHARCLOCK's set-up to the 74LS166 load with a 74LS163 "
            "is a few ns at worst-case delays)",
    "IC18": "74S85 (the V1.x card's; a 74LS85 also works)",
    "IC2": "74LS373 (NOT a 74LS374: its pin 11 is a clock, not LE)",
    "IC31": "ATmega328P-PU with the Arduino Uno bootloader burned (ISP) before fitting",
    "J2": "Same Sky (CUI Devices) MD-60SM, date code after 2022-03-03 (the footprint follows that layout): lay the "
          "part on the footprint before soldering",
    "F1": "Bourns MF-RHT050 (0.5 A hold, radial)",
    "J4": "1x6 pin header; a 5 V FTDI cable (TTL-232R-5V) or a 5 V FTDI Basic",
    "JP3": "1x2 pin header and one 2.54 mm shunt, left off (polled): fitted, the card may drive -INT",
    "JP2": "1x2 pin header and one 2.54 mm shunt: fitted = 8 dots (64 x 24), open = 6 dots (80 x 24)",
    "SV3": "2x4 pin header and one 2.54 mm shunt (on 5-6: the $D000 block)",
    "SV4": "1x3 pin header and one 2.54 mm shunt (1-2: the 12 MHz crystal)",
    "Y1": "16 MHz, HC-49/U, parallel resonant, 18-20 pF load (for C41 / C42 22 pF, as on an Arduino Uno)",
    "Q2": "12 MHz, HC-49/U",
    "RN2": "10k x4 BUSSED, pin 1 common, 5-pin SIP; not an isolated network",
    "C16": "47 uF electrolytic, 16 V or more, radial 6.3 mm, 2.5 mm pitch (V1.3: 10 uF)",
    "X2": "DE-9 female, right-angle PCB mount: the V1.0 card's part, or check a new one's pin pitch first - the F09HP "
          "footprint is 2.74 mm pitch, 2.54 mm between rows (most DE-9s 2.77 / 2.84 mm)",
    "J3": "RCA jack, right-angle PCB mount: the V1.0 card's part (the footprint is V1.0's)",
}
for _r, _p in PARTS.items():
    if _p[0] == "100n": BUY[_r] = "ceramic X7R, 50 V, 2.5 mm lead spacing"
    elif _p[0] == "22p": BUY[_r] = "ceramic C0G (NP0), 50 V, 2.5 mm lead spacing"
SOCKETS = "every IC in a socket (the 6845, the IDT7134, the 2732 and the ATmega at least)"


def check():
    """every pin accounted for once, no single-pin net, no two outputs on a net, an output on every net of ICs, a
    capacitor for every IC; returns the list of faults"""
    faults = []
    seen = {}
    for net, pins in NETS.items():
        for ref, pin in pins:
            if ref not in PARTS: faults.append("%s: %s is not a part" % (net, ref)); continue
            if pin not in PINS[ref]: faults.append("%s: %s has no pin %s" % (net, ref, pin))
            if (ref, pin) in seen: faults.append("%s.%s is on %s and on %s" % (ref, pin, seen[(ref, pin)], net))
            seen[(ref, pin)] = net
    for ref, pins in NO_CONNECT.items():
        for pin in pins:
            if (ref, pin) in seen: faults.append("%s.%s is on %s and in NO_CONNECT" % (ref, pin, seen[(ref, pin)]))
            seen[(ref, pin)] = None
    for ref in PARTS:
        for pin in PINS[ref]:
            if (ref, pin) not in seen: faults.append("%s.%s is not connected" % (ref, pin))
    for net, pins in NETS.items():
        if len(set(pins)) < 2: faults.append("net %s has one pin" % net)
        if net.rstrip("0123456789") in SHARED or net in SHARED: continue
        drivers = [(r, p) for r, p in pins if p.isdigit() and int(p) in OUTPUTS.get(r, ())]
        if len(drivers) > 1: faults.append("net %s has %d outputs: %r" % (net, len(drivers), drivers))
        # a net of ICs only needs an output among them (one with a connector, a resistor or the ATmega is driven from there)
        if not drivers and net not in ("VCC", "GND") and all(r.startswith("IC") and r != "IC31" for r, p in pins):
            faults.append("net %s has no output on it" % net)
    for ref in PARTS:
        if ref.startswith("IC") and ref not in OUTPUTS and ref != "IC31": faults.append("%s has no OUTPUTS entry" % ref)
        if ref.startswith("IC") and ref not in DECOUPLE.values(): faults.append("%s has no capacitor" % ref)
    for cap, ic in DECOUPLE.items():
        if PARTS[cap][2] != FP_C: faults.append("%s (bypass) is not on 2.5 mm leads" % cap)
    if sum(1 for r in PARTS if r.startswith("IC")) != NIC: faults.append("NIC is not the number of ICs")
    return faults


def read_v13():
    """../v1.3/reports/netlist.net -> ({(ref, pin): net} of its nets, {(ref, pin)} of its unconnected pins), the pins
    and parts renamed as here (C16 +/- = 1/2; PWR0 = LED1, K/A = 1/2; U$3 = J3)"""
    ren = {("C16", "+"): ("C16", "1"), ("C16", "-"): ("C16", "2"), ("PWR0", "A"): ("LED1", "2"), ("PWR0", "K"): ("LED1", "1")}
    refs = {"U$3": "J3"}
    s = open(V13_NETLIST).read()
    on, open_ = {}, set()
    for blk in re.split(r'\(net\s*\(code', s[s.index("(nets"):])[1:]:
        name = re.search(r'\(name "([^"]*)"', blk).group(1)
        for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', blk):
            k = ren.get((r, p), (refs.get(r, r), p))
            if name.startswith("unconnected-"): open_.add(k)
            else: on[k] = name
    return on, open_


def v13_compare():
    """the V1.3 part pin for pin against ../v1.3/reports/netlist.net. Every pin of a V1.3 part: on the net of V1.3's
    name, or open where V1.3 left it open (an "unconnected-" pin, a bus pin alone on its net, a pin its symbol did
    not draw), but for CHANGES. Every net of two pins or more: the same V1.3 pins. The new parts join V1.3's nets
    only on power, the data bus, -RESET, the bus pins V1.3 leaves unused (IO-ADDR0-3, -IO-RD, -IO-WR, -INT) and the
    latch's gate (N$16, -MEM-RD).
    -> (faults, the number of V1.3 pins compared)"""
    faults = []
    on, open_ = read_v13()
    here = {(r, p): n for n, pins in NETS.items() for r, p in pins}
    nc = {(r, p) for r, ps in NO_CONNECT.items() for p in ps}
    v13refs = {r for r, p in list(on) + list(open_)}
    if v13refs != (V13_PARTS | V13_REMOVED) - {"C30"}:
        faults.append("V1.3's parts %s, here %s" % (sorted(v13refs - V13_PARTS - V13_REMOVED), sorted(V13_PARTS - v13refs)))
    multi = {}
    for k, n in on.items():
        multi.setdefault(n, set()).add(k)
    n = 0
    for ref in sorted(V13_PARTS):
        for pin in PINS[ref]:
            k = (ref, pin)
            n += 1
            old = on.get(k)
            if old is not None and len(multi[old]) == 1:
                old = None                              # a bus pin alone on its net: open on V1.3
            new = here.get(k)
            if k in CHANGES:
                want_old, want_new = CHANGES[k]
                if old != want_old or new != want_new:
                    faults.append("%s.%s: V1.3 %s, here %s (the change says %s -> %s)" % (ref, pin, old, new, want_old, want_new))
                continue
            if old is None:
                if k not in open_ and k not in V13_UNDRAWN and not (ref == "X1" and k in on):
                    faults.append("%s.%s is not in V1.3's netlist" % (ref, pin))
                if new is not None and not (ref == "X1" and new == on.get(k)):
                    faults.append("%s.%s: open on V1.3, here on %s" % (ref, pin, new))
                elif new is None and k not in nc:
                    faults.append("%s.%s: open, not in NO_CONNECT" % (ref, pin))
            elif new != old:
                faults.append("%s.%s: V1.3 %s, here %s" % (ref, pin, old, new))
    shared_ok = {"VCC", "GND", "-RESET", "IO-ADDR0", "IO-ADDR1", "IO-ADDR2", "IO-ADDR3", "-IO-RD", "-IO-WR", "-INT",
                 "N$16", "-MEM-RD", "LATCHOE#"} | \
                {"DATA%d" % i for i in range(8)}
    for net, pins in NETS.items():
        v13 = {(r, p) for r, p in pins if r in V13_PARTS}
        new = {(r, p) for r, p in pins if r not in V13_PARTS}
        if v13 and new and net not in shared_ok:
            faults.append("net %s: new parts %s on a V1.3 net" % (net, sorted(new)))
        if net in multi and len(multi[net]) > 1:
            gone = {k for k in multi[net] - v13 - set(CHANGES) if k[0] not in V13_REMOVED}
            if gone: faults.append("net %s: V1.3's pins %s missing" % (net, sorted(gone)))
    return faults, n


def key_check():
    """KEY against NETS: -> the faults"""
    here = {(r, p): n for n, pins in NETS.items() for r, p in pins}
    return ["%s.%s on %s, want %s" % (r, p, here.get((r, p)), want) for r, p, want in KEY if here.get((r, p)) != want]


if __name__ == "__main__":
    f = check()
    ics = sum(1 for r in PARTS if r.startswith("IC"))
    print("%s %s: %d parts (%d ICs), %d nets, %d pins on nets" % (CARD, REV, len(PARTS), ics, len(NETS),
                                                                 sum(len(p) for p in NETS.values())))
    for x in f: print("  " + x)
    print("check: %s" % ("%d faults" % len(f) if f else "every pin accounted for, no net with one pin, no two outputs on "
                                                       "a net, an output on every net of ICs, a capacitor for every IC"))
    g, n = v13_compare()
    for x in g: print("  " + x)
    print("V1.3 part: %s" % ("%d faults" % len(g) if g else "%d pins of %d parts as in ../v1.3/reports/netlist.net but "
                             "for %s" % (n, len(V13_PARTS), ", ".join("%s.%s %s -> %s" % (r, p, o or "(none)", w or "open")
                                                                      for (r, p), (o, w) in CHANGES.items()))))
    k = key_check()
    for x in k: print("  " + x)
    print("key connections: %s" % ("%d faults" % len(k) if k else "%d as the design note has them" % len(KEY)))
    raise SystemExit(1 if f or g or k else 0)
