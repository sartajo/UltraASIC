"""SKY130 model characterization. Run --pilot first, then without arguments.

Isolated device fixtures, not an LNA verification suite. All dimensions are um.
PMOS uses source/bulk=0 and negative gate/drain DC biases; results use magnitudes.
"""
import argparse
import csv
import datetime as dt
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PDK = ROOT / 'vendor/sky130_fd_pr'
PIN = 'f62031a1be9aefe902d6d54cddd6f59b57627436'
PARAMS = ['gm', 'gds', 'vdsat']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_csv(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

class Suite:
    def __init__(self):
        self.out = ROOT / 'results' / ('characterization_' + dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
        self.out.mkdir(parents=True, exist_ok=False)
        (self.out / '.spiceinit').write_text('set ngbehavior=hsa\n')
        self.env = dict(os.environ, SPICE_USERINIT_DIR=str(self.out), MPLCONFIGDIR=str(self.out / 'mplconfig'))
        self.report = {'model_revision': PIN, 'python': sys.version, 'script_sha256': sha(Path(__file__)),
                       'simulator': subprocess.check_output(['ngspice', '--version'], text=True),
                       'runs': [], 'checks': {}, 'status': 'RUNNING'}
        actual = subprocess.check_output(['git','-C',str(PDK),'rev-parse','HEAD'], text=True).strip()
        if actual != PIN:
            raise RuntimeError('Unexpected PDK revision')
        # Audit only files used by this suite, normalizing CRLF for Git comparison.
        self.report['model_files'] = {}
        for kind in ['n', 'p']:
            directory = PDK / 'cells' / (kind + 'fet_01v8')
            for path in sorted(directory.glob('*.spice')) + ([PDK/'models/parameters/lod.spice'] if kind=='p' else []):
                rel = path.relative_to(PDK).as_posix()
                committed = subprocess.check_output(['git','-C',str(PDK),'show',f'{PIN}:{rel}'])
                if path.read_bytes().replace(b'\r\n', b'\n') != committed.replace(b'\r\n', b'\n'):
                    raise RuntimeError(f'Modified model: {rel}')
                self.report['model_files'][rel] = sha(path)
        print('Results:', self.out, flush=True)

    def checkpoint(self):
        (self.out / 'summary.json').write_text(json.dumps(self.report, indent=2))

    def check(self, name, passed):
        self.report['checks'][name] = bool(passed)

    def run(self, name, kind, w, l, vd, temp=27, corner='tt', vg=.7, analysis='dc', step=.01):
        sign = 1 if kind == 'n' else -1
        model = f'sky130_fd_pr__{kind}fet_01v8'
        folder = (PDK / 'cells' / (kind+'fet_01v8')).as_posix()
        internal = f'@m.xdev.m{model}'
        prefix = f'''{name}: isolated {kind.upper()}MOS characterization
.include "{PDK.as_posix()}/models/parameters/lod.spice"
.include "{folder}/{model}__mismatch.corner.spice"
.include "{folder}/{model}__{corner}.corner.spice"
.options scale=1u
.temp {temp}
Vd d 0 {sign*vd}
Vg g 0 {sign*vg} ac 1 sin({sign*vg} 1m 3.5meg)
Xdev d g 0 0 {model} w={w} l={l}
* Noiseless 1-ohm transimpedance monitor for drain-source current.
Hmonitor mon 0 Vd 1
.control
set noaskquit
set numdgt=12
set wr_singlescale
set wr_vecnames
save all {' '.join(internal+'['+p+']' for p in PARAMS)}
'''
        if analysis == 'dc':
            commands = f'''dc Vg 0 {sign*1.8} {sign*step}
let ids=abs(i(vd))
let gm={internal}[gm]
let gds={internal}[gds]
let vdsat={internal}[vdsat]
wrdata {name}.dat ids gm gds vdsat
'''
        elif analysis == 'detail':
            commands = f'''op
let ids=abs(i(vd))
let gm={internal}[gm]
let gds={internal}[gds]
let vdsat={internal}[vdsat]
wrdata {name}_op.dat ids gm gds vdsat
ac lin 1 3.5meg 3.5meg
let cin=-imag(i(vg))/(2*PI*3.5e6)
let y21=mag(i(vd))
let gm_real=abs(real(i(vd)))
wrdata {name}_ac.dat cin y21 gm_real
noise v(mon) Vg dec 50 10k 100meg
setplot noise1
wrdata {name}_noise.dat inoise_spectrum onoise_spectrum
'''
        else:
            commands = f'''tran {step} 4u 0 {step}
let ids=abs(i(vd))
wrdata {name}_tran.dat v(g) ids
'''
        deck = self.out / (name+'.cir')
        deck.write_text(prefix+commands+'quit\n.endc\n.end\n')
        start = time.perf_counter()
        try:
            p = subprocess.run(['ngspice','-b',str(deck)],cwd=self.out,env=self.env,
                               text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
            log = p.stdout
        except subprocess.TimeoutExpired as exc:
            log = str(exc)
            (self.out / (name+'.log')).write_text(log)
            raise
        (self.out / (name+'.log')).write_text(log)
        self.report['runs'].append(dict(name=name,seconds=time.perf_counter()-start,returncode=p.returncode,
                                       deck_sha256=sha(deck),warnings=[s for s in log.splitlines() if 'warning' in s.lower()]))
        if p.returncode or re.search(r'(?im)^\s*(error|fatal)|no such vector|no such parameter|out of range',log):
            self.checkpoint()
            raise RuntimeError(f'{name}: simulator error, inspect log')
        return self.data(name+'.dat') if analysis == 'dc' else None

    def data(self, name):
        a = np.loadtxt(self.out/name,skiprows=1,ndmin=2)
        if not np.all(np.isfinite(a)):
            raise RuntimeError(f'Nonfinite output in {name}')
        return a

def bias_for(curve, target):
    ratio = curve[:,2]/np.maximum(curve[:,1],1e-30)
    valid = curve[:,1]>1e-9
    idx = np.where(valid[:-1]&valid[1:]&(ratio[:-1]>=target)&(ratio[1:]<=target))[0]
    if not len(idx):
        raise RuntimeError(f'No gm/Id={target} crossing in characterized range')
    i = idx[0]
    return float(np.interp(target,ratio[i:i+2][::-1],abs(curve[i:i+2,0])[::-1]))

def main(pilot=False):
    suite = Suite()
    try:
        curves, rows, details, pvt = {}, [], [], []
        # 100 um is an exclusive upper bin boundary in these raw models.
        geometries = list(itertools.product(['n','p'],[10,30,90],[.15,.5,1.0]))
        if pilot:
            geometries = [('n',30,.5),('p',30,.5)]
        for kind,w,l in geometries:
            for vd in ([.9] if pilot else [.3,.6,.9]):
                name = f'dc_{kind}_w{w}_l{l}_vd{vd}'
                a = suite.run(name,kind,w,l,vd)
                curves[(kind,w,l,vd)] = a
                slope = np.gradient(a[:,1],abs(a[:,0]))
                valid = (a[:,1]>1e-6)&(a[:,1]<2e-3)&(abs(a[:,0])<1.7)
                suite.check(name+'_points',len(a)==181)
                suite.check(name+'_monotonic',np.all(np.diff(a[:,1])>=-1e-12))
                suite.check(name+'_gm_derivative',np.max(abs(slope[valid]/a[valid,2]-1))<.03)
                for v,idc,gm,gds,vdsat in a:
                    rows.append(dict(kind=kind,w_um=w,l_um=l,vds_V=vd,vgs_V=abs(v),id_A=idc,gm_S=gm,
                                     gds_S=gds,gm_id_Vinv=gm/max(idc,1e-30),vdsat_V=abs(vdsat)))
            print('DC',kind,w,l,flush=True)
        write_csv(suite.out/'dc_sweep.csv',rows)
        for kind,w,l in geometries:
            for efficiency in ([15] if pilot else [12,18]):
                vg = bias_for(curves[(kind,w,l,.9)],efficiency)
                name = f'detail_{kind}_w{w}_l{l}_eff{efficiency}'
                suite.run(name,kind,w,l,.9,vg=vg,analysis='detail')
                op = suite.data(name+'_op.dat')[0]
                ac = suite.data(name+'_ac.dat')[0]
                noise = suite.data(name+'_noise.dat')
                en = float(np.interp(3.5e6,noise[:,0],noise[:,1]))
                frequencies = np.r_[2e6,noise[(noise[:,0]>2e6)&(noise[:,0]<5e6),0],5e6]
                integrated = np.sqrt(np.trapezoid(np.interp(frequencies,noise[:,0],noise[:,1])**2,frequencies))
                suite.check(name+'_bias',abs(op[2]/op[1]/efficiency-1)<.01)
                suite.check(name+'_cap_positive',0<ac[1]<1e-10)
                # Compare conductance with conductance, excluding capacitive quadrature current.
                suite.check(name+'_ac_gm_real',abs(ac[3]/op[2]-1)<.02)
                suite.check(name+'_noise_positive',np.all(noise[:,1:]>0))
                details.append(dict(kind=kind,w_um=w,l_um=l,target_gm_id=efficiency,vgs_V=vg,id_A=op[1],gm_S=op[2],
                    gm_id_Vinv=op[2]/op[1],gds_S=op[3],intrinsic_gain=op[2]/op[3],vdsat_V=abs(op[4]),
                    cin_F=ac[1],en_3p5MHz_V_rtHz=en,en_2to5MHz_Vrms=integrated,
                    current_budget_mW_at_1p8V=1.8*op[1]*1e3))
                print('Noise / AC',name,flush=True)
        write_csv(suite.out/'candidate_biases.csv',details)
        if not pilot:
            for kind in ['n','p']:
                fixed_vg = bias_for(curves[(kind,30,.5,.9)],15)
                for corner,temp,vd in itertools.product(['tt','ff','ss','fs','sf'],[-20,27,85],[.3,.6,.9]):
                    name = f'pvt_{kind}_{corner}_{temp}_vd{vd}'
                    a = suite.run(name,kind,30,.5,vd,temp,corner)
                    vals = [float(np.interp(fixed_vg,abs(a[:,0]),a[:,j])) for j in range(1,5)]
                    pvt.append(dict(kind=kind,corner=corner,temp_C=temp,vds_V=vd,vgs_fixed_V=fixed_vg,
                                    id_A=vals[0],gm_S=vals[1],gds_S=vals[2],vdsat_V=abs(vals[3])))
                    suite.check(name+'_finite_positive',all(v>0 for v in vals[:3]))
                print('Corners / temperature / drain bias',kind,flush=True)
            write_csv(suite.out/'process_temperature_bias.csv',pvt)
            # Independent drain-voltage derivative check and timestep convergence.
            for kind in ['n','p']:
                vg = bias_for(curves[(kind,30,.5,.9)],15)
                probe = []
                for vd in [.899,.901]:
                    name=f'gds_{kind}_{vd}'
                    suite.run(name,kind,30,.5,vd,vg=vg,analysis='detail')
                    probe.append(suite.data(name+'_op.dat')[0])
                gds_fd=(probe[1][1]-probe[0][1])/.002
                suite.check(kind+'_gds_derivative',abs(gds_fd/np.mean([r[3] for r in probe])-1)<.01)
                waves=[]
                for step in [1e-9,.5e-9]:
                    name=f'tran_{kind}_{step}'
                    suite.run(name,kind,30,.5,.9,vg=vg,analysis='tran',step=step)
                    waves.append(suite.data(name+'_tran.dat'))
                t=np.linspace(2e-6,4e-6,4001)
                currents=[np.interp(t,a[:,0],a[:,2]) for a in waves]
                error=float(np.sqrt(np.mean((currents[0]-currents[1])**2))/np.std(currents[1]))
                suite.check(kind+'_timestep_convergence',error<.001)
                suite.report[kind+'_transient_relative_rms_error']=error
            plot(suite,curves,details,pvt)
        suite.report['sweep_rows']=len(rows)
        suite.report['pvt_gate_sweep_rows']=len(pvt)*181
        suite.report['numpy']=np.__version__
        suite.report['candidate_biases']=details
        suite.report['pvt_bias_points']=len(pvt)
        suite.report['status']='PASS' if all(suite.report['checks'].values()) else 'FAIL'
        suite.report['failed_checks']=[k for k,v in suite.report['checks'].items() if not v]
    except Exception as exc:
        suite.report['status']='FAIL'
        suite.report['error']=str(exc)
        raise
    finally:
        suite.checkpoint()
        print(suite.report['status'],len(suite.report['runs']),'decks;',sum(suite.report['checks'].values()),'/',len(suite.report['checks']),'checks',flush=True)
        print(suite.report.get('failed_checks',[]),flush=True)
    return 0 if suite.report['status']=='PASS' else 1

def plot(suite,curves,details,pvt):
    os.environ['MPLCONFIGDIR']=str(suite.out/'mplconfig')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8),constrained_layout=True)
    for kind in ['n','p']:
        for l in [.15,.5,1.0]:
            a=curves[(kind,30,l,.9)]
            good=(a[:,1]>1e-6)&(a[:,1]<2e-3)
            axes[0,0].semilogx(a[good,1]*1e6,a[good,2]/a[good,1],label=f'{kind.upper()} L={l} um')
            axes[0,1].semilogx(a[good,1]*1e6,a[good,2]/a[good,3],label=f'{kind.upper()} L={l} um')
        chosen=[d for d in details if d['kind']==kind]
        axes[1,0].scatter([d['id_A']*1e6 for d in chosen],[d['en_3p5MHz_V_rtHz']*1e9 for d in chosen],label=kind.upper())
        axes[1,1].scatter([d['cin_F']*1e12 for d in chosen],[d['en_3p5MHz_V_rtHz']*1e9 for d in chosen],label=kind.upper())
    axes[0,0].set(xlabel='Drain current magnitude (uA)',ylabel='gm/Id (1/V)',title='Bias efficiency: W=30 um, TT, 27 C, |Vds|=0.9 V')
    axes[0,1].set(xlabel='Drain current magnitude (uA)',ylabel='gm/gds (V/V)',title='Intrinsic gain; not loaded amplifier gain')
    axes[1,0].set(xlabel='Drain current magnitude (uA)',ylabel='Input noise at 3.5 MHz (nV/sqrt(Hz))',title='18 geometries at gm/Id targets 12 and 18')
    axes[1,1].set(xlabel='Input capacitance, AC-clamped drain (pF)',ylabel='Input noise at 3.5 MHz (nV/sqrt(Hz))',title='Device-only noise versus input loading')
    for ax in axes.flat:
        ax.grid(True,alpha=.25); ax.legend(fontsize=8)
    fig.savefig(suite.out/'device_tradeoffs.png',dpi=160)
    fig.savefig(suite.out/'device_tradeoffs.svg')
    plt.close(fig)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--pilot',action='store_true')
    args=parser.parse_args()
    import numpy as np
    sys.exit(main(args.pilot))
