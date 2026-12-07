#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
bash experiments/distinction_015c/reproduce.sh "$@"
python -m experiments.distinction_015c.supplement.historical "$@"
python -m experiments.distinction_015c.supplement.check_records
