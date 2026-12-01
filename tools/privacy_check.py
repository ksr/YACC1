#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tools/privacy_check.py - no personal data in a tracked file of this repository, which its public copy is made from (2026-11-27).

What is read: every file git tracks, whole, as bytes and, where it holds UTF-16 text (Windows and SketchUp
metadata), as that text; every member of every zip (.zip, and the zip-format documents: .xlsx, .docx, .pptx,
Keynote .key with its snappy-compressed .iwa parts, .jar; a zip inside one too); every member of a .rar/.7z/.tar/
.tgz (by bsdtar), of a .gz and of a .Z (by gzip), at the top or inside a zip; and the text of every PDF as a reader
shows it (macOS's PDFKit, through swift).
What is looked for:
  - a home folder's path, as a Mac, Windows or Linux machine writes it (the Users or home folder, then a name; the
    generic names of examples, /home/user/ and the like, pass), and macOS's private temporary folder: a user's name
    and how one Mac is laid out;
  - the patterns in ../private-resources/YACC1-D/privacy-patterns.txt (an address, old e-mail addresses, a licence
    serial, the Macs' login names; each a label, a regex and a plain text the match holds), kept there because they
    are themselves the private data. Where that repository is not beside this tree (a public clone) the check says
    so, looks for the paths only, and does not judge tools/privacy_allow.txt's lines (it cannot see what they hold).
A known gap: text a PDF draws as shapes with no text layer, and text in a picture (a screen in a photo). Eagle's
older prints draw their page footer so; --ocr reads every PDF page and picture with macOS's Vision (minutes, not
seconds, so the audit does not run it).
A file may be listed in tools/privacy_allow.txt (a path, a tab, the reason): other people's published text, kept as
it came, and files waiting for a decision. The check prints a pattern's label and the file, never what matched.
Exit 1 on any finding.

    python3 tools/privacy_check.py            the check (tools/audit_tree.py runs it)
    python3 tools/privacy_check.py --all      also list the allowed files that match
    python3 tools/privacy_check.py --ocr      also the text recognised in every PDF page and picture
