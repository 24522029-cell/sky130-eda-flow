#!/usr/bin/env bash
# xschem must find the sky130 symbols and write a .subckt netlist without opening a window.
cd "$(dirname "$0")/.." || exit 1
source env/sky130.env 2>/dev/null
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
cat > "$T/ONEFET.sch" <<'S'
v {xschem version=3.4.8RC file_version=1.3}
G {}
K {}
V {}
S {}
F {}
E {}
C {sky130_fd_pr/nfet_01v8.sym} 400 -240 0 0 {name=M1 W=1 L=0.15 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
C {devices/iopin.sym} 420 -270 0 0 {name=p1 lab=D}
C {devices/ipin.sym} 380 -240 0 0 {name=p2 lab=G}
C {devices/iopin.sym} 420 -210 0 0 {name=p3 lab=S}
C {devices/iopin.sym} 420 -240 0 0 {name=p4 lab=B}
S
bash flow/netlist "$T/ONEFET.sch" "$T/o.spice" >"$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep -i '^XM1 D G S B sky130_fd_pr__nfet_01v8' "$T/o.spice"
