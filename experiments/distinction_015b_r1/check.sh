#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
dir=experiments/distinction_015b_r1
for manifest in BASELINE SOURCE EVIDENCE; do
    sha256sum --quiet --check "$dir/$manifest.sha256"
done
cache=${VCE_015_CACHE:-"$HOME/.cache/vce-015a"}
if [[ ${1:-} == --acquire ]]; then
    shift
    python -B - "$cache" <<'PY'
from pathlib import Path
import sys
from experiments.distinction_015a.common import CORPORA
from experiments.distinction_015a.steward import archive

for corpus in CORPORA:
    archive(Path(sys.argv[1]), corpus)
PY
fi
python -B -m experiments.distinction_015b_r1.study replay --cache "$cache" "$@"
