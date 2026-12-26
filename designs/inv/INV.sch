v {xschem version=3.4.8RC file_version=1.3}
G {}
K {}
V {}
S {}
F {}
E {}
T {INV: PMOS 1.8/0.26, NMOS 0.42/0.26} 300 -560 0 0 0.4 0.4 {}
N 340 -440 340 -240 {lab=X}
N 300 -340 340 -340 {lab=X}
N 340 -440 380 -440 {lab=X}
N 340 -240 380 -240 {lab=X}
N 420 -410 420 -270 {lab=Y}
N 420 -340 480 -340 {lab=Y}
N 420 -510 420 -470 {lab=VDD}
N 420 -210 420 -170 {lab=VSS}
N 420 -440 460 -440 {lab=VDD}
N 460 -490 460 -440 {lab=VDD}
N 420 -490 460 -490 {lab=VDD}
N 420 -240 460 -240 {lab=VSS}
N 460 -240 460 -190 {lab=VSS}
N 420 -190 460 -190 {lab=VSS}
C {devices/ipin.sym} 300 -340 0 0 {name=p1 lab=X}
C {devices/opin.sym} 480 -340 0 0 {name=p2 lab=Y}
C {devices/iopin.sym} 420 -510 0 0 {name=p3 lab=VDD}
C {devices/iopin.sym} 420 -170 0 0 {name=p4 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 -440 0 0 {name=M1
W=1.8
L=0.26
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {sky130_fd_pr/nfet_01v8.sym} 400 -240 0 0 {name=M2
W=0.42
L=0.26
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
