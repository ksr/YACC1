#!/bin/sh
# Author: Claude (Anthropic) for Ken Rother's YACC1 project, 2026

# build.sh - build and verify the YACC1 video card V1.4 (2026-11-30): the schematic and the 4-layer, 220 mm board from
# v14_netlist.py, every signal routed by Freerouting, the reports and the checks. The V4.0 card's build
# (../v4.0/build.sh) is the model, without its clocks laid first (the V1.3 circuit was routed by Freerouting alone).
#
#   hardware/cards/video/kicad/v1.4/build.sh          rebuild everything from v14_netlist.py, then verify
#   PLACE=1 hardware/cards/video/kicad/v1.4/build.sh  the light steps only: the netlist's own checks, the schematic
#                                                     and its ERC, the unrouted board with its silkscreen, the
#                                                     placement check, the placement drawing and the BOM. No routing,
#                                                     no renders; the board file is the unrouted board
#   SILK=1 hardware/cards/video/kicad/v1.4/build.sh   the routed board kept: its silkscreen texts anew, then verify;
#                                                     with RELABEL="REF ...", only those parts' labels and the
#                                                     legends that changed are placed again
#
# Steps: v14_netlist.py (every pin accounted for, the V1.3 part pin for pin against ../v1.3/reports/netlist.net, the
# key connections); gen_v14.py sch (local libraries + the schematic: a root and seven wired sheets, node + elkjs) and
# its netlist checked against v14_netlist.py; the project rules; the unrouted board (gen_v14.py board: the blank card's
# X1, a 220 mm outline, In1.Cu GND / In2.Cu VCC planes, every part placed, every pad on its net) and the placement
# check; one Freerouting run per DSN component order (SEEDS, in parallel; Power = GND/VCC not routed: -inc Power), each
# imported and DRC'd; the best kept (fewest unrouted, then fewest vias, then shortest) and its planes made one piece
# each (gen_v14.py planes); the reports (netlist, ERC, DRC with schematic parity, schematic PDF, the placement drawing,
# renders, the 1:1 print, netlist proof, BOM); gen_v14.py verify; and, when every check has passed, the order's files (gen_v14.py
# fab: gerbers/ and the zip that pcb-check reads). Needs KiCad 10 and Freerouting 1.9 (FRJAR, default
# ~/freerouting/freerouting.jar; it opens a window for each run while it works).
HERE=$(cd "$(dirname "$0")" && pwd)
PYK=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FRJAR="${FRJAR:-$HOME/freerouting/freerouting.jar}"
JAVA="${JAVA:-$(command -v java || echo /opt/homebrew/opt/openjdk/bin/java)}"
SEEDS=${SEEDS:-"0 1 2 3"}     # the component orders tried, all at once: at most four (the M3 Pro's performance cores)
MP=${MP:-100}                # Freerouting's most passes
MT=${MT:-1}                  # its optimiser's threads; MT=0: no optimising after the passes, a quicker answer
KEEP=${KEEP:-}               # a folder to keep each run's log and board in (for a look at a route that failed)
PLACE=${PLACE:-}             # PLACE=1: stop after the placement (above)
SILK=${SILK:-}               # SILK=1: no new board and no routing - the board as it is gets its silkscreen texts
                             # written and placed afresh (gen_v14.py silk), then the reports and the checks
RELABEL=${RELABEL:-}         # with SILK=1: the parts whose labels alone are placed again (gen_v14.py silk <pcb> REF...)
WATCHDOG=${WATCHDOG:-14400}  # seconds of running time for the Freerouting runs; a run stopped while it optimises
                             # leaves no result
