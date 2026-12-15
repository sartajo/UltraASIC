"""Publish a compact portfolio report from an explicitly selected completed run.

Usage: python3 scripts/report_characterization.py results/characterization_<UTC>
"""
import csv
import json
import os
from pathlib import Path
import shutil
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
run=Path(sys.argv[1]).resolve()
summary=json.loads((run/'summary.json').read_text())
if summary['status']!='PASS':
    raise SystemExit('Refusing to publish a passing report from a failed/incomplete run')
os.environ['MPLCONFIGDIR']=str(run/'mplconfig')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(name):
    with (run/name).open() as f:
        return [{k:(v if k in ('kind','corner') else float(v)) for k,v in row.items()} for row in csv.DictReader(f)]

points=read('candidate_biases.csv')
pvt=read('process_temperature_bias.csv')
evidence=ROOT/'docs'/'characterization-evidence'
evidence.mkdir(exist_ok=True)
for filename in ['candidate_biases.csv','process_temperature_bias.csv','summary.json']:
    shutil.copyfile(run/filename,evidence/filename)

fig,axes=plt.subplots(1,2,figsize=(11,4.5),constrained_layout=True)
for kind,marker in [('n','o'),('p','s')]:
    d=[r for r in points if r['kind']==kind]
    axes[0].scatter([r['id_A']*1e6 for r in d],[r['en_3p5MHz_V_rtHz']*1e9 for r in d],label=kind.upper()+'MOS',marker=marker)
    axes[1].scatter([r['intrinsic_gain'] for r in d],[r['en_3p5MHz_V_rtHz']*1e9 for r in d],label=kind.upper()+'MOS',marker=marker)
for ax in axes:
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.axhline(5,color='gray',linestyle='--',label='Provisional device noise target')
    ax.set_ylabel('Input noise at 3.5 MHz (nV/sqrt(Hz))')
    ax.grid(True,which='both',alpha=.2); ax.legend(fontsize=8)
axes[0].set_xlabel('Drain current magnitude (uA)')
axes[1].set_xlabel('Intrinsic gain gm/gds (V/V)')
axes[1].axvline(10,color='gray',linestyle=':')
fig.suptitle('SKY130 isolated devices: TT, 27 C, |VDS|=0.9 V\n18 geometries, gm/Id targets 12 and 18; no load or bias-network noise')
fig.savefig(evidence/'noise_tradeoffs.png',dpi=170)
fig.savefig(evidence/'noise_tradeoffs.svg')
plt.close(fig)

selected=[r for r in points if r['w_um']==90 and r['target_gm_id']==12 and (r['kind']=='p' or r['l_um']>=.5)]
lines=[
'# SKY130 transistor characterization results',
'',
f"Run `{run.name}`: **{len(summary['runs'])} simulation decks completed; {sum(summary['checks'].values())}/{len(summary['checks'])} numerical and model-consistency checks passed.**",
'',
'This is device characterization, not LNA verification. See [method and failure history](characterization-method.md).',
'',
'## Coverage',
'',
f"- {summary['sweep_rows']:,} nominal DC bias points across 18 geometries and three drain voltages.",
f"- {summary['pvt_gate_sweep_rows']:,} additional gate-sweep points across five corners, three temperatures and three drain voltages, with {summary['pvt_bias_points']} fixed-gate-bias results extracted.",
'- 36 detailed bias points with operating point, 3.5 MHz AC input capacitance and 10 kHz–100 MHz noise spectra.',
'- Independent gm/gds derivative checks and transient timestep comparison (1 ns versus 0.5 ns).',
'- No stochastic mismatch, full amplifier supply/PVT test, extracted parasitics or silicon correlation.',
'',
'## LNA candidates',
'',
'These selected points all have W=90 um, gm/Id approximately 12 V^-1, TT, 27 C and |VDS|=0.9 V. Width is a characterization parameter; final fingers and layout remain undecided.',
'',
'| Device | L (um) | Id (uA) | gm (mS) | gm/gds | Cin (pF) | Noise at 3.5 MHz (nV/sqrt(Hz)) | 2–5 MHz noise (uV rms) | 1.8 V branch allocation (mW) |',
'|---|---:|---:|---:|---:|---:|---:|---:|---:|'
]
for r in selected:
    lines.append(f"| {r['kind'].upper()}MOS | {r['l_um']:g} | {r['id_A']*1e6:.2f} | {r['gm_S']*1e3:.3f} | {r['intrinsic_gain']:.1f} | {r['cin_F']*1e12:.3f} | {r['en_3p5MHz_V_rtHz']*1e9:.2f} | {r['en_2to5MHz_Vrms']*1e6:.2f} | {r['current_budget_mW_at_1p8V']:.3f} |")
