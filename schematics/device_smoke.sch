v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {SKY130 schematic-to-simulator check} 100 -180 0 0 0.5 0.5 {}
T {NMOS W/L = 10/0.5 um; VGS = 0.7 V; VDS = 0.9 V
Expected drain current: approximately 30.53 uA.
Device fixture only - not an LNA. Zero diffusion geometry matches the original smoke test.} 100 -130 0 0 0.25 0.25 {}
C {sky130_fd_pr/nfet_01v8.sym} 380 70 0 0 {name=M1
W=10 L=0.5 nf=1 mult=1
ad=0 as=0 pd=0 ps=0 nrd=0 nrs=0 sa=0 sb=0 sd=0
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 400 40 0 1 {name=p1 sig_type=std_logic lab=d}
C {devices/lab_pin.sym} 360 70 0 0 {name=p2 sig_type=std_logic lab=g}
C {devices/lab_pin.sym} 400 100 0 1 {name=p3 sig_type=std_logic lab=0}
C {devices/lab_pin.sym} 400 70 0 1 {name=p4 sig_type=std_logic lab=0}
C {devices/vsource.sym} 120 70 0 0 {name=Vd value=0.9 savecurrent=false}
C {devices/lab_pin.sym} 120 40 0 0 {name=p5 sig_type=std_logic lab=d}
C {devices/lab_pin.sym} 120 100 0 0 {name=p6 sig_type=std_logic lab=0}
C {devices/vsource.sym} 240 70 0 0 {name=Vg value=0.7 savecurrent=false}
C {devices/lab_pin.sym} 240 40 0 0 {name=p7 sig_type=std_logic lab=g}
C {devices/lab_pin.sym} 240 100 0 0 {name=p8 sig_type=std_logic lab=0}
C {devices/code_shown.sym} 100 220 0 0 {name=MODEL_SETUP only_toplevel=false value=".include ../../vendor/sky130_fd_pr/cells/nfet_01v8/sky130_fd_pr__nfet_01v8__mismatch.corner.spice
.include ../../vendor/sky130_fd_pr/cells/nfet_01v8/sky130_fd_pr__nfet_01v8__tt.corner.spice
.options scale=1u
.temp 27"}
C {devices/code_shown.sym} 100 360 0 0 {name=CONTROL only_toplevel=false value=".control
op
let ids=-i(vd)
print ids
write device_smoke.raw
.endc"}