"""
import gzip, io, os, re, shutil, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIV = os.path.join(os.path.dirname(ROOT), "private-resources", "YACC1-D", "privacy-patterns.txt")
ALLOW = os.path.join(ROOT, "tools", "privacy_allow.txt")
U = "Us" + "ers"                       # spelt in two parts, so this file does not match itself
PUBLIC = [("home folder path", r"(?:^|[^A-Za-z0-9])[A-Za-z]?:?[/\\]" + U + r"[/\\][A-Za-z0-9_.-]", U.lower() + "/"),
          ("home folder path", r"(?:^|[^A-Za-z0-9])[A-Za-z]?:?[/\\]" + U + r"[/\\][A-Za-z0-9_.-]", U.lower() + "\\"),
          ("home folder path", r"(?:^|[^A-Za-z0-9.])/home/(?!(?:user|username|you|yourname|name|me|runner|ubuntu|pi)/)"
           r"[A-Za-z0-9_.-]+/", "/home/"),
          ("/private/tmp path", "/priv" + "ate/tmp/", "/priv" + "ate/tmp/")]
ZIPS = (".zip", ".xlsx", ".docx", ".pptx", ".key", ".numbers", ".pages", ".odt", ".ods", ".jar")
TARS = (".rar", ".7z", ".tar", ".tgz", ".tar.gz")
# PDF text: swift script mode, one run for every PDF (about 7 s for the tree's 180); a PDF it cannot open gives ""
PDFTEXT = """import PDFKit
import Foundation
let out = CommandLine.arguments[1]
let files = (try? String(contentsOfFile: CommandLine.arguments[2], encoding: .utf8))?.split(separator: "\\n") ?? []
for (i, f) in files.enumerated() {
    let s = PDFDocument(url: URL(fileURLWithPath: String(f)))?.string ?? ""
    try? s.write(toFile: "\\(out)/\\(i).txt", atomically: false, encoding: .utf8)
}
"""


def patterns():
    """-> (list of (label, compiled bytes regex, lower-case text the match holds), whether the private list was read)"""
    pats = list(PUBLIC)
    have = os.path.isfile(PRIV)
    if have:
        for line in open(PRIV, encoding="utf-8"):
            line = line.rstrip("\n")
            if line and not line.startswith("#") and line.count("\t") == 2:
                pats.append(tuple(line.split("\t")))
    return [(label, re.compile(rx.encode(), re.I), hint.lower().encode()) for label, rx, hint in pats], have


def allowed():
    if not os.path.exists(ALLOW):
        return {}
    return {l.split("\t")[0]: l.rstrip("\n").split("\t", 1)[-1] for l in open(ALLOW, encoding="utf-8")
            if l.strip() and not l.startswith("#")}


def tracked():
    r = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    return [f.decode("utf-8", "surrogateescape") for f in r.stdout.split(b"\0") if f]


def scan_bytes(data, pats):
    low = data.lower()                 # the plain-text test first: a regex over 770 MB takes a minute, this a second
    hits = {label for label, rx, hint in pats if hint in low and rx.search(data)}
    if b"\0" in data:                  # UTF-16 text (little or big end): test the hint so spelt, then drop the zeros
        if any(h.decode("latin-1").encode("utf-16-le") in low or h.decode("latin-1").encode("utf-16-be") in low
               for _, _, h in pats):
            plain = data.replace(b"\0", b"")
            lowp = plain.lower()
            hits |= {label for label, rx, hint in pats if hint in lowp and rx.search(plain)}
    return sorted(hits)


def snappy(b):
    """a raw snappy block, decompressed (Keynote's .iwa parts): a few lines rather than a module to install"""
    n, shift, pos = 0, 0, 0
    while True:
        c = b[pos]; pos += 1; n |= (c & 0x7F) << shift; shift += 7
        if c < 0x80: break
    out = bytearray()
    while pos < len(b):
        tag = b[pos]; t = tag & 3
        if t == 0:
            ln = (tag >> 2) + 1; pos += 1
            if ln > 60:
                k = ln - 60; ln = int.from_bytes(b[pos:pos + k], "little") + 1; pos += k
            out += b[pos:pos + ln]; pos += ln; continue
        if t == 1:
            ln = ((tag >> 2) & 7) + 4; off = ((tag >> 5) << 8) | b[pos + 1]; pos += 2
        elif t == 2:
            ln = (tag >> 2) + 1; off = int.from_bytes(b[pos + 1:pos + 3], "little"); pos += 3
        else:
            ln = (tag >> 2) + 1; off = int.from_bytes(b[pos + 1:pos + 5], "little"); pos += 5
        if off <= 0 or off > len(out): raise ValueError("bad snappy offset")
        for _ in range(ln): out.append(out[-off])
    return bytes(out[:n])


def iwa(data):
    """Keynote/Pages/Numbers .iwa: chunks of a zero byte, a 3-byte length and a snappy block"""
    out, pos = [], 0
    while pos + 4 <= len(data) and data[pos] == 0:
        ln = int.from_bytes(data[pos + 1:pos + 4], "little"); out.append(snappy(data[pos + 4:pos + 4 + ln])); pos += 4 + ln
    return b"".join(out)


def unpack(name, data):
    """-> the contents of a compressed member or file, or None if it is not one of the forms read here"""
    n = name.lower()
    try:
        if n.endswith(".iwa"): return iwa(data)
        if n.endswith(".z"):
            return subprocess.run(["gzip", "-dc"], input=data, capture_output=True, timeout=120).stdout
        if n.endswith(".gz") and not n.endswith(".tar.gz"): return gzip.decompress(data)
        if n.endswith(TARS):
            return subprocess.run(["bsdtar", "-xOf", "-"], input=data, capture_output=True, timeout=120).stdout
    except (OSError, ValueError, IndexError, EOFError, subprocess.TimeoutExpired):
        return None
    return None


def scan(pats, files=None, root=None):
    """-> {path or 'path!member': [labels]}; root: a tree other than this one (tools/public/export.py's)"""
    out = {}
    root = root or ROOT
    for f in files if files is not None else tracked():
        p = os.path.join(root, f)
        if not os.path.isfile(p):
            continue
        data = open(p, "rb").read()
        hits = scan_bytes(data, pats)
        if hits:
            out[f] = hits
        if f.lower().endswith(ZIPS):
            scan_zip(f, data, pats, out)
        else:
            u = unpack(f, data)        # .rar/.7z/.tar/.tgz (the members one after the other), .gz, .Z
            if u:
                h = scan_bytes(u, pats)
                if h:
                    out[f + "!*"] = h
    return out


def scan_zip(name, data, pats, out, depth=0):
    """every member of a zip, and of a zip inside it (a fab's order archive holds the gerber zip it was sent)"""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        for i in z.infolist():
            d = z.read(i)
            h = scan_bytes(d, pats)
            if h:
                out[name + "!" + i.filename] = h
            if i.filename.lower().endswith(ZIPS) and depth < 3:
                scan_zip(name + "!" + i.filename, d, pats, out, depth + 1)
            else:
                u = unpack(i.filename, d)
                if u:
                    h = scan_bytes(u, pats)
                    if h:
                        out[name + "!" + i.filename + "!*"] = h
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError):
        pass


