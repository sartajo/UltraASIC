"""Netlist the first schematic and verify assembly/bias; not LNA sign-off."""
import json
import os
from pathlib import Path
import subprocess
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/xschem'
OUT.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,SPICE_USERINIT_DIR=str(OUT))
p=subprocess.run(['xschem','--rcfile',str(ROOT/'schematics/xschemrc'),'-x','-q','-n','-s',str(ROOT/'schematics/lna_v1.sch')],
                 cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
(OUT/'lna_v1_netlist.log').write_text(p.stdout)
if p.returncode:
    raise SystemExit('Xschem netlisting failed; inspect log')
p=subprocess.run(['ngspice','-b','lna_v1.spice'],cwd=OUT,env=env,text=True,
                 stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
(OUT/'lna_v1_simulation.log').write_text(p.stdout)
if p.returncode or 'Error' in p.stdout:
    raise SystemExit('ngspice failed; inspect log')
op=np.loadtxt(OUT/'lna_v1_op.dat',skiprows=1,ndmin=2)[0]
ac=np.loadtxt(OUT/'lna_v1_ac.dat',skiprows=1,ndmin=2)
tran=np.loadtxt(OUT/'lna_v1_tran.dat',skiprows=1,ndmin=2)
at=lambda f: float(np.interp(f,ac[:,0],ac[:,1]))
dc_gain=at(1e4)
cutoff=float(np.interp(dc_gain/np.sqrt(2),ac[::-1,1],ac[::-1,0]))
checks={'finite':bool(all(np.all(np.isfinite(a)) for a in [op,ac,tran])),
        'output_near_mid_supply':bool(.8<op[2]<1.0),
        'current_near_characterized_point':bool(115e-6<op[3]<130e-6),
        'low_frequency_gain_near_10':bool(9<dc_gain<11),
        'inverting_at_low_frequency':bool(abs(abs(ac[0,3])-180)<1),
        'small_signal_transient_inside_rails':bool(np.all((tran[:,2]>0)&(tran[:,2]<1.8)))}
report={'checks':checks,'status':'PASS' if all(checks.values()) else 'FAIL',
        'scope':'Initial assembly/bias checks only. Ideal bias and source; ideal passive devices.',
        'gate_V':float(op[1]),'output_V':float(op[2]),'supply_current_A':float(op[3]),'power_W':float(op[4]),
        'gain_10kHz_V_V':dc_gain,'gain_3p5MHz_V_V':at(3.5e6),'gain_2MHz_V_V':at(2e6),
        'gain_5MHz_V_V':at(5e6),'band_variation_2to5MHz_dB':float(20*np.log10(at(2e6)/at(5e6))),
        'estimated_f3dB_Hz':cutoff}
(OUT/'lna_v1_summary.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['status']=='PASS' else 1)
