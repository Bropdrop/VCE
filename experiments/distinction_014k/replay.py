"""Replay enrollment, protected service, signed receipts and full economic accounting."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .contract import ARMS, E, HERE, ROOT, check, digest, read, save
from .controls import controls
from .prepare import prepare
from .run import operate, summarize
from .verify import audit


def execute(folder):
    seed = read(folder/"opening.json")
    check(digest(bytes.fromhex(seed))==read(folder/"commitment.json"),"opening")
    records, signatures = {}, {}
    with ProcessPoolExecutor(max_workers=3) as workers:
        tasks = {arm:workers.submit(operate,folder,arm,seed) for arm in ARMS}
        for arm,task in tasks.items():
            records[arm],signatures[arm] = task.result()
    save(folder/"records.json",records)
    save(folder/"signatures.json",signatures)
    save(folder/"report.json",summarize(read(folder/"plans.json"),records))


def claims(report):
    retire = report["retire"]
    totals = {k:x["fresh"] for k,x in report.items()}
    fresh = retire["leases"][1:]
    success = all(r["correct"]+r["dispatch"]+r["publication"]==32 and not r["wrong"] and not r["missing"] for r in fresh)
    success &= [bool(r["ancestor_calls"]) for r in fresh]==[False, True, True, False]
    reg = retire["leases"][0]
    return dict(milestone="DISTINCTION-014K",capability=success and reg["correct"]==104 and reg["dispatch"]+reg["publication"]==24,
            fresh_total=totals,competitive=totals["retire"]<min(totals["direct"],totals["correct"]),
            tested_contract="finite checkpoint-zero prices 16 through 112",external_governance="NOT_RUN",
            independent_family_CEI="NOT_RUN", experimental_model_calls=0,paid_inference_calls=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-only",action="store_true")
    args = parser.parse_args()
    inventory = read(HERE/"preservation.json")
    check(len(verify_preservation(ROOT,HERE,"BASELINE.sha256"))==inventory["unchanged"],"baseline inventory")
    verify_preservation(ROOT,HERE,"FEATURE.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    check(verify_preservation(HERE,HERE,"EVIDENCE.sha256")=={"evidence/"+p.name for p in E.iterdir()}|{"claim_ledger.json"},
          "evidence inventory")
    result = audit(E)
    check(controls(E)==read(E/"controls.json"),"negative control drift")
    check(claims(result)==read(HERE/"claim_ledger.json"),"claim ledger")
    if not args.audit_only:
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            prepare(out)
            for p in [E/"plans.json",*E.glob("*.pyz")]:
                check((out/p.name).read_bytes()==p.read_bytes(),"qualification drift "+p.name)
            for name in ("commitment.json","opening.json"):
                shutil.copyfile(E/name,out/name)
            execute(out)
            check(audit(out)==result,"fresh-key audit")
            for name in ("records.json","report.json"):
                check((out/name).read_bytes()==(E/name).read_bytes(),"service replay "+name)
    print(claims(result))


if __name__=="__main__":
    main()
