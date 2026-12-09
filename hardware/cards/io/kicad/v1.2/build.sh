#!/bin/sh
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

# build.sh - build and verify the YACC1 I/O card V1.2 (2026-11-18): the schematic and the 4-layer, 218 mm board from
# io12_netlist.py, the clock chip's crystal wired first by gen_io12.py, every other signal routed by Freerouting, the
# reports and the checks. The video card V4.0's build (../../../video/kicad/v4.0/build.sh) is the model.
#
#   hardware/cards/io/kicad/v1.2/build.sh        rebuild everything from io12_netlist.py, then verify
#   SILK=1 hardware/cards/io/kicad/v1.2/build.sh the routed board kept: its silkscreen texts anew, then verify
#   PADS=1 hardware/cards/io/kicad/v1.2/build.sh the routed board kept through a netlist change that needs no track:
#                                                the schematic anew, open pads joined to a plane, then verify
#   RINGS=1 hardware/cards/io/kicad/v1.2/build.sh the routed board kept: the unplated holes' copper rings removed
#                                                (their pads the drill's size), the planes as they are, then verify
#
# Steps: gen_io12.py sch (local libraries + the schematic: a root and six wired sheets, node + elkjs) and its netlist
# checked against io12_netlist.py; the project rules; the unrouted board (gen_io12.py board: the blank card's X1, a
# 218 mm outline, In1.Cu GND / In2.Cu VCC planes, every part placed, every pad on its net) and the placement check;
# the crystal (gen_io12.py xtal: Y1's two tracks to the clock chip, locked, and the keepouts round them) and KiCad's
# DRC of that alone; one Freerouting run per DSN component order (SEEDS, in parallel; Power = GND/VCC not routed:
# -inc Power; the crystal's tracks are fixed wiring to it), each imported, its planes refilled and DRC'd; the best
# kept (fewest unrouted, then fewest vias, then shortest) and its planes made one piece each (gen_io12.py planes);
# the reports (netlist, ERC, DRC with schematic parity, schematic PDF, the placement drawing, the 1:1 check print,
# renders, netlist proof, BOM); gen_io12.py verify; and, when every check has passed, the order's files (gen_io12.py
# fab: gerbers/ and the zip that pcb-check reads). Needs KiCad 10 and Freerouting 1.9 (FRJAR, default
# ~/freerouting/freerouting.jar; it opens a window for each run while it works); the 1:1 print needs reportlab in the
# system python3.
HERE=$(cd "$(dirname "$0")" && pwd)
PYK=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FRJAR="${FRJAR:-$HOME/freerouting/freerouting.jar}"
JAVA="${JAVA:-$(command -v java || echo /opt/homebrew/opt/openjdk/bin/java)}"
SEEDS=${SEEDS:-"0 1 2 3"}     # the component orders tried, all at once: at most four
MP=${MP:-100}                # Freerouting's most passes
MT=${MT:-1}                  # its optimiser's threads. MT=0: no optimising after the passes, for a quick answer to
                             # "does this placement route?" (half an hour; a run killed while it optimises leaves
                             # no result at all)
KEEP=${KEEP:-}               # a folder to keep each run's log and board in (for a look at a route that failed)
SILK=${SILK:-}               # SILK=1: no new board and no routing - the board as it is gets its silkscreen texts
                             # written and placed afresh (gen_io12.py silk: no part, track, via or plane is touched),
                             # then the reports, the checks and the order's files as after any build
PADS=${PADS:-}               # PADS=1: no new board and no routing, for a change in io12_netlist.py that only ties
                             # open pins to GND or VCC. The schematic is
                             # written anew and checked as in step 1; gen_io12.py padnets gives those through-hole
                             # pads their net on the board as it is and refuses any other difference (that needs a
                             # route: the whole build); the planes are filled again, which joins the pads; then the
                             # reports, the checks and the order's files. No part, track or via is touched
