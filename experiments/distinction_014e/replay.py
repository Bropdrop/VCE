"""Rebuild, independently certify and re-run the matched cold deployments."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from experiments.distinction_014a.stages import read, write
from experiments.distinction_014a.trial import encode
from .controls import controls
from .study import deploy, prepare
from .verify import HERE, OLD, ROOT, assess, require

EVID = HERE/"evidence"


def inputs():
    return [read(OLD/"evidence",name) for name in ("opening","commitments","runs")]


def ledger(summary):
    return dict(milestone="DISTINCTION-014E",cohort="locked, previously public 014D development fleets",
                equivalence="protected releases and action trajectories match always-deep",
                planner_calls=summary["arms"]["embedded"]["calls"],economic_success=summary["economic_success"],
                primary_ticks={m:v["total"] for m,v in summary["arms"].items()},
                checks_per_arm=summary["checked_inputs_per_arm"],independent_family_CEI="NOT_RUN",
                independent_governance="NOT_RUN",external_reproduction_at_publication="NOT_REPORTED",
                experimental_model_calls=0,paid_inference_calls=0)


def records(folder, opening, commitments, prior, runs, images):
    return dict(assessment=assess(opening,commitments,prior,runs,images),
                controls=controls(folder,images,opening["worlds"],runs,prior))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt",type=Path,help="write a reproduction receipt outside the checkout")
    args = parser.parse_args()
    require(sys.implementation.name=="cpython" and sys.version_info[:2]==(3,12), "requires CPython 3.12")
    inventory = read(HERE,"preservation")
    kept = verify_preservation(ROOT,HERE,"BASELINE.sha256")
    require(len(kept)==inventory["unchanged"]==inventory["total"]-len(inventory["updated"]), "baseline scope")
    verify_preservation(ROOT,HERE,"FEATURE.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files = verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+p.name for p in EVID.iterdir()}, "evidence inventory")
    opening, commitments, prior = inputs()
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        images = prepare(folder)
        require((folder/"embedded.pyz").read_bytes()==(EVID/"embedded.pyz").read_bytes(), "executable drift")
        require(encode(images)==(EVID/"images.json").read_bytes(), "image or qualification drift")
        runs, _ = deploy(folder,images,opening["worlds"])
        require(encode(runs)==(EVID/"runs.json").read_bytes(),"cold deployment drift")
        output = records(folder,opening,commitments,prior,runs,images)
        for name, value in output.items():
            require(encode(value)==(EVID/(name+".json")).read_bytes(),"record drift "+name)
    summary = output["assessment"]
    claims = ledger(summary)
    require(claims==read(HERE,"claim_ledger"), "claim ledger")
    for mode, row in summary["arms"].items():
        print(f"{mode:9} {row['calls']:2} planner calls, {row['total']:>9,} ticks")
    print("Verified 54 fleets, 522 releases and 133,632 outcomes per arm.")
    if args.receipt:
        commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        receipt = dict(commit=commit,python=sys.version,platform=platform.platform(),
                       evidence_manifest_sha256=sha256((HERE/"EVIDENCE.sha256").read_bytes()).hexdigest(),
                       executable_sha256=images["embedded"]["sha256"],claims=claims,
                       checks="preservation, image rebuild, full replay, independent trajectory audit, controls")
        args.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
