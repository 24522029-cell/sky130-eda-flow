#!/usr/bin/env bash
# One layout check at a time: step.sh <drc|lvs|pex> [CELL.conf]. Called by run_drc, run_lvs, run_pex.
#   run_drc [CELL.conf]    design rules: KLayout deck + magic drc(full), each error with its position
#   run_lvs [CELL.conf]    layout against schematic: KLayout LVS + netgen, with a short explanation
#   run_pex [CELL.conf]    extract parasitic C and RC from the layout (magic), for post-layout simulation
# Without an argument the only .conf file of the current folder is used. run_drc -n skips magic (faster).
set -u
HERE="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"; STEP="$1"; ME="run_$1"; shift
CONF= EXTRA=()
for x in "$@"; do case "$x" in -h|--help) sed -n 3,6p "$HERE/lib/step.sh"; exit 0 ;; -n) [ "$STEP" = drc ] || { echo "-n is only for run_drc"; exit 1; }; EXTRA+=(-n) ;; -*) echo "Unknown option: $x"; exit 1 ;; *) CONF="$x" ;; esac; done
if [ -z "$CONF" ]; then
  shopt -s nullglob; c=(*.conf)
  [ ${#c[@]} = 1 ] || { echo "Which cell? Usage: $ME CELL.conf   (.conf files here: ${c[*]:-none})"; exit 1; }
  CONF="${c[0]}"
fi
[ -f "$CONF" ] || CONF="$CONF.conf"; [ -f "$CONF" ] || { echo "Config file not found: $CONF"; exit 1; }
val() { sed -nE "s/^[[:space:]]*$1=([^#[:space:]]*).*/\1/p" "$CONF" | tail -1; }
D="$(cd "$(dirname "$CONF")" && pwd)"; N="$(basename "$CONF" .conf)"; O="$(val OUT)"; O="${O:-results/$N}"; case "$O" in /*) ;; *) O="$D/$O" ;; esac
G="$(val GDS)"; case "$G" in /*) ;; *) G="$D/$G" ;; esac
if [ "$STEP" = lvs ]; then      # the netlist must be newer than the schematic
  S="$(val SCH)"; case "$S" in /*) ;; *) S="$D/$S" ;; esac
  [ "${S%.spice}.sch" -nt "$S" ] && [ -f "$S" ] && echo "WARNING: ${S%.spice}.sch is newer than the netlist. Run: netlist $(basename "${S%.spice}").sch"
fi
if [ "$STEP" = pex ]; then      # parasitics of a wrong layout are meaningless
  L="$O/summary_lvs.txt"; [ -f "$L" ] || L="$O/summary.txt"; [ "$O/summary.txt" -nt "$L" ] && L="$O/summary.txt"
  if [ ! -f "$L" ] || [ "$G" -nt "$L" ]; then echo "WARNING: this layout has no LVS result yet. Run run_lvs first."
  elif [ "$(grep -cE '^(2|4)\. LVS.*PASS' "$L")" != 2 ]; then echo "WARNING: LVS is not clean, the extracted netlist may be wrong."; fi
fi
OUTTXT="$(bash "$HERE/check_cell" -f "$CONF" -S "$STEP" ${EXTRA[@]+"${EXTRA[@]}"})"; rc=$?
echo "$OUTTXT"; [ $rc = 0 ] || exit $rc
case "$STEP" in
  drc) echo "See the errors in the layout: KLayout > Tools > Marker Browser > open $O/drc_klayout.lyrdb" ;;
  lvs) echo "Full reports: $O/lvs_netgen.out ; KLayout > Tools > Netlist Browser > open $O/lvs_klayout.lvsdb" ;;
  pex) echo "Post-layout netlists: $O/pex_c.spice (C only), $O/pex_rc.spice (R and C)"
       echo "Next: run_tb <your testbench>.sch --view pre,c,rc" ;;
esac
! grep -qE '^[1-4][a-c]?\. .*(FAIL|ERROR)' <<<"$OUTTXT"
