#!/usr/bin/env bash
set -euo pipefail
project=$(git rev-parse --show-toplevel)
cd "$project"
pin=5b0319e141dfc83b32a232399578096165b302af
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
if [[ $# == 0 ]]; then
    checkout="$scratch/repository"
    git init -q "$checkout"
    git -C "$checkout" fetch -q --depth=1 https://github.com/Bropdrop/WolfAlibi.git "$pin"
elif [[ $# == 1 ]]; then
    checkout=$1
else
    echo "Usage: bash experiments/wolfprint_001/reproduce.sh [WOLFALIBI_CHECKOUT]" >&2
    exit 2
fi
mkdir "$scratch/pinned"
git -C "$checkout" archive "$pin" alibi.py wolfalibi | tar -x -C "$scratch/pinned"
PYTHONPATH="$scratch/pinned" python -m experiments.wolfprint_001.replay
