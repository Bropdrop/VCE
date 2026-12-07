#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
d=experiments/distinction_015a
for list in BASELINE SOURCE EVIDENCE; do sha256sum --quiet --check "$d/$list.sha256"; done
python -m experiments.distinction_015a.study replay "$@"
