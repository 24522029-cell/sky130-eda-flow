#!/usr/bin/env bash
# Inverter DC test with the SKY130 models: v(out) must be ~1.8 V for in = 0.
cd "$(dirname "$0")/.." || exit 1
source env/sky130.env 2>/dev/null
LIB="${PDK_ROOT:-/nonexistent}/sky130A/libs.tech/combined/sky130.lib.spice"
[ -f "$LIB" ] || { echo "model library not found: $LIB"; exit 1; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
cat > "$T/inv.cir" <<CIR
* sky130 inverter smoke test
.lib $LIB tt
Vdd vdd 0 1.8
Vin in 0 0
XM1 out in 0 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15
XM2 out in vdd vdd sky130_fd_pr__pfet_01v8 w=1.0 l=0.15
.op
.control
run
print v(out)
.endc
.end
CIR
ngspice -b "$T/inv.cir" -o "$T/inv.log" >/dev/null 2>&1
v="$(grep -i '^v(out)' "$T/inv.log" | awk '{print $3}' | head -1)"
echo "v(out) = ${v:-?}"
awk -v v="${v:-0}" 'BEGIN{exit !(v>1.7 && v<1.9)}'
