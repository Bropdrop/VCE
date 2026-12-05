"""Rebuild images and opening, cold-start fresh hosts, then check all deterministic records."""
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
from experiments.distinction_014a.stages import read
from experiments.distinction_014a.trial import encode
from .controls import controls
from .study import deploy, prepare, seal
from .supplier import workloads
from .verify import HERE, assess, require

EVID=HERE/"evidence"


def ledger(s):
    a=s["arms"]
    return dict(milestone="DISTINCTION-014F",scope="two development hosts; one supplied forecast family",
                certified_transfer=s["capability"],economic_success=s["economic_success"],
                retained_rules=a["carry"]["decision_counts"]["install"],
                hits_at_new_host_prices=a["carry"]["decision_counts"]["new_host_price_later_fleet"],
                paid_forecasts={m:r["decision_counts"]["paid_calls"] for m,r in a.items()},
                total_ticks={m:r["total"] for m,r in a.items()},
                cheapest_control=s["cheapest_control"],excess_vs_cheapest=s["excess_vs_cheapest"],
                saved_vs_reset=a["reset"]["total"]-a["carry"]["total"],checked_cases_per_arm=s["checked_cases_per_arm"],
                grammar_and_installer="supplied",independent_family_CEI="NOT_RUN",independent_governance="NOT_RUN",
                experimental_model_calls=0,paid_inference_calls=0)


def replay():
    require(sys.implementation.name=="cpython" and sys.version_info[:3]==(3,12,14),
            "exact byte and line-event replay requires CPython 3.12.14")
    root=HERE.parents[1]
    preservation=read(HERE,"preservation")
    paths=verify_preservation(root,HERE,"BASELINE.sha256")
    require(len(paths)==preservation["unchanged"]==preservation["total"]-len(preservation["updated"]),"preservation scope")
    verify_preservation(root,HERE,"FEATURE.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+p.name for p in EVID.iterdir()},"evidence scope")
    opening=read(EVID,"opening")
    hosts=workloads(opening["seed"])
    require(encode(dict(seed=opening["seed"],hosts=hosts))==(EVID/"opening.json").read_bytes(),"workload drift")
    commitments=seal(opening["seed"],hosts)
    require(encode(commitments)==(EVID/"commitments.json").read_bytes(),"commitment drift")
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        images=prepare(folder)
        require(encode(images)==(EVID/"images.json").read_bytes(),"image or qualification invoice drift")
        require((folder/"carry.pyz").read_bytes()==(EVID/"carry.pyz").read_bytes(),"deployable archive drift")
        runs,_=deploy(folder,images,hosts)
        require(encode(runs)==lzma.decompress((EVID/"runs.json.xz").read_bytes()),"transcript or metered work drift")
        s=assess(opening,commitments,runs,images)
        c=controls(folder,images,hosts,runs)
        require(encode(s)==(EVID/"assessment.json").read_bytes(),"independent accounting drift")
        require(encode(c)==(EVID/"controls.json").read_bytes(),"control drift")
    claims=ledger(s)
    require(claims==read(HERE,"claim_ledger"),"claim ledger")
    for mode,row in s["arms"].items():
        print(f"{mode:8} {row['decision_counts']['paid_calls']:3} paid forecasts; {row['total']:>10,} ticks")
    print(f"{s['releases_per_arm']:,} releases; {s['checked_cases_per_arm']:,} checked outcomes per arm")
    return claims


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--receipt",type=Path)
    args=p.parse_args()
    claims=replay()
    if args.receipt:
        commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=HERE,text=True).strip()
        args.receipt.write_text(json.dumps(dict(commit=commit,python=sys.version,platform=platform.platform(),
            evidence_manifest=sha256((HERE/"EVIDENCE.sha256").read_bytes()).hexdigest(),claims=claims),
            sort_keys=True,indent=2)+"\n")
