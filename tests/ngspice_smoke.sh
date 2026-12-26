#!/usr/bin/env bash
# Two single transistors with the SKY130 models: on-current of nfet and pfet (W=1, L=0.15) must be in a sane range.
cd "$(dirname "$0")/.." || exit 1
source env/sky130.env 2>/dev/null
LIB="${PDK_ROOT:-/nonexistent}/sky130A/libs.tech/combined/sky130.lib.spice"
[ -f "$LIB" ] || { echo "model library not found: $LIB"; exit 1; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
cat > "$T/t.cir" <<CIR
* sky130 model smoke test
.lib $LIB tt
Vn dn 0 1.8
Vp dp 0 -1.8
XMn dn dn 0 0 sky130_fd_pr__nfet_01v8 w=1 l=0.15
XMp dp dp 0 0 sky130_fd_pr__pfet_01v8 w=1 l=0.15
.op
.control
run
let idn = -i(vn)
let idp = i(vp)
print idn idp
.endc
.end
CIR
ngspice -b "$T/t.cir" > "$T/t.log" 2>&1
n="$(awk '$1=="idn"{print $3}' "$T/t.log")"; p="$(awk '$1=="idp"{print $3}' "$T/t.log")"
echo "Ion nfet = ${n:-?} A, pfet = ${p:-?} A"
awk -v n="${n:-0}" -v p="${p:-0}" 'BEGIN{exit !(n>1e-4 && n<2e-3 && p>5e-5 && p<1e-3)}'