lines += ['',
'The shortest PMOS has the lowest modeled noise here, but intrinsic gain below 8 V/V cannot deliver our provisional 10 V/V gain in a simple common-source stage. The 0.5 um PMOS is a stronger first candidate: approximately 3.43 nV/sqrt(Hz), 122 uA and intrinsic gain 128 V/V. Keep NMOS L=1 um as a comparison. This is a starting point for circuit tests, not a final device selection.',
'',
'Cin is measured with the drain AC-clamped. Actual LNA input loading includes Miller multiplication and external protection, pad and cable capacitance. Device noise excludes load/bias/source noise; the 1.8 V column is a current budget, not total implemented circuit power.',
'',
'![Noise versus current and intrinsic gain](characterization-evidence/noise_tradeoffs.png)',
'',
'## Bias robustness',
'',
'For W/L=30/0.5 um and |VDS|=0.9 V, hold the gate voltage at the TT gm/Id=15 bias while varying corners and temperature:',
'',
'| Device | Fixed gate-source magnitude (V) | Minimum Id (uA) | Maximum Id (uA) |',
'|---|---:|---:|---:|'
]
for kind in ['n','p']:
    d=[r for r in pvt if r['kind']==kind and r['vds_V']==.9]
    lines.append(f"| {kind.upper()}MOS | {d[0]['vgs_fixed_V']:.4f} | {min(r['id_A'] for r in d)*1e6:.2f} | {max(r['id_A'] for r in d)*1e6:.2f} |")
lines += ['',
'This large fixed-gate-bias current variation means a fixed voltage alone is not an adequate bias strategy. We need a bias circuit and must recheck its output current, headroom and power across corners. These extrema do not describe a completed LNA or a 90 um-wide candidate.',
'',
'## Numerical results and reproducibility',
'',
f"Transient waveform relative RMS change after halving timestep: NMOS {summary['n_transient_relative_rms_error']*100:.5f}%, PMOS {summary['p_transient_relative_rms_error']*100:.5f}% (relative to AC drain-current RMS).",
'',
f"Simulator subprocess wall time summed over this run: {sum(r['seconds'] for r in summary['runs']):.1f} s; excludes model audit and plotting. This is not a behavioral-model speedup measurement.",
'',
'Raw decks, logs, DC curves and spectra remain in the ignored run directory. The [summary](characterization-evidence/summary.json), [candidate table](characterization-evidence/candidate_biases.csv) and [corner table](characterization-evidence/process_temperature_bias.csv) are retained here for the portfolio. The summary records script/model/deck hashes, versions and all checks. Generated deck hashes contain host-dependent paths.',
'',
'```sh',
'python3 scripts/characterize.py',
f'python3 scripts/report_characterization.py results/{run.name}',
'```',
'',
'Next: implement a loaded common-source stage and a defensible bias arrangement, then measure gain/bandwidth/noise/swing with source and load sensitivity. Include load-resistor noise and overload recovery before describing it as a verified LNA.'
]
warning_runs=sum(bool(r['warnings']) for r in summary['runs'])
lines += ['', '## Simulator warnings and sensitivity check', '',
f'{warning_runs} detailed/noise decks reported source/drain conductance resets to 1000 S with the default zero diffusion-square parameters. These warnings are retained in the logs and summary; the numerical PASS does not mean a warning-free model setup.', '']
sensitivity=run/'series_resistance_sensitivity'/'summary.json'
if sensitivity.exists():
    sens=json.loads(sensitivity.read_text())
    shutil.copyfile(sensitivity,evidence/'series_resistance_sensitivity.json')
    worst=max(abs(c['change_percent']) for c in sens['cases'])
    lines += [f'Four additional decks applied explicit nrd=nrs=1 and 10 squares to the PMOS 90/0.5 and NMOS 90/1 candidates. Their warnings disappeared and modeled noise at 3.5 MHz changed by at most {worst:.3f}%. This bounds sensitivity for those two candidates only; it is not a substitute for layout-derived resistance and junction geometry. [Sensitivity results](characterization-evidence/series_resistance_sensitivity.json).', '']
(ROOT/'docs'/'characterization-results.md').write_text('\n'.join(lines)+'\n')
print(ROOT/'docs'/'characterization-results.md')
