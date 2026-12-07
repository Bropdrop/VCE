#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
d=experiments/distinction_015e
for list in BASELINE SOURCE EVIDENCE; do
    sha256sum --quiet --check "$d/$list.sha256"
done
cache=${VCE_015_CACHE:-"$HOME/.cache/vce-015a"}
if [[ ${1:-} == --acquire ]]; then
    shift
    python -B - "$cache" <<'PY'
import sys
from pathlib import Path
from experiments.distinction_015a.common import CORPORA
from experiments.distinction_015a.steward import archive
for corpus in CORPORA:
    archive(Path(sys.argv[1]), corpus)
PY
fi
for ds in arguana nfcorpus scifact; do
    test -s "$cache/$ds.zip" || { echo "Missing $ds.zip in $cache. Use --acquire or set VCE_015_CACHE." >&2; exit 1; }
done
bash experiments/distinction_015d/check.sh > /dev/null
python -B -m experiments.distinction_015e.study replay --cache "$cache" "$@"
python -B "$d"/checks/reconcile.py | cmp - "$d"/claim_ledger.json
