#!/usr/bin/env bash
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
d=experiments/wolfprint_003
for list in BASELINE SOURCE EVIDENCE; do sha256sum --check --quiet "$d/$list.sha256"; done
pin=b0a57b95ab041ae891f6b9be3d2c1aeb2dfb6142
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
if [[ $# == 0 ]]; then
    checkout="$scratch/repository"
    git init --quiet "$checkout"
    git -C "$checkout" fetch --quiet --depth=1 https://github.com/Bropdrop/WolfAlibi.git "$pin"
elif [[ $# == 1 ]]; then
    checkout=$1
else
    echo "Usage: bash experiments/wolfprint_003/reproduce.sh [WOLFALIBI_CHECKOUT]" >&2
    exit 2
fi
mkdir "$scratch/pin"
git -C "$checkout" archive "$pin" alibi.py wolfalibi test_wolfprint_gate.py | tar -x -C "$scratch/pin"
(cd "$scratch/pin" && python -m unittest -q test_wolfprint_gate)
PYTHONPATH="$scratch/pin" python -m experiments.wolfprint_003.replay
