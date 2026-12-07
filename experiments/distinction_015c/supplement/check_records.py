"""External audit of final coverage, bound arithmetic, disclosure charges and sealed scope."""
import gzip
import json
from math import isclose, log2
from pathlib import Path

from experiments.distinction_015a.common import hashof, need, read

DATA = Path(__file__).resolve().parent.parent / "evidence"


def load(name):
    return json.loads(gzip.decompress((DATA / (name + ".json.gz")).read_bytes()))


def close(observed, expected):
    need(all(isclose(a, b, abs_tol=1e-12) for a, b in zip(observed, expected, strict=True)),
         "uncertainty arithmetic mismatch")


def run():
    labels, manifest, ranks, scores = (load(k) for k in ("final-labels", "labels-manifest", "rank", "score"))
    bills = read(DATA / "invoices.json")
    chain = read(DATA / "release-chain.json")["stages"]
    receipts = load("develop")
    checked = 0
    for arm, result in ranks.items():
        need(chain[1]["output"][arm] == hashof(result), "unsealed rank record")
        phases = bills["arms"][arm]["phases"]
        charges = 0
        for invoice in phases.values():
            prices = dict(assessor_requests=2048, grades_delivered=32768, retrieval_queries=2048)
            total = sum(n * prices.get(k, 1) for k, n in invoice["units"].items())
            need(invoice["total"] == total and invoice["prices"] == prices, "unbalanced tariff")
            charges += total
        need(charges + bills["common"] == bills["arms"][arm]["total"], "incorrect lifecycle total")
        bought = sum(len(p.get("receipts", [])) for p in receipts[arm].values())
        need(phases["develop"]["units"].get("assessor_requests", 0) == bought, "request bill mismatch")
        for ds, run in result.items():
            all_docs = set(manifest[ds]["parts"]["docs"])
            need(run["queries"].keys() == labels[ds].keys() == scores[arm][ds].keys(), "wrong query scope")
            for q, ranking in run["queries"].items():
                judges = labels[ds][q]
                ids = [d for d, _ in ranking["top100"]]
                eligible = all_docs - {q}
                need(set(judges) <= eligible and set(ids) <= eligible and len(ids) == len(set(ids)) and
                     ranking["count"] == len(eligible), "foreign or missing ranking scope")
                unknown = eligible - judges.keys()
                positives = {d for d, g in judges.items() if g > 0}
                c = scores[arm][ds][q]["coverage"]
                need((c["eligible"], c["judged"], c["known_positives"], c["unjudged"]) ==
                     (len(eligible), len(judges), len(positives), len(unknown)), "incorrect coverage")
                for k in (10, 100):
                    top = set(ids[:k])
                    # Construct the two actual binary completions attaining the extrema.
                    floor = positives | (unknown - top)
                    ceiling = positives | (unknown & top)
                    expected = [len(top & rel) / len(rel) for rel in (floor, ceiling)]
                    entry = c[str(k)]
                    close(entry["recall_bounds"], expected)
                    need((entry["judged"], entry["unjudged"], entry["known_hits"]) ==
                         (len(top & judges.keys()), len(top & unknown), len(top & positives)), "top coverage")
                gains = {d: 2**g - 1 for d, g in judges.items()}
                def discounted(sequence):
                    return sum(v/log2(i+2) for i, v in enumerate(sequence[:10]))
                ideal = sorted(gains.values(), reverse=True)
                possible = sorted(ideal + [3]*min(10, len(unknown)), reverse=True)
                lo = discounted([gains.get(d, 0) for d in ids[:10]]) / discounted(possible)
                hi = discounted([gains.get(d, 3) for d in ids[:10]]) / discounted(ideal)
                close(c["ndcg10_bounds"], [lo, min(1., hi)])
                checked += 1
    print(f"Audited {checked} final query records and {len(ranks)} invoices.")


if __name__ == "__main__":
    run()
