"""Rebuild all controllers, run both workloads and independently reconstruct their bills."""
import argparse
from hashlib import sha256
import json
import lzma
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_013a.report import verify_preservation
from experiments.distinction_014a.stages import read, write
from experiments.distinction_014a.trial import encode
from experiments.distinction_014c.verify import require
from experiments.distinction_014f.study import seal
from experiments.distinction_014f.supplier import workloads
from .controls import controls
from .study import G, HERE, NEW, ROOT, deploy, prepare, workload
from .verify import assess, confirm_report

EVID = HERE / "evidence"
LABELS = ("014g_fresh", "new")


def audit(folder, runs_folder, records, label):
    opening, commitments = workload(label, records)
    require(workloads(opening["seed"]) == opening["hosts"] and seal(opening["seed"], opening["hosts"]) == commitments,
            "supplier or commitments drift")
    runs = json.loads(lzma.decompress((runs_folder/(label+".json.xz")).read_bytes()))
    images = read(folder, "images")
    result = assess(opening, commitments, runs, images, read(G/"evidence", "census"))
    if label == "014g_fresh":
        baseline = read(G/"evidence", "fresh_assessment")
        for name in ("direct", "history", "deep", "embedded", "split"):
            arm = result["arms"][name]
            old = baseline["arms"][name]
            require(arm["total"] == old["total"] and arm["invoice"] == old["invoice"], "014G baseline drift")
        require(result["split_excess_after_both_discounts"] == baseline["excess_with_both_free"] == 729956,
                "optimization target changed")
    return result, opening, runs


def claims(results):
    return dict(milestone="DISTINCTION-014H", scope="fixed public acquisition model and development-fleet family",
                cohorts={key:{k:row[k] for k in ("fleets", "checked_per_arm", "split_excess_after_both_discounts",
                    "native_saving_vs_discounted_split", "native_saving_vs_direct", "native_saving_vs_matched",
                    "native_beats_direct", "native_cheapest")} for key,row in results.items()},
                native_deep_beats_direct_on_both=all(row["native_beats_direct"] for row in results.values()),
                native_deep_cheapest_on_both=all(row["native_cheapest"] for row in results.values()),
                deployed_online_learning=False, independent_family_CEI="NOT_RUN",
                independent_governance="NOT_RUN", experimental_model_calls=0, paid_inference_calls=0)


def replay(folder, measure):
    images = prepare(folder)
    require(encode(images) == (EVID/"images.json").read_bytes(), "preparation or image drift")
    write(folder, "images", images)
    for mode in NEW:
        name = mode + ".pyz"
        require((folder/name).read_bytes() == (EVID/name).read_bytes(), "standalone image drift")
    results, physical = {}, {}
    for label in LABELS:
        opening, _ = workload(label, EVID)
        deploy(folder, label, images, opening, measure)
        require((folder/(label+".json.xz")).read_bytes() == (EVID/(label+".json.xz")).read_bytes(), "journal drift")
        result, opening, runs = audit(folder, folder, EVID, label)
        confirm_report(result, read(EVID, label+"_assessment"))
        results[label] = result
        if measure:
            physical[label] = read(folder, label+"_timing")
        if label == LABELS[0]:
            require(controls(folder, images, opening, runs, result) == read(EVID, "controls"), "control drift")
    ledger = claims(results)
    require(ledger == read(HERE, "claim_ledger"), "claim drift")
    return ledger, physical


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--measure", type=Path, help="also time the uninstrumented programs and save new OS readings")
    args = parser.parse_args()
    require(sys.platform.startswith("linux") and sys.implementation.name == "cpython"
            and sys.version_info[:3] == (3, 12, 14), "reproduction requires Linux CPython 3.12.14")
    inv = read(HERE, "preservation")
    unchanged = verify_preservation(ROOT, HERE, "BASELINE.sha256")
    require(len(unchanged) == inv["total"] - len(inv["updated"]) == inv["unchanged"], "preservation scope")
    verify_preservation(ROOT, HERE, "FEATURE.sha256")
    verify_preservation(HERE, HERE, "SOURCE.sha256")
    observed = verify_preservation(HERE, HERE, "EVIDENCE.sha256")
    require(observed == {"evidence/"+p.name for p in EVID.iterdir()}, "evidence inventory")
    with TemporaryDirectory() as directory:
        ledger, physical = replay(Path(directory), args.measure is not None)
    if args.measure:
        args.measure.write_bytes(encode(physical))
    if args.receipt:
        commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        args.receipt.write_bytes(encode(dict(commit=commit, claims=ledger, platform=platform.platform(),
            evidence_sha256=sha256((HERE/"EVIDENCE.sha256").read_bytes()).hexdigest())))
    print(json.dumps(ledger["cohorts"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
