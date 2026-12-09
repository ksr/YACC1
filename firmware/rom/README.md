# firmware/rom

- `shipped/rom` — the 8K image for the memory card's 28C64: BASIC at $E000 (`basic.img`) followed by the monitor at
  $F000 (`monitor.img`), built with `makerom`; reproducible from source (`tools/verify_firmware.py`). **2026-09-22: this
  is the rebuild with the monitor's G command fixed (`JSRUR R7`, was `BRVR R7`); **burned 2026-09-23 (the afternoon build below) and booting on the machine.** Before that the chip held
  the 2021 build, captured with the bus tester 2026-09-18: `eprom-captured-2026-09-18.bin/.hex` (byte-identical to
  the 2021 sources). Burn `shipped/rom`, then re-capture and compare (`tests/memory/rom_verify.py`).
- **2026-09-25: `shipped/rom` and `rom.bin` are `ROM 2026-09-25` — NOT BURNED.** The monitor gains the video unit
  (`docs/programming/MONITOR.md` section 11): the $D000 probe at reset (`VIDEO CARD FOUND` in the banner), a screen
  driver, CHAROUT/UARTOUT mirroring while `VIDMIR` ($0FF1) is set (off at reset: `VIDAUTO EQU 0`), the `V` command,
  the video entry `JSR vidctl / RET` at $FFBC below the full vector table, variables at $0FF0-$0FF7; to make room the
  help text is shorter and six never-called routines and the T-menu's help strings are gone. BASIC is unchanged.
  Monitor half 3,947 of 4,096 bytes (149 free: $FF15-$FF8F and $FFA2-$FFBB). **MD5 (rom.bin)
  3ebc67898f70d319853fe42abdfd2cb9**; `tools/verify_firmware.py`: FIRMWARE VERIFIED. The chip in the machine is still
  `ROM 2026-09-23` (d2d7b027, below), and everything else in the tree still works with it: Y1/OS's `video` command
  says that ROM has no driver. Burn the new one when ready; afterwards $FFBC reads $04 (the old chip: $FF).
- **2026-10-07: `shipped/rom` and `rom.bin` are `ROM 2026-10-07` — BURNED the same day** (with the TL866II+ (`minipro -p AT28C64B -u -P -w`: erase, write, verify OK, software data protection on) and read back identical; the chip was once fitted reversed and powered that day - afterwards its pin test passed, a second burn verified and the read-back was identical, so it is in service). **Re-burned 2026-10-08 with the 2026-10-08 layout** (MD5 122f1a937f23db61c2b53893613375e6): in the first build the new code had shifted most of BASIC by 13-20 bytes, and on the machine `LIST` then showed line 20 of `10 L=0 / 20 C=0` as 18452; with every routine back at its ROM 2026-09-23 address it lists 20 (`firmware/basic/README.md`). The 2026-09-25 monitor (the video
  unit above, unchanged but for the banner date) and BASIC with its line input fixed (`firmware/basic/README.md`):
  backspace and DEL take back a character, lower case is accepted (letters outside `"..."` are stored in upper
  case), and a character no token starts with gives `SYNTAX ERROR` instead of an endless loop. BASIC half 3,983 of
  4,096 bytes. **MD5 (rom.bin) 122f1a937f23db61c2b53893613375e6** (the 2026-10-08 layout, below; the first 2026-10-07 build was 3a4ff07923bff1cf752a5f67c9df3526); `tools/verify_firmware.py`: FIRMWARE VERIFIED.
  **The chip in the machine is an Atmel AT28C64B** (its marking, 2026-10-07). Burn with the TL866II+ and minipro
  (`brew install minipro`; it warned firmware 04.2.86 against the 04.2.132 it expects, and worked):
  `minipro -p AT28C64B -u -P -w firmware/rom/shipped/rom.bin` - `-u` lifts the software data protection before
  writing, `-P` sets it again afterwards, so on the machine a store into $E000-$FFFF is ignored by the chip (review M2: the v1.3
  card had no write-protect jumper; the memory card v2.0 in the machine since 2026-11-09 also has JP3, on 2-3 = ROM
  write-protected, `docs/system/MACHINE.md`). Nothing in the tree writes the ROM in place. Then read back and
  compare: `minipro -p AT28C64B -r /tmp/rb.bin && cmp /tmp/rb.bin firmware/rom/shipped/rom.bin`.
