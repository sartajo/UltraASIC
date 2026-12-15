# Experiment log

## 2026-12-11: first loaded PMOS stage

Created `schematics/lna_v1.sch` and ran its Xschem-generated netlist through ngspice. Six initial assembly/bias checks passed. Output=0.896632 V, supply current=122.063 uA, low-frequency gain magnitude=9.913 V/V and gain at 3.5 MHz=7.937 V/V. The 5 pF load limits bandwidth to approximately 4.679 MHz; 2–5 MHz flatness is not yet met. See [v1 circuit notes](lna-v1.md). No complete LNA verification is claimed.

## 2026-12-10: NMOS/PMOS characterization

Completed run `characterization_20261210T223640Z`: 188 ngspice decks, 400/400 consistency checks. See [results](characterization-results.md) and [method/failure history](characterization-method.md). Includes 18 geometries, 26,064 DC bias points in total, 36 detailed AC/noise operating points, process/temperature/drain-bias exploration and numerical derivative/timestep checks. Full-circuit supply PVT, stochastic mismatch and LNA verification remain future work.

## 2026-12-09: repository and host inspection

- Local Sonolite commit: `ed0b753b64b6fe949ecb82facf2b735a12f4dd7e`; working tree clean before this addition.
- Ubuntu under WSL supplies the simulator and schematic editor.
- Input tap choice remains open: characterize both protected raw input and existing amplified output.

Subsequent simulation results must include exact deck, simulator version, model revision, commands and measured values. No LNA or physical verification has yet been performed.

## Bootstrap failures and changes

Installed Ubuntu package ngspice `45.2+ds-1`; Python is 3.14.4. Downloaded the public SKY130 primitive repository at `f62031a1be9aefe902d6d54cddd6f59b57627436` into ignored `vendor/`.

1. The initial integrity check interpreted the Windows checkout as modified under WSL. `git -c core.autocrlf=true status --porcelain` returned clean. Both scripts now use this normalization; no device equations changed.
2. Run `20261209T203423818759Z`: behavioral AC gain, phase and transient analytic checks passed. The device deck failed before simulation: `Not enough parameters`, at `include "sky130_fd_pr__esd_nfet_05v0_nvt.pm3"` in the raw `nfet_05v0_nvt` corner file. Full raw `models/sky130.lib.spice` is therefore NOT validated with this setup.
3. Changed the device deck to include only the unmodified `nfet_01v8` mismatch-parameter and TT corner files (the corner includes its own model). This is a restricted device smoke test, not a substitute for installing the processed open_pdks library. Mismatch coefficients being included does not activate stochastic mismatch: this TT model has deterministic zero statistical multipliers by default.

## Successful device and behavioral smoke test

Run `20261209T203557507189Z`, command `python3 scripts/run_smoke.py` from `afe_ic` under Ubuntu WSL: **PASS, 9/9 checks**. Model revision and software versions are as above. Raw decks, logs, JSON, numeric tables and device I-V SVG are retained in the corresponding ignored `results/` directory; rerun to regenerate them.

| Measurement | Simulated result | Interpretation |
|---|---:|---|
| NMOS drain current | 30.528156 uA | TT, 27 C, W=10 um, L=0.5 um, VGS=0.7 V, VDS=0.9 V |
| DC finite-difference gm | 0.476104 mS | Central difference at VGS=0.7 V, gate step 10 mV |
| AC drain transadmittance magnitude | 0.475832 mS | 3.5 MHz; within 0.06% of DC slope, includes capacitive contribution |
| Behavioral gain | 9.438584 V/V | Gain 10 followed by 10 MHz RC pole, evaluated at 3.5 MHz |
| Behavioral phase | -19.290046 degrees | Matches -atan(3.5/10) |
| Behavioral transient RMS error | 88.86 nV | Compared with analytic settled sinusoid after 1 us; 1 ns maximum timestep |

The NMOS DC sweep has 181 points from 0 to 1.8 V with monotonic current. Transient current was finite and positive. Behavioral gain was checked within 0.1%, phase within 0.1 degree, and waveform RMS error below 10 uV. Device checks are sanity/consistency checks, not calibration against measured silicon.

One-run subprocess wall times: behavioral 0.065 s; device 0.615 s. These different circuits cannot establish behavioral-versus-transistor LNA speedup. Times exclude the model Git integrity check; no repeatability claim is made.

Generated deck SHA-256:

- Behavioral: `2a178a00ab15a3cd02f0d89b80a7d149a38cffac5d8f7e1d1a55bf4592fafa22`
- Device: `a79b730617566133c3a55918391cebdd115f97a0b0b9453eec92d94473c5cd84`

Absolute model paths appear in generated decks, so their hashes are host-path dependent. The committed template and pinned model revision are the portable provenance.

Next experiment: characterize NMOS and PMOS across W/L, VGS, VDS for gm/Id, ro, capacitance and noise; use those data to choose LNA bias and dimensions. No LNA gain/noise, filter implementation, PVT, mismatch, overload recovery, DRC, LVS or extraction result is claimed here.
