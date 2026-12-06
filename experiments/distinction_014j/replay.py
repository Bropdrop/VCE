"""Audit the archived records, rerun all deployments with fresh signing keys and compare."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .contract import ARMS, HERE, read, require, save
from .run import execute, summarize, train
from .verify import audit

E = HERE/"evidence"


def produce(out, seeds):
    cal, first, policy = train(seeds["calibration"])
    save(out/"calibration.json", cal)
    save(out/"policy.json", policy)
    rows, second = execute(seeds["reserved"], 4, list(ARMS), policy["buy"])
    save(out/"reserved.json", rows)
    save(out/"signatures.json", dict(calibration=first, reserved=second))
    save(out/"report.json", summarize(rows,cal))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    verify_preservation(HERE.parents[1], HERE, "BASELINE.sha256")
    verify_preservation(HERE, HERE, "SOURCE.sha256")
    require(verify_preservation(HERE,HERE,"EVIDENCE.sha256")=={p.name for p in HERE.iterdir() if p.name=="claim_ledger.json"} |
            {"evidence/"+p.name for p in E.iterdir()}, "manifest scope")
    summary = audit(E)
    from .controls import controls
    require(controls(E)==read(E/"controls.json"), "negative controls")
    expected = read(HERE/"claim_ledger.json")
    require(expected["cost_ticks"]=={k:v["total"] for k,v in summary.items()} and
            expected["primary_success"]==all(summary["learned"]["total"]<v["total"] for k,v in summary.items() if k!="learned"),
            "economic ledger")
    if not args.audit_only:
        with TemporaryDirectory() as temp:
            out = Path(temp)
            for name in ("openings.json","commitments.json"):
                shutil.copyfile(E/name, out/name)
            produce(out,read(out/"openings.json"))
            audit(out)
            for name in ("calibration","policy","reserved","report"):
                require((out/(name+".json")).read_bytes()==(E/(name+".json")).read_bytes(), "fresh "+name)
    print("Verified 32 calibration and 128 matched reserved deployments across five policies.")
    print(expected)


if __name__=="__main__":
    main()
