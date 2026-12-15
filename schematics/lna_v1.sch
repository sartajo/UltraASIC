v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Sonolite RX - PMOS common-source stage, v1} 80 10 0 0 0.5 0.5 {}
T {First-pass amplifier: ideal gate bias and ideal resistors/capacitors.
TT, 27 C. Not a completed or verified LNA.} 80 60 0 0 0.25 0.25 {}
T {1.8 V supply} 80 120 0 0 0.25 0.25 {}
T {Gate bias + small echo} 200 160 0 0 0.25 0.25 {}
T {Source and body tied to VDD} 480 110 0 0 0.25 0.25 {}
T {Next-stage load} 720 250 0 0 0.25 0.25 {}
T {RD converts drain-current changes to voltage.
Increasing gate voltage reduces PMOS current:
output voltage falls (inverting gain).} 400 470 0 0 0.25 0.25 {}
T {Bias is a starting point from device characterization.
Practical bias circuit, source impedance and T/R interface come later.} 80 550 0 0 0.25 0.25 {}
N 100 170 100 130 {lab=VDD}
N 100 230 100 400 {lab=0}
N 260 240 260 200 {lab=IN}
N 260 200 480 200 {lab=IN}
N 260 300 260 400 {lab=0}
N 520 130 520 170 {lab=VDD}
N 520 130 600 130 {lab=VDD}
N 600 130 600 200 {lab=VDD}
N 520 200 600 200 {lab=VDD}
N 520 230 520 300 {lab=OUT}
N 520 300 520 320 {lab=OUT}
N 520 300 720 300 {lab=OUT}
N 720 300 900 300 {lab=OUT}
N 720 300 720 320 {lab=OUT}
N 900 300 900 320 {lab=OUT}
N 520 380 520 400 {lab=0}
N 720 380 720 400 {lab=0}
N 900 380 900 400 {lab=0}
C {devices/vsource.sym} 100 200 0 0 {name=VDD value=1.8 savecurrent=false}
C {devices/lab_pin.sym} 100 130 0 0 {name=p1 sig_type=std_logic lab=VDD}
C {devices/gnd.sym} 100 400 0 0 {name=p2 lab=0}
C {devices/vsource.sym} 260 270 0 0 {name=VIN value="DC 0.699008576 AC 1 SIN(0.699008576 1m 3.5meg)" savecurrent=false}
C {devices/lab_pin.sym} 350 200 0 0 {name=p3 sig_type=std_logic lab=IN}
C {devices/gnd.sym} 260 400 0 0 {name=p4 lab=0}
C {sky130_fd_pr/pfet_01v8.sym} 500 200 0 0 {name=M1 W=90 L=0.5 nf=1 mult=1
ad=0 as=0 pd=0 ps=0 nrd=1 nrs=1 sa=0 sb=0 sd=0
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 520 130 0 0 {name=p5 sig_type=std_logic lab=VDD}
C {devices/res.sym} 520 350 0 0 {name=RD value=7.4k m=1}
C {devices/gnd.sym} 520 400 0 0 {name=p6 lab=0}
C {devices/capa.sym} 720 350 0 0 {name=CL value=5p m=1}
C {devices/gnd.sym} 720 400 0 0 {name=p7 lab=0}
C {devices/res.sym} 900 350 0 0 {name=RL value=1meg m=1}
C {devices/gnd.sym} 900 400 0 0 {name=p8 lab=0}
C {devices/lab_pin.sym} 900 300 0 1 {name=p9 sig_type=std_logic lab=OUT}
C {devices/code.sym} 80 660 0 0 {name=MODEL_SETUP only_toplevel=false value=".include ../../vendor/sky130_fd_pr/models/parameters/lod.spice
.include ../../vendor/sky130_fd_pr/cells/pfet_01v8/sky130_fd_pr__pfet_01v8__mismatch.corner.spice
.include ../../vendor/sky130_fd_pr/cells/pfet_01v8/sky130_fd_pr__pfet_01v8__tt.corner.spice
.options scale=1u
.temp 27"}
C {devices/code.sym} 400 660 0 0 {name=SIMULATION only_toplevel=false value=".control
set wr_singlescale
set wr_vecnames
set numdgt=12
op
let idd=-i(vdd)
let power=1.8*idd
wrdata lna_v1_op.dat v(in) v(out) idd power
ac dec 60 10k 100meg
let gain=mag(v(out)/v(in))
let gain_db=db(v(out)/v(in))
let phase_deg=180/PI*cph(v(out)/v(in))
wrdata lna_v1_ac.dat gain gain_db phase_deg
write lna_v1_ac.raw
tran 1n 3u 0 1n
wrdata lna_v1_tran.dat v(in) v(out)
write lna_v1_tran.raw
.endc"}
