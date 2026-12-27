#!/usr/bin/env bash
# run_tb end to end on a throw-away RC cell: xschem netlist, corner models, .meas table, chart, .param sweep.
cd "$(dirname "$0")/.." || exit 1
source env/sky130.env 2>/dev/null
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
H='v {xschem version=3.4.8RC file_version=1.3}
G {}
V {}
S {}
F {}
E {}'
{ echo "$H"; cat <<'S'
K {}
C {devices/ipin.sym} 0 0 0 0 {name=p1 lab=A}
C {devices/opin.sym} 60 0 0 0 {name=p2 lab=Y}
C {devices/res.sym} 30 0 3 0 {name=R1 value=1k m=1}
C {devices/capa.sym} 60 30 0 0 {name=C1 value=1p m=1}
C {devices/gnd.sym} 60 60 0 0 {name=l1 lab=0}
S
} > "$T/RCELL.sch"
{ echo "$H"; cat <<'S'
K {type=subcircuit
format="@name @pinlist @symname"
template="name=x1"}
B 5 -42.5 -2.5 -37.5 2.5 {name=A dir=in}
B 5 37.5 -2.5 42.5 2.5 {name=Y dir=out}
S
} > "$T/RCELL.sym"
{ echo "$H"; cat <<S
K {}
C {$T/RCELL.sym} 0 0 0 0 {name=x1}
C {devices/vsource.sym} -40 30 0 0 {name=Vin value="pulse(0 1 1n 1p 1p 20n 40n)" savecurrent=false}
C {devices/gnd.sym} -40 60 0 0 {name=l1 lab=0}
C {devices/capa.sym} 40 30 0 0 {name=C2 value=\\{CL\\} m=1}
C {devices/gnd.sym} 40 60 0 0 {name=l2 lab=0}
C {devices/lab_pin.sym} -40 0 0 0 {name=p1 lab=A}
C {devices/lab_pin.sym} 40 0 0 1 {name=p2 lab=Y}
C {devices/code_shown.sym} 0 -200 0 0 {name=SIM only_toplevel=true value="
.param CL=1f
.tran 5p 15n
.meas tran td TRIG v(A) VAL=0.5 RISE=1 TARG v(Y) VAL=0.5 RISE=1
"}
S
} > "$T/tb_RCELL.sch"
flow/run_tb "$T/tb_RCELL.sch" -p CL=1f,1p > "$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep '^td' "$T/log"
[ -s "$T/results/tb_RCELL/wave_v_y.svg" ] || { echo "no chart"; cat "$T/log"; exit 1; }
# td = R*C*ln2 = 0.694 ns and 1.386 ns
awk -F, 'NR==2{a=$NF} NR==3{b=$NF} END{exit !(a>6.8e-10 && a<7.1e-10 && b>1.36e-9 && b<1.42e-9)}' "$T/results/tb_RCELL/tb_RCELL.csv"
