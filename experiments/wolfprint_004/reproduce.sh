#!/usr/bin/env bash
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
d=experiments/wolfprint_004
for list in BASELINE SOURCE EVIDENCE; do sha256sum --check --quiet "$d/$list.sha256"; done
pin=ed8644137929ad801d4edeb50ac318150869abbc
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
if [[ $# == 0 ]]; then
    checkout="$scratch/repository"
    git init --quiet "$checkout"
    git -C "$checkout" fetch --quiet --depth=1 https://github.com/Bropdrop/WolfAlibi.git "$pin"
elif [[ $# == 1 ]]; then
    checkout=$1
else
    echo "Usage: bash experiments/wolfprint_004/reproduce.sh [WOLFALIBI_CHECKOUT]" >&2
    exit 2
fi
mkdir "$scratch/pin"
git -C "$checkout" archive "$pin" alibi.py wolfalibi test_wolfprint_gate.py test_wolfprint_reconciliation.py | tar -x -C "$scratch/pin"
(cd "$scratch/pin" && python -m unittest -q test_wolfprint_gate test_wolfprint_reconciliation)
PYTHONPATH="$scratch/pin" python -m experiments.wolfprint_004.replay
