# firmware/video

`chargen.bin` — a 2732 (4K) character-generator image for the video card V1.0's IC25, written by
`python3 tools/vidsim.py chargen` (2026-10-10). A 2513-style set of 64 characters (codes 00-1F = `@A..Z[\]^_`, 20-3F =
space `!"#..?`, so a byte's bits 0-5 = the ASCII code's), 5x7 dots in an 8-row cell, laid out for the card's wiring:
address = code x 8 + row (the code on A3..A8 from IC23, the row on A0..A2 from the 6845's RA0..2), the five dots in
D7..D3 with D7 the leftmost (the 74LS166 shifts H = D7 out first), D2..D0 and everything above $1FF zero. For when the
fitted EPROM is blank or holds a foreign set (read it first: `minipro -p 2732A@DIP24 -r chargen-read.bin`, and draw it with
`tools/vidsim.py ... --chargen chargen-read.bin`). Burn with `minipro -p 2732A@DIP24 -w firmware/video/chargen.bin`.
`docs/procedures/VIDEO-BRINGUP.md` phase 0.

`chargen-v13.bin` (2026-10-22) — the EPROM for the v1.3 design (`hardware/cards/video/kicad/v1.3`) and the V1.4
(`hardware/cards/video/kicad/v1.4`, 2026-11-30: the v1.3's character path unchanged, DOTS on A10), written by
`python3 tools/vidsim.py chargen --card v1.3`: two fonts selected by A10, which v1.3 wires to the DOTS jumper. $000-$1FF
the 8-dot font (DOTS fitted): 7x7 glyphs drawn for the card, a glyph row in D7..D1 with D7 the leftmost, D0 = 0 (the gap
column; v1.3's 74LS166 loads all eight bits); $400-$5FF the 6-dot font (DOTS open): the same 5x7 glyphs as
`chargen.bin`, D7..D3, D2..D0 = 0. Same 2513 order and code x 8 + row addressing; the rest zero. Not burned (no v1.3
or V1.4 board exists). `tests/video/overlay_check.py` checks that this file is what the tool writes.

`chargen-v40.bin` (2026-11-14) - the character generator of the V4 card (`hardware/cards/video/kicad/v4.0`, IC18, an
**AT28C64B-15**, 8K): 256 characters of 8 x 16 dots and, for each, its cursor form. Written by
`python3 tools/vidsim.py chargen --card v4` from **Terminus Font's bold 8 x 16** (`upstream/terminus-font-4.49.1/`:
the font's own file and its licence, the SIL Open Font License 1.1; the image, made from the font, is under the same
licence). The font was chosen 2026-11-14 from seven drawn as the card's screen: two-dot strokes, and `0 O`, `1 l I |`,
`5 S` told apart.

- **Address** = flag x 4096 + code x 16 + line: A3..0 the 6845's RA3..0, A11..4 the code from the text RAM, A12 the
  cursor flag. Bit 7 of a byte is the left-hand dot. All eight dots of a cell are shown and the rows touch, so lines
  and blocks join from cell to cell.
- **$20-$7E**: ASCII, lower case with it; the ROM driver stores characters as they come. **$7F** blank.
- **$00-$1F** (the driver acts on control codes and stores none, so these places are free for a program that writes
  the text RAM itself): $00 blank; $01-$0B the lines of a frame (horizontal, vertical, the four corners down-right,
  down-left, up-right, up-left, the four tees right, left, down, up, the cross); $0C-$0F the quarters upper left,
  upper right, lower left, lower right; $10 the upper half, $11 the left half, $12 the diagonal pair (upper left and
  lower right); $13 light shade, $14 medium shade; $15-$18 arrows left, up, right, down; $19-$1F bullet, degree,
  plus-minus, micro, pi, ohm, divide.
- **$80-$FF**: the same 128 inverted - **inverse video is code + $80** (the text RAM has no attribute bits). So $A0
  is a solid cell, and the blocks' inverses complete the set: with $0C-$12, their inverses, the space and $A0, all
  sixteen patterns of a cell cut in 2 x 2 (160 x 50 blocks on the screen); $93 is the dark shade.
- **$1000-$1FFF, the cursor's forms**: every glyph inverted, shown on the scan lines the 6845's R10 / R11 name (the
  ROM's table: lines 14-15, an underline, blinking). The form of code c is the glyph of code c XOR $80.

`python3 tools/vidsim.py testcard --card v4 --png card.png` draws the card's test card with it (`--raster`: in the
monitor's 480 lines). Burn it like the ROM: `minipro -p AT28C64B -u -P -w firmware/video/chargen-v40.bin`, then read
back and compare. The chip can be burned again: another font, or other glyphs in $00-$1F, is a new image and no change
to the card. Not burned (no V4 board exists). `tests/video/overlay_check.py` checks the file.

## The card's own EPROM (read 2026-10-18)

`chargen-read.bin` is IC25 as found, read twice with the TL866II+ (`minipro -p 2732A@DIP24 -r`, MD5
bb67b3db2664e64437f5ab180bb9fb77, both reads identical). It holds a full 128-character ASCII set: address = ASCII code x
8 + row, 5x7 glyphs with a blank top row, dots in D7..D3 with D7 the leftmost - the dot order this card's 74LS166
expects - in $000-$3FF ($000 the control codes, blank; $100 space..`?`; $200 `@`, `A`..`Z`, `[\]^_`; $300 lower case);
$400-$FFF are blank ($FF).

The card wires only VDATA0..5 to A3..A8 and grounds A9-A11, so it reaches $000-$1FF of this chip: blank control codes
and space..`?`. **Every letter (and `@[\]^_`) is at $200-$2FF, out of reach**: with this EPROM the card shows digits
and punctuation and leaves letters blank (the ROM driver stores `A` as code $01). `tools/vidsim.py run
tests/video/asm/testcard.img --chargen firmware/video/chargen-read.bin --png card.png` draws it.

`chargen-remapped.bin` is the same font in the card's layout: codes 00-1F = the chip's $200-$2FF (`@A..Z[\]^_`), codes
20-3F = its $100-$1FF (space..`?`), the rest zero - a 2513-style set in the original shapes. Burn it into a 2732A (a
blank one, or another chip after UV erasing; keep the original as found):

```bash
minipro -p 2732A@DIP24 -w firmware/video/chargen-remapped.bin
```

`chargen-remapped.hex` is the same 512 bytes as Intel hex (32 data records of 16 bytes from $0000, CR LF line ends)
for programmers whose software takes hex, e.g. Batronix Prog-Express: the bytes above $01FF are left to the
programmer's blank value, which the card never reads.

**Burned 2026-10-20** into a Fujitsu MBM2732A on an XGecu T48 (firmware 00.1.03) with minipro 0.7.4:

```bash
minipro -p MBM2732A@DIP24 -o vpp=21 -o pulse=1000 -w firmware/video/chargen-remapped.bin
```

17 s, minipro's verify OK, two read-backs identical to the image (MD5 99914414a8ea6b8a17b751795e2e183b). The pulse
matters: with the same 21 V, minipro's default 200 µs and a 50 ms pulse both left the chip blank; 1 ms (the "intelligent"
programming pulse) took every byte. A second MBM2732A burned the same way the same day (identical read-back): a spare. The original chip (`chargen-read.bin`, the ELF's `gr2`) is kept as found.

Burning (2026-10-18): a TL866II+ cannot program the NMOS-era parts at hand - a Fujitsu MBM2732A and a National
NMC27C32Q (no B) both stayed blank after every attempt (minipro's profiles give them 18 V; they need about 21 V; the pin
test passed). Parts it can program: an NMC27C32B(Q) (13 V), an AT28C16 EEPROM (5 V); or a 21 V programmer.

The alternative, keeping the chip and reaching its letters, would take VDATA6 to A9 through a latch beside IC23 (which
has no free flip-flop) - a board change, not a wire.
