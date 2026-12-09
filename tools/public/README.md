# The public copy of YACC1-D

YACC1-D has two repositories (decided 2026-11-28, "a fresh public copy"):

| | | |
|---|---|---|
| YACC1-D | private | the working repository: every change is made here, with the history and the notes for Claude sessions (`CLAUDE.md`) |
| ksr/YACC1 | public | this repository's publishable files, made by `export.py` from a YACC1-D commit, with no history of its own |

Third-party files without a licence to pass them on, and files with personal data, are in neither: they are in the
private repository `private-resources`, beside them, under `YACC1-D/` (`tools/private_files.txt` lists them). The
public repository is `github.com/ksr/YACC1` (named 2026-11-28); the copy is made in the local folder
`~/Developer/YACC1-public`, and the GitHub repository is created and pushed to by hand.

**Its history was started again on 2026-12-09**, as System-5's was the day before: 15 of its 18 commits (2026-11-28
to 12-02) held a personal email address as author and committer. `ksr/YACC1` was deleted on GitHub and made again,
public, with the same name and description, holding one commit, `52aa413` (the export of YACC1-D `e9b15e76`, no-reply
author, the same 20 paths left out, the scan clean). A force-push was not used: it would have left the old commits
reachable by their hashes. Locally, `../YACC1-public` is the new repository (origin set, the export's marker in
`.git/`); the old one is `../YACC1-public-old-history`, kept with no remote until it is no longer wanted. A clone of
the old repository on another Mac does not pull from the new one (the histories are unrelated): clone it again.
Exports carry on as below, each a commit on top of `52aa413`, with the repository-local `user.email` set to the
GitHub no-reply address.

## Making and updating it

    python3 tools/public/export.py                                         scan only
    python3 tools/public/export.py --out ../YACC1-public                   write ../YACC1-public (git init the first time)
    python3 tools/public/export.py --out ../YACC1-public --commit "..."    and commit there
    python3 tools/public/export.py --choices                               the choices and their settings
    python3 tools/public/export.py --set rcasm=in ...                      one run with a choice changed

Then, after a look at what changed (`git -C ../YACC1-public show --stat`), the copy is pushed by hand. `export.py`
works from a commit (default `HEAD`), so commit in YACC1-D first; it never pushes and never creates a repository
anywhere but the `--out` folder. A full run takes about ten minutes, most of it the text recognition; `--no-ocr` is
for trying a change, never for a copy to publish. It needs `../private-resources` beside the tree (the private
patterns of the scan) and macOS with the Xcode command-line tools (`swift`: the PDFs' text and the OCR).

What it does:

- takes every file of the commit except `CLAUDE.md` and `.github/workflows/website.yml` (the website is built and
  published from YACC1-D: it dates every page by its last commit, which the copy has none of);
- leaves out each group the choices set to `out` (below), writes `KEPT-PRIVATE.md` at the copy's root listing every
  path left out, why, and where other people's work can be had, ends every Markdown document of the copy that names
  a left-out path with a note pointing there, and drops the lines of `tools/privacy_allow.txt` whose file is not in
  the copy;
- scans the result and stops on any finding: `tools/privacy_check.py`'s patterns (home-folder paths of Mac, Windows
  and Linux, `/private/tmp`, and the private patterns: an address, old e-mail addresses, a licence serial, the
  Macs' login names) and elf's (System-5's) scans: secrets (private keys, tokens, passwords), e-mail addresses,
  phone numbers, reserved-rights and do-not-distribute notices, a GPS position, a camera, a capture date or a time-zone offset in a picture's Exif or XMP data, text in a picture's metadata, a
  file over 50 MB. It reads every file, every member of a zip (and of a zip in a zip, and the zip-format documents:
  .xlsx, .docx, Keynote with its compressed .iwa parts, .jar), .rar/.7z/.tar/.tgz/.gz/.Z contents, UTF-16 text,
  each PDF's compressed streams, each PDF's text as a reader shows it, and the text macOS's Vision recognises in
  every PDF page and picture (a footer Eagle draws as lines, a screen in a photo). A finding checked by hand and
  kept is listed in `ALLOW` with the reason; a finding is printed with what matched, except a private pattern's,
  which is printed by its label only;
- makes the output folder hold exactly that tree. It refuses a folder it did not create itself (the mark is a file
  in the folder's `.git/`).

## The choices (2026-11-28)

| Choice | Setting | What |
|---|---|---|
| `pending` | out | the five files `tools/privacy_allow.txt` marks PENDING, which hold a home folder's path or an old e-mail address: four fab records of built cards (memory V1.3's two gerber/order zips, ALU V3.0's gerber zip, the register V1.0's JLCPCB order archive) and a Logisim file of the memory V1.3's design (`ROM ZSelect.circ`). They stay unchanged in YACC1-D |
| `tcbasic` | out | Thomas Cort's tcbasic (GPL-3.0), gen-1 |
| `tinybasic-il` | out | Tom Pittman's Tiny Basic IL interpreter (no licence to pass it on) |
| `controlp5` | out | ControlP5 2.2.6 for Processing (LGPL-2.1), gen-1 |
| `rcasm` | out | Michael H. Riley's RC/asm 2.2 and its YACC1 port, `software/assembler/` (no licence to pass it on). Building the firmware from source needs it |
| `eagle-libs` | out | other people's Eagle libraries (Adafruit, SparkFun and others); the designs hold the parts they use |
| `logisim-7400` | out | a Logisim library marked Copyright 2005 Technological Services Company |
| `arduino-libs` | in | Adafruit_MCP23017 1.1.0 (BSD) and extEEPROM 3.4.1 (GPL-3.0), which the sketches are built with |
| `ekermit` | in | E-Kermit 1.8 (revised 3-clause BSD), which `/bin/kermit` is built from |
| `ubasic` | in | Adam Dunkels' uBASIC (revised 3-clause BSD), which the assembly BASIC was ported from |

The first seven are left out of the public copy as System-5 leaves out its third-party code; the last three carry a
licence that lets them be passed on with it, and the build needs them (kept in, 2026-11-28). In YACC1-D all of them stay where they are.

The home page's photo is `media/system1-cropped.jpeg`: the cards, cut from the photo of the whole bench (kept in
private-resources: its Mac screen shows a login name), saved without EXIF data (no camera, date or position).

---
*Public copy: `.github/workflows/website.yml`, `CLAUDE.md`, `hardware/cards/memory/eagle/deprecated/v1.3-do-not-use/ROM ZSelect.circ`, `software/assembler/` named in this document are kept in the private repository and not in this copy (`KEPT-PRIVATE.md` at the copy's root says why and where to get other people's work).*
