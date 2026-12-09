#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tools/kicad/netlist_relpath.py - the schematic's path in a KiCad netlist made relative to the repository (2026-11-27).

kicad-cli sch export netlist writes the schematic's whole path into the netlist's header, (source "/Users/<name>/...
/x.kicad_sch"): a user's name and where the tree lies on one Mac, in a file the public repository carries. This makes
it the path from the repository's top (hardware/cards/.../x.kicad_sch), the one line changed and every other byte as
it was (checked: the old and the new text differ in that line only).

    netlist_relpath.py FILE.net ...      rewrite each in place
    netlist_relpath.py --check FILE ...  only say which hold an absolute path (exit 1 if any)
    netlist_relpath.py --tracked         every tracked .net outside deprecated/ and archive/ (frozen: never edited)

Run after kicad-cli has written a netlist; tools/audit_tree.py fails on a tracked one with an absolute path.
"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = re.compile(r'(\(source ")(/[^"]*)(")')
FROZEN = ("deprecated/", "archive/")


def relative(path):
    """the shortest tail of an absolute path that names a file from the repository's top; None if none does"""
    parts = path.strip("/").split("/")
    for i in range(len(parts)):
        cand = "/".join(parts[i:])
        if os.path.exists(os.path.join(ROOT, cand)):
            return cand
    return None


def rewrite(fn, check_only=False):
    """-> (changed, what); raises if the rewrite would touch anything but the source line"""
    text = open(fn, encoding="utf-8").read()
    m = SRC.search(text)
    if not m:
        return False, "no absolute source path"
    rel = relative(m.group(2))
    if rel is None:
        raise SystemExit("%s: %s names no file of this repository" % (fn, m.group(2)))
    if check_only:
        return True, "%s -> %s" % (m.group(2), rel)
    new = text[:m.start(2)] + rel + text[m.end(2):]
    a, b = text.split("\n"), new.split("\n")
    diff = [i for i in range(max(len(a), len(b))) if i >= len(a) or i >= len(b) or a[i] != b[i]]
    if len(a) != len(b) or len(diff) != 1 or "(source " not in a[diff[0]]:
        raise SystemExit("%s: the rewrite would change more than the source line: %r" % (fn, diff[:5]))
    open(fn, "w", encoding="utf-8").write(new)
    return True, "%s -> %s" % (m.group(2), rel)


def tracked():
    r = subprocess.run(["git", "ls-files", "-z", "--", "*.net"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [os.path.join(ROOT, f) for f in r.stdout.split("\0") if f and not f.startswith(FROZEN) and
            not any("/" + z in "/" + f for z in FROZEN)]


def main(argv):
    check = "--check" in argv
    files = tracked() if "--tracked" in argv else [a for a in argv if not a.startswith("--")]
    n = 0
    for fn in files:
        changed, what = rewrite(fn, check)
        if changed:
            n += 1
            print("%s %s: %s" % ("absolute" if check else "rewritten", os.path.relpath(fn, ROOT), what))
    print("netlist_relpath: %d of %d %s" % (n, len(files), "with an absolute path" if check else "rewritten"))
    return 1 if (check and n) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
