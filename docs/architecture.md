# Architecture and initial specification

## Established context

Sonolite uses a single-element transducer centered near 3.5 MHz. The first IC milestone is a receive LNA and filter with external high-voltage pulsing and T/R protection. Both receive interfaces below are under consideration.

Sonolite README at commit `ed0b753b64b6fe949ecb82facf2b735a12f4dd7e` describes a PicoScope 2204A, pulser-board receive chain, preamplifier and low-pass filter. Its 5 kHz / 2 Vpp figures describe the pulser trigger, not transducer voltage or echo amplitude. The 4 cm scan is lateral travel, not a specified imaging depth. Earlier README settings differ; record actual acquisition configuration per measurement.

## Two possible interfaces

`Transducer -> external T/R protection -> AC coupling/bias -> LNA -> filter -> external instrument`

or

`Transducer -> existing pulser-board receive amplifier -> attenuation/AC coupling -> IC receive block -> external instrument`

The latter tests a downstream amplifier and cannot demonstrate transducer-referred noise without de-embedding the board gain/noise. Preserve both testbench modes. Keep external protection capacitance, leakage, clamp impedance and cable loading in the model. The IC must not be connected directly to the HV transmit node. Behavioral limiting alone cannot establish device electrical overstress safety.

## Provisional design targets, not measured requirements

| Item | Initial target / sweep | Reason and validation |
|---|---|---|
| Core supply | 1.8 V nominal; 1.62–1.98 V exploration | SKY130 1.8 V devices; verify allowed terminal biases against PDK before adopting extremes |
| Receive signal band | 2–5 MHz | Exploratory band enclosing 3.5 MHz; replace with measured echo spectrum |
| LNA gain | 20 dB at 3.5 MHz, ±2 dB initial tolerance | Modest fixed gain before later TGC; at gain 10, 10 mV peak gives 100 mV peak output |
| LNA bandwidth | <1 dB variation over 2–5 MHz | Keep LNA broader than filter; a single pole needs about 10 MHz or higher for this flatness |
| Filter | Begin with 10 MHz single-pole low-pass; later compare 2-pole 7 MHz Butterworth | Isolate loading/pole reasoning first; no ADC anti-alias claim until ADC rate and stopband targets exist |
| Input source | 50, 200, 1000 ohm resistive cases; capacitance 20, 100, 500 pF | Sensitivity cases only; replace with complex impedance and cable/protection model |
| Input loading | Initial goal Cin <=5 pF, bias resistance >=100 kohm | Quantify gain lost with each source; 1 kohm/5 pF alone gives a 31.8 MHz pole; external capacitance may dominate |
| Input noise | <=5 nV/sqrt(Hz) at 3.5 MHz for LNA alone | Budget hypothesis, not acoustic sensitivity; integrate 2–5 MHz noise including source/protection separately |
| Linear signal | 10 mV peak at IC input; THD <-40 dBc at 3.5 MHz | Initial single-tone target; sweep to measure input P1dB and clipping separately |
| Power | <=5 mW LNA + filter at nominal supply | First allocation; include bias generation and output buffer when implemented |
| Output load | 1 Mohm || 5 pF core test; separately 10–100 pF instrument/cable loads | A core LNA is not automatically a cable driver; add buffer when required |
| Overload | Explore both polarities with bounded, in-rail input bursts; vary duration 0.1–10 us | Measure recovery after overload ends; not a clamp/survival validation |
| Recovery | Provisional <=5 us to restore small-echo amplitude within 1% and baseline within 1 mV | Define at output against a no-overload reference; relate to required earliest echo only after measurement |

With white 5 nV/sqrt(Hz) input noise, an ideal rectangular 3 MHz band integrates to about 8.66 uV rms. A 10 mV peak sinusoid is 7.07 mV rms, giving about 58 dB ratio before source/filter noise and distortion. This is budget arithmetic, not simulated dynamic range. Actual equivalent noise bandwidth and frequency-dependent gain must be integrated.

## Circuit reasoning for the next step

Start by characterizing an NMOS common-source stage with resistive load and source degeneration. It exposes gm, ro, bias headroom, resistor noise and gain directly. It is a learning candidate, not a selected final LNA. An active load raises gain but adds noise and bias sensitivity; a cascode reduces Miller coupling but spends voltage headroom. Common-gate input matching costs roughly gm=1/Rsource and should not be imposed without knowing the transducer impedance. A feedback amplifier can improve gain stability/linearity but introduces loop stability and additional device noise.

For a rough channel-noise estimate, en²≈4kTγ/gm. With γ=2/3 and 300 K, 5 nV/sqrt(Hz) suggests gm≈0.44 mS before resistor, flicker and other device noise. Gain≈gm*(RD||ro)/(1+gm*RS). For gm≈1 mS and gain≈10 without degeneration, RD||ro≈10 kohm; a 0.9 V resistor drop then allows only about 90 uA. That requires gm/Id≈11 V^-1, a plausible characterization starting point rather than a sizing result. Extract real gm/Id and capacitance vs geometry before choosing W/L. Check VDS margin over full signal swing and corners.

A filter capacitor across the output load creates a pole dependent on actual output resistance. A separate ideal RC filter does not demonstrate transistor filter implementation. First measure this loading interaction; then decide whether a buffer or active filter is needed.

## Measurements needed before freezing specifications

1. Transducer complex impedance versus frequency (approximately 0.5–15 MHz), with fixture/cable calibration; identify resonance, antiresonance and loaded bandwidth. Fit BVD only if the data support it.
2. Echo waveform at each accessible interface, with volts/time units, sample rate, probe impedance/capacitance, attenuation, board gain, target distance and coupling medium. Capture weak and strong reflectors and a transmit-only/no-echo baseline.
3. Protected-input residual transmit voltage, clamp current estimate, ringdown duration and recovery versus PRF. Establish allowed pin voltage/current from device limits and protection design.
4. Existing receive gain/phase, noise and output impedance; external output load and intended later ADC full-scale/sample rate.

The first examined `bMode/Data/20260225python_01.csv` has 0.00032000 ms sample spacing (3.125 MS/s). Its Nyquist frequency is below 3.5 MHz: it cannot establish unaliased RF bandwidth. Other captures need independent time-unit and acquisition-setting checks. No echo-amplitude requirement has been inferred from these files.

## Verification gates

Record OP currents/voltages/gm/gds, gain/phase and input impedance, output swing, integrated input/output noise (2–5 MHz), THD, input P1dB, power and overload recovery. Use coherent settled waveforms for FFTs; halve maximum timestep to check numerical convergence. Use identical source/load/bias and stimulus in behavioral and transistor comparisons; report gain/phase/time-domain errors and repeated wall times including stated startup overhead. Behavioral noise and saturation must be explicitly modeled before claiming those comparisons.

Run TT/FF/SS/FS/SF where supplied, supply and temperature grids (-20, 27, 85 C provisional). Global corners are not mismatch. Audit statistical model switches and instance independence; record seeds/sample counts and label any hand-added variations as sensitivity tests. Later DRC/LVS/PEX results must name tool/deck versions, unresolved violations and extracted elements. None of these gates is satisfied by a device smoke test.
