#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""Make the public copy of YACC1-D: one commit of its publishable files, with no history (2026-11-28).

    python3 tools/public/export.py                                  build the copy in a temporary folder and scan it
    python3 tools/public/export.py --out ../YACC1-public            ... and make ../YACC1-public hold exactly that copy
    python3 tools/public/export.py --out ../YACC1-public --commit "message"      ... and commit it there
    --ref COMMIT        the commit to copy (default HEAD: nothing uncommitted is ever published)
    --set NAME=VALUE    change one of CHOICES below for this run (e.g. --set rcasm=in); --choices lists them
    --no-ocr            skip the text recognition of PDF pages and pictures (minutes); a copy to publish needs it

YACC1-D stays the private working repository, with its history and Claude's notes (CLAUDE.md). The public copy is
made from a commit, as System-5 is made from elf (elf's tools/public/export.py, whose scans are reused here):

1. The commit's files (git archive), minus PRIVATE and minus each group that CHOICES leaves out (the third-party
   code, the files waiting for a decision). What was left out is listed in a KEPT-PRIVATE.md the copy gets at its
   root, with where each third-party work can be had; every Markdown document of the copy that names a left-out
   file or folder ends with a note pointing there; tools/privacy_allow.txt loses the lines of files not in the copy.
2. The scan, of every file, every member of a zip (.zip and the zip-format documents, a zip inside a zip), of a
   .rar/.7z/.tar/.tgz/.gz/.Z and of a Keynote .iwa (tools/privacy_check.py's readers), of UTF-16 text, of each
   PDF's compressed streams, of each PDF's text as a reader shows it, and (unless --no-ocr) of the text macOS's
   Vision recognises in every PDF page and picture (glyph text, a screen in a photo):
     - tools/privacy_check.py's patterns: home folders (/Users/, C:\\Users\\, /home/<name>/), /private/tmp, and the
       private ones in ../private-resources/YACC1-D/privacy-patterns.txt (the export refuses to run without them);
     - elf's: secrets (private keys, tokens, passwords), e-mail addresses, phone numbers, reserved-rights and
       do-not-distribute notices, a GPS position, a camera, a capture time or a time-zone offset
       (Exif or XMP) or other text in a picture's metadata, a file over 50 MB.
   Any finding stops it, unless ALLOW names it with the reason it was checked and kept. A finding is printed with
   the text that matched, except where that text matches a private pattern: then only its label.
3. With --out, the folder is made to hold exactly the copy (git init -b main on first use, and a mark in its .git
   that this program made it); a folder it did not make is refused. With --commit, it is committed there. The
   program never pushes and never creates a repository anywhere else.
"""
import argparse, io, os, re, shutil, subprocess, sys, tarfile, tempfile, zipfile, zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import privacy_check as pc                                     # noqa: E402

MARK = "yacc1-public-export"            # in the output's .git/: this program made that folder and may empty it
NOTE = "KEPT-PRIVATE.md"

PRIVATE = [                             # never in the public copy
    ("CLAUDE.md", "the working notes for Claude sessions"),
    (".github/workflows/website.yml", "the website is built and published from the private repository, as "
     "System-5's is from elf: it dates each page by its last commit, which a copy without history does not have"),
]

# Third-party work: each group in or out of the copy. tcbasic, Tiny Basic, ControlP5, RC/asm and the Eagle libraries
# are left out of the public copy, as System-5 leaves out its third-party code (2026-11-28). The groups after those
# carry a licence that allows passing them on and are in unless that is changed (the build needs E-Kermit, uBASIC and the Arduino
# libraries). In the private repository they all stay where they are. KEPT-PRIVATE.md says where each left-out one
# can be had. A group: (default, paths, what it is, where to get it).
THIRD_PARTY = {
    "tcbasic": ("out", ["archive/gen1-2015-2018/YACC1A/tinyBasic/tcbasic-master/"],
                "tcbasic, Thomas Cort's small BASIC interpreter in C (GPL-3.0), used for the gen-1 machine",
                "https://github.com/tcort/tcbasic"),
    "tinybasic-il": ("out", ["archive/superseded-revisions/snapshot-2020-08-orig/Software/TinyBasicC/"],
                     "Tom Pittman's Tiny Basic IL interpreter in C (tb.c, 2004), with its output and a Mac build; "
                     "no licence that allows republishing it",
                     "http://www.ittybittycomputers.com/IttyBitty/TinyBasic/"),
    "controlp5": ("out", ["archive/gen1-2015-2018/YACC1A1/Processing/libraries/controlP5/"],
                  "ControlP5 2.2.6, Andreas Schlegel's GUI library for Processing (LGPL-2.1), used by the gen-1 "
                  "front-panel sketch", "https://github.com/sojamo/controlp5"),
    "rcasm": ("out", ["software/assembler/", "archive/superseded-revisions/assembler-port-2020/"],
              "RC/asm 2.2, Michael H. Riley's table-driven cross assembler, and its YACC1 port (the YACC1 instruction "
              "table yacc1.def, the port's changes, the 2020 stages of the port); no licence that allows republishing "
              "it. The firmware's sources and images are in the copy; building them from source needs the assembler. "
              "The YACC1's own assemblers, /bin/asm (os/commands-asm/asm.asm) and its C twin os/commands/asm.c, are "
              "in the copy and take the same dialect",
              "Michael H. Riley's RC/asm 2.2 (as distributed with his 1802 tools; ask its author)"),
    "eagle-libs": ("out", ["hardware/libraries/eagle/Libraries/",
                    "archive/gen1-2015-2018/YACC1A1/eagle/Libraries/SparkFun-Eagle-Libraries-master/",
                    "archive/gen1-2015-2018/YACC1A1/eagle/Libraries/dp_devices.lbr",
                    "archive/gen1-2015-2018/YACC1A1/eagle/Libraries/E14_Arduino.lbr",
                    "archive/gen1-2015-2018/YACC1A1/eagle/Libraries/JNHuaMao.lbr",
                    "archive/gen1-2015-2018/YACC1A1/eagle/Libraries/led_rgb.lbr",
                    "archive/gen1-2015-2018/YACC1A1/eagle/Libraries/wicked-device.lbr"],
                   "other people's Eagle libraries (Adafruit, SparkFun, Dangerous Prototypes, element14, JNHuaMao, "
                   "Wicked Device, an RGB LED library); the boards' .sch/.brd files hold the parts they use, so the "
                   "designs open without them",
                   "https://github.com/adafruit/Adafruit-Eagle-Library, "
                   "https://github.com/sparkfun/SparkFun-Eagle-Libraries, and each library's own publisher"),
    "arduino-libs": ("in", ["embedded/libraries/Adafruit_MCP23017_Arduino_Library/", "embedded/libraries/extEEPROM/"],
                     "the Arduino libraries the sketches are built with: Adafruit_MCP23017 1.1.0 (BSD) and Jack "
                     "Christensen's extEEPROM 3.4.1 (GPL-3.0); install them with the Arduino IDE's library manager "
                     "(the sketches need Adafruit_MCP23017's 1.x API)",
                     "https://github.com/adafruit/Adafruit-MCP23017-Arduino-Library (release 1.1.0), "
                     "https://github.com/JChristensen/extEEPROM (3.4.1)"),
    "logisim-7400": ("out", ["archive/gen1-2015-2018/YACC1A1/Simulation/Libraries/7400-series-rev1.circ"],
                     "a Logisim 7400-series library marked Copyright 2005 Technological Services Company (the 74x "
                     "library beside it is public domain and is in the copy)",
                     "its publisher"),
    "ekermit": ("in", ["os/upstream/ekermit-1.8/"],
                "E-Kermit 1.8, the Kermit Project's embedded Kermit (revised 3-clause BSD licence, kept with it): "
                "Y1/OS's /bin/kermit (os/commands/kermit.c) is built from it",
                "https://www.kermitproject.org/ek.html"),
    "ubasic": ("in", ["software/ubasic-c/ubasic-master-orig/", "software/ubasic-c/ubasic-master/",
                      "archive/conflict-losers/YACC1-2020/Software-vs/ubasic-master/",
                      "archive/conflict-losers/YACC1-2020/Software/ubasic-master-orig/",
                      "archive/conflict-losers/YACC1-2020/Software/ubasic-master/",
                      "archive/conflict-losers/newgit/Software/ubasic-master-orig/",
                      "archive/superseded-revisions/snapshot-2021-07/Software/ubasic-master/"],
               "Adam Dunkels' uBASIC (revised 3-clause BSD licence, kept with it) and the YACC1 versions of it "
               "the assembly BASIC was ported from", "https://github.com/adamdunkels/ubasic"),
}

# The choices, each switchable with --set NAME=VALUE. The defaults are the decisions of 2026-11-28.
CHOICES = {
    "pending": "out",                   # the files tools/privacy_allow.txt marks PENDING: out of the copy (they stay
                                        # in the private repository: four fab records of built cards and a Logisim
                                        # file of the memory V1.3's design); "in" fails
                                        # the scan, as they hold a home folder's path or the old e-mail address
    **{k: v[0] for k, v in THIRD_PARTY.items()},   # each third-party group: "out" or "in"
}

# Findings checked by hand and kept: (rule, path regex, matched-text regex, why). The matched text of a private
# pattern is never written here: such a finding is allowed by its rule (the label) and path only.
EAGLE = r"\.(brd|sch|lbr|job|cam|ok|orig)$|/tmp\d+$"
ALLOW = [
    ("email", EAGLE, r"^(librarian|alf)@cadsoft\.de$",
     "CadSoft's library addresses, which Eagle copies from its own libraries into a design and its CAM jobs"),
    ("email", EAGLE, r"^hol\.bet\.@rhein-main\.net$|^federico\.rd@fdpinternational\.com$|^Support@PCBLayout\.com$|"
     r"^support\.eagle@autodesk\.com$",
     "the published addresses of other people's Eagle libraries and CAM jobs, which Eagle copies into a design"),
    ("email", r"^software/emulator/main\.c$|^archive/superseded-revisions/software-old-obsolete/Emulator/intelhex\.c$",
     r"^paul@ece\.orst\.edu$", "Paul Stoffregen's Intel HEX code, public domain, which asks to keep his name and "
     "address in copies"),
    ("rights", r"", r"Apple Inc\., all right[s] reserved$", "the notice of Apple's colour profile embedded in a picture "
     "or PDF"),
    ("rights", r"^os/upstream/ekermit-1\.8/|^os/commands/kermit\.c$", r"(?i)all right[s] reserved$",
     "E-Kermit's copyright notice, part of its revised 3-clause BSD licence, which lets it be passed on with it"),
    ("rights", r"/ubasic-master(-orig)?/", r"(?i)all right[s] reserved$",
     "uBASIC's copyright notice, part of its revised 3-clause BSD licence, which lets it be passed on with it"),
    ("email", r"^hardware/cards/protocard/eagle/v1\.0/pdf/ProtoCard-Prod-V1\.0-board\.pdf$", r"^wwo@onepagecomputer\.com$",
     "the OCR's reading of the board's silkscreen, which says onepagecomputer.com (the project's old site), not an "
     "address"),
    ("email", r"^os/upstream/ekermit-1\.8/", r"^fdc@columbia\.edu$",
     "E-Kermit's author's published address, in its own README"),
    ("email", r"^embedded/libraries/Adafruit_MCP23017_Arduino_Library/library\.properties$", r"^info@adafruit\.com$",
     "Adafruit's published address, in its own library's properties"),
    ("rights", r"^embedded/libraries/Adafruit_MCP23017_Arduino_Library/", r"Adafruit Industries\s+All right[s] reserved$",
     "Adafruit's copyright notice, part of the library's BSD licence, which lets it be passed on with it"),
]

SECRETS = [(re.compile(p), what) for p, what in [
    (rb"-----BEGIN [A-Z ]*PRIVATE KEY-----", "a private key"),
    (rb"\bgh[pousr]_[A-Za-z0-9]{36,}", "a GitHub token"),
    (rb"\bgithub_pat_[A-Za-z0-9_]{22,}", "a GitHub token"),
    (rb"\bAKIA[0-9A-Z]{16}\b", "an AWS key"),
    (rb"\bAIza[0-9A-Za-z_-]{35}", "a Google API key"),
    (rb"\bxox[abposr]-[A-Za-z0-9-]{10,}", "a Slack token"),
    (rb"\bsk_live_[0-9A-Za-z]{16,}", "a payment key"),
    (rb"(?i)\b(password|passwd|secret|api[_-]?key|auth[_-]?token)\b\s*[:=]\s*['\"][^'\"\s]{6,}['\"]", "a password or key"),
]]
EMAIL = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE = re.compile(rb"(?<![\w.$#-])(?:\(\d{3}\) ?|\d{3}[-. ])\d{3}[-.]\d{4}(?![\w.-])")
RIGHTS = re.compile(rb"(?i)all right[s] reserved|do not distribut[e]|not for (?:re)?distributio[n]|confidentia[l]|proprietar[y]")
IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".webp")
DATA = {".gbr", ".gbl", ".gtl", ".gbs", ".gts", ".gbo", ".gto", ".gko", ".gbp", ".gtp", ".gm1", ".g1", ".g2", ".drl",
        ".xln", ".kicad_pcb", ".kicad_sch", ".kicad_pro", ".kicad_prl", ".kicad_sym", ".kicad_mod", ".net", ".hex",
        ".lst", ".rpt", ".pos", ".svg", ".dsn", ".ses", ".sym", ".ps", ".eps", ".rom", ".bin", ".img", ".lbr", ".brd",
        ".sch", ".pdf", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".step", ".wrl", ".dri", ".gpi", ".cmp",
        ".sol", ".stc", ".sts", ".plc", ".pls", ".crc", ".crs", ".gbrjob", ".cam", ".dru", ".circ", ".tsv", ".csv",
        ".ihx", ".obj", ".o", ".a", ".out", ".mem", ".bit", ".jed"}   # numbers in these are data, not phone numbers
BIG = 50 * 1024 * 1024
# an address's last part must be a real top-level domain, all lower or all upper case: the regex alone matches
# picture names (mt1@2x.jpg) and chance runs of letters in a PDF's or a picture's packed bytes
TLDS = set("com net org edu gov mil int info biz name pro io co me tv us uk de fr nl be at ch it es pt se no dk fi "
           "is ie pl cz sk hu ro ru ua jp cn kr tw hk sg in au nz ca mx br ar za eu cc ws".split())


def real_email(m):
    tld = m.rsplit(b".", 1)[-1]
    return tld.lower().decode("latin-1") in TLDS and (tld.islower() or tld.isupper())


def files(top):
    for d, dirs, fs in os.walk(top):
        dirs[:] = [x for x in dirs if x != ".git"]
        for f in fs:
            yield os.path.relpath(os.path.join(d, f), top)


def under(rel, prefixes):
    return any(rel == p or (p.endswith("/") and rel.startswith(p)) for p in prefixes)


def pending():
    """the files tools/privacy_allow.txt marks PENDING"""
    return [p for p, why in pc.allowed().items() if why.startswith("PENDING")]


def build(ref, stage, choices):
    """the commit's files into stage, minus PRIVATE and the groups left out; -> [(path or folder, why, where)]"""
    p = subprocess.Popen(["git", "-C", ROOT, "archive", "--format=tar", ref], stdout=subprocess.PIPE)
    with tarfile.open(fileobj=p.stdout, mode="r|") as t:
        t.extractall(stage, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    if p.wait():
        sys.exit("git archive %s failed" % ref)
    left = []
    for rel, why in PRIVATE:
        if os.path.lexists(os.path.join(stage, rel)):
            os.remove(os.path.join(stage, rel)); left.append((rel, why, None))
    groups = []
    if choices["pending"] == "out":
        for f in pending():
            what = ("a Logisim file of a built card's design that holds a home folder's path" if f.endswith(".circ")
                    else "a fab record of a built card (the gerbers or the order archive sent to the fab) that holds "
                    "a home folder's path or an old e-mail address")
            groups.append(([f], what + "; kept unchanged in the private repository", None))
    for k, (_, paths, what, where) in THIRD_PARTY.items():
        if choices[k] == "out":
            groups.append((paths, "third-party: " + what, where))
    for paths, why, where in groups:
        for rel in paths:
            p = os.path.join(stage, rel.rstrip("/"))
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            elif os.path.lexists(p):
                os.remove(p)
            else:
                sys.exit("%s is not in %s: correct the export's list" % (rel, ref))
            left.append((rel, why, where))
    return left


def notes(stage, left, sha):
    """KEPT-PRIVATE.md at the root; a note at the end of each Markdown file that names a left-out path; the allow
    list without the lines of files not in the copy. -> number of documents given the note"""
    out = ["# Kept out of this public copy\n",
           "This repository is the public copy of YACC1-D, made by `tools/public/export.py` from commit %s of the "
           "private working repository, without its history. These files and folders of that commit are not in "
           "it.\n" % sha]
    third = [(r, w, h) for r, w, h in left if w.startswith("third-party")]
    if third:
        out.append("\n## Other people's work\n\nWhere to get it; put it back at the same path to use it.\n")
        seen = {}
        for r, w, h in third:
            seen.setdefault((w, h), []).append(r)
        for (w, h), rs in seen.items():
            out.append("\n- %s.\n  Where: %s.\n  Path%s: %s\n" % (w[len("third-party: "):], h, "s" if len(rs) > 1 else "",
                                                                 ", ".join("`%s`" % r for r in rs)))
    rest = [(r, w) for r, w, h in left if not w.startswith("third-party")]
    if rest:
        out.append("\n## This project's own files\n\n")
        for r, w in rest:
            out.append("- `%s`: %s.\n" % (r, w))
    open(os.path.join(stage, NOTE), "w").write("".join(out))
    names = {}
    for r, w, h in left:
        names[r.rstrip("/")] = r                         # a folder by its path: its last name is often a word
        if not r.endswith("/"):
            names.setdefault(os.path.basename(r), r)     # a file by its name too
    n = 0
    for rel in files(stage):
        if not rel.lower().endswith(".md") or rel == NOTE:
            continue
        p = os.path.join(stage, rel)
        text = open(p, encoding="utf-8", errors="surrogateescape").read()
        hit = sorted({full for name, full in names.items() if len(name) > 4 and name in text})
        if hit:
            text = text.rstrip("\n") + ("\n\n---\n*Public copy: %s named in this document %s kept in the private "
                                        "repository and not in this copy (`%s` at the copy's root says why and "
                                        "where to get other people's work).*\n" % (
                                            ", ".join("`%s`" % h for h in hit), "is" if len(hit) == 1 else "are", NOTE))
            open(p, "w", encoding="utf-8", errors="surrogateescape").write(text)
            n += 1
    a = os.path.join(stage, "tools", "privacy_allow.txt")
    if os.path.exists(a):
        keep = [l for l in open(a, encoding="utf-8") if l.startswith("#") or not l.strip()
                or os.path.exists(os.path.join(stage, l.split("\t")[0]))]
        open(a, "w", encoding="utf-8").writelines(keep)
    return n


# ---- the scan -------------------------------------------------------------------------------------------------

def pdf_streams(b):
    out = []
    for m in re.finditer(rb"stream\r?\n", b):
        try:
            out.append(zlib.decompressobj().decompress(b[m.end():m.end() + 4_000_000]))
        except zlib.error:
            pass
    return b"\n".join(out)


def parts(name, data, depth=0):
    """(name, bytes) of a file and of everything inside it that privacy_check reads: zip members (a zip in a zip
    too), .rar/.7z/.tar/.tgz/.gz/.Z contents, Keynote .iwa, and a PDF's inflated streams"""
    yield name, data
    low = name.lower()
    if low.endswith(".pdf"):
        yield name + "!streams", pdf_streams(data)
    elif low.endswith(pc.ZIPS):
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            for i in z.infolist():
                if not i.filename.endswith("/") and depth < 3:
                    yield from parts(name + "!" + i.filename, z.read(i), depth + 1)
        except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError):
            yield name + "!", b"unreadable zip"
    else:
        u = pc.unpack(name.split("!")[-1], data)
        if u:
            yield name + "!*", u


def elf_scan(rel, b, found, ext):
    """elf's patterns over bytes, and over the bytes with the zeros of UTF-16 text dropped"""
    views = [b]
    if b"\0" in b and (b"@\0" in b or b"\0@" in b or b"U\0s\0e\0r\0s" in b):
        views.append(b.replace(b"\0", b""))
    for v in views:
        for rx, what in SECRETS:
            for m in rx.finditer(v):
                found.append(("secret: " + what, rel, m.group(0)))
        for m in EMAIL.finditer(v):
            if real_email(m.group(0)):
                found.append(("email", rel, m.group(0)))
        if ext not in DATA and b"\0" not in v[:8192]:
            for m in PHONE.finditer(v):
                found.append(("phone", rel, m.group(0)))
        for m in RIGHTS.finditer(v):
            found.append(("rights", rel, v[max(0, m.start() - 60):m.end()]))


CAMERA = {271: "Make", 272: "Model", 306: "DateTime", 36867: "DateTimeOriginal", 36868: "DateTimeDigitized",
          36880: "OffsetTime", 36881: "OffsetTimeOriginal", 36882: "OffsetTimeDigitized", 42033: "BodySerialNumber",
          42036: "LensModel", 315: "Artist", 33432: "Copyright"}
XMP_FIELDS = re.compile(rb"(?:xmp:(?:CreateDate|ModifyDate|MetadataDate)|photoshop:DateCreated|exif:DateTimeOriginal|"
                        rb"tiff:(?:Make|Model)|dc:creator)\b[^<>]{0,40}")


def image_meta(rel, path, found, pats):
    try:
        from PIL import Image
        with Image.open(path) as im:
            exif = im.getexif()
            g = exif.get_ifd(0x8825)
            sub = exif.get_ifd(0x8769)          # the Exif sub-IFD: the capture times and their offsets
            text = [v for v in list(exif.values()) + list(im.info.values()) if isinstance(v, (str, bytes))]
        if g and (2 in g or 4 in g):
            found.append(("GPS position", rel, b"(a position)"))
        tags = {k: v for k, v in list(exif.items()) + list(sub.items()) if k in CAMERA}
        if tags:                                 # when and with what it was taken, and the photographer's time zone
            found.append(("picture metadata", rel, ", ".join("%s %s" % (CAMERA[k], str(v).strip("\0 ")[:24])
                                                            for k, v in sorted(tags.items())).encode()))
        raw = open(path, "rb").read(256 * 1024)  # XMP, which PIL does not parse: a date or a camera in it
        if b"<x:xmpmeta" in raw:
            m = XMP_FIELDS.search(raw)
            if m:
                found.append(("picture metadata", rel, b"XMP " + m.group(0)[:60]))
        t = b"\n".join(v.encode("utf-8", "replace") if isinstance(v, str) else v for v in text)
        elf_scan(rel + "!metadata", t, found, ".txt")
        for label in pc.scan_bytes(t, pats):
            found.append((label, rel + "!metadata", None))
    except Exception as e:                       # an image PIL cannot read is looked at by hand
        found.append(("unreadable image", rel, str(e)[:80].encode()))


def scan(stage, pats, ocr):
    found = []                                   # (rule, where, matched bytes, or None for a private pattern)
    every = sorted(files(stage))
    for rel in every:
        path = os.path.join(stage, rel)
        if os.path.islink(path):
            continue
        if os.path.getsize(path) > BIG:
            found.append(("over 50 MB", rel, str(os.path.getsize(path)).encode()))
        if rel.lower().endswith(IMAGES):
            image_meta(rel, path, found, pats)
            continue
        for name, data in parts(rel, open(path, "rb").read()):
            ext = os.path.splitext(name.split("!")[-1] if "!" in name else rel)[1].lower()
            if name.endswith("!streams"):
                ext = ".pdf"
            elf_scan(name, data, found, ext)
            for label in pc.scan_bytes(data, pats):
                found.append((label, name, None))
    texts = {}
    hits, read = pc.scan_pdf_text(pats, every, root=stage, texts=texts)
    if not read:
        sys.exit("the PDFs' text could not be read (swift, from the Xcode command-line tools): the scan is incomplete")
    n_ocr = 0
    if ocr:
        o, n_ocr = pc.scan_ocr(pats, every, root=stage, texts=texts)
        hits.update(o)
    for k, labels in hits.items():
        for label in labels:
            found.append((label, k, None))
    for f, t in texts.items():                   # elf's patterns over the shown and the recognised text
        for rx, what in SECRETS:
            for m in rx.finditer(t):
                found.append(("secret: " + what, f + "!text", m.group(0)))
        for m in EMAIL.finditer(t):
            if real_email(m.group(0)):
                found.append(("email", f + "!text", m.group(0)))
        for m in RIGHTS.finditer(t):
            found.append(("rights", f + "!text", t[max(0, m.start() - 60):m.end()]))
    found = list(dict.fromkeys(found))
    def ok(f):
        txt = "" if f[2] is None else f[2].decode("latin-1")
        return any(r == f[0] and re.search(p, f[1].split("!")[0]) and (f[2] is None and not t or
                   f[2] is not None and re.search(t, txt)) for r, p, t, _ in ALLOW)
    allowed = [f for f in found if ok(f)]
    return [f for f in found if not ok(f)], allowed, n_ocr


def shown(f, pats):
    """a finding as printed: never the text a private pattern matches"""
    rule, where, text = f
    if text is None:
        return "  %-28s %s" % (rule, where)
    if pc.scan_bytes(text, pats):
        return "  %-28s %s: (matches a private pattern: %s)" % (rule, where, ", ".join(pc.scan_bytes(text, pats)))
    return "  %-28s %s: %s" % (rule, where, text.decode("latin-1")[-100:].replace("\0", "").replace("\n", " "))


def check_out(out):
    """refuse a folder this program may not write, before anything else is done; -> its absolute path"""
    out = os.path.abspath(out)
    if out == ROOT or ROOT.startswith(out + os.sep) or out.startswith(ROOT + os.sep):
        sys.exit("--out %s is this repository or around it: refused" % out)
    if os.path.isdir(os.path.join(out, ".git")):
        if not os.path.exists(os.path.join(out, ".git", MARK)):
            sys.exit("--out %s is a git repository this program did not make (no .git/%s): refused" % (out, MARK))
    elif os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        sys.exit("--out %s is a folder this program did not make: refused" % out)
    return out


def sync(stage, out):
    """make out hold exactly the files in stage (its .git kept)"""
    out = check_out(out)
    if not os.path.isdir(os.path.join(out, ".git")):
        os.makedirs(out, exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", "main", out], check=True)
        open(os.path.join(out, ".git", MARK), "w").write("made by YACC1-D's tools/public/export.py\n")
    for name in os.listdir(out):
        if name == ".git":
            continue
        p = os.path.join(out, name)
        shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    for name in os.listdir(stage):
        s, d = os.path.join(stage, name), os.path.join(out, name)
        shutil.copytree(s, d, symlinks=True) if os.path.isdir(s) and not os.path.islink(s) else \
            shutil.copy2(s, d, follow_symlinks=False)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--out")
    ap.add_argument("--commit", metavar="MESSAGE")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--choices", action="store_true")
    ap.add_argument("--no-ocr", action="store_true")
    a = ap.parse_args()
    choices = dict(CHOICES)
    for s in a.set:
        k, _, v = s.partition("=")
        if k not in choices or v not in ("in", "out"):
            sys.exit("--set %s: the choices are %s, each in or out" % (s, ", ".join(choices)))
        choices[k] = v
    if a.choices:
        for k, v in choices.items():
            print("%-14s %s" % (k, v))
        return
    pats, have = pc.patterns()
    if not have:
        sys.exit("../private-resources/YACC1-D/privacy-patterns.txt is not beside this tree: the scan needs it")
    if a.commit and not a.out:
        sys.exit("--commit needs --out")
    if a.out:
        check_out(a.out)                         # refused now, not after the scan
    sha = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", a.ref], capture_output=True, text=True,
                         check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        stage = os.path.join(tmp, "YACC1")
        left = build(a.ref, stage, choices)
        n_notes = notes(stage, left, sha)
        n = sum(1 for _ in files(stage))
        size = sum(os.path.getsize(os.path.join(stage, f)) for f in files(stage)
                   if not os.path.islink(os.path.join(stage, f)))
        print("YACC1-D %s -> %d files, %.1f MB; left out: %d paths (%s), %d documents given the note" % (
            sha, n, size / 1e6, len(left), NOTE, n_notes))
        print("choices: " + ", ".join("%s=%s" % kv for kv in choices.items()))
        found, allowed, n_ocr = scan(stage, pats, not a.no_ocr)
        print("scanned: every file, archive member, PDF stream and PDF text; OCR: %s" % (
            "%d PDFs and pictures" % n_ocr if not a.no_ocr else "NOT RUN (--no-ocr): not fit to publish"))
        print("allowed (checked by hand, ALLOW): %d" % len(allowed))
        if found:
            print("FINDINGS: %d" % len(found))
            for f in found:
                print(shown(f, pats))
            sys.exit(1)
        print("scan: clean")
        if a.out:
            out = sync(stage, a.out)
            subprocess.run(["git", "-C", out, "add", "-A", "--force"], check=True)   # the commit's files, ignored or not
            st = subprocess.run(["git", "-C", out, "status", "--short"], capture_output=True, text=True).stdout
            print("%s: %d changes staged" % (out, len(st.splitlines())))
            if a.commit and st:
                subprocess.run(["git", "-C", out, "commit", "-q", "-m", a.commit], check=True)
                print(subprocess.run(["git", "-C", out, "log", "--oneline", "-1"], capture_output=True,
                                     text=True).stdout.strip())


if __name__ == "__main__":
    main()
