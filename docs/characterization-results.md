# SKY130 transistor characterization results

Run `characterization_20261210T223640Z`: **188 simulation decks completed; 400/400 numerical and model-consistency checks passed.**

This is device characterization, not LNA verification. See [method and failure history](characterization-method.md).

## Coverage

- 9,774 nominal DC bias points across 18 geometries and three drain voltages.
- 16,290 additional gate-sweep points across five corners, three temperatures and three drain voltages, with 90 fixed-gate-bias results extracted.
- 36 detailed bias points with operating point, 3.5 MHz AC input capacitance and 10 kHz–100 MHz noise spectra.
- Independent gm/gds derivative checks and transient timestep comparison (1 ns versus 0.5 ns).
- No stochastic mismatch, full amplifier supply/PVT test, extracted parasitics or silicon correlation.

## LNA candidates

These selected points all have W=90 um, gm/Id approximately 12 V^-1, TT, 27 C and |VDS|=0.9 V. Width is a characterization parameter; final fingers and layout remain undecided.

| Device | L (um) | Id (uA) | gm (mS) | gm/gds | Cin (pF) | Noise at 3.5 MHz (nV/sqrt(Hz)) | 2–5 MHz noise (uV rms) | 1.8 V branch allocation (mW) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NMOS | 0.5 | 652.02 | 7.822 | 118.6 | 0.286 | 4.38 | 7.74 | 1.174 |
| NMOS | 1 | 310.48 | 3.724 | 196.3 | 0.530 | 4.41 | 7.73 | 0.559 |
| PMOS | 0.15 | 259.51 | 3.114 | 7.9 | 0.092 | 2.69 | 4.68 | 0.467 |
| PMOS | 0.5 | 122.25 | 1.467 | 127.7 | 0.237 | 3.43 | 5.96 | 0.220 |
| PMOS | 1 | 61.95 | 0.743 | 372.8 | 0.456 | 4.69 | 8.13 | 0.112 |

The shortest PMOS has the lowest modeled noise here, but intrinsic gain below 8 V/V cannot deliver our provisional 10 V/V gain in a simple common-source stage. The 0.5 um PMOS is a stronger first candidate: approximately 3.43 nV/sqrt(Hz), 122 uA and intrinsic gain 128 V/V. Keep NMOS L=1 um as a comparison. This is a starting point for circuit tests, not a final device selection.

Cin is measured with the drain AC-clamped. Actual LNA input loading includes Miller multiplication and external protection, pad and cable capacitance. Device noise excludes load/bias/source noise; the 1.8 V column is a current budget, not total implemented circuit power.

![Noise versus current and intrinsic gain](characterization-evidence/noise_tradeoffs.png)

## Bias robustness

For W/L=30/0.5 um and |VDS|=0.9 V, hold the gate voltage at the TT gm/Id=15 bias while varying corners and temperature:

| Device | Fixed gate-source magnitude (V) | Minimum Id (uA) | Maximum Id (uA) |
|---|---:|---:|---:|
| NMOS | 0.7060 | 43.15 | 243.87 |
| PMOS | 1.0320 | 1.66 | 78.18 |

This large fixed-gate-bias current variation means a fixed voltage alone is not an adequate bias strategy. We need a bias circuit and must recheck its output current, headroom and power across corners. These extrema do not describe a completed LNA or a 90 um-wide candidate.

## Numerical results and reproducibility

Transient waveform relative RMS change after halving timestep: NMOS 0.00331%, PMOS 0.00331% (relative to AC drain-current RMS).

Simulator subprocess wall time summed over this run: 31.4 s; excludes model audit and plotting. This is not a behavioral-model speedup measurement.

Raw decks, logs, DC curves and spectra remain in the ignored run directory. The [summary](characterization-evidence/summary.json), [candidate table](characterization-evidence/candidate_biases.csv) and [corner table](characterization-evidence/process_temperature_bias.csv) are retained here for the portfolio. The summary records script/model/deck hashes, versions and all checks. Generated deck hashes contain host-dependent paths.

```sh
python3 scripts/characterize.py
python3 scripts/report_characterization.py results/characterization_20261210T223640Z
```

Next: implement a loaded common-source stage and a defensible bias arrangement, then measure gain/bandwidth/noise/swing with source and load sensitivity. Include load-resistor noise and overload recovery before describing it as a verified LNA.

## Simulator warnings and sensitivity check

40 detailed/noise decks reported source/drain conductance resets to 1000 S with the default zero diffusion-square parameters. These warnings are retained in the logs and summary; the numerical PASS does not mean a warning-free model setup.

Four additional decks applied explicit nrd=nrs=1 and 10 squares to the PMOS 90/0.5 and NMOS 90/1 candidates. Their warnings disappeared and modeled noise at 3.5 MHz changed by at most 0.587%. This bounds sensitivity for those two candidates only; it is not a substitute for layout-derived resistance and junction geometry. [Sensitivity results](characterization-evidence/series_resistance_sensitivity.json).
