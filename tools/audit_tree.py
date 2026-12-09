#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""Every file in YACC1-D must be explained: a plan row (hash re-checked), an extra source from migrate_run.py's
log, a hand-made file (tools/, migration/, front-page docs, placeholder README.md, session captures), or a
generated FABRICATED marker/index. Prints buckets, hash mismatches, unexplained files, and plan rows missing
from disk, and tracked netlists that name a whole local path; then tools/privacy_check.py (no personal data in a
tracked file). Run from anywhere. Exit code 1 if anything is
unexplained/mismatched/missing or a netlist names such a path.

The plan rows in tools/private_files.txt are third-party files kept out of this repository and its public copy, at the same
paths in ../private-resources/YACC1-D/ (2026-11-20); since 2026-11-27 also files that are not plan rows (generated
ones, and files holding personal data), each with its own MD5 on its line. They are not expected in the tree: where that repository is
beside this one each must be there with the plan's hash, and where it is not (a public clone) the audit says so
and checks everything else. None of them may be tracked by git here again."""
import re, csv, os, hashlib, glob, collections, sys
DST = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAND_MADE = ("firmware/rom/eprom-captured-", "tests/video/", "tests/memory/", "tests/registers/", "tests/alu/", "tests/io/", "tests/cards/", "hardware/cards/video/docs/", "embedded/bus-tester/readback/", "embedded/bus-tester/bus-stepper/", "embedded/video-ps2/", "firmware/basic/programs/", "firmware/video/", "embedded/sequencer-card/readback/", "tests/sequencer/", "tests/assembler/ledcount/", "tests/assembler/brur/", "tests/assembler/romcount/", "tests/assembler/romdiag/", "docs/system/waveforms/", "embedded/sequencer-card/sequencer4/", "hardware/reviews/", "software/compiler/", "tests/compiler/", "software/ucemu/", "tests/ucemu/", "software/y1dbg/", "tests/y1dbg/", "software/gatemodel/", "mk/", "os/", "tests/os/", "tests/ybasic/", "tests/asm/", "tests/disasm/", "tests/native/", "tests/monload/", "tests/y1term/", "tests/kermit/", "tests/bench/", "tests/cfcard/", "hardware/cards/cf/", "software/cfmodel.h", "software/opclocks.h", "software/videomodel.h", "software/rtcmodel.h", "software/panelmodel.h", "firmware/abi/README.md", "docs/cards/", "docs/programming/", "docs/procedures/", "docs/system/ARCHITECTURE.md", "docs/system/MICROCODE.md", "docs/system/SPEED.md", "docs/system/BUS.md", "docs/DOC-PLAN.md", "docs/stories/", "docs/history/beginning-2014-2016.md", "docs/history/images/", "website/", ".github/", "media/mem switch v1.1 top.jpeg", "media/mem register v1.0 top.jpeg", "media/system1-cropped.jpeg", "media/video v1.0 top.jpeg", "hardware/BUILD-RULES.md")   # session artefacts / bench tests written in YACC1-D, not from YACCS      # session artefacts that are not from YACCS
PATCHED = {l.split("\t")[0].strip() for l in open(os.path.join(DST, "tools/patched_files.txt")) if l.strip() and not l.startswith("#")}
# A line's third field, when there is one, is the file's own MD5: a file that is not a copy/archive row of the plan
# (a generated or hand-filed one, 2026-11-27) is checked against it; a plan row's MD5 comes from the plan.
OWN = {l.split("\t")[0].strip(): l.rstrip("\n").split("\t")[2].strip() for l in open(os.path.join(DST, "tools/private_files.txt"))
       if l.strip() and not l.startswith("#") and len(l.rstrip("\n").split("\t")) > 2}
def h(p):
    m = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): m.update(c)
    return m.hexdigest()
plan = {r["destination"]: r for r in csv.DictReader(open(os.path.join(DST, "migration/dryrun-plan.tsv")), delimiter="\t")}
logged = {r["destination"] for lf in glob.glob(os.path.join(DST, "migration/run-log-*.tsv"))
          for r in csv.DictReader(open(lf), delimiter="\t") if r["result"] in ("copied", "already", "clash")}
buckets = collections.Counter(); unexplained = []; bad = []
for root, dirs, files in os.walk(DST):
    dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]   # node_modules: npm's, git-ignored (tools/kicad)
    for f in files:
        p = os.path.join(root, f); rel = os.path.relpath(p, DST)
        if rel == ".git": continue          # a second worktree's .git is a file naming the repository (2026-11-10)
        if os.path.islink(p): buckets["generated: layout links (tools/layout_links.py)"] += 1; continue
        if rel in PATCHED: buckets["mine: patched migrated source (tools/patched_files.txt)"] += 1; continue
        if rel in OWN:          # a copy of a file kept in ../private-resources, brought back to its old place (untracked)
            buckets["kept private: a copy back at its old place (tools/private_files.txt)"] += 1
            if h(p) != OWN[rel]: bad.append(rel)
            continue
        if rel in plan:
            r = plan[rel]; buckets["plan: " + r["mode"]] += 1
            if r["mode"] in ("copy", "archive") and not rel.endswith("Readme.md") and h(p) != r["md5"]: bad.append(rel)
        # the built memory card v1.3: the Fusion 360 export (~/Downloads 2026-09-24, not from YACCS; filed as eagle/v1.3-fusion-export-2026-09-24,
        # renamed to eagle/v1.3 the same day). Checked before the run log, which still lists the earlier save's 2026-09-20 copies at this path
        elif rel.startswith("hardware/cards/memory/eagle/v1.3/") and "/pdf/" not in rel and f != "README.md": buckets["mine: Fusion export of the built card (~/Downloads 2026-09-24, not from YACCS)"] += 1
        # the register card v1.0's JLCPCB order archive (~/Desktop/2000765A_Y6.rar, filed 2026-09-27, not from YACCS)
        elif rel == "hardware/cards/register/eagle/deprecated/v1.0/fab/jlcpcb-order-2000765A-Y6.rar": buckets["mine: JLCPCB order archives (not from YACCS)"] += 1
        elif rel in logged: buckets["extra sources (kicad pilot, Arduino libs, eagle conv)"] += 1
        elif rel.startswith(("tools/", "migration/")) or rel in ("README.md", "CLAUDE.md", "MIGRATION.md", ".gitignore", ".gitattributes", "BACKLOG.md", "docs/system/MACHINE.md", "docs/system/OS-PLAN.md"): buckets["mine: tools/migration/front-page docs"] += 1
        elif f == "README.md": buckets["mine: placeholder README.md"] += 1
        elif f == "Makefile": buckets["mine: hand-written Makefile (2026-09)"] += 1
        # third-party source kept unmodified next to its port (2026-09-26: os/upstream/ekermit-1.8, E-Kermit for
        # /BIN/KERMIT): a folder <x>/upstream/<name>/ whose README.md says where it came from and holds its licence
        # (2026-11-14: firmware/video/upstream/terminus-font-4.49.1, the V4 video card's font, its licence in OFL.TXT)
        elif "/upstream/" in rel and os.path.exists(os.path.join(DST, rel.split("/upstream/")[0], "upstream",
                rel.split("/upstream/")[1].split("/")[0], "README.md")) and any(os.path.exists(os.path.join(DST,
                rel.split("/upstream/")[0], "upstream", rel.split("/upstream/")[1].split("/")[0], lic))
                for lic in ("LICENSE", "COPYING", "LICENSE.txt", "OFL.TXT")): buckets["third-party: unmodified upstream source with its licence (README.md = origin, version, checksums)"] += 1
        elif rel.startswith(HAND_MADE): buckets["mine: session captures"] += 1
        # the design reviews, in each card's (or bus board's) own reviews/ folder (moved there 2026-10-26)
        elif rel.startswith(("hardware/cards/", "hardware/bus/")) and rel.split("/")[3:4] == ["reviews"] and f.endswith(".md"): buckets["mine: design reviews (hardware/<cards|bus>/<board>/reviews/)"] += 1
        elif rel.startswith("hardware/bus/blank-card/eagle/v3.2/"): buckets["mine: derived design (Blank V3.2, tools/make_blank_v32.py)"] += 1
        elif rel == "hardware/PROVENANCE.md": buckets["generated: provenance index (tools/gen_provenance.py)"] += 1
        elif rel == "firmware/rom/shipped/rom.bin": buckets["generated: 8K burn image of shipped/rom (tools/img2bin.py --fill 0xFF --size 8192)"] += 1
        elif f.endswith(".md") and os.path.exists(os.path.join(root, f[:-3] + ".rtf")): buckets["generated: Markdown twins of .rtf notes (tools/rtf_to_md.py)"] += 1
        elif f == "FABRICATED" or rel == "hardware/FABRICATED.md": buckets["generated: FABRICATED markers/index"] += 1
        elif rel == "hardware/NEWER-DESIGNS-vs-ACTIVE.txt": buckets["generated: design comparison report (tools/compare_eagle.py)"] += 1
        elif f == "SKIP.txt" and os.path.basename(root) == "pdf": buckets["mine: pdf/SKIP.txt lists"] += 1
        elif rel.startswith(("hardware/cards/video/kicad/v1.1/", "hardware/cards/video/kicad/v1.2/", "hardware/cards/video/kicad/v1.3/", "hardware/cards/memory/kicad/v2.0/")): buckets["mine: KiCad design masters (MASTER marker)"] += 1
        elif rel.startswith("docs/bom/"): buckets["generated: bills of material (tools/gen_bom.py)"] += 1
        elif rel.startswith("docs/isa/"): buckets["generated: ISA timing diagrams (tools/ucode_wavedrom.py)"] += 1
        elif (rel.startswith("hardware/") and "/kicad/" in rel) or rel == "hardware/KICAD.md": buckets["generated: KiCad conversions (tools/eagle_to_kicad_all.py)"] += 1
        elif (f.endswith("-board.pdf") and os.path.basename(root) == "pdf") or rel == "hardware/BOARDS.md": buckets["generated: board PDFs (tools/brd_to_pdf.py)"] += 1
        elif (f.endswith("-schematic.pdf") and os.path.basename(root) == "pdf") or rel == "hardware/SCHEMATICS.md": buckets["generated: schematic PDFs (tools/sch_to_pdf.py)"] += 1
        else: unexplained.append(rel)
# build products and other git-ignored files are not part of the tree's content
if unexplained:
    import subprocess
    r = subprocess.run(["git", "check-ignore", "--stdin"], cwd=DST, input="\n".join(unexplained), capture_output=True, text=True)
    ignored = set(r.stdout.split("\n")) if r.returncode in (0, 1) else set()
    buckets["ignored by git (build products)"] += len([u for u in unexplained if u in ignored])
    unexplained = [u for u in unexplained if u not in ignored]
for k, v in sorted(buckets.items(), key=lambda kv: -kv[1]): print("%6d  %s" % (v, k))
# Third-party files kept out of this repository and its public copy (tools/private_files.txt, 2026-11-20). A copy brought back to
# its old place (git-ignored) was hash-checked by the walk above; the others are looked for in the private repository.
PRIVATE = sorted({l.split("\t")[0].strip() for l in open(os.path.join(DST, "tools/private_files.txt")) if l.strip() and not l.startswith("#")})
PRIV = os.path.join(os.path.dirname(DST), "private-resources", "YACC1-D"); THERE = "../private-resources/YACC1-D"
notplan = [d for d in PRIVATE if d not in OWN and (d not in plan or plan[d]["mode"] not in ("copy", "archive"))]
want = lambda d: OWN.get(d) or plan[d]["md5"]
away = [d for d in PRIVATE if d not in notplan and not os.path.exists(os.path.join(DST, d))]
missing = [d for d, r in plan.items() if r["mode"] in ("copy", "archive") and d not in away and not os.path.exists(os.path.join(DST, d))]
if os.path.isdir(PRIV):
    gone = [d for d in away if not os.path.isfile(os.path.join(PRIV, d))]
    wrong = [d for d in away if d not in gone and h(os.path.join(PRIV, d)) != want(d)]
    missing += [THERE + "/" + d for d in gone]; bad += [THERE + "/" + d for d in wrong]
    where = [(len(away) - len(gone) - len(wrong), "there with the recorded hash"), (len(wrong), "there with ANOTHER hash"),
             (len(gone), "NOT there (is ../private-resources up to date? git -C ../private-resources pull --ff-only)")]
else:
    where = [(len(away), "NOT CHECKED (%s is not beside this tree: a public clone does not have it)" % THERE)]
where += [(len(PRIVATE) - len(notplan) - len(away), "in the tree as a git-ignored copy"), (len(notplan), "not a row of the plan")]
where = " + ".join("%d %s" % (n, t) for i, (n, t) in enumerate(where) if n or i == 0)   # the parts add up to the list's length
import subprocess
try: r = subprocess.run(["git", "--literal-pathspecs", "ls-files", "-z", "--"] + PRIVATE, cwd=DST, capture_output=True, text=True)
except OSError: r = None                                                             # no git on this machine: nothing to say
tracked = [t for t in r.stdout.split("\0") if t] if PRIVATE and r and r.returncode == 0 else []   # (nor outside a repository)
# a netlist that names its schematic by a whole path on one Mac (a user's name and folders, in a public repository;
# kicad-cli writes it so): tools/kicad/netlist_relpath.py makes it the path from the tree's top (2026-11-27). The
# frozen folders, deprecated/ and archive/, are never edited and are not looked at
abspath = []
try:
    r2 = subprocess.run(["git", "ls-files", "-z", "--", "*.net"], cwd=DST, capture_output=True, text=True)
    for f in (r2.stdout.split("\0") if r2.returncode == 0 else []):
        if not f or any(z in "/" + f for z in ("/deprecated/", "/archive/")):
            continue
        try:
            with open(os.path.join(DST, f), encoding="utf-8", errors="replace") as fh:
                if re.search(r'\(source "/', fh.read(4096)): abspath.append(f)
        except OSError:
            pass
except OSError:
    pass
print("hash mismatches: %d %s" % (len(bad), bad[:10])); print("unexplained files: %d %s" % (len(unexplained), unexplained[:10]))
print("netlists naming a whole local path: %d %s%s" % (len(abspath), abspath[:5],
      " (python3 tools/kicad/netlist_relpath.py --tracked)" if abspath else ""))
print("plan rows missing from disk: %d %s" % (len(missing), missing[:10]))
print("plan rows kept in %s (tools/private_files.txt): %d = %s" % (THERE, len(PRIVATE), where))
if notplan: print("tools/private_files.txt lines that are not copy/archive rows of the plan: %d %s" % (len(notplan), notplan[:10]))
if tracked: print("third-party files tracked by git again (tools/private_files.txt): %d %s" % (len(tracked), tracked[:10]))
# no personal data in a tracked file: a home folder's path, macOS's private temporary folder, and the private patterns kept in
# ../private-resources/YACC1-D/privacy-patterns.txt (tools/privacy_check.py, 2026-11-27)
sys.stdout.flush()
priv = subprocess.run([sys.executable, os.path.join(DST, "tools", "privacy_check.py")], cwd=DST)
sys.exit(1 if (bad or unexplained or missing or notplan or tracked or abspath or priv.returncode) else 0)
