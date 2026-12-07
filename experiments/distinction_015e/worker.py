"""Meter one alternative and phase in a fresh process."""
import argparse
import resource
import time
from pathlib import Path

from experiments.distinction_015a.common import CORPORA
from experiments.distinction_015b.scoring import Invoice
from experiments.distinction_015c.deployment import build, dispatch
from experiments.distinction_015c.uncertainty import dcg, describe
from .contract import ARMS, HERE, Broker, hashof, menu, need, pack, public_panel, read, write
from .verify import score_check


def run(root, arm, phase):
    start = time.process_time_ns(), time.monotonic_ns()
    out = root / arm
    bill = Invoice()
    results = {}
    def fetch(path):
        bill["bound_artifact_read_bytes"] += path.stat().st_size
        return read(path)

    if phase != "fit":
        frozen = fetch(HERE / "freeze.json")
        lock = fetch(root / "rank-permit.json" if phase == "rank" else root / "score-permit.json")
        need(lock["phase"] == phase and lock["freeze"] == hashof(frozen), "wrong evaluation phase")
    for ds in CORPORA:
        if phase == "fit":
            if arm == "bm25":
                results[ds] = dict(definition=menu(arm)[0], receipts=[], reason="fixed benchmark")
                continue
            from .policy import select
            from .verify import check_selection
            p = fetch(root / "fit" / (ds + ".json"))
            need(hashof(p) == fetch(root/"fit-permit.json")[ds], "unbound calibration packet")
            public = public_panel(ds, p)
            broker = Broker(public, p["labels"], bill)
            bill["public_input_bytes"] += len(pack(public))
            result = select(arm, public, broker, bill)
            check_selection(ds, arm, p, public, result, bill)
            results[ds] = result
            continue
        def part(kind):
            obj = fetch(root / "evaluation" / ds / (kind + ".json"))
            need(hashof(obj) == lock["parts"][ds][kind], "wrong held-out data")
            return obj
        if phase == "rank":
            expr = frozen["definitions"][arm][ds]
            docs = part("docs")
            scope = "015E/" + ds + "/" + hashof(docs)
            seal = build(out / ds, docs, expr, scope, bill)
            pin = hashof(seal)
            write(out / ds / "seal.json", seal)
            bill["seal_written_bytes"] += (out / ds / "seal.json").stat().st_size
            queries = part("queries")
            results[ds] = dispatch(out / ds, fetch(out / ds / "seal.json"), pin, docs, queries, expr, scope, bill)
            results[ds]["index_pin"] = pin
            continue
        ranks = fetch(out / "rank.json")
        need(hashof(ranks) == lock["rank_pins"][arm], "altered frozen ranking")
        labels = part("labels")
        need(labels.keys() == ranks[ds]["queries"].keys(), "incomplete held-out score panel")
        rows = {}
        for q, grades in sorted(labels.items()):
            r = ranks[ds]["queries"][q]
            ids = [d for d, _ in r["top100"]]
            bill["grades_delivered"] += len(grades)
            row = describe(ids, r["count"], grades, bill)
            row["observed"]["dcg10"] = dcg([grades.get(d, 0) for d in ids[:10]])
            score_check(ids, grades, row["observed"])
            bill["independent_score_checks"] += len(grades) + len(ids)
            rows[q] = row
        results[ds] = rows
    write(out / (phase + ".json"), results)
    bill["operational_evidence_bytes"] += (out / (phase + ".json")).stat().st_size
    write(out / (phase + "-bill.json"), bill.receipt())
    write(out / (phase + "-timing.json"), dict(cpu_ns=time.process_time_ns()-start[0],
          wall_ns=time.monotonic_ns()-start[1], peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("phase", choices=("fit", "rank", "score"))
    run(**vars(parser.parse_args()))
