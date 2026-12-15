# Xschem installation and project launch

Installed 2026-12-11: Ubuntu WSL package `xschem 3.4.4-1build1`, using WSLg for the Windows-visible editor. ngspice remains version 45.2. A project-local symbol path points to the upstream [Xschem SKY130 library](https://github.com/StefanSchippers/xschem_sky130), revision `2bfd7d654e12492d47986b78e68bb770e633b5da`, under ignored `vendor/xschem_sky130`. Its Apache-2.0 license is retained there.

Launch the editor from PowerShell in the repository root.

```powershell
.\Open-Xschem.ps1
```

Alternatively, run the shell launcher from the repository root in Ubuntu.

```sh
bash scripts/open_xschem.sh
```

The launcher opens `schematics/device_smoke.sch`. To open another schematic in Ubuntu, pass its path to the shell launcher. Save project schematics under `schematics/`.

Configuration is in `schematics/xschemrc`. Netlists and simulator outputs go to ignored `results/xschem/`; a local `.spiceinit` selects `ngbehavior=hsa`. The smoke schematic's model paths are relative to that output directory; changing the output directory requires updating the includes.

## Verification performed

- Xschem version command completed.
- Batch netlisting of a real SKY130 NMOS symbol produced `XM1 d g 0 0 sky130_fd_pr__nfet_01v8 L=0.5 W=10 ...` with the intended pin order.
- ngspice operating point on that generated netlist produced `ids = 3.052816e-05 A`, matching the original smoke-test current to its printed precision.
- WSLg PNG schematic export succeeded and the rendering was inspected.
- An interactive Xschem process was launched with the test schematic.

Repeat the netlist and simulation check:

```sh
xschem --rcfile schematics/xschemrc -x -q -n -s schematics/device_smoke.sch
cd results/xschem
ngspice -b device_smoke.spice
```

## Boundaries

This is a working editor + symbol + raw-model bootstrap, not a full SKY130A installation. The symbol library includes many devices that have not been verified in this flow. Symbol parameter-check helpers and PDK menus from the upstream full `xschemrc` are not configured by this minimal project setup; do not interpret schematic appearance as a model-compatibility or DRC/LVS result. Use the previously validated NMOS/PMOS include sets for initial work.

The smoke instance explicitly sets diffusion geometry and series-square parameters to zero to reproduce the original device test. New symbol instances have different geometry defaults; inspect their generated netlists. Layout-derived geometry, full open_pdks integration and a completed LNA schematic remain future work.

## Reinstall symbols on another machine

Run these commands from the repository root with Git installed and an unused destination directory.

```sh
git init vendor/xschem_sky130
git -C vendor/xschem_sky130 remote add origin https://github.com/StefanSchippers/xschem_sky130.git
git -C vendor/xschem_sky130 fetch --depth 1 origin 2bfd7d654e12492d47986b78e68bb770e633b5da
git -C vendor/xschem_sky130 checkout --detach FETCH_HEAD
```

Install Xschem through Ubuntu's package manager, and fetch the device models with the existing `scripts/fetch_models.py`. The newer symbol-file version successfully loaded/netlisted in Xschem 3.4.4 for this NMOS test; the whole symbol catalog has not been compatibility-tested.