P=video-v1.4
R="$HERE/reports"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
q() { grep --line-buffered -vE 'Debug|assert|wxApp|traits|Fontconfig|memory leak|^$'; }
# run CMD...: its output through q, its own exit status kept (a pipe into q would give grep's)
run() { "$@" > "$TMP/run.log" 2>&1; st=$?; q < "$TMP/run.log"; return $st; }
cd "$HERE" || exit 1
TMP=$(mktemp -d "${TMPDIR:-/tmp}/video-v14-build.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$R"

echo "== 0  the circuit's own checks =="
run python3 v14_netlist.py || exit 1

if [ -n "$SILK" ]; then
  echo "== the silk only: the board as it is, its texts written and placed afresh =="
  [ -f "$P.kicad_pcb" ] || { echo "no board"; exit 1; }
  # shellcheck disable=SC2086
  run "$PYK" gen_v14.py silk "$P.kicad_pcb" $RELABEL || exit 1
else
echo "== 1  schematic, netlist, project rules, the unrouted board =="
run "$PYK" gen_v14.py sch || exit 1
"$PYK" gen_v14.py project 2>&1 | q
"$CLI" sch export netlist --format kicadsexpr -o "$R/netlist.net" "$P.kicad_sch" >/dev/null 2>&1 || exit 1
python3 ../../../../../tools/kicad/netlist_relpath.py "$R/netlist.net" >/dev/null || exit 1   # no local path in it
run "$PYK" gen_v14.py checknet "$R/netlist.net" || exit 1
"$PYK" gen_v14.py board "$R/netlist.net" "$TMP/unrouted.kicad_pcb" 2>&1 | q
cp "$P.kicad_pro" "$TMP/unrouted.kicad_pro"; cp "$P.kicad_dru" "$TMP/unrouted.kicad_dru"
run "$PYK" gen_v14.py place "$TMP/unrouted.kicad_pcb" || exit 1

if [ -n "$PLACE" ]; then
  echo "== 2  the placement only (PLACE=1): the unrouted board, ERC, the placement drawing, the BOM =="
  cp "$TMP/unrouted.kicad_pcb" "$P.kicad_pcb"
  fail=0
  "$CLI" sch erc --format json --severity-all -o "$R/erc.json" "$P.kicad_sch" >/dev/null 2>&1
  python3 - "$R/erc.json" <<'EOF' || fail=1
import json, sys, collections
e = json.load(open(sys.argv[1]))
erc = collections.Counter(v["type"] for s in e["sheets"] for v in s["violations"])
real = {k: n for k, n in erc.items() if k not in ("endpoint_off_grid",)}
print("  ERC: %s, real %s" % (dict(erc), real or "none"))
sys.exit(1 if real else 0)
EOF
  "$CLI" sch export pdf -o "$R/$P-schematic.pdf" "$P.kicad_sch" >/dev/null 2>&1
  run "$PYK" gen_v14.py drawing "$P.kicad_pcb" || fail=1
  "$PYK" gen_v14.py bom 2>&1 | q
  [ $fail = 0 ] && echo "build.sh PLACE=1: ALL CHECKS PASS (not routed)" || echo "build.sh PLACE=1: FAILED"
  exit $fail
fi

"$PYK" gen_v14.py dsn "$TMP/unrouted.kicad_pcb" "$TMP/v14.dsn" 2>&1 | q

echo "== 2  Freerouting, one run per component order: $SEEDS =="
pids=""
for s in $SEEDS; do
  mkdir -p "$TMP/s$s"
  "$PYK" gen_v14.py shuffle "$TMP/v14.dsn" "$s" "$TMP/s$s/v14.dsn" 2>&1 | q
  ( cd "$TMP/s$s" && exec "$JAVA" -jar "$FRJAR" -de v14.dsn -do v14.ses -mp "$MP" -oit 100 -mt "$MT" -inc Power ) \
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
  [ -s "$D/v14.ses" ] || { echo "  seed $s: no session"; continue; }
  cp "$P.kicad_pro" "$D/r.kicad_pro"; cp "$P.kicad_dru" "$D/r.kicad_dru"
  "$PYK" gen_v14.py ses "$TMP/unrouted.kicad_pcb" "$D/v14.ses" "$D/r.kicad_pcb" 2>&1 | q
  "$CLI" pcb drc --format json --severity-all -o "$D/drc.json" "$D/r.kicad_pcb" >/dev/null 2>&1
  printf "  seed %s: " "$s"; "$PYK" gen_v14.py stats "$D/r.kicad_pcb" "$D/drc.json" "$D/stats.json" 2>&1 | q
done
if [ -n "$KEEP" ]; then
  mkdir -p "$KEEP"; cp "$TMP/unrouted.kicad_pcb" "$KEEP/unrouted.kicad_pcb"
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
"$PYK" gen_v14.py planes "$P.kicad_pcb" > "$TMP/planes.log" 2>&1; st=$?   # each plane one piece
q < "$TMP/planes.log"; [ $st = 0 ] || exit 1
fi

echo "== 3  reports =="
"$CLI" sch erc --format json --severity-all -o "$R/erc.json" "$P.kicad_sch" >/dev/null 2>&1
"$CLI" pcb drc --format json --severity-all --schematic-parity -o "$R/drc.json" "$P.kicad_pcb" >/dev/null 2>&1
"$CLI" sch export pdf -o "$R/$P-schematic.pdf" "$P.kicad_sch" >/dev/null 2>&1
python3 ../../../../../tools/models/fit_ps2.py "$P.kicad_pcb" --side top --width 2400 --height 1200 --zoom 1.9 -o "$R/$P-top.png" >/dev/null 2>&1
python3 ../../../../../tools/models/fit_ps2.py "$P.kicad_pcb" --side bottom --width 2400 --height 1200 --zoom 1.9 -o "$R/$P-bottom.png" >/dev/null 2>&1
"$PYK" gen_v14.py drawing "$P.kicad_pcb" 2>&1 | q
# the 1:1 check print, US Letter: the board's own silkscreen, pads, holes and bodies (to lay the MD-60SM and the RCA on)
{ run "$PYK" gen_v14.py geom "$P.kicad_pcb" "$TMP/geom.json" && python3 print_1to1.py "$TMP/geom.json" "$P-1to1.pdf"; } ||
  { rm -f "$P-1to1.pdf"; echo "  1:1 print: NOT made (reportlab in the system python3?)"; }   # none, rather than another board's
"$PYK" gen_v14.py bom 2>&1 | q
python3 ../../../../../tools/kicad/compare_netlists.py "$R/netlist.net" "$P.kicad_pcb" > "$R/netlist-compare.txt"
tail -1 "$R/netlist-compare.txt"

echo "== 4  checks =="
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
run "$PYK" gen_v14.py place "$P.kicad_pcb" || fail=1
run "$PYK" gen_v14.py verify "$R/netlist.net" "$P.kicad_pcb" || fail=1
if [ $fail = 0 ]; then
  echo "== 5  the order's files, for pcb-check (nothing is ordered) =="
  run "$PYK" gen_v14.py fab "$P.kicad_pcb" || fail=1
else                         # no order's files beside a board that failed: they would be another board's
  rm -rf gerbers "$P-gerbers.zip"
fi
[ $fail = 0 ] && echo "build.sh: ALL CHECKS PASS" || echo "build.sh: FAILED"
exit $fail
