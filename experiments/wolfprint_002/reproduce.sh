#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=experiments/wolfprint_002
for manifest in BASELINE SOURCE EVIDENCE; do
  sha256sum --check --quiet "$d/$manifest.sha256"
done
python -m experiments.wolfprint_002.provenance
python -m experiments.wolfprint_002.hosted "$d/evidence" --archive
python -m experiments.wolfprint_002.reproduce
