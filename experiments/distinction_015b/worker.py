"""One isolated process per compared alternative and trial phase."""
import argparse
import resource
import time
from pathlib import Path
from experiments.distinction_015a.common import CORPORA, HERE as PREVIOUS, hashof, need, pack, read, write
from experiments.distinction_015a.metrics import macro
from .scoring import BM25, COMPACT, Invoice, assess, installed, serve

HERE = Path(__file__).resolve().parent
ARMS = ("dual", "direct", "direct-no-buy", "bm25", "compact")


def develop(ds, arm, packet, bill):
    from .policy import approve, propose, purchase_service
    from .verify import audit
    buy, receipts = purchase_service(packet["public"], packet["bank"], bill)
    proposal = propose(arm, packet["public"], buy, bill, ds + "/fit")
    lock = hashof(proposal)
    release = approve(proposal, lock, packet["public"]["docs"], packet["approval"], ds + "/approval", bill)
    audit(arm, packet, receipts, proposal, release, lock, bill)
    judgments = {"initial": packet["public"]["anchor"], "purchases": receipts,
                 "approval": packet["approval"]["labels"] if "candidate" in release else {}}
    return dict(proposal=proposal, fit_pin=lock, receipts=receipts, release=release, judgments=judgments)


def program_cost(arm):
    common = [PREVIOUS / (s + ".py") for s in
              ("common", "audit", "metrics", "engine", "reference", "retrieval")]
    common += [PREVIOUS / "contract.json", HERE / "worker.py", HERE / "scoring.py"]
    if arm not in ("bm25", "compact"):
        common += [HERE / "policy.py", HERE / "verify.py"]
    return sum(p.stat().st_size for p in common)


def run(root, arm, phase):
    start = time.monotonic_ns(), time.process_time_ns()
    out = root / "arms" / arm
    bill = Invoice()
    report = {}
    if phase == "develop":
        bill["deployment_program_bytes"] += program_cost(arm)
    else:
        freeze = read(HERE / "freeze.json")
        permit = read(root / "permit.json")
        need(permit["phase"] == phase and permit["freeze"] == hashof(freeze), "out-of-order release")
    for ds in CORPORA:
        scope = "015B/final/" + ds
        if phase == "develop":
            if arm in ("bm25", "compact"):
                report[ds] = {"release": {"route": "fixed", "expr": BM25 if arm == "bm25" else COMPACT}}
            else:
                path = root / "development" / (ds + ".json")
                packet = read(path)
                bill["broker_and_audit_packet_read_bytes"] += path.stat().st_size
                report[ds] = develop(ds, arm, packet, bill)
            continue
        expr = freeze["definitions"][arm][ds]
        def part(kind):
            value = read(root / "delivery" / ds / (kind + ".json"))
            need(hashof(value) == permit["deliveries"][ds][kind], "wrong delivery")
            bill["bound_input_bytes"] += len(pack(value)) + 1
            return value
        if phase == "index":
            obj, seal = installed(part("docs"), expr, scope, bill)
            write(out / (ds + ".index"), obj)
            report[ds] = seal
        elif phase == "rank":
            seals = read(out / "index.json")
            bill["seal_bytes_read"] += (out / "index.json").stat().st_size
            need(hashof(seals) == permit["previous"][arm], "changed sealed indexes")
            docs, queries = part("docs"), part("queries")
            report[ds] = serve(docs, expr, scope, read(out / (ds + ".index")), seals[ds],
                               hashof(seals[ds]), queries, bill)
            (out / (ds + ".index")).unlink()
        else:
            labels = part("labels")
            runs = read(out / "rank.json")
            need(hashof(runs) == permit["previous"][arm] and runs[ds].keys() == labels.keys(),
                 "changed frozen rankings or query scope")
            bill["ranking_evidence_bytes_read"] += len(pack(runs)) + 1
            bill["grades_delivered"] += sum(len(v) for v in labels.values())
            per = {q: assess([i for i, _ in r["top100"]], labels[q], bill) for q, r in runs[ds].items()}
            report[ds] = {"per_query": per, "quality": macro(list(per.values()))}
    write(out / (phase + ".json"), report)
    bill["decision_or_evidence_bytes"] += len(pack(report)) + 1
    write(out / (phase + ".invoice"), bill.receipt())
    write(out / (phase + ".meter"), dict(wall_ns=time.monotonic_ns()-start[0],
          cpu_ns=time.process_time_ns()-start[1], peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("arm", choices=ARMS)
    p.add_argument("phase", choices=("develop", "index", "rank", "score"))
    run(**vars(p.parse_args()))
