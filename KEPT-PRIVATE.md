# Kept out of this public copy
This repository is the public copy of YACC1-D, made by `tools/public/export.py` from commit 77aa8556 of the private working repository, without its history. These files and folders of that commit are not in it.

## Other people's work

Where to get it; put it back at the same path to use it.

- tcbasic, Thomas Cort's small BASIC interpreter in C (GPL-3.0), used for the gen-1 machine.
  Where: https://github.com/tcort/tcbasic.
  Path: `archive/gen1-2015-2018/YACC1A/tinyBasic/tcbasic-master/`

- Tom Pittman's Tiny Basic IL interpreter in C (tb.c, 2004), with its output and a Mac build; no licence that allows republishing it.
  Where: http://www.ittybittycomputers.com/IttyBitty/TinyBasic/.
  Path: `archive/superseded-revisions/snapshot-2020-08-orig/Software/TinyBasicC/`

- ControlP5 2.2.6, Andreas Schlegel's GUI library for Processing (LGPL-2.1), used by the gen-1 front-panel sketch.
  Where: https://github.com/sojamo/controlp5.
  Path: `archive/gen1-2015-2018/YACC1A1/Processing/libraries/controlP5/`

- RC/asm 2.2, Michael H. Riley's table-driven cross assembler, and its YACC1 port (the YACC1 instruction table yacc1.def, the port's changes, the 2020 stages of the port); no licence that allows republishing it. The firmware's sources and images are in the copy; building them from source needs the assembler. The YACC1's own assemblers, /bin/asm (os/commands-asm/asm.asm) and its C twin os/commands/asm.c, are in the copy and take the same dialect.
  Where: Michael H. Riley's RC/asm 2.2 (as distributed with his 1802 tools; ask its author).
  Paths: `software/assembler/`, `archive/superseded-revisions/assembler-port-2020/`

- other people's Eagle libraries (Adafruit, SparkFun, Dangerous Prototypes, element14, JNHuaMao, Wicked Device, an RGB LED library); the boards' .sch/.brd files hold the parts they use, so the designs open without them.
  Where: https://github.com/adafruit/Adafruit-Eagle-Library, https://github.com/sparkfun/SparkFun-Eagle-Libraries, and each library's own publisher.
  Paths: `hardware/libraries/eagle/Libraries/`, `archive/gen1-2015-2018/YACC1A1/eagle/Libraries/SparkFun-Eagle-Libraries-master/`, `archive/gen1-2015-2018/YACC1A1/eagle/Libraries/dp_devices.lbr`, `archive/gen1-2015-2018/YACC1A1/eagle/Libraries/E14_Arduino.lbr`, `archive/gen1-2015-2018/YACC1A1/eagle/Libraries/JNHuaMao.lbr`, `archive/gen1-2015-2018/YACC1A1/eagle/Libraries/led_rgb.lbr`, `archive/gen1-2015-2018/YACC1A1/eagle/Libraries/wicked-device.lbr`

- a Logisim 7400-series library marked Copyright 2005 Technological Services Company (the 74x library beside it is public domain and is in the copy).
  Where: its publisher.
  Path: `archive/gen1-2015-2018/YACC1A1/Simulation/Libraries/7400-series-rev1.circ`

## This project's own files

- `CLAUDE.md`: the working notes for Claude sessions.
- `.github/workflows/website.yml`: the website is built and published from the private repository, as System-5's is from elf: it dates each page by its last commit, which a copy without history does not have.
- `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/ROM ZSelect.circ`: a Logisim file of a built card's design that holds a home folder's path; kept unchanged in the private repository.
- `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/fab/Memory V1_2025-06-27.zip`: a fab record of a built card (the gerbers or the order archive sent to the fab) that holds a home folder's path or an old e-mail address; kept unchanged in the private repository.
- `hardware/cards/memory/eagle/v1.3/fab/jlcpcb-order-2000765A-Y42.zip`: a fab record of a built card (the gerbers or the order archive sent to the fab) that holds a home folder's path or an old e-mail address; kept unchanged in the private repository.
- `hardware/cards/alu/eagle/deprecated/v3.0-2layer/fab/alu4_2020-06-14.zip`: a fab record of a built card (the gerbers or the order archive sent to the fab) that holds a home folder's path or an old e-mail address; kept unchanged in the private repository.
- `hardware/cards/register/eagle/deprecated/v1.0/fab/jlcpcb-order-2000765A-Y6.rar`: a fab record of a built card (the gerbers or the order archive sent to the fab) that holds a home folder's path or an old e-mail address; kept unchanged in the private repository.