- **2026-10-22: `shipped/rom` and `rom.bin` were `ROM 2026-10-22` — never burned; superseded by `ROM 2026-11-30`** (the chip holds `ROM 2026-10-21`,
  MD5 68b584fc04885ac6abbfc26a96548696). The video geometry from the card: at reset, after the probe, `vmode` reads
  the JP1 latch at $D801 - bit 2 = 1 the V1.0-V1.2 card (80 x 24, the 11.0592 MHz table as before), bit 2 = 0 a V1.3
  card, its DOTS jumper on bit 0 (open: 80 x 24, 126/80/98/10; fitted: 64 x 24, 94/64/75/8, both 12 MHz). The columns
  are a variable (`VCOLSV` $0FF8, the scroll count `VSCRLN` $0FF9); `V S` ends with `COLS 50` / `COLS 40`. CHAROUT mirrors only
  while `VIDPRES` is exactly 1 (it tested non-zero: RAM no reset has set reads $FF on the emulators, which turned the
  mirror on with the new variables unset - `tests/ucemu`'s boot images). The monitor half grew 119 bytes (3,947 ->
  4,066; 30 free: $FF8C-$FF8F and $FFA2-$FFBB); its routines after the video driver
  moved, the vectors at $FFBC-$FFFF are where they were (their targets changed); BASIC unchanged. **MD5 (rom.bin)
  ffee916318157f829a75cba09e6b2139**; `tools/verify_firmware.py`: FIRMWARE VERIFIED. On the card in the machine fit a
  jumper on **JP1 pins 3-4** first (VCC to the latch's 3D: bit 2 held at 1; open it floats). Burn and compare:
  `minipro -p AT28C64B -u -P -w firmware/rom/shipped/rom.bin`, then
  `minipro -p AT28C64B -r /tmp/rb.bin && cmp /tmp/rb.bin firmware/rom/shipped/rom.bin`. Until it is burned the bus
  tester's ROM checks report the chip as differing: pass `--rom` with the burned image (`git show cb5463f:firmware/rom/shipped/rom.bin`).
- **2026-11-30: `shipped/rom` and `rom.bin` are `ROM 2026-11-30` — NOT BURNED** (built on the branch
  `design/video-v1.4-sw`, on main since the merge `7e97efc4`; the chip holds `ROM 2026-10-21`, MD5 68b584fc04885ac6abbfc26a96548696). The console input
  takes the video card V1.4's PS/2 keyboard (`hardware/cards/video/kicad/v1.4/README.md`: the V1.3 with the V4.0's
  keyboard on the I/O ports PD / PE): `kbst` returns 1 when a card was found at reset (`VIDPRES` = 1), its latch at
  $D801 reads bit 2 = 0 and bit 3 = 0 (a V1.4) and IN PD reads FULL with bits 7..3 = 0; `const`, `uartin` and
  `uartinne` take that key (IN PE, CR made LF) before the UART (`docs/programming/MONITOR.md` section 11, "The V1.4
  keyboard"). A V1.0-V1.3 card with JP1 5-6 open (latch bit 3 = 1), or no card: PD and PE are never read, and the console is the
  UART as before. A V1.3 with a jumper on JP1 5-6 reads bits 3..2 = 00 as a V1.4, so the ROM reads PD; the guard (IN
  PD AND $F9 must be 1) does not take the floating $FF for a key. Room: `kbst`
  (26 bytes) fills the gap $FFA2-$FFBB between the interrupt routine and the video entry; in the body `uartin`'s
  machine path became a `JSR` into `uartinne`'s (the same wait, read and CR-to-LF), which paid for the keyboard in
  `const` and `uartinne` but for 1 byte. Monitor half 4,093 of 4,096 bytes (3 free: $FF8D-$FF8F); the code after
  `consthw` ($F332) moved up 6 bytes as far as `uartin` ($FA7D), `uartinne` down 9 ($FA8C), and from `blink` ($FAAE)
  on it is 1 byte higher than before; the vectors at $FFBC-$FFFF are where they were (the
  targets of UARTIN, UARTOUT/CHAROUT and UARTINNE changed, CONST's did not); BASIC unchanged. **MD5 (rom.bin)
  a213faebcfd5a4015b974dbe2c4abbbe**; `tools/verify_firmware.py`: FIRMWARE VERIFIED. On the V1.0 card in the machine
  the jumper on JP1 pins 3-4 (bit 2 held at 1) also keeps the keyboard off, whatever its open bit 3 reads. Burn and
  compare: `minipro -p AT28C64B -u -P -w firmware/rom/shipped/rom.bin`, then
  `minipro -p AT28C64B -r /tmp/rb.bin && cmp /tmp/rb.bin firmware/rom/shipped/rom.bin`.
- **2026-10-21: `shipped/rom` and `rom.bin` were `ROM 2026-10-21` — burned 2026-10-21 on the T48 (`minipro -p AT28C64B -u -P -w`, verify OK, read back and `cmp` identical).** The monitor's video unit at the
  timing proven on the card that day with the CPU out: `vcrtab` R0..R9 = 116, 80, 94, 9, 31, 6, 24, 27, 0, 7 for the
  11.0592 MHz crystal and IC28's ÷ 6 (was 126, 80, 98, 10, 31, 6, 24, 28 for an assumed 10 MHz ÷ 5) - 15.75 kHz /
  60.1 Hz, 80 x 24 with even margins on a TV-rate monitor - and the banner date. Same size, no address moves: 6 bytes
  differ from `ROM 2026-10-07`; BASIC unchanged. **MD5 (rom.bin) 68b584fc04885ac6abbfc26a96548696**; a first build
  that day for a 9 MHz crystal (`VCOLS` 64, 94, 64, 75, 8, ...; MD5 8b5f778f8371e3e87c70fdc9e9425435) was never burned;
  `tools/verify_firmware.py`: FIRMWARE VERIFIED. Burn and compare:
  `minipro -p AT28C64B -u -P -w firmware/rom/shipped/rom.bin`, then
  `minipro -p AT28C64B -r /tmp/rb.bin && cmp /tmp/rb.bin firmware/rom/shipped/rom.bin`. Until it is burned,
  `tests/memory/memory_status.py` reports the chip's ROM as different from the tree's: give it the burned image with
  `--rom` (`git show bd6a620:firmware/rom/shipped/rom.bin > /tmp/rom-2026-10-07.bin`).
- `shipped/rom.bin` — the same image as a flat 8,192-byte file for a chip programmer (Visual Minipro / minipro, device
  28C64): `python3 tools/img2bin.py firmware/rom/shipped/rom firmware/rom/shipped/rom.bin --base 0xE000 --end 0x10000 --fill 0xFF --size 8192`.
  Offset 0 = $E000; bytes the sources never write are $FF like a blank part. Checked 2026-09-22: its BASIC half is
  byte-identical to the chip capture, the monitor half differs (the new monitor: G fix, CF driver, O command, four
  new vectors). **Rebuilt 2026-09-23** (still not burned): a fifth vector, `UARTINNE` at $FFFC (console byte without
  echo, for Y1/OS's CONIN syscall; `firmware/abi/README.md`), so the table now ends exactly at $FFFF and the old
  end-label byte is gone. **Rebuilt again 2026-09-23 afternoon** (still not burned): the `:` Intel-hex loader
  (`tools/monload.py` on the host) and the banner `YACC 2020: HELLO WORLD  ROM 2026-09-23`, so the build date shows at
  power-up. MD5 d2d7b027e7c6951d7dd93412a8fd9cd8 (earlier: a42ea1ef… the morning build, 33efa63d… 2026-09-22);
  that build was burned and boots, and it is the current image again: a 2026-09-23 evening rebuild (`ROM 2026-09-23B`,
  CF on P4/P5 for an I/O card v2.0) was withdrawn on 2026-09-24, when the CF interface moved to the memory card and back
  to ports P8/P9. The chip in the machine matched `shipped/rom.bin` byte for byte until the 2026-09-25 rebuild
  above (`git show 65851b0:firmware/rom/shipped/rom.bin` is its image).
  **Telling a chip apart**: the banner's date; failing that, $FFEC (`04` = a 2026 build, `00` = the 2021 chip) and
  $FFFC (`04` = 2026-09-23 or later). The exact vector bytes change with every monitor edit, so they are not quoted.
- `builds/2021-09-02-3bcacf3-not-working/rom` — the git-HEAD build, never burned.
- `makerom` — `awk` drops the last line of basic.img, then concatenates monitor.img.
