#!/usr/bin/env bash
# End-to-end check of the flow on one transistor: KLayout DRC+LVS, magic DRC+extraction, netgen LVS must all pass.
cd "$(dirname "$0")/.." || exit 1
source env/sky130.env 2>/dev/null
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
klayout -b -r tests/one_fet.py -rd out="$T" >"$T/log" 2>&1; [ -s "$T/ONEFET.gds" ] || { cat "$T/log"; exit 1; }
bash flow/check_cell -g "$T/ONEFET.gds" -t ONEFET -s "$T/ONEFET.spice" -o "$T/o" | grep -E '^[1-4][a. ]' | tee "$T/sum"
[ "$(grep -c PASS "$T/sum")" = 4 ]
