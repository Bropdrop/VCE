#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
d=experiments/distinction_015d
for manifest in BASELINE SOURCE EVIDENCE; do
    sha256sum --quiet --check "$d/$manifest.sha256"
done
python -B -m experiments.distinction_015d.study replay "$@"
