#!/usr/bin/env python3
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

"""tests/sequencer/run.py - exercise tools/ucode_send.py against mock_card.py (no hardware).

  1. differential send: a cache that differs from test.hex in a few records -> exactly those records reach the
     card, with the right bytes, and the cache ends up equal to test.hex (minus the '!' sentinel)
  2. --all send: all 256 records reach the card
  3. --boot-check's dump comparison on the 2026-09-21 run-mode transcript against the five records it dumped, as the
     tree generated them before the 2026-09-29 three-step fetch prologue (boot-2026-09-21-records.hex; the tree's
     test.hex has since changed every record's prologue, so it cannot be the reference for a 2026-09-21 dump)
  4. the card's own checksum check: download_host.cpp compiles the card's download.ino on the Mac and is fed a good
     record (written, byte for byte), the same record with one data digit changed (FAULT 7, nothing written) and
     with a character that is not hex (FAULT 5, nothing written)
  5. ucode_send refuses a test.hex with a changed digit (its checksum no longer matches) before it opens a port
  6. a character changed on the line: the mock card stops with FAULT 7 at that record, ucode_send fails naming it,
     and the cache lists every record before it as loaded and that record and those after it as not
"""
import os, sys, shutil, subprocess, tempfile, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SEND = os.path.join(ROOT, "tools/ucode_send.py")
HEX = os.path.join(ROOT, "firmware/microcode/ucode-generator2/test.hex")
MOCK = os.path.join(HERE, "mock_card.py")


def records():
    lines = open(HEX).read().split("\n")
    return [l for l in lines if l.startswith("%")]


