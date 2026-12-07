"""Evaluator-owned public-archive partitioner. Selection receives only its released panel."""
from hashlib import sha256
import gzip
import json

from experiments.distinction_015a.common import CORPORA, HERE as A
from experiments.distinction_015b.steward import ordered, read_inputs
from .contract import HERE, hashof, need, pack


def allocate(cache, phase, bill):
    need(phase in ("fit", "evaluation"), "phase")
    data, banned, costs = read_inputs(cache)
    bill.update(costs)
    bill["prior_manifest_bytes"] += (A / "evidence/manifests.json.gz").stat().st_size
    for old in ("distinction_015b", "distinction_015c"):
        for file in ("development-manifest.json.gz", "labels-manifest.json.gz"):
            raw = (HERE.parent / old / "evidence" / file).read_bytes()
            plain = gzip.decompress(raw)
            bill["prior_manifest_bytes"] += len(raw) + len(plain)
            for ds, manifest in json.loads(plain).items():
                docs, qs, _ = data[ds]
                for role, items in (("docs", docs), ("queries", qs)):
                    for i in manifest["parts"][role]:
                        banned.add(items[i][0])
                        bill["prior_ids_checked"] += 1
    packets, manifests = {}, {}
    for ds in CORPORA:
        docs, qs, labels = data[ds]
        def candidates(rows):
            bill["overlap_tests"] += len(rows)
            rows = {i: (sha256(("015E-v1\0" + h).encode()).hexdigest(), value)
                    for i, (h, value) in rows.items() if h not in banned}
            ids = ordered(rows, set(), int(phase == "evaluation"))
            return {i: rows[i][0] for i in ids}
        dids, qids = candidates(docs), candidates(qs)
        pool, chosen = set(), []
        for q in qids:
            rated = sorted(labels.get(q, {}).keys() & dids.keys(), key=lambda d: (dids[d], d))
            positive = next((d for d in rated if labels[q][d] > 0), None)
            if positive is None:
                continue
            subset = rated[:8]
            if positive not in subset:
                subset[-1] = positive
            pool.update(subset)
            chosen.append(q)
            if len(chosen) == 8:
                break
        for d in dids:
            if len(pool) >= 256:
                break
            pool.add(d)
        p = dict(docs={d: docs[d][1] for d in sorted(pool)}, queries={q: qs[q][1] for q in chosen},
                 labels={q: {d: g for d, g in labels[q].items() if d in pool} for q in chosen})
        need(all(q != d and type(g) is int and 0 <= g <= 2 for q, row in p["labels"].items()
                 for d, g in row.items()), "conflict or invalid grade")
        norm = sorted({docs[d][0] for d in pool} | {qs[q][0] for q in chosen})
        need(not banned.intersection(norm), "historical text overlap")
        manifests[ds] = dict(phase=phase, packet=hashof(p), normalized=norm,
                             docs=len(pool), queries=chosen, grades=sum(map(len, p["labels"].values())))
        bill["packet_and_manifest_bytes"] += len(pack(p)) + len(pack(manifests[ds]))
        packets[ds] = p
    return packets, manifests
