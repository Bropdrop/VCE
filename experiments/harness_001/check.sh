#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
sha256sum -c experiments/harness_001/FROZEN.sha256
out=$(mktemp)
trap 'rm -f "$out"' EXIT
python3 -B -m experiments.harness_001.study --output "$out"
test "$(sha256sum "$out" | awk '{print $1}')" = "$(cat experiments/harness_001/EVIDENCE.sha256)"
python3 -B -m experiments.harness_001.verify "$out"
