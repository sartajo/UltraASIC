"""Check the effect of explicit diffusion squares on two candidate noise results.

Use an existing characterization run as input. This is a sensitivity test, not
extracted geometry. Neither the upstream models nor baseline decks are edited.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np

run=Path(sys.argv[1]).resolve()
out=run/'series_resistance_sensitivity'
out.mkdir(exist_ok=False)
(out/'.spiceinit').write_text('set ngbehavior=hsa\n')
env=dict(os.environ,SPICE_USERINIT_DIR=str(out))
rows=[]
for name in ['detail_p_w90_l0.5_eff12','detail_n_w90_l1.0_eff12']:
    deck=(run/(name+'.cir')).read_text()
    base_noise=np.loadtxt(run/(name+'_noise.dat'),skiprows=1)
    base_en=np.interp(3.5e6,base_noise[:,0],base_noise[:,1])
    for squares in [1,10]:
        case=out/(name+'_squares'+str(squares))
        case.mkdir()
        altered='\n'.join(line+f' nrd={squares} nrs={squares}' if line.startswith('Xdev ') else line for line in deck.splitlines())+'\n'
        path=case/'test.cir'; path.write_text(altered)
        p=subprocess.run(['ngspice','-b',str(path)],cwd=case,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
        (case/'test.log').write_text(p.stdout)
        if p.returncode or 'Error' in p.stdout:
            raise RuntimeError('Sensitivity simulation failed')
        a=np.loadtxt(case/(name+'_noise.dat'),skiprows=1)
        en=float(np.interp(3.5e6,a[:,0],a[:,1]))
        rows.append(dict(candidate=name,nrd_nrs=squares,en_V_rtHz=en,baseline_en_V_rtHz=float(base_en),
                         change_percent=100*(en/base_en-1),warnings=[l for l in p.stdout.splitlines() if 'Warning' in l]))
report={'description':'Hypothetical diffusion-square sensitivity; not extracted layout.', 'cases':rows,
        'all_changes_below_5_percent':all(abs(r['change_percent'])<5 for r in rows)}
(out/'summary.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
sys.exit(0 if report['all_changes_below_5_percent'] else 1)
