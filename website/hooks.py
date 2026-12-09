# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""MkDocs hook: a relative link to a repository file that is not part of the site (a source, a schematic, a datasheet)
becomes a link to that file on GitHub; an image that is not part of the site is shown from GitHub's raw files.

Pictures (Ken, 2026-11-23): each card's theory page and version page with no picture above its first section gets one
under its title: the photo of that version when media/ has one ("<card> v<version> top.jpeg"), else its KiCad render
(docs/cards/images/<card>-v<version>-render-top.png, tools/render_populated.py), and the caption says which. A photo
added to media/ takes the render's place by itself."""
import glob, os, posixpath, re, subprocess
from urllib.parse import unquote

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository this folder is in
GH = "https://github.com/ksr/YACC1"          # the public copy (tools/public/README.md), where a visitor can follow a link
RAW = "https://raw.githubusercontent.com/ksr/YACC1/main/"
LINK = re.compile(r'(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\((<[^>]+>|[^)\s]+)((?:\s+"[^"]*")?)\)')
stats = {"github": 0, "photo": 0, "render": 0}


def card_versions(card):
    """[(label, staged page)] for each design version of hardware/cards/<card>/, oldest first. A version
    is a folder under eagle/ or kicad/ with a README (the built card's Eagle export wins over its KiCad conversion);
    deprecated/ and option folders are not versions."""
    found = {}
    for tool in ("kicad", "eagle"):                               # eagle second, so it wins for the same version
        base = os.path.join(REPO, "hardware", "cards", card, tool)
        if not os.path.isdir(base): continue
        for name in os.listdir(base):
            m = re.match(r"v(\d+(?:\.\d+)*)", name, re.I)
            readme = os.path.join(base, name, "README.md")
            if m and os.path.isfile(readme):
                found[m.group(1)] = (os.path.join(base, name), "hardware/cards/%s/%s/%s/notes.md" % (card, tool, name))
    if not found: return []
    status = {}                                                  # version -> label, from tools/fabricated.py
    for c, folder, ver, st, note in re.findall(r'\(\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*"[^"]*",\s*"([^"]*)"',
                                             open(os.path.join(REPO, "tools", "fabricated.py"), encoding="utf-8").read()):
        if c != card or "deprecated" in folder: continue
        v = ver.lower().lstrip("v")
        if st == "in-machine": status[v] = "in the machine"
        elif st == "fabricated": status[v] = "ordered" if "not yet received" in note or "ORDERED" in note else "built"
    key = lambda v: [int(x) for x in v.split(".")]
    masters = [v for v, (d, _) in found.items() if os.path.exists(os.path.join(d, "MASTER")) and v not in status]
    if masters and len(found) > 1: status.setdefault(max(masters, key=key), "current design")   # the newest of several designs
    return [("V%s%s" % (v, " (%s)" % status[v] if v in status else ""), found[v][1]) for v in sorted(found, key=key)]


def on_config(config):
    """Each card in the Cards menu becomes a submenu, generation by generation: a generation's theory-of-operation
    page, then its versions. docs/cards/<card>.md is the oldest generation's theory, docs/cards/<card>-v<N>.md the
    theory of generation N (V2.0, V2.1 ... share docs/cards/<card>-v2.md). docs/cards/<card>-how-it-works.md, the
    card explained with pictures, comes first when there is one."""
    for section in config["nav"]:
        if not (isinstance(section, dict) and "Cards" in section): continue
        items = []
        for item in section["Cards"]:
            (label, path), = item.items()
            card = os.path.splitext(os.path.basename(path))[0] if isinstance(path, str) else None
            versions = card_versions(card) if card and path.startswith("docs/cards/") else []
            easy = "docs/cards/%s-how-it-works.md" % card if card else None
            if not versions:
                # a page with no board versions in hardware/cards (the backplane): its how-it-works page, if any, first
                if easy and path.startswith("docs/cards/") and os.path.isfile(os.path.join(REPO, easy)):
                    item = {label: [{"How it works": easy}, {"Theory of operation": path}]}
                items.append(item); continue
            major = lambda l: int(re.match(r"V(\d+)", l).group(1))
            gens = sorted({major(l) for l, _ in versions})
            theory = {g: "docs/cards/%s-v%d.md" % (card, g) for g in gens
                      if os.path.isfile(os.path.join(REPO, "docs", "cards", "%s-v%d.md" % (card, g)))}
            theory.setdefault(gens[0], path)                      # the card's own page: the oldest generation
            several = len(theory) > 1
            sub = []                                                    # the card explained with pictures, first
            if os.path.isfile(os.path.join(REPO, easy)): sub.append({"How it works": easy})
            for g in gens:
                if g in theory:
                    sub.append({"Theory of operation" + (" \u2014 V%d" % g if several else ""): theory[g]})
                sub += [{l: p} for l, p in versions if major(l) == g]
            items.append({label: sub})
        section["Cards"] = items
    return config


