# UltraASIC

UltraASIC is an ultrasound analog front-end ASIC project for [Sonolite](https://github.com/sartajo/Sonolite), a portable scanner with a single mechanically scanned transducer centered near 3.5 MHz. The project uses SKY130 transistor models, Xschem, ngspice and Python.

The first milestone is a receive low-noise amplifier (LNA) and filter. The current design is a single PMOS common-source stage with ideal gate bias. The high-voltage pulser and transmit/receive protection remain external. Future work includes transmit timing, receiver blanking, time-gain compensation and an ADC.

## First amplifier results

The [v1 schematic](schematics/lna_v1.sch) uses a 90 µm / 0.5 µm PMOS and a 7.4 kΩ drain resistor. At the typical process corner, 27 °C and 1.8 V, the simulated output sits near mid-supply. The 1 MΩ ∥ 5 pF load limits the bandwidth.

| Simulated quantity | Result |
|---|---:|
| Output bias | 0.897 V |
| Stage supply current | 122 µA |
| Gain magnitude at 3.5 MHz | 7.94 V/V |
| Upper −3 dB frequency | 4.68 MHz |
| Gain variation across 2–5 MHz | 2.58 dB |

**The stage misses the provisional <1 dB flatness target.** The next design iteration needs to address output loading and bias stability. Source impedance, echo amplitude and useful receive bandwidth still need measurement. See the [circuit analysis](docs/lna-v1.md) and [architecture and targets](docs/architecture.md).

## Device characterization

A sweep of 18 NMOS and PMOS geometries compared transconductance efficiency, intrinsic gain, input capacitance and noise. The [characterization report](docs/characterization-results.md) covers 188 simulation decks and 400 model and numerical checks. The [method and failure history](docs/characterization-method.md) documents model limits and changes to the tests. Full amplifier noise, linearity, overload recovery and physical verification remain open.

![Simulated transistor noise versus current and intrinsic gain](docs/characterization-evidence/noise_tradeoffs.png)

## Reproduce the simulations

Run the commands from the repository root in Linux or Ubuntu under WSL. The device smoke test requires Git, Python 3 and ngspice. It downloads the pinned public model checkout into the ignored `vendor/` directory.

```sh
python3 scripts/fetch_models.py
python3 scripts/run_smoke.py
```

For the device sweeps, install NumPy 2 or later and Matplotlib. Omit `--pilot` to run the full characterization.

```sh
python3 scripts/characterize.py --pilot
```

For the amplifier, install Xschem and [fetch the pinned SKY130 symbols](docs/xschem-setup.md#reinstall-symbols-on-another-machine). The first command below generates the netlist and runs ngspice. The second opens the schematic in the editor.

```sh
python3 scripts/check_lna_v1.py
bash scripts/open_xschem.sh schematics/lna_v1.sch
```

The [toolchain notes](docs/toolchain.md) describe the tested model subset. The [experiment log](docs/experiments.md) records simulation results and limitations. Raw runs stay in `results/`. Selected evidence lives in [docs/characterization-evidence](docs/characterization-evidence).
