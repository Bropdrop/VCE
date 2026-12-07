"""Run one deployment alternative in its own process."""
import argparse
import resource
import time
from pathlib import Path

from experiments.distinction_015a.common import CORPORA, HERE as A, hashof, need, pack, read, write
from experiments.distinction_015b.scoring import BM25, Invoice
from .data import HERE, PREVIOUS as B
from .deployment import build, dispatch
from .uncertainty import describe

ARMS = ("governed", "no-buy", "always-buy", "ndcg-only", "direct", "direct-no-buy", "bm25")


def code_cost(arm):
    files = [A / (s + ".py") for s in ("common", "audit", "metrics", "engine", "reference", "retrieval")]
    files += [A / "contract.json", B / "scoring.py", HERE / "worker.py", HERE / "deployment.py",
              HERE / "uncertainty.py"]
    if arm != "bm25":
        files += [HERE / "controller.py", HERE / "verify.py", B / "policy.py", A / "selection.py"]
    return sum(p.stat().st_size for p in files)


def execute(root, arm, stage):
    start = time.monotonic_ns(), time.process_time_ns()
    bill = Invoice()
    report = {}
    out = root / arm
    if stage == "develop":
        bill["shipped_code_bytes"] += code_cost(arm)
    else:
        frozen = read(HERE / "freeze.json")
        permit = read(root / "permit.json")
        need(permit["stage"] == stage and permit["freeze"] == hashof(frozen), "out-of-order access")
        previous = {}
        if stage != "index":
            p = out / ("index.json" if stage == "rank" else "rank.json")
            previous = read(p)
            bill["sealed_records_read"] += p.stat().st_size
            need(hashof(previous) == permit["previous"][arm], "changed preceding release")
    for ds in CORPORA:
        scope = "015C/" + ds
        indexdir = out / ds
        if stage == "develop":
            if arm == "bm25":
                report[ds] = dict(release=dict(expr=BM25, reason="fixed benchmark"))
            else:
                from .controller import develop
                from .verify import verify_release
                path = root / "development" / (ds + ".json")
                packet = read(path)
                bill["development_broker_and_verifier_bytes"] += path.stat().st_size
                rec = develop(arm, packet, scope, bill)
                verify_release(rec["proposal"], rec["release"], arm == "ndcg-only")
                bill["verified_policy_decisions"] += 1 + len(rec["proposal"]["trials"])
                report[ds] = rec
            continue
        expr = frozen["definitions"][arm][ds]
        def part(kind):
            path = root / "final" / ds / (kind + ".json")
            value = read(path)
            bill["delivered_input_bytes"] += path.stat().st_size
            need(hashof(value) == permit["parts"][ds][kind], "unbound delivery")
            return value
        if stage == "index":
            report[ds] = build(indexdir, part("docs"), expr, scope, bill)
        elif stage == "rank":
            receipt = previous[ds]
            report[ds] = dispatch(indexdir, receipt, hashof(receipt), part("docs"), part("queries"),
                                  expr, scope, bill)
        else:
            labels = part("labels")
            runs = previous[ds]["queries"]
            need(runs.keys() == labels.keys(), "incomplete evaluation")
            bill["grades_delivered"] += sum(map(len, labels.values()))
            report[ds] = {q: describe([i for i, _ in run["top100"]], run["count"], labels[q], bill)
                          for q, run in runs.items()}
    write(out / (stage + ".json"), report)
    bill["operational_record_bytes"] += len(pack(report)) + 1
    write(out / (stage + ".invoice"), bill.receipt())
    write(out / (stage + ".meter"), dict(wall_ns=time.monotonic_ns()-start[0],
          cpu_ns=time.process_time_ns()-start[1], peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("arm", choices=ARMS)
    p.add_argument("stage", choices=("develop", "index", "rank", "score"))
    execute(**vars(p.parse_args()))