# a card's name in the photos' file names, where it is not the folder's name
PHOTO_NAME = {"register": "index register", "bus-tester": "test board"}
# the theory pages -> the version each describes
THEORY = {"backplane": ("backplane", "2.0"), "sequencer-logic": ("sequencer-logic", "2.1"),
          "sequencer-memory": ("sequencer-memory", "2.1"), "alu": ("alu", "3.2"), "register": ("register", "1.1"),
          "memory": ("memory", "1.3"), "memory-v2": ("memory", "2.0"), "io": ("io", "1.1"), "video": ("video", "1.0"),
          "video-v4": ("video", "4.0"), "cf": ("cf", "1.0"), "bus-tester": ("bus-tester", "1.1"),
          "mem-switch": ("mem-switch", "1.1"), "mem-register": ("mem-register", "1.0"),
          "address-tmp": ("address-tmp", "1.0"), "protocard": ("protocard", "1.0")}


def pictured(uri):
    """(card, version) of the board a page shows, or None."""
    m = re.fullmatch(r"docs/cards/([^/]+)\.md", uri)
    if m: return THEORY.get(m.group(1))
    m = re.fullmatch(r"hardware/cards/([^/]+)/(?:eagle|kicad)/v(\d+(?:\.\d+)*)[^/]*/notes\.md", uri)
    return m.groups() if m else None


def fab_state(card, version):
    """What tools/fabricated.py (the one table of the boards that were made) says of a version: "built" (in the
    machine), "made", or None (not in it, or design-only: never ordered)."""
    state = None
    for c, folder, ver, st in re.findall(r'\(\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)"',
                                         open(os.path.join(REPO, "tools", "fabricated.py"), encoding="utf-8").read()):
        if c != card or ver.lower().lstrip("v") != version: continue
        if st == "in-machine": return "built"
        if st == "fabricated": state = "made"
    return state


def picture(card, version, here):
    photo = "media/%s v%s top.jpeg" % (PHOTO_NAME.get(card, card.replace("-", " ")), version)
    render = "docs/cards/images/%s-v%s-render-top.png" % (card, version)
    if os.path.exists(os.path.join(REPO, photo)):
        src, short = photo.replace(" ", "-").replace(".jpeg", ".jpg"), "Photo: V%s" % version
        caption = short + ", the built board"
        stats["photo"] += 1
    elif os.path.exists(os.path.join(REPO, render)):
        src, short = render, "KiCad render: V%s" % version
        caption = short + {"built": ", built, no photo yet", "made": ", made, no photo"}.get(
            fab_state(card, version), ", not built") + ". A part with no 3D model shows as its outline or bare pads."
        stats["render"] += 1
    else: return ""
    return '![%s](<%s>){ width="420" }\n\n*%s*\n' % (short, posixpath.relpath(src, here or "."), caption)


def add_picture(markdown, uri):
    board = pictured(uri)
    if not board: return markdown
    intro = re.split(r"(?m)^## ", markdown, maxsplit=1)[0]
    if re.search(r"!\[|<img", intro): return markdown                             # it has a picture at the top already
    shown = picture(board[0], board[1], posixpath.dirname(uri))
    if not shown: return markdown
    return re.sub(r"(?m)^# .*$", lambda m: m.group(0) + "\n\n" + shown, markdown, count=1)


def on_page_markdown(markdown, page, config, files):
    markdown = add_picture(markdown, page.file.src_uri)
    site = {f.src_uri for f in files}
    here = posixpath.dirname(page.file.src_uri)

    def fix(m):
        bang, text, target, title = m.groups()
        t = target[1:-1] if target.startswith("<") else target
        if re.match(r"^[a-z][a-z0-9+.-]*:", t, re.I) or t.startswith("#") or t.startswith("/"): return m.group(0)
        path, _, frag = t.partition("#")
        if not path: return m.group(0)
        resolved = posixpath.normpath(posixpath.join(here, unquote(path)))
        if resolved in site or resolved.startswith(".."): return m.group(0)
        if not os.path.exists(os.path.join(REPO, resolved)): return m.group(0)       # leave MkDocs to report it
        stats["github"] += 1
        if bang: url = RAW + resolved
        else:
            kind = "tree" if os.path.isdir(os.path.join(REPO, resolved)) else "blob"
            url = "%s/%s/main/%s" % (GH, kind, resolved) + ("#" + frag if frag else "")
        return "%s[%s](<%s>%s)" % (bang, text, url, title)

    return LINK.sub(fix, markdown)


def on_post_build(config):
    print("hooks: %d links to files outside the site now point at GitHub" % stats["github"])
    print("hooks: %d photos and %d KiCad renders added under page titles" % (stats["photo"], stats["render"]))
    for p in sorted(glob.glob(os.path.join(REPO, "docs", "cards", "images", "*-render-top.png"))):
        card, version = re.match(r"(.+)-v([\d.]+)-render-top", os.path.basename(p)).groups()
        boards = [b for top in ("cards", "bus") for b in
                  glob.glob(os.path.join(REPO, "hardware", top, card, "kicad", "v%s*" % version, "*.kicad_pcb"))]
        if boards and 0 < committed(p) < max(committed(b) for b in boards):
            print("hooks: %s is older than its board: render it again" % os.path.relpath(p, REPO))


def committed(path):
    """When a file was last committed (seconds), 0 when it never was."""
    r = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%ct", "--", path], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)
