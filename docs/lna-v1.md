# First PMOS common-source stage

Created 2026-12-11 in `schematics/lna_v1.sch`. This schematic combines the amplifier and an ideal-source testbench so the first circuit is easy to inspect. It is not a completed LNA.

## Starting values and reasoning

- SKY130 `pfet_01v8`, W/L=90/0.5 um, nf=1; source and body at 1.8 V.
- Gate DC voltage 0.699008576 V gives VSG about 1.101 V, from the characterized gm/Id=12 point.
- RD=7.4 kohm to ground converts current changes into output voltage. With characterized gm=1.467 mS and gds=11.485 uS, gain is approximately `-gm/(1/RD + 1/RL + gds)`, near -10 V/V.
- Output test load RL=1 Mohm, CL=5 pF matches the provisional core-load assumption.
- VIN is an ideal source containing both gate DC bias and a 1 mV-peak, 3.5 MHz sine; AC magnitude 1 is small-signal normalization, not a 1 V physical echo test.
- Resistors and capacitor are ideal SPICE elements. No claim is made that they have been mapped to PDK passives.
- Diffusion areas/perimeters and stress distances are zero; nrd=nrs=1 is an explicit series-resistance assumption consistent with the sensitivity test. Final finger count and layout geometry remain pending.

## Initial actual simulation results

Generated with Xschem 3.4.4 and simulated using ngspice 45.2, pinned SKY130 models, TT at 27 C:

| Measurement | Result |
|---|---:|
| Gate voltage | 0.699009 V |
| Output bias | 0.896632 V |
| Supply current | 122.063 uA |
| Supply power, this stage only | 0.219714 mW |
| Gain magnitude at 10 kHz | 9.913 V/V |
| Gain magnitude at 3.5 MHz | 7.937 V/V |
| Gain magnitude at 2 / 5 MHz | 9.115 / 6.773 V/V |
| Gain variation over 2–5 MHz | 2.580 dB |
| Estimated -3 dB bandwidth relative to 10 kHz | 4.679 MHz |

Six assembly/bias consistency checks passed: finite outputs, output near mid-supply, expected current, low-frequency gain near 10, inversion and a small-signal transient inside the rails. **This does not pass the provisional <1 dB 2–5 MHz flatness target.** The high output resistance and 5 pF load produce a substantial pole. The 3.5 MHz gain is also slightly below the provisional 20 dB +/-2 dB range. Gain improvement and output loading must be addressed before calling the block an LNA that meets its specifications.

No noise, THD, compression, maximum-input-amplitude, practical bias, source-network, overload-recovery, circuit PVT or mismatch result is claimed for this schematic yet.

## Open and reproduce

From Ubuntu, in `afe_ic`:

```sh
bash scripts/open_xschem.sh schematics/lna_v1.sch
python3 scripts/check_lna_v1.py
```

In Xschem, the `MODEL_SETUP` and `SIMULATION` code symbols contain the model includes and analyses; select one and edit its properties to inspect the text. Relative model includes assume netlists run from `results/xschem/` as configured.

Generated netlist, logs, raw waveforms, numeric data and `lna_v1_summary.json` are in `results/xschem/`. The check script overwrites these v1 outputs on rerun. The known-good `device_smoke.sch` is retained separately.
