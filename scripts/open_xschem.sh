#!/usr/bin/env bash
set -euo pipefail
afe_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$afe_root"
exec xschem --rcfile "$afe_root/schematics/xschemrc" "${1:-$afe_root/schematics/device_smoke.sch}"
