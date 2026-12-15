# Toolchain decision

Update 2026-12-11: Xschem 3.4.4 is installed in Ubuntu WSL, with project-local SKY130 symbol paths and a verified schematic-to-ngspice NMOS smoke test. See [Xschem setup](xschem-setup.md). Full open_pdks SKY130A and physical-verification tools remain pending.

Preferred first flow: ngspice + SKY130 1.8 V MOS models, plain SPICE netlists, Python standard-library automation initially; NumPy/SciPy/Matplotlib for later analysis. Use Xschem for schematics, Magic for layout/extraction, Netgen for LVS, and KLayout for viewing when the circuit is ready. Full layout integration should use a pinned open_pdks-built SKY130A installation, not an isolated model download.

Why SKY130: SPICE BSIM MOS models avoid requiring a Verilog-A compiler for the first transistor experiment; open_pdks supplies tool integration. IHP SG13G2 is a viable later alternative but its ngspice compact-model setup introduces OSDI/compiler configuration. No RF transistor speed advantage is needed merely to explore a 3.5 MHz receiver.

Behavioral baseline: ngspice B sources for algebraic gain/limiting, explicit R/C state for poles, and PWL/pulse sources for timing. Test these constructs in the actual simulator. Verilog-A through OSDI/OpenVAF is a separate optional milestone. OSDI support is not evidence of general Verilog-AMS event-driven co-simulation; do not assume commercial `laplace_nd`, `cross`, digital disciplines or full AMS testbenches will work. Native SPICE behavioral models also need explicit noise sources for noise comparisons.

Sources checked 2026-12-09:

- [ngspice downloads](https://ngspice.sourceforge.io/download.html): native Windows distribution and source builds.
- [ngspice OSDI](https://ngspice.sourceforge.io/osdi.html): compiled Verilog-A model interface from ngspice 39 onward.
- [open_pdks](https://github.com/fossi-foundation/open-pdks): SKY130 and GF180 tool integration.
- [SKY130 primitive models](https://github.com/google/skywater-pdk-libs-sky130_fd_pr): public model provenance.
- [IHP open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK): alternative process and tool support.

Local inspection: Windows PATH had Git, WSL and a Python WindowsApps alias; ngspice, Xyce, Xschem, Magic, Netgen, KLayout and Docker were not found on PATH. This does not prove they are absent elsewhere. WSL enumeration required elevated execution and found Ubuntu. See experiment log for actual execution results.

Bootstrap implementation uses Ubuntu WSL ngspice 45.2 (distribution package), Python 3.14.4 and the pinned raw SKY130 primitive repository. The device test includes just the NMOS TT model and its mismatch-parameter definitions. The full raw library failed on unrelated HV syntax; do not point a larger design at that library and assume compatibility. Install/pin an open_pdks-built SKY130A before broadening device coverage or using layout decks. The smoke test runs with an isolated `ngbehavior=hsa` startup file and records version, generated deck hash and model revision.
