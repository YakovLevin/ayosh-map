#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/fetch_sources.sh
for s in 1_build_layers 2_add_population 3_build_streets 4_build_standalone; do echo "== $s"; python3 -I "scripts/$s.py"; done
