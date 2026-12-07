"""Release development, freeze proposals, then index, rank and unseal final judgments."""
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

from experiments.distinction_015a.common import CORPORA, HERE as OLD, hashof, need, pack, read, write
from experiments.distinction_015a.metrics import macro
from experiments.distinction_015a.study import compress
from . import controls, steward
from .worker import HERE, ARMS


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    paths = list(HERE.glob("*.py")) + [HERE / "PROTOCOL.md"]
    paths.extend(OLD.glob("*.py"))
    paths += [OLD / "contract.json", OLD / "evidence/manifests.json.gz"]
    return {str(p.relative_to(HERE.parent)): digest(p) for p in sorted(paths)}


def run_workers(root, phase):
    for arm in ARMS:
        subprocess.run([sys.executable, "-m", "experiments.distinction_015b.worker",
                        str(root), arm, phase], check=True)
    return {a: read(root / "arms" / a / (phase + ".json")) for a in ARMS}


def deliver(root, cache, part):
    start = time.perf_counter_ns(), time.process_time_ns()
    dev = part == "development"
    packets, manifests, cost = steward.prepare(cache, dev)
    delivered = {}
    for ds, packet in packets.items():
        value = packet if dev else packet[part]
        path = root / "development" / (ds + ".json") if dev else root / "delivery" / ds / (part + ".json")
        write(path, value)
        cost["delivery_bytes"] = cost.get("delivery_bytes", 0) + path.stat().st_size
        delivered[ds] = hashof(value)
    write(root / "common" / (part + ".json"), cost)
    write(root / "meter" / (part + ".json"), dict(wall_ns=time.perf_counter_ns()-start[0],
          cpu_ns=time.process_time_ns()-start[1], peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    # Do not expose final query IDs, text hashes or label pins before the corresponding release.
    if part == "labels":
        compress(root / "records/final-judgments.json.gz", {ds: p["labels"] for ds, p in packets.items()})
    if dev or part == "labels":
        compress(root / "records" / (part + "-manifest.json.gz"), manifests)
    return delivered


def development(root, cache):
    need(not root.exists() or not any(root.iterdir()), "use an empty workspace")
    pins = deliver(root, cache, "development")
    dev = run_workers(root, "develop")
    compress(root / "records/development.json.gz", dev)
    write(root / "records/controls.json", controls.run())
    freeze = dict(version="015B-v1", code=sources(), packets=pins, fits=hashof(dev),
                  definitions={a: {d: r["release"]["expr"] for d, r in result.items()}
                               for a, result in dev.items()})
    write(root / "proposal.json", freeze)
    print("Development freeze", hashof(freeze), flush=True)


def evaluate(root, cache):
    frozen = read(HERE / "freeze.json")
    need(read(root / "proposal.json") == frozen and frozen["code"] == sources(), "unfrozen source or proposals")
    need(not (root / "delivery").exists(), "reserved delivery already opened")
    chain = [{"freeze": hashof(frozen)}]
    previous = {}
    deliveries = {ds: {} for ds in CORPORA}
    snapshots = {}
    for part, phase in (("docs", "index"), ("queries", "rank"), ("labels", "score")):
        if previous:
            need(previous == {a: hashof(read(root / "arms" / a / (chain[-1]["phase"] + ".json")))
                              for a in ARMS}, "altered prior output")
        pins = deliver(root, cache, part)
        for ds in CORPORA:
            deliveries[ds][part] = pins[ds]
        write(root / "permit.json", dict(phase=phase, freeze=hashof(frozen), previous=previous, deliveries=deliveries))
        snap = run_workers(root, phase)
        previous = {a: hashof(v) for a, v in snap.items()}
        snapshots[phase] = snap
        chain.append(dict(phase=phase, released=pins, sealed=previous))
    write(root / "records/chain.json", chain)
    for phase in ("rank", "score", "index"):
        compress(root / "records" / (phase + ".json.gz"), snapshots[phase])
    def manifest(stage):
        return json.loads(gzip.decompress((root / "records" / (stage + "-manifest.json.gz")).read_bytes()))
    before, after = manifest("development"), manifest("labels")
    keys = lambda rows: set().union(*(r["normalized"] for r in rows.values()))
    need(not keys(before) & keys(after), "development/final normalized overlap")
    phases = ("develop", "index", "rank", "score")
    shared = {p.stem: read(p) for p in sorted((root / "common").glob("*.json"))}
    common = sum(sum(row.values()) for row in shared.values())
    common += sum(p.stat().st_size for p in (HERE / "steward.py", HERE / "study.py", OLD / "steward.py",
                                             OLD / "feedback.py", OLD / "evidence/manifests.json.gz"))
    invoices, profiles, summary = {}, {}, {}
    for a in ARMS:
        base = root / "arms" / a
        fees = {phase: read(base / (phase + ".invoice")) for phase in phases}
        total = common + sum(row["total"] for row in fees.values())
        invoices[a] = dict(phases=fees, common=common, total=total)
        profiles[a] = {phase: read(base / (phase + ".meter")) for phase in phases}
        rows = snapshots["score"][a]
        available = [r["quality"] for r in rows.values() if r["per_query"]]
        need(available, "empty final evaluation")
        summary[a] = dict(quality=macro(available), ticks=total,
                          misses=sum(int(v["miss10"]) for r in rows.values() for v in r["per_query"].values()),
                          queries=sum(len(r["per_query"]) for r in rows.values()))
    duel = {}
    for a in ("direct", "direct-no-buy", "bm25"):
        ours, other = summary["dual"], summary[a]
        duel[a] = dict(cost=ours["ticks"] <= other["ticks"], quality=all(ours["quality"][k] >= other["quality"][k]
                       for k in ("ndcg10", "recall100")), delta_ticks=ours["ticks"]-other["ticks"])
    verdict = dict(methods=summary, comparisons=duel, joint_pass=all(c["cost"] and c["quality"] for c in duel.values()),
                   external_family="NOT_RUN")
    write(root / "records/results.json", verdict)
    write(root / "records/invoices.json", dict(arms=invoices, common_categories=shared, total_common=common))
    write(root / "timing.json", dict(arms=profiles, common={p.stem: read(p) for p in (root/"meter").glob("*.json")}))
    print(json.dumps(verdict, indent=2))


def replay(root, cache):
    development(root, cache)
    evaluate(root, cache)
    files = lambda directory: {p.name: digest(p) for p in directory.iterdir() if p.is_file()}
    need(files(HERE/"evidence") == files(root/"records"), "deterministic records differ")
    print("Verified every deterministic record.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("develop", "evaluate", "replay"))
    parser.add_argument("--cache", type=Path, default=Path.home()/".cache/vce-015a")
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    if args.mode == "replay" and args.work is None:
        with tempfile.TemporaryDirectory() as tmp:
            replay(Path(tmp), args.cache)
    else:
        need(args.work, "specify a workspace")
        {"develop": development, "evaluate": evaluate, "replay": replay}[args.mode](args.work, args.cache)
