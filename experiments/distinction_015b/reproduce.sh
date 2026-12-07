#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
milestone=experiments/distinction_015b
for list in BASELINE SOURCE EVIDENCE; do
    sha256sum --quiet --check "$milestone/$list.sha256"
done
python -m experiments.distinction_015b.study replay "$@"