def scan_pdf_text(pats, files=None, root=None, texts=None):
    """-> ({'path!text': [labels]}, whether the text could be read); texts: a dict to receive each PDF's text"""
    root = root or ROOT
    pdfs = [f for f in (files if files is not None else tracked()) if f.lower().endswith(".pdf")
            and os.path.isfile(os.path.join(root, f))]
    if not pdfs or not shutil.which("swift"):
        return {}, not pdfs
    out = {}
    with tempfile.TemporaryDirectory() as t:
        open(os.path.join(t, "p.swift"), "w").write(PDFTEXT)
        open(os.path.join(t, "list"), "w").write("\n".join(os.path.join(root, f) for f in pdfs))
        try:
            subprocess.run(["swift", os.path.join(t, "p.swift"), t, os.path.join(t, "list")], capture_output=True,
                           timeout=600)
        except (OSError, subprocess.TimeoutExpired):
            return {}, False
        n = 0
        for i, f in enumerate(pdfs):
            p = os.path.join(t, "%d.txt" % i)
            if os.path.exists(p):
                n += 1
                b = open(p, "rb").read()
                if texts is not None:
                    texts[f] = b
                h = scan_bytes(b, pats)
                if h:
                    out[f + "!text"] = h
    return out, n > 0


# --ocr: macOS's Vision on every PDF page (drawn at twice its size) and every picture; one line of text per file
OCR = """import Foundation
import PDFKit
import Vision
import AppKit
func words(_ img: CGImage) -> String {
    let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.usesLanguageCorrection = false
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([r])
    return (r.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " ")
}
let out = CommandLine.arguments[1]
let files = (try? String(contentsOfFile: CommandLine.arguments[2], encoding: .utf8))?.split(separator: "\\n") ?? []
for (i, f) in files.enumerated() {
    var text = ""
    let url = URL(fileURLWithPath: String(f))
    if f.lowercased().hasSuffix(".pdf"), let d = PDFDocument(url: url) {
        for k in 0..<d.pageCount {
            guard let p = d.page(at: k) else { continue }
            let b = p.bounds(for: .mediaBox)
            let im = p.thumbnail(of: NSSize(width: b.width * 2, height: b.height * 2), for: .mediaBox)
            if let c = im.cgImage(forProposedRect: nil, context: nil, hints: nil) { text += words(c) + "\\n" }
        }
    } else if let s = CGImageSourceCreateWithURL(url as CFURL, nil), let c = CGImageSourceCreateImageAtIndex(s, 0, nil) {
        text = words(c)
    }
    try? text.write(toFile: "\\(out)/\\(i).txt", atomically: false, encoding: .utf8)
}
"""
PICTURES = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".tif", ".tiff", ".bmp", ".heic")


def scan_ocr(pats, files=None, root=None, texts=None):
    """-> ({'path!ocr': [labels]}, files read); texts: a dict to receive each file's recognised text"""
    root = root or ROOT
    fs = [f for f in (files if files is not None else tracked()) if f.lower().endswith(PICTURES)
          and os.path.isfile(os.path.join(root, f))]
    if not shutil.which("swift"):
        return {}, 0
    out, n = {}, 0
    with tempfile.TemporaryDirectory() as t:
        open(os.path.join(t, "o.swift"), "w").write(OCR)
        open(os.path.join(t, "list"), "w").write("\n".join(os.path.join(root, f) for f in fs))
        subprocess.run(["swift", os.path.join(t, "o.swift"), t, os.path.join(t, "list")], capture_output=True)
        for i, f in enumerate(fs):
            p = os.path.join(t, "%d.txt" % i)
            if os.path.exists(p):
                n += 1
                b = open(p, "rb").read()
                if texts is not None:
                    texts[f] = b
                h = scan_bytes(b, pats)
                if h:
                    out[f + "!ocr"] = h
    return out, n


def main(argv):
    pats, have = patterns()
    allow = allowed()
    found = scan(pats)
    text, read = scan_pdf_text(pats)
    found.update(text)
    if "--ocr" in argv:
        o, n = scan_ocr(pats)
        found.update(o)
        print("privacy: OCR read %d PDFs and pictures" % n)
    bad = {k: v for k, v in found.items() if k.split("!")[0] not in allow}
    ok = {k: v for k, v in found.items() if k.split("!")[0] in allow}
    # an allowed file that no longer matches: judged only when every pattern and the PDF text were looked for; a
    # public clone cannot see the private patterns, so the lines that need them would look stale there
    stale = [a for a in allow if a not in {k.split("!")[0] for k in found}] if (have and read) else []
    for k in sorted(bad):
        print("personal data: %s: %s" % (k, ", ".join(bad[k])))
    if "--all" in argv:
        for k in sorted(ok):
            print("allowed: %s: %s (%s)" % (k, ", ".join(ok[k]), allow[k.split("!")[0]]))
    for a in stale:
        print("tools/privacy_allow.txt names a file that no longer matches (remove the line): %s" % a)
    print("privacy: %d tracked files with personal data, %d allowed (tools/privacy_allow.txt)%s%s" % (
        len({k.split("!")[0] for k in bad}), len({k.split("!")[0] for k in ok}),
        "" if read else "; the PDFs' text NOT CHECKED (no swift: macOS's Xcode command-line tools)",
        "" if have else "; the private patterns NOT CHECKED, nor whether tools/privacy_allow.txt's lines still match "
        "(../private-resources/YACC1-D/privacy-patterns.txt is not beside this tree: a public clone does not have it)"))
    return 1 if (bad or stale) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
