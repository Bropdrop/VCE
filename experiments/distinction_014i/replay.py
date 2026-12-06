"""Full offline replay. Verify archived signatures and rerun the same deployments with fresh private keys."""
import argparse
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .build import prepare
from .contract import ARMS,HERE,ROOT,check,digest,read,wire
from .controls import controls
from .run import run,save
from .verify import score

EVID=HERE/"evidence"


def evaluate(folder):
    return score(folder,read(folder/"registry.json"),read(folder/"openings.json"),read(folder/"commitments.json"),
                 read(folder/"transcripts.json"),read(folder/"signatures.json"))


def claims(report):
    return dict(milestone="DISTINCTION-014I",observed_crossings={k:v["first_strict_win"]
        for k,v in report["repetition"].items()},versioned_host_periods_per_arm=20,
        total_ticks={k:v["total"] for k,v in report["arms"].items()},
        update_savings=report["update_savings"],update_beats_all_controls=report["update_wins"],
        authority="local separate process and ephemeral key",externally_administered_governance="NOT_RUN",
        independent_family_CEI="NOT_RUN",experimental_model_calls=0,paid_inference_calls=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--receipt",type=Path)
    p.add_argument("--audit-only",action="store_true")
    args=p.parse_args()
    check(sys.implementation.name=="cpython" and sys.version_info[:3]==(3,12,14) and sys.platform=="linux",
          "requires Linux CPython 3.12.14")
    inv=read(HERE/"preservation.json")
    check(len(verify_preservation(ROOT,HERE,"BASELINE.sha256"))==inv["unchanged"]==inv["total"]-len(inv["updated"]),
          "inventory")
    verify_preservation(ROOT,HERE,"FEATURE.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    check(verify_preservation(HERE,HERE,"EVIDENCE.sha256")=={"evidence/"+p.name for p in EVID.iterdir()},"file scope")
    from .demand import execute as rebuild_on_demand, verify as verify_on_demand
    original=evaluate(EVID)
    demand=read(EVID/"demand.json")
    verify_on_demand(demand,read(EVID/"demand_signatures.json"),read(EVID/"registry.json"),
                     read(EVID/"transcripts.json")["arms"]["update"])
    check(wire(original)==(EVID/"report.json").read_bytes(),"original report")
    if not args.audit_only:
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            registry=prepare(folder)
            save(folder/"registry.json",registry)
            check(registry==read(EVID/"registry.json"),"qualification drift")
            for name in ("openings.json","commitments.json"):
                shutil.copyfile(EVID/name,folder/name)
            from experiments.distinction_014f.supplier import workloads
            for opening in read(folder/"openings.json"):
                check(workloads(opening["seed"])==opening["hosts"],"allocated host drift")
            run(folder)
            check((folder/"transcripts.json").read_bytes()==(EVID/"transcripts.json").read_bytes(),"trial drift")
            check({p.name for p in folder.glob("*.xz")}=={p.name for p in EVID.glob("*.xz")},"trace set")
            for src in folder.glob("*.xz"):
                check(src.read_bytes()==(EVID/src.name).read_bytes(),"host trace drift")
            check(evaluate(folder)==original,"fresh signing replay")
            check(controls(folder,registry)==read(EVID/"controls.json"),"refusal drift")
            rebuilt,_,_=rebuild_on_demand(folder)
            check(rebuilt==demand,"on-demand build drift")
    ledger=claims(original)
    check(ledger==read(HERE/"claim_ledger.json"),"claim drift")
    print(wire(ledger).decode(),end="")
    if args.receipt:
        sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        save(args.receipt,dict(commit=sha,platform=platform.platform(),audit_only=args.audit_only,
                               evidence=digest((HERE/"EVIDENCE.sha256").read_bytes()),claims=ledger))


if __name__=="__main__":
    main()
