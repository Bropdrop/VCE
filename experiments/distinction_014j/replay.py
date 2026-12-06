"""Audit the archived records, rerun all deployments with fresh signing keys and compare."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .contract import ARMS, HERE, read, require, save
from .run import execute, summarize, train
from .outcomes import score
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
    root = HERE.parents[1]
    preserved = verify_preservation(root, HERE, "BASELINE.sha256")
    require(len(preserved)==read(HERE/"preservation.json")["unchanged"]==1770, "baseline inventory")
    verify_preservation(root, HERE, "FEATURE.sha256")
    verify_preservation(HERE, HERE, "SOURCE.sha256")
    records = {"evidence/"+p.name for p in E.iterdir()} | {"claim_ledger.json"}
    require(verify_preservation(HERE,HERE,"EVIDENCE.sha256")==records, "manifest scope")
    summary = audit(E)
    comparisons = score(read(E/"reserved.json"),read(E/"calibration.json"),summary)
    require(comparisons==read(E/"paired.json"), "paired comparison or cold tariff")
    from .controls import controls
    require(controls(E)==read(E/"controls.json"), "negative controls")
    expected = read(HERE/"claim_ledger.json")
    require(expected == dict(milestone="DISTINCTION-014J", reserved_per_arm=128, calibration_paid_by_learner=32,
            primary_success=all(summary["learned"]["total"] < v["total"] for k,v in summary.items() if k!="learned"),
            cost_ticks={k:v["total"] for k,v in summary.items()}, learned_choices=read(E/"policy.json")["buy"],
            fresh_authority_sessions=672, distinct_service_prices_in_census=97,
            wrong_publications={k:v["paired"].get("published_wrong",0) for k,v in comparisons.items()},
            external_governance="NOT_RUN", independent_family_CEI="NOT_RUN", neural_weight_interventions="NOT_RUN",
            experimental_model_calls=0, paid_inference_calls=0), "claim ledger")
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
