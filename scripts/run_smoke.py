"""Run real ngspice smoke tests, archive logs, check independent analytic limits."""
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PIN = "f62031a1be9aefe902d6d54cddd6f59b57627436"
MODEL = ROOT / "vendor/sky130_fd_pr"
SIM = shutil.which("ngspice")
if not SIM:
    raise SystemExit("ngspice not found; see docs/toolchain.md")
rev = subprocess.check_output(["git", "-C", str(MODEL), "rev-parse", "HEAD"], text=True).strip()
dirty = subprocess.check_output(["git", "-c", "core.autocrlf=true", "-C", str(MODEL), "status", "--porcelain"], text=True).strip()
if rev != PIN or dirty:
    raise SystemExit("Unexpected or modified model checkout; run scripts/fetch_models.py")
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
OUT = ROOT / "results" / stamp
OUT.mkdir(parents=True)
# Isolate compatibility setup from user startup files; vendor models remain untouched.
(OUT / ".spiceinit").write_text("set ngbehavior=hsa\n")
env = dict(os.environ, SPICE_USERINIT_DIR=str(OUT))
report = {"model_revision": rev, "simulator": subprocess.check_output([SIM, "--version"], text=True),
          "python": sys.version, "results": str(OUT), "runs": {}, "checks": {}}

def run(name):
    source = ROOT / "sim" / (name + ".cir")
    deck = source.read_text().replace("@MODEL_ROOT@", MODEL.as_posix())
    target = OUT / source.name
    target.write_text(deck)
    start = time.perf_counter()
    p = subprocess.run([SIM, "-b", str(target)], cwd=OUT, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    (OUT / (name + ".log")).write_text(p.stdout)
    report["runs"][name] = {"returncode": p.returncode, "seconds": time.perf_counter()-start,
                            "deck_sha256": hashlib.sha256(deck.encode()).hexdigest()}
    if p.returncode or any(line.lower().startswith(("error", "fatal")) for line in p.stdout.splitlines()):
        raise RuntimeError(f"{name} failed; inspect {OUT / (name + '.log')}")

def data(name):
    rows = [[float(x) for x in line.split()] for line in (OUT / name).read_text().splitlines()[1:] if line.strip()]
    if not rows or not all(math.isfinite(x) for row in rows for x in row):
        raise RuntimeError(f"Missing or nonfinite data: {name}")
    return rows

def check(name, ok):
    report["checks"][name] = bool(ok)

try:
    run("behavioral_smoke")
    ac = data("behavior_ac.dat")[0]
    expected_gain = 10 / math.sqrt(1 + 0.35**2)
    expected_phase = -math.degrees(math.atan(0.35))
    check("behavior_ac_gain_0.1pct", abs(ac[1]/expected_gain-1) < .001)
    check("behavior_ac_phase_0.1deg", abs(ac[2]-expected_phase) < .1)
    tran = data("behavior_tran.dat")
    settled = [r for r in tran if r[0] > 1e-6]
    errors = [r[2] - .001*expected_gain*math.sin(2*math.pi*3.5e6*r[0]+math.radians(expected_phase)) for r in settled]
    rms_error = math.sqrt(sum(e*e for e in errors)/len(errors))
    check("behavior_transient_rms_error_lt_10uV", rms_error < 10e-6)
    run("device_smoke")
    op = data("device_op.dat")[0][1]
    dc = data("device_dc.dat")
    gm = data("device_ac.dat")[0][1]
    slope = (dc[71][1]-dc[69][1])/(dc[71][0]-dc[69][0])
    check("device_dc_181_points", len(dc) == 181)
    check("device_on_current_positive_and_bounded", 1e-6 < op < .01)
    check("device_current_monotonic", all(b[1] >= a[1]-1e-12 for a,b in zip(dc,dc[1:])))
    check("device_gate_modulates_current", dc[-1][1] > 100*max(dc[0][1],1e-15))
    check("device_ac_matches_dc_slope_5pct", slope > 0 and abs(gm/slope-1) < .05)
    devtran = data("device_tran.dat")
    check("device_transient_finite_and_positive", len(devtran)>1000 and all(r[2]>0 for r in devtran))
    report["measurements"] = {"behavior_gain_V_V": ac[1], "behavior_phase_deg": ac[2],
        "behavior_transient_rms_error_V": rms_error, "device_Id_A": op,
        "device_ac_transadmittance_S": gm, "device_dc_gm_S": slope}
    # Simple portable SVG plot; no plotting dependency needed for the bootstrap.
    pts = " ".join(f"{60+600*r[0]/1.8:.2f},{330-280*r[1]/dc[-1][1]:.2f}" for r in dc)
    (OUT / "device_dc.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="400"><rect width="100%" height="100%" fill="white"/><text x="50" y="25">SKY130 NMOS TT, W/L=10/0.5 um, Vds=0.9 V, 27 C</text><path d="M60 50V330H660" fill="none" stroke="black"/><polyline points="{pts}" fill="none" stroke="blue" stroke-width="2"/><text x="300" y="380">Vgs: 0 to 1.8 V</text><text x="65" y="48">Id top scale: {dc[-1][1]*1e3:.3f} mA</text></svg>')
    report["status"] = "PASS" if all(report["checks"].values()) else "FAIL"
except Exception as exc:
    report["status"] = "FAIL"
    report["error"] = str(exc)
finally:
    (OUT / "summary.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
sys.exit(0 if report["status"] == "PASS" else 1)
