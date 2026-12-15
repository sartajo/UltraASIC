"""Fetch the pinned public model checkout; never overwrite an existing checkout."""
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
REV = "f62031a1be9aefe902d6d54cddd6f59b57627436"
DEST = ROOT / "vendor" / "sky130_fd_pr"
URL = "https://github.com/google/skywater-pdk-libs-sky130_fd_pr.git"

def git(*args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=true", *args], text=True).strip()

if not DEST.exists():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    git("init", str(DEST))
    git("-C", str(DEST), "remote", "add", "origin", URL)
    git("-C", str(DEST), "fetch", "--depth", "1", "origin", REV)
    git("-C", str(DEST), "checkout", "--detach", "FETCH_HEAD")
actual = git("-C", str(DEST), "rev-parse", "HEAD")
if actual != REV or git("-C", str(DEST), "status", "--porcelain"):
    raise SystemExit("Model checkout differs from pin or is dirty; inspect manually.")
print(f"Models verified at {actual}; license retained in {DEST}")
