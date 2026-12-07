"""Freeze all decisions, then deliver documents, queries and grades in separate stages."""
import argparse
import gzip
import json
import resource
import subprocess
import sys
import tempfile
import time
from hashlib import sha256
from pathlib import Path

from experiments.distinction_015a.common import CORPORA, HERE as A, hashof, need, read, write
from experiments.distinction_015a.metrics import macro
from experiments.distinction_015a.study import compress
from . import controls
from .data import HERE, HISTORY, PREVIOUS, prepare
from .uncertainty import paired, summary
from .worker import ARMS


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    paths = [HERE/"PROTOCOL.md", *HERE.glob("*.py"), *A.glob("*.py"), A/"contract.json",
             A/"evidence/manifests.json.gz", *PREVIOUS.glob("*.py"), *HISTORY]
    return {str(p.relative_to(HERE.parent)): sha(p) for p in paths}


def deliver(root, cache, part):
    ts = time.perf_counter_ns(), time.process_time_ns()
    dev = part == "development"
    packets, manifests, work = prepare(cache, dev)
    pins = {}
    for ds, packet in packets.items():
        value = packet if dev else packet[part]
        destination = root/"development"/(ds+".json") if dev else root/"final"/ds/(part+".json")
        write(destination, value)
        work["released_bytes"] = work.get("released_bytes", 0) + destination.stat().st_size
        pins[ds] = hashof(value)
    if dev or part == "labels":
        compress(root/"records"/(part+"-manifest.json.gz"), manifests)
    if part == "labels":
        compress(root/"records/final-labels.json.gz", {ds: p["labels"] for ds, p in packets.items()})
    write(root/"shared"/(part+".json"), work)
    write(root/"meters"/(part+".json"), dict(cpu_ns=time.process_time_ns()-ts[1],
          wall_ns=time.perf_counter_ns()-ts[0], peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    return pins


def workers(root, stage):
    for arm in ARMS:
        subprocess.run([sys.executable, "-m", "experiments.distinction_015c.worker", str(root), arm, stage],
                       check=True)
    results = {arm: read(root/arm/(stage+".json")) for arm in ARMS}
    compress(root/"records"/(stage+".json.gz"), results)
    return results


def development(root, cache):
    need(not root.exists() or not any(root.iterdir()), "use a fresh study directory")
    pins = deliver(root, cache, "development")
    decisions = workers(root, "develop")
    for ds in CORPORA:
        for arm in ("ndcg-only", "direct"):
            need(decisions[arm][ds]["receipts"] == decisions["governed"][ds]["receipts"] and
                 decisions[arm][ds]["proposal"]["decisions"] == decisions["governed"][ds]["proposal"]["decisions"],
                 "unmatched purchase intervention")
    write(root/"records/controls.json", controls.run())
    freeze = dict(version="015C-v1", code=sources(), packets=pins, decisions=hashof(decisions),
                  definitions={a: {ds: rec["release"]["expr"] for ds, rec in result.items()}
                               for a, result in decisions.items()})
    write(root/"proposal.json", freeze)
    print("Verified development", hashof(freeze), flush=True)


def account(root, scores):
    shared = {p.stem: read(p) for p in (root/"shared").glob("*.json")}
    shared_code = [HERE/"data.py", HERE/"study.py", PREVIOUS/"steward.py", A/"steward.py", A/"feedback.py",
                   A/"evidence/manifests.json.gz", *HISTORY]
    shared_bytes = sum(p.stat().st_size for p in shared_code)
    common = shared_bytes + sum(sum(v.values()) for v in shared.values())
    invoices, meters, outcomes = {}, {}, {}
    phases = ("develop", "index", "rank", "score")
    for arm in ARMS:
        fees = {s: read(root/arm/(s+".invoice")) for s in phases}
        total = common + sum(v["total"] for v in fees.values())
        invoices[arm] = dict(phases=fees, common=common, total=total)
        meters[arm] = {s: read(root/arm/(s+".meter")) for s in phases}
        corpora = {ds: macro([r["observed"] for r in rows.values()])
                   for ds, rows in scores[arm].items() if rows}
        need(len(corpora) == len(CORPORA), "missing final corpus")
        rows = [r for queries in scores[arm].values() for r in queries.values()]
        outcomes[arm] = dict(corpora=corpora, quality=macro(list(corpora.values())), ticks=total,
                             coverage=summary(rows), queries=len(rows), misses=sum(r["observed"]["miss10"] for r in rows))
    comparisons = {}
    ours = outcomes["governed"]
    for a, other in outcomes.items():
        if a == "governed":
            continue
        delta = {k: ours["quality"][k] - other["quality"][k] for k in ("ndcg10", "recall100")}
        cost = ours["ticks"] - other["ticks"]
        pass_gate = min(delta.values()) >= 0 and cost <= 0 and (max(delta.values()) > 0 or cost < 0)
        comparisons[a] = dict(delta_ticks=cost, delta_quality=delta, passes=pass_gate,
                              paired=paired(scores["governed"], scores[a]))
    verdict = dict(arms=outcomes, comparisons=comparisons, economic_pass=all(comparisons[a]["passes"]
                   for a in ("bm25", "direct", "direct-no-buy")), independent_family_CEI="NOT_RUN")
    write(root/"records/results.json", verdict)
    write(root/"records/invoices.json", dict(arms=invoices, categories=shared, code_bytes=shared_bytes, common=common))
    write(root/"timing.json", dict(arms=meters, common={p.stem: read(p) for p in (root/"meters").glob("*.json")}))
    print("Economic gate", verdict["economic_pass"], flush=True)


def evaluate(root, cache):
    frozen = read(HERE/"freeze.json")
    need(read(root/"proposal.json") == frozen and sources() == frozen["code"], "unfrozen program or definitions")
    need(not (root/"final").exists(), "reserved release already used")
    parts = {ds: {} for ds in CORPORA}
    chain = []
    previous = {}
    for part, stage in (("docs", "index"), ("queries", "rank"), ("labels", "score")):
        if chain:
            need(previous == {a: hashof(read(root/a/(chain[-1]["stage"]+".json"))) for a in ARMS},
                 "preceding sealed output changed")
        pins = deliver(root, cache, part)
        for ds in CORPORA:
            parts[ds][part] = pins[ds]
        write(root/"permit.json", dict(freeze=hashof(frozen), stage=stage, parts=parts, previous=previous))
        results = workers(root, stage)
        previous = {a: hashof(v) for a, v in results.items()}
        chain.append(dict(stage=stage, delivery=pins, output=previous))
    def keys(stage):
        manifest = json.loads(gzip.decompress((root/"records"/(stage+"-manifest.json.gz")).read_bytes()))
        return set().union(*(v["normalized"] for v in manifest.values()))
    need(not keys("development") & keys("labels"), "fit/final normalized-text overlap")
    write(root/"records/release-chain.json", dict(freeze=hashof(frozen), stages=chain))
    account(root, results)


def replay(root, cache):
    development(root, cache)
    evaluate(root, cache)
    entries = lambda d: {p.name: sha(p) for p in d.iterdir() if p.is_file()}
    need(entries(HERE/"evidence") == entries(root/"records"), "replay differs")
    print("Verified all deterministic records.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["develop", "evaluate", "replay"])
    parser.add_argument("--cache", type=Path, default=Path.home()/".cache/vce-015a")
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    if args.mode == "replay" and args.work is None:
        with tempfile.TemporaryDirectory() as tmp:
            replay(Path(tmp), args.cache)
    else:
        need(args.work, "--work required")
        {"develop": development, "evaluate": evaluate, "replay": replay}[args.mode](args.work, args.cache)
