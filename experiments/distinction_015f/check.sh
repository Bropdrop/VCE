#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
d=experiments/distinction_015f
for manifest in BASELINE SOURCE EVIDENCE; do
    sha256sum --quiet --check "$d/$manifest.sha256"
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
    archive(Path(sys.argv[1]),corpus)
PY
fi
for ds in arguana nfcorpus scifact; do
    test -s "$cache/$ds.zip" || { echo "Missing $ds.zip; set VCE_015_CACHE or use --acquire." >&2; exit 1; }
done
python -B -m experiments.distinction_015f.study replay --cache "$cache" "$@"
python -B "$d"/checks/ledger.py | cmp - "$d"/claim_ledger.json