RINGS=${RINGS:-}             # RINGS=1: no new board and no routing - the unplated holes' pads made their drill's size
                             # (gen_io12.py rings, 2026-11-27: the libraries' pads left a ring that joins nothing); no
                             # part, track, via, plane fill or text is touched. Then as after any build
WATCHDOG=${WATCHDOG:-7200}   # seconds of running time (a sleeping Mac's hours do not count). A run stopped while it
                             # optimises leaves no result
P=io-v1.2
R="$HERE/reports"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
q() { grep --line-buffered -vE 'Debug|assert|wxApp|traits|Fontconfig|memory leak|^$'; }
# run CMD...: its output through q, its own exit status kept (a pipe into q would give grep's)
run() { "$@" > "$TMP/run.log" 2>&1; st=$?; q < "$TMP/run.log"; return $st; }
cd "$HERE" || exit 1
TMP=$(mktemp -d "${TMPDIR:-/tmp}/io-v12-build.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$R"
# no idle sleep while this runs (macOS; it ends with this script). A closed lid still sleeps the Mac: the runs then
# go on when it wakes
command -v caffeinate >/dev/null 2>&1 && caffeinate -i -w $$ &

if [ -n "$SILK" ]; then
  echo "== the silk only: the board as it is, its texts written and placed afresh =="
  [ -f "$P.kicad_pcb" ] || { echo "no board"; exit 1; }
  run "$PYK" gen_io12.py silk "$P.kicad_pcb" || exit 1
elif [ -n "$RINGS" ]; then
  echo "== the routed board kept: no copper ring round an unplated hole =="
  [ -f "$P.kicad_pcb" ] || { echo "no board"; exit 1; }
  run "$PYK" gen_io12.py rings "$P.kicad_pcb" || exit 1
  # the planes are not filled again: a refill moves their outlines by a few hundredths of a millimetre all over the
  # board; as they are, they keep their clearance to the old, wider pads (2026-11-27)
elif [ -n "$PADS" ]; then
  echo "== the routed board kept: the schematic anew, open pads the netlist now has on a plane joined to it =="
  [ -f "$P.kicad_pcb" ] || { echo "no board"; exit 1; }
  "$PYK" gen_io12.py sch 2>&1 | q
  "$PYK" gen_io12.py project 2>&1 | q
  "$CLI" sch export netlist --format kicadsexpr -o "$R/netlist.net" "$P.kicad_sch" >/dev/null 2>&1 || exit 1
  run "$PYK" gen_io12.py checknet "$R/netlist.net" || exit 1
  run "$PYK" gen_io12.py padnets "$R/netlist.net" "$P.kicad_pcb" || exit 1
  # the planes filled again: the pads joined, each plane still one piece
  "$PYK" gen_io12.py planes "$P.kicad_pcb" > "$TMP/planes.log" 2>&1; st=$?
  q < "$TMP/planes.log"; [ $st = 0 ] || exit 1
else
echo "== 1  schematic, netlist, project rules, the unrouted board =="
"$PYK" gen_io12.py sch 2>&1 | q
"$PYK" gen_io12.py project 2>&1 | q
"$CLI" sch export netlist --format kicadsexpr -o "$R/netlist.net" "$P.kicad_sch" >/dev/null 2>&1 || exit 1
run "$PYK" gen_io12.py checknet "$R/netlist.net" || exit 1
"$PYK" gen_io12.py board "$R/netlist.net" "$TMP/unrouted.kicad_pcb" 2>&1 | q
cp "$P.kicad_pro" "$TMP/unrouted.kicad_pro"; cp "$P.kicad_dru" "$TMP/unrouted.kicad_dru"
run "$PYK" gen_io12.py place "$TMP/unrouted.kicad_pcb" || exit 1

echo "== 2  the crystal first: its two tracks to the clock chip, locked, and the keepouts round them =="
run "$PYK" gen_io12.py xtal "$TMP/unrouted.kicad_pcb" "$TMP/fixed.kicad_pcb" || exit 1
cp "$P.kicad_pro" "$TMP/fixed.kicad_pro"; cp "$P.kicad_dru" "$TMP/fixed.kicad_dru"
"$CLI" pcb drc --format json --severity-all --refill-zones -o "$TMP/fixed-drc.json" "$TMP/fixed.kicad_pcb" >/dev/null 2>&1
printf "  the crystal's tracks alone: "; "$PYK" gen_io12.py stats "$TMP/fixed.kicad_pcb" "$TMP/fixed-drc.json" "$TMP/fixed-stats.json" 2>&1 | q
python3 -c 'import json, sys; sys.exit(1 if json.load(open(sys.argv[1]))["copper"] else 0)' "$TMP/fixed-stats.json" \
  || { echo "  the crystal's tracks break a rule of the board"; exit 1; }
"$PYK" gen_io12.py dsn "$TMP/fixed.kicad_pcb" "$TMP/io12.dsn" 2>&1 | q

echo "== 3  Freerouting, one run per component order: $SEEDS =="
pids=""
for s in $SEEDS; do
  mkdir -p "$TMP/s$s"
  "$PYK" gen_io12.py shuffle "$TMP/io12.dsn" "$s" "$TMP/s$s/io12.dsn" 2>&1 | q
  ( cd "$TMP/s$s" && exec "$JAVA" -jar "$FRJAR" -de io12.dsn -do io12.ses -mp "$MP" -oit 100 -mt "$MT" -inc Power ) \
    > "$TMP/s$s/fr.log" 2>&1 &
  pids="$pids $!"
done
t0=$(date +%s); ran=0
alive() { for p in $pids; do kill -0 "$p" 2>/dev/null && return 0; done; return 1; }
while alive; do
  if [ "$ran" -gt "$WATCHDOG" ]; then
    echo "  watchdog: Freerouting still running after ${WATCHDOG}s - killed"; kill $pids 2>/dev/null
    sleep 2; kill -9 $pids 2>/dev/null; break
  fi
  sleep 5; ran=$(( ran + 5 ))
done
echo "  Freerouting: $ran s of running time, $(( $(date +%s) - t0 )) s by the clock"
for s in $SEEDS; do
  D="$TMP/s$s"
  [ -s "$D/io12.ses" ] || { echo "  seed $s: no session"; continue; }
  cp "$P.kicad_pro" "$D/r.kicad_pro"; cp "$P.kicad_dru" "$D/r.kicad_dru"
  "$PYK" gen_io12.py ses "$TMP/fixed.kicad_pcb" "$D/io12.ses" "$D/r.kicad_pcb" 2>&1 | q
  "$CLI" pcb drc --format json --severity-all -o "$D/drc.json" "$D/r.kicad_pcb" >/dev/null 2>&1
  printf "  seed %s: " "$s"; "$PYK" gen_io12.py stats "$D/r.kicad_pcb" "$D/drc.json" "$D/stats.json" 2>&1 | q
done
if [ -n "$KEEP" ]; then
  mkdir -p "$KEEP"; cp "$TMP/fixed.kicad_pcb" "$KEEP/fixed.kicad_pcb"
  for s in $SEEDS; do
    for f in fr.log r.kicad_pcb drc.json; do [ -f "$TMP/s$s/$f" ] && cp "$TMP/s$s/$f" "$KEEP/s$s-$f"; done
  done
fi
BEST=$(python3 - "$TMP" $SEEDS <<'EOF'
import json, os, sys
t = sys.argv[1]; best = None
for s in sys.argv[2:]:
    f = os.path.join(t, "s" + s, "stats.json")
    if not os.path.exists(f): continue
    r = json.load(open(f))
    if r["copper"]: continue
    k = (r["unrouted"], r["vias"], r["length"])
    if best is None or k < best[0]: best = (k, s)
print(best[1] if best else "")
EOF
)
[ -n "$BEST" ] || { echo "no clean route"; exit 1; }
echo "  kept: seed $BEST"
cp "$TMP/s$BEST/r.kicad_pcb" "$P.kicad_pcb"
"$PYK" gen_io12.py planes "$P.kicad_pcb" > "$TMP/planes.log" 2>&1; st=$?   # each plane one piece
q < "$TMP/planes.log"; [ $st = 0 ] || exit 1
fi

echo "== 4  reports =="
"$CLI" sch erc --format json --severity-all -o "$R/erc.json" "$P.kicad_sch" >/dev/null 2>&1
"$CLI" pcb drc --format json --severity-all --schematic-parity -o "$R/drc.json" "$P.kicad_pcb" >/dev/null 2>&1
"$CLI" sch export pdf -o "$R/$P-schematic.pdf" "$P.kicad_sch" >/dev/null 2>&1
"$CLI" pcb render --side top --width 2400 --height 1200 --zoom 1.9 -o "$R/$P-top.png" "$P.kicad_pcb" >/dev/null 2>&1
"$CLI" pcb render --side bottom --width 2400 --height 1200 --zoom 1.9 -o "$R/$P-bottom.png" "$P.kicad_pcb" >/dev/null 2>&1
"$PYK" gen_io12.py drawing "$P.kicad_pcb" 2>&1 | q
# the 1:1 check print, US Letter: the board's own silkscreen, pads, holes and bodies (to lay the parts on, by hand)
{ run "$PYK" gen_io12.py geom "$P.kicad_pcb" "$TMP/geom.json" && python3 print_1to1.py "$TMP/geom.json" "$P-1to1.pdf"; } ||
  { rm -f "$P-1to1.pdf"; echo "  1:1 print: NOT made (reportlab in the system python3?)"; }   # none, rather than another board's
"$PYK" gen_io12.py bom 2>&1 | q
python3 ../../../../../tools/kicad/compare_netlists.py "$R/netlist.net" "$P.kicad_pcb" > "$R/netlist-compare.txt"
tail -1 "$R/netlist-compare.txt"

echo "== 5  checks =="
fail=0
grep -q "RESULT: MATCH" "$R/netlist-compare.txt" || { echo "  netlist proof: MISMATCH"; fail=1; }
python3 - "$R/drc.json" "$R/erc.json" <<'EOF' || fail=1
import json, sys, collections
d = json.load(open(sys.argv[1])); e = json.load(open(sys.argv[2]))
COSMETIC = {"silk_overlap", "silk_edge_clearance", "silk_over_copper", "text_height", "text_thickness", "lib_footprint_mismatch",
            "lib_footprint_issues", "items_not_allowed"}  # items_not_allowed: X1's two mounting holes in their keepouts
c = collections.Counter(v["type"] for v in d["violations"])
copper = {k: n for k, n in c.items() if k not in COSMETIC}
erc = collections.Counter(v["type"] for s in e["sheets"] for v in s["violations"])
real = {k: n for k, n in erc.items() if k not in ("endpoint_off_grid",)}
parity = d.get("schematic_parity", [])
print("  DRC: unconnected %d, copper %s, cosmetic %s; schematic parity %d" % (
    len(d["unconnected_items"]), copper or "none", dict(c - collections.Counter(copper)), len(parity)))
for v in parity[:5]: print("    parity: %s" % v["description"])
print("  ERC: %s, real %s" % (dict(erc), real or "none"))
sys.exit(1 if d["unconnected_items"] or copper or real or parity else 0)
EOF
run "$PYK" gen_io12.py place "$P.kicad_pcb" || fail=1
run "$PYK" gen_io12.py verify "$R/netlist.net" "$P.kicad_pcb" || fail=1
if [ $fail = 0 ]; then
  echo "== 6  the order's files, for pcb-check (nothing is ordered) =="
  run "$PYK" gen_io12.py fab "$P.kicad_pcb" || fail=1
else                         # no order's files beside a board that failed: they would be another board's
  rm -rf gerbers "$P-gerbers.zip"
fi
[ $fail = 0 ] && echo "build.sh: ALL CHECKS PASS" || echo "build.sh: FAILED"
exit $fail
