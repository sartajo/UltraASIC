# Transistor characterization method

Run from `afe_ic` under Ubuntu WSL:

```sh
python3 scripts/characterize.py --pilot
python3 scripts/characterize.py
```

Requires ngspice, Python, NumPy and Matplotlib. Tested versions and model hashes are recorded with each run; installed analysis packages are Ubuntu NumPy 2.3.5 and Matplotlib 3.10.7. The script writes a unique `results/characterization_<UTC>/` directory containing every generated deck, simulator log, measurement table, summary and plots. A nonzero exit status means a simulator or numerical check failed. PASS is a model/measurement consistency result, not an LNA specification pass.

## Device fixtures and coverage

Only standard SKY130 `nfet_01v8` and `pfet_01v8` models from pinned revision `f62031a1be9aefe902d6d54cddd6f59b57627436` are used. Model files are compared against their committed Git content (normalizing CRLF), and SHA-256 values are archived. Required mismatch coefficient and `models/parameters/lod.spice` includes are loaded without editing their values. Statistical multipliers remain zero; this does not simulate mismatch.

NMOS source/body are at 0 V with positive drain/gate biases. PMOS source/body are at 0 V with negative drain/gate biases; these are relative terminal-voltage fixtures, not proposed negative IC supply rails. Body bias is zero. Geometry defaults leave diffusion areas/perimeters and layout stress distances at zero: actual layouts and source/drain junction parasitics must be supplied later. Single-finger width exploration is not an approved layout recommendation.

- Width: 10, 30, 90 um; length: 0.15, 0.5, 1.0 um, both polarities (18 geometries).
- Nominal DC: TT, 27 C, |VDS| 0.3/0.6/0.9 V; |VGS| 0–1.8 V in 10 mV steps (54 curves, 9,774 bias points).
- Detailed AC/noise: all 18 geometries, |VDS|=0.9 V, bias interpolated for gm/Id=12 and 18 V^-1. Actual OP gm/Id is checked within 1%.
- Process/temperature/drain bias: W/L=30/0.5 um, both polarities, TT/FF/SS/FS/SF, -20/27/85 C and |VDS|=0.3/0.6/0.9 V (90 additional gate sweeps). Extract values at one fixed gate bias per polarity, selected for TT gm/Id=15 V^-1 at 0.9 V.
- Numerical checks: compare model gm against DC finite differences, gds against drain-voltage finite differences, AC transfer against gm, and 1 ns versus 0.5 ns maximum transient timestep for a 3.5 MHz, 1 mV gate sine.

This is process/temperature/terminal-bias characterization, **not full circuit PVT**: there is no implemented bias network or VDD supply sweep. Sweeping gate voltage also covers triode operation; none of those sweep points is automatically an acceptable amplifier bias.

## What each measurement means

- `gm/Id`: incremental signal-current response per DC bias current, in V^-1.
- `gm/gds`: intrinsic device gain with an ideal current-source load. Actual resistor/active loads reduce it; it is not achieved amplifier gain.
- `vdsat`: the compact model's saturation-voltage parameter. It is a useful indicator, not a guarantee of low distortion or sufficient signal-swing margin.
- `Cin = -Im(I(Vg))/(2*pi*f)`: terminal input capacitance at 3.5 MHz with drain AC-clamped, source/body grounded. It includes applicable model terminal capacitance, but not circuit Miller multiplication, pads, protection or cable capacitance.
- Noise: a noiseless 1-ohm current-controlled voltage source monitors the drain-bias-source current. ngspice `noise v(mon) Vg` refers the modeled transistor noise back to the ideal gate voltage source. `inoise_spectrum` is V/sqrt(Hz), not V^2/Hz. The spectrum spans 10 kHz–100 MHz at 50 points/decade. The 2–5 MHz result integrates its square, with interpolated band edges, then takes a square root.
- `1.8*Id`: hypothetical branch-current allocation from a 1.8 V supply, not measured total LNA power (the fixture itself has different source power).

Ideal bias/monitor sources contribute no noise. Source resistance, load resistor noise, bias circuitry, T/R protection, packaging and subsequent stages are absent. Input current noise interacting with a real transducer impedance must be evaluated with the actual source network. A short-circuit device noise spectrum cannot establish complete receiver noise figure or minimum detectable echo.

## Failure history

1. Pilot `20261210T223154Z`: PMOS parsing stopped at undefined `sky130_fd_pr__pfet_01v8__wlod_diff`. Resolved by including the PDK's own `models/parameters/lod.spice`; no model constants were invented.
2. Pilot `20261210T223234Z`: 4 decks, 14/14 checks passed, including both polarities and noise extraction.
3. Full attempt `20261210T223303Z`: 18 DC decks passed their checks; the next deck at W=100 um, L=0.15 um failed model-bin selection (`could not find a valid modelname`). Changed the largest test width to 90 um, inside the modeled bin range. This does not establish any physical maximum-width design rule.
4. Attempt `20261210T223347Z`: all 54 nominal DC curves and 12 detailed bias cases passed (210 checks), then bias selection stopped because a wide/short NMOS needed over the script's arbitrary 2 mA search cutoff to reach gm/Id=12. Removed that cutoff from bias selection; high-current cases remain visible as power trade-offs. The gm finite-difference consistency check still evaluates its specified 1 uA–2 mA range.
5. Attempt `20261210T223448Z`: 73 decks and 238 checks completed before a small PMOS gm/Id=18 search failed at the 1 uA lower cutoff. Extended the bias search down to 1 nA so weak-inversion points can be characterized; low gm is reported rather than assumed useful for an LNA. These stops were automation coverage limits, not simulator convergence failures.
6. Full run `20261210T223531Z` completed 188 decks; 397/400 checks passed. Three short-channel PMOS cases at gm/Id=18 failed the AC-magnitude/DC-gm comparison. At W=10 um the DC gm was 64.02 nS and AC magnitude 66.67 nS: at such tiny currents, capacitive feedthrough is significant relative to gm. Corrected the check to compare the real part of drain transadmittance with gm, retaining the magnitude as a separate measurement. This fixes a test definition rather than relaxing its tolerance.
7. Final run `20261210T223640Z`: 188 decks, 400/400 checks passed. Forty detailed/noise decks still emitted source/drain conductance reset warnings with zero diffusion-square defaults. Four supplemental decks (`scripts/check_series_resistance.py`) set nrd=nrs=1 and 10 for the two shortlisted candidates. Warnings disappeared; noise changed by less than 0.6%. The baseline results and warnings remain intact. Real diffusion geometry and layout-dependent effects are still pending.

## References

- [SKY130 device documentation](https://skywater-pdk.readthedocs.io/en/main/rules/device-details.html): process-device context.
- [ngspice 45 manual](https://ngspice.sourceforge.io/docs/ngspice-45-manual.pdf): noise command, spectra and device measurements.
- [Pinned public primitive library](https://github.com/google/skywater-pdk-libs-sky130_fd_pr/tree/f62031a1be9aefe902d6d54cddd6f59b57627436): model provenance and licensing.
