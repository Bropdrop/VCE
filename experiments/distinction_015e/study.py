"""Freeze the entire fit batch before opening evaluation; seal every ranking before scoring."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import resource
from statistics import mean
import subprocess
import sys
import tempfile
import time

from experiments.distinction_015a.common import CORPORA
from experiments.distinction_015a.study import compress
from .contract import ARMS, HERE, hashof, need, pack, read, write
from .data import allocate
from .historical import historical

PKG = "experiments.distinction_015e"
A = HERE.parent / "distinction_015a"
B = HERE.parent / "distinction_015b"
C = HERE.parent / "distinction_015c"


def pins():
    files = sorted(HERE.glob("*.py")) + [HERE/"PROTOCOL.md"]
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in files}


def deliver(root, cache, phase):
    start = time.process_time_ns(), time.monotonic_ns()
    bill = Counter()
    packets, manifests = allocate(cache, phase, bill)
    for ds, p in packets.items():
        if phase == "fit":
            write(root/phase/(ds+".json"), p)
        else:
            for kind, obj in p.items():
                write(root/phase/ds/(kind+".json"), obj)
            manifests[ds]["parts"] = {k: hashof(v) for k, v in p.items()}
    bill["delivery_bytes"] += sum(p.stat().st_size for p in (root/phase).rglob("*.json"))
    write(root/(phase+"-common.json"), dict(bill))
    write(root/(phase+"-timing.json"), dict(cpu_ns=time.process_time_ns()-start[0],
          wall_ns=time.monotonic_ns()-start[1], peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    compress(root/"records"/(phase+"-manifest.json.gz"), manifests)
    return manifests


def workers(root, phase):
    for a in ARMS:
        subprocess.run([sys.executable, "-B", "-m", PKG+".worker", str(root), a, phase], check=True)
    records = {a: read(root/a/(phase+".json")) for a in ARMS}
    compress(root/"records"/(phase+".json.gz"), records)
    return records


def fit(root, cache):
    need(not root.exists() or not any(root.iterdir()), "use an empty work directory")
    stage = deliver(root, cache, "fit")
    write(root/"fit-permit.json", {ds: row["packet"] for ds, row in stage.items()})
    rows = workers(root, "fit")
    for ds in CORPORA:
        need(rows["direct"][ds] == rows["contrast"][ds], "matched selectors disagree")
    seal = dict(version="015E-v1", source=pins(), fit_manifest=hashof(stage), submissions=hashof(rows),
                definitions={a: {ds: r["definition"] for ds, r in rows[a].items()} for a in ARMS})
    write(root/"freeze.json", seal)
    print("Fit freeze", hashof(seal), flush=True)


def programs(arm):
    common = [A/(k+".py") for k in ("audit","common","metrics","engine","reference","retrieval","steward","feedback")]
    common += [A/"contract.json", B/"scoring.py", B/"steward.py", C/"deployment.py", C/"uncertainty.py"]
    common += [HERE/(k+".py") for k in ("study","worker","contract","data","verify")]
    if arm != "bm25":
        common.append(HERE/"policy.py")
    return sum(p.stat().st_size for p in common)


def report(root, decisions, scores, runs):
    results, invoices, timing = {}, {}, {}
    phase_cost = {k: read(root/(k+"-common.json")) for k in ("fit","evaluation")}
    for arm in ARMS:
        stages = {p: read(root/arm/(p+"-bill.json")) for p in ("fit","rank","score")}
        queries = {ds: len(rows) for ds, rows in scores[arm].items()}
        panels = {}
        for ds, rows in scores[arm].items():
            d = decisions[arm][ds]
            r = runs[arm][ds]
            need(r["actual"] == d["definition"], "selected deployment failed to serve")
            qmean = {k: mean(v["observed"][k] for v in rows.values()) for k in next(iter(rows.values()))["observed"]} if rows else {}
            offers = d.get("values", [])
            best = max((e["value_numerator"]/e["value_denominator"] for e in offers), default=None)
            panels[ds] = dict(queries=len(rows), quality=qmean, deployed=r["actual"], receipts=d["receipts"],
                              prior_action=d.get("no_buy_action",0), action=d.get("chosen",0),
                              best_offer_value_ticks=best, recorded_top10_judged=sum(
                                  v["coverage"]["10"]["judged"] for v in rows.values()))
        active = [r["quality"] for r in panels.values() if r["queries"]]
        need(active, "no evaluable held-out corpus")
        macro = {k: mean(r[k] for r in active) for k in active[0]}
        common = {k: v for k, v in phase_cost.items() if arm != "bm25" or k != "fit"}
        units = sum(sum(row.values()) for row in common.values())
        source = programs(arm)
        total = units + source + sum(s["total"] for s in stages.values())
        invoices[arm] = dict(shared=common, shared_ticks=units, program_bytes=source, stages=stages, total=total)
        timing[arm] = {p: read(root/arm/(p+"-timing.json")) for p in stages}
        results[arm] = dict(macro=macro, corpora=panels, ticks=total, queries=sum(queries.values()),
                            purchases=sum(len(d["receipts"]) for d in decisions[arm].values()))
    ours = results["contrast"]
    comp = {}
    for a, other in results.items():
        if a == "contrast":
            continue
        gap = ours["ticks"] - other["ticks"]
        dcg = ours["macro"]["dcg10"] - other["macro"]["dcg10"]
        nd = ours["macro"]["ndcg10"] - other["macro"]["ndcg10"]
        recall = ours["macro"]["recall100"] - other["macro"]["recall100"]
        comp[a] = dict(delta_ticks=gap, ndcg10=nd, recall100=recall, dcg10=dcg,
                       valued_quality_minus_cost_delta=4000000*dcg-gap,
                       passes=gap<=0 and nd>=0 and recall>=0 and (gap<0 or nd>0 or recall>0))
    history = historical()
    write(root/"records/historical.json", history)
    write(root/"records/results.json", dict(arms=results, comparison=comp,
          passes_primary=all(comp[a]["passes"] for a in ("bm25","direct","wide-direct")),
          contrast_with_cold_015d_certificate_ticks=ours["ticks"]+history["cold_certificate_ticks"],
          independent_family="NOT_RUN", new_human_assessments=0, paid_inference=0))
    write(root/"records/invoices.json", invoices)
    write(root/"timing.json", dict(arms=timing, shared={k: read(root/(k+"-timing.json")) for k in phase_cost}))
    print({a: [r["purchases"], r["ticks"]] for a, r in results.items()})


def evaluate(root, cache):
    frozen = read(HERE/"freeze.json")
    decisions = {a: read(root/a/"fit.json") for a in ARMS}
    manifest = json.loads(gzip.decompress((root/"records/fit-manifest.json.gz").read_bytes()))
    need(frozen == read(root/"freeze.json") and frozen["source"] == pins() and
         frozen["fit_manifest"] == hashof(manifest) and frozen["submissions"] == hashof(decisions),
         "fit/source mismatch before evaluation")
    need(not (root/"evaluation").exists(), "evaluation already opened")
    stage = deliver(root, cache, "evaluation")
    keys = lambda m: set().union(*(r["normalized"] for r in m.values()))
    need(not keys(stage) & keys(manifest), "cross-phase normalized text overlap")
    parts = {ds: row["parts"] for ds, row in stage.items()}
    permit = dict(phase="rank", parts={ds: {k: row[k] for k in ("docs","queries")} for ds,row in parts.items()},
                  freeze=hashof(frozen))
    write(root/"rank-permit.json", permit)
    ranks = workers(root, "rank")
    lock = dict(phase="score", parts={ds: {"labels": row["labels"]} for ds,row in parts.items()},
                freeze=hashof(frozen), rank_pins={a: hashof(r) for a,r in ranks.items()})
    write(root/"score-permit.json", lock)
    write(root/"records/release-chain.json", [permit,lock])
    scores = workers(root, "score")
    report(root, decisions, scores, ranks)
    from .controls import run
    write(root/"records/controls.json", run())


def execute(mode, root, cache):
    if mode != "evaluate":
        fit(root, cache)
    if mode != "fit":
        evaluate(root, cache)
    if mode == "replay":
        expected = HERE/"evidence"
        actual = root/"records"
        need({p.name for p in actual.iterdir()} == {p.name for p in expected.iterdir()}, "record inventory")
        for p in expected.iterdir():
            need(p.read_bytes() == (actual/p.name).read_bytes(), "replay mismatch " + p.name)
        print("Verified all deterministic 015E records.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("fit","evaluate","replay"))
    parser.add_argument("--cache", type=Path, default=Path.home()/".cache/vce-015a")
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    if args.work:
        execute(args.mode, args.work, args.cache)
    else:
        need(args.mode == "replay", "fit/evaluate needs persistent --work")
        with tempfile.TemporaryDirectory() as temp:
            execute(args.mode, Path(temp), args.cache)
