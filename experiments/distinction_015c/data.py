"""Trusted archive steward. New normalized-text partitions exclude both earlier pilots."""
import gzip
import json
from hashlib import sha256
from pathlib import Path

from experiments.distinction_015b.steward import partition, read_inputs

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "distinction_015b"
HISTORY = [PREVIOUS / "evidence" / name for name in ("development-manifest.json.gz", "labels-manifest.json.gz")]


def prepare(cache, development):
    datasets, banned, cost = read_inputs(cache)
    for p in HISTORY:
        raw = p.read_bytes()
        cost["historical_manifest_bytes"] += len(raw)
        for section in json.loads(gzip.decompress(raw)).values():
            banned.update(section["normalized"])
    packets, manifests = {}, {}
    for name, (docs, queries, rels) in datasets.items():
        def fresh(rows):
            cost["historical_overlap_tests"] += len(rows)
            return {i: (sha256(("015C-v1\0" + key).encode("ascii")).hexdigest(), value)
                    for i, (key, value) in rows.items() if key not in banned}
        packets[name], manifests[name] = partition((fresh(docs), fresh(queries), rels), set(), development)
    return packets, manifests, dict(cost)
