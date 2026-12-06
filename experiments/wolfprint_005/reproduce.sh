#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
exp=experiments/wolfprint_005
for inventory in BASELINE SOURCE EVIDENCE; do
  sha256sum --check --quiet "$exp/$inventory.sha256"
done
python -m unittest -q experiments.wolfprint_005.test_boundaries
python -m experiments.wolfprint_005.archive
python -m experiments.wolfprint_005.replay
