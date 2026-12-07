"""One separately metered process per alternative; cross-check deterministic outputs on replay."""
import argparse
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
from zipfile import BadZipFile

from experiments.distinction_015a.common import CORPORA, need, pack
from .inputs import ARMS, Bill, HERE, pinned, recover
from .reconstruct import Unscorable, adjudicate

PRIOR = HERE.parent / "distinction_015a"
PACKAGE = "experiments.distinction_015b_r1"


def clock():
    return time.process_time_ns(), time.monotonic_ns()


def sample(start):
    cpu, wall = clock()
    return dict(cpu_ns=cpu-start[0], wall_ns=wall-start[1], process_peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def worker(arm, cache, out):
    start = clock()
    stages = defaultdict(Bill)
    common = stages["common"]
    freeze = pinned("freeze.json", common)
    need(freeze["version"] == "015B-v1", "historical protocol version")
    dev = pinned("evidence/development.json.gz", common)
    need(common.digest(dev) == freeze["fits"] and set(dev) == set(ARMS), "frozen fit archive")
    need(set(dev[arm]) == set(CORPORA) == set(freeze["definitions"][arm]), "trial scope")
    results = pinned("evidence/results.json", common)
    history = pinned("evidence/invoices.json", common)["arms"][arm]
    need(results["methods"][arm]["ticks"] == history["total"] ==
         history["common"] + sum(p["total"] for p in history["phases"].values()), "historical invoice")
    # Account for the full executable shipped to this arm, including shared dependencies.
    for file in [HERE / (m + ".py") for m in ("inputs", "reconstruct", "study")] + [
            PRIOR / p for p in ("common.py", "reference.py", "contract.json", "audit.py")]:
        data = file.read_bytes()
        common["deployed_source_bytes"] += len(data)
        if file.parent == PRIOR:
            need(sha256(data).hexdigest() == freeze["code"]["distinction_015a/" + file.name], "interpreter pin")
    adaptive = arm not in ("bm25", "compact")
    manifests = pinned("evidence/development-manifest.json.gz", common) if adaptive else {}
    times = {"common": sample(start)}
    records = {}
    for ds in CORPORA:
        begin = clock()
        meters = {phase: stages[ds + "/" + phase] for phase in ("inputs", "binding", "fit", "approval", "storage")}
        phase_start = clock()
        phase_times = {}

        def mark(stage):
            nonlocal phase_start
            phase_times[stage] = sample(phase_start)
            phase_start = clock()

        pin = freeze["packets"][ds]
        try:
            packet = recover(cache, ds, manifests[ds], pin, meters["inputs"]) if adaptive else None
            mark("inputs")
            report = adjudicate(arm, ds, dev[arm][ds], freeze["definitions"][arm][ds], packet, pin, meters, mark)
            report["status"] = "VERIFIED"
        except Unscorable as exc:
            report = dict(status="UNSCORABLE", arm=arm, corpus=ds, error=str(exc))
        except (ValueError, KeyError, BadZipFile) as exc:
            report = dict(status="INVALID_EVIDENCE", arm=arm, corpus=ds, error=str(exc))
        except (MemoryError, OSError) as exc:
            report = dict(status="INCOMPLETE", arm=arm, corpus=ds, error=type(exc).__name__)
        # Keep the full per-query certificates; price their encoding, durable storage and readback.
        payload = pack(report) + b"\n"
        compressed = gzip.compress(payload, compresslevel=9, mtime=0)
        path = out / (arm + "-" + ds + ".json.gz")
        path.write_bytes(compressed)
        need(gzip.decompress(path.read_bytes()) == payload, "certificate readback")
        meters["storage"]["certificate_encode_decode_bytes"] += 2 * len(payload)
        meters["storage"]["certificate_write_read_bytes"] += 2 * len(compressed)
        meters["storage"]["certificate_hash_bytes"] += len(compressed)
        summary = dict(status=report["status"], certificate_sha256=sha256(compressed).hexdigest())
        if report["status"] == "VERIFIED":
            summary.update(fit_route=report.get("fit_route", "fixed"), release=report["release"]["route"],
                           definition=report["release"]["expr"], attempts=len(report["fit"]),
                           approval_models=len(report["approval"]), receipts=len(report.get("receipts", [])))
        else:
            summary["error"] = report["error"]
        records[ds] = summary
        mark("storage")
        times[ds] = dict(overall=sample(begin), phases=phase_times)
    # Bill the operational invoice's own write and readback at its stable encoded size.
    # Iteration is bounded because only the decimal widths of byte counts can change.
    billing = stages["accounting"]
    billing["invoice_io_bytes"] = 0
    for _ in range(12):
        extra = sum(b.total() for b in stages.values())
        invoice = dict(units={k: dict(v) for k, v in stages.items()},
                       stage_ticks={k: v.total() for k, v in stages.items()}, historical_ticks=history["total"],
                       audit_ticks=extra, combined_ticks=extra + history["total"], records=records,
                       archived_final_quality=results["methods"][arm]["quality"])
        encoded = pack(invoice) + b"\n"
        if billing["invoice_io_bytes"] == 2 * len(encoded):
            break
        billing["invoice_io_bytes"] = 2 * len(encoded)
    else:
        raise ArithmeticError("invoice size did not stabilize")
    invoice_path = out / (arm + "-invoice.json")
    invoice_path.write_bytes(encoded)
    need(invoice_path.read_bytes() == encoded, "invoice readback")
    times["all"] = sample(start)
    (out / (arm + "-timing.json")).write_bytes(pack(times) + b"\n")


def run(out, cache, replay):
    need(not out.exists() or not any(out.iterdir()), "use an empty output directory")
    out.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        subprocess.run([sys.executable, "-B", "-m", PACKAGE + ".study", "worker", "--arm", arm,
                        "--cache", str(cache), "--work", str(out)], check=True)
    from .controls import run_controls
    (out / "controls.json").write_bytes(pack(run_controls()) + b"\n")
    if replay:
        names = {f.name for f in out.iterdir() if not f.name.endswith("-timing.json")}
        expected = HERE / "evidence"
        need(names == {f.name for f in expected.iterdir()}, "evidence file inventory")
        for name in sorted(names):
            need((expected / name).read_bytes() == (out / name).read_bytes(), "replay mismatch: " + name)
    all_verified = True
    for arm in ARMS:
        invoice = json.loads((out / (arm + "-invoice.json")).read_bytes())
        all_verified &= all(r["status"] == "VERIFIED" for r in invoice["records"].values())
        print(arm, invoice["historical_ticks"], "+", invoice["audit_ticks"], "=", invoice["combined_ticks"])
    need(all_verified, "incomplete or refuted records; see per-corpus certificates")
    from .examine import summarize
    ledger = pack(summarize(out)) + b"\n"
    if replay:
        need((HERE / "claim_ledger.json").read_bytes() == ledger, "claim ledger mismatch")
    (out / "claim_ledger.json").write_bytes(ledger)
    print("Verified 15 records.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["worker", "generate", "replay"])
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/vce-015a")
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    if args.mode == "worker":
        worker(args.arm, args.cache, args.work)
    elif args.work:
        run(args.work, args.cache, args.mode == "replay")
    else:
        with tempfile.TemporaryDirectory() as temp:
            run(Path(temp), args.cache, args.mode == "replay")