def run_send(extra, cache_lines, tmp, bad=None):
    """bad = [II, POS, CHAR] for the mock to change on the line: ucode_send is then expected to fail."""
    cache = os.path.join(tmp, "cache"); out = os.path.join(tmp, "card.txt")
    open(cache, "w").write("\n".join(cache_lines) + "\n")
    if os.path.exists(out): os.remove(out)
    mock = subprocess.Popen([sys.executable, MOCK, out] + (bad or []), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    port = mock.stdout.readline().strip()
    r = subprocess.run([sys.executable, SEND, "--port", port, "--cache", cache, "--delay", "0",
                        "--timeout", "3" if bad else "20"] + extra, capture_output=True, text=True)
    if bad:
        mock.kill(); mock.wait()
        if not r.returncode: sys.exit("ucode_send succeeded with a changed character on the line")
    else:
        if r.returncode: mock.kill(); sys.exit("ucode_send failed:\n" + r.stdout + r.stderr)
        mock.wait(timeout=60)
    got = {}; fault = None
    for l in open(out):
        if l.startswith("FAULT"): fault = int(l.split()[1]); continue
        i, h = l.strip().split(": "); got[int(i, 16)] = None if h == "-" else bytes.fromhex(h)
    c = open(cache).read().split("\n")
    while c and c[-1] == "": c.pop()
    return (got, c, r.stdout + r.stderr, fault) if bad else (got, c, r.stdout)


def card_check(tmp, recs, failed):
    """4. the card's download.ino on the Mac, fed records directly."""
    cxx = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
    if not cxx: print("FAIL card checksum: no C++ compiler"); return failed + 1
    exe = os.path.join(tmp, "download_host")
    r = subprocess.run([cxx, "-std=c++11", "-Wall", "-o", exe, os.path.join(HERE, "download_host.cpp")], capture_output=True, text=True)
    if r.returncode: print("FAIL card checksum: download_host.cpp does not compile\n" + r.stderr); return failed + 1
    good = recs[3][:1029]
    def feed(rec):
        return subprocess.run([exe], input=rec + "!", capture_output=True, text=True).stdout.split("\n")
    o = feed(good)
    if o[:4] != ["PROMPT", "WRITE 03 " + good[5:].upper(), "PROMPT", "END"]: print("FAIL card checksum: good record: %s" % [x[:20] for x in o]); return failed + 1
    pos = 5 + 100; d = good[pos]
    changed = good[:pos] + ("1" if d != "1" else "2") + good[pos + 1:]
    o = feed(changed)
    if o[:2] != ["PROMPT", "FAULT 7"]: print("FAIL card checksum: changed digit: %s" % [x[:20] for x in o]); return failed + 1
    o = feed(good[:pos] + "G" + good[pos + 1:])
    if o[:2] != ["PROMPT", "FAULT 5"]: print("FAIL card checksum: non-hex: %s" % [x[:20] for x in o]); return failed + 1
    print("PASS card checksum: good record written, changed digit FAULT 7, non-hex FAULT 5, nothing written for either")
    return failed


def main():
    recs = records(); failed = 0
    tmp = tempfile.mkdtemp()
    want = {i: bytes.fromhex(recs[i][5:5 + 1024]) for i in range(256)}

    # 1. differential
    cache = list(recs); changed = [0x03, 0xAD, 0x40, 0xFF]
    for i in changed: cache[i] = cache[i][:5] + ("00" if cache[i][5:7] != "00" else "FF") + cache[i][7:]
    cache[0x10] = ""                                            # never sent before
    got, newcache, out = run_send([], cache, tmp)
    sent = sorted(i for i in got if got[i] is not None)
    if sent != sorted(changed + [0x10]): print("FAIL differential: sent %s" % [hex(i) for i in sent]); failed += 1
    elif any(got[i] != want[i] for i in sent): print("FAIL differential: bytes differ"); failed += 1
    elif newcache != recs: print("FAIL differential: cache not updated to test.hex"); failed += 1
    else: print("PASS differential send: %d records" % len(sent))

    # 2. --all
    got, newcache, out = run_send(["--all"], [""] * 256, tmp)
    if any(got[i] != want[i] for i in range(256)): print("FAIL --all: image differs"); failed += 1
    elif newcache != recs: print("FAIL --all: cache"); failed += 1
    else: print("PASS --all send: 256 records")

    # 3. boot transcript comparison
    spec = importlib.util.spec_from_file_location("ucode_send", SEND); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    text = open(os.path.join(HERE, "boot-run-mode-2026-09-21-sequencer4.log"), encoding="latin1").read()
    pinned = {int(l[3:5], 16): l for l in open(os.path.join(HERE, "boot-2026-09-21-records.hex")) if l.startswith("%")}
    checked, bad = m.check_dumps(text, pinned)
    # that transcript predates the 2026-09-22 PUSHR fix (H-1), so instruction $07 differs and nothing else may
    other = [b for b in bad if not b.startswith("$07 ")]
    if checked != 5 * 64 or other or not bad: print("FAIL boot-check: %d lines, %d mismatches %s" % (checked, len(bad), (other or bad)[:3])); failed += 1
    else: print("PASS boot-check: %d dumped lines compared, only the pre-fix $07 (PUSHR) lines differ (%d)" % (checked, len(bad)))

    # 4. the card's own check
    failed = card_check(tmp, recs, failed)

    # 5. a damaged test.hex is refused before any port is opened
    lines = open(HEX).read().split("\n"); k = next(j for j, l in enumerate(lines) if l.startswith("%"))
    k += 0x21; d = lines[k][200]; lines[k] = lines[k][:200] + ("1" if d != "1" else "2") + lines[k][201:]
    bad_hex = os.path.join(tmp, "bad.hex"); open(bad_hex, "w").write("\n".join(lines))
    r = subprocess.run([sys.executable, SEND, "--hex", bad_hex, "--port", "/dev/null-not-a-port", "--cache",
                        os.path.join(tmp, "cache-unused"), "--all"], capture_output=True, text=True)
    if r.returncode == 0 or "record 33: its checksum" not in r.stderr:
        print("FAIL damaged test.hex: rc %d, %s" % (r.returncode, (r.stdout + r.stderr).strip()[:200])); failed += 1
    else: print("PASS damaged test.hex refused: " + r.stderr.strip().split(":")[1].strip())

    # 6. a character changed on the line, in the fourth of six records to send
    cache = list(recs); todo = [0x05, 0x06, 0x07, 0x08, 0x09, 0x0A]
    for i in todo: cache[i] = ""
    got, newcache, out, fault = run_send(["--settle", "0"], cache, tmp, bad=["08", "300", "Z" if recs[8][5 + 300] != "Z" else "0"])
    expect = list(recs)
    for i in todo[3:]: expect[i] = ""
    written = sorted(i for i in got if got[i] is not None)
    if fault != 7: print("FAIL line error: the mock card's fault is %s, not 7" % fault); failed += 1
    elif written != todo[:3]: print("FAIL line error: written %s" % [hex(i) for i in written]); failed += 1
    elif newcache != expect: print("FAIL line error: cache %s" % [hex(i) for i in range(256) if newcache[i] != expect[i]]); failed += 1
    elif "did not take record $08" not in out: print("FAIL line error: ucode_send says: " + out.strip()[-300:]); failed += 1
    else: print("PASS line error: FAULT 7 at $08, ucode_send names $08, cache keeps $08-$0A unsent")

    shutil.rmtree(tmp, ignore_errors=True)
    print("%d failed" % failed); sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
