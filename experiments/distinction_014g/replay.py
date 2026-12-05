"""Rebuild, rerun and independently audit both lifecycle experiments."""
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
from .controls import closure, controls, scientific_census
from .study import F, HERE, build, deploy, encode, prepare, read, seal, workloads
from .verify import MODES, assess, direct_proof, forecast, interval, require

EVID=HERE/"evidence"


def data(label):
    root=EVID if label=="fresh" else F/"evidence"
    return read(root,"opening"),read(root,"commitments")


def journal(label):
    return json.loads(lzma.decompress((EVID/(label+".json.xz")).read_bytes()))


def ledger(summaries):
    return dict(milestone="DISTINCTION-014G",scope="one supplied development family",
                paired={k:dict(excess_over_direct=s["total_excess_over_direct"],strict_win=s["strict_win"],
                split_ticks=s["arms"]["split"]["total"],direct_ticks=s["arms"]["direct"]["total"],
                resident_ticks=s["arms"]["resident"]["total"],checked_per_arm=s["checked_outcomes_per_arm"],
                paid_children=s["arms"]["split"]["stats"]["reaped_children"],
                retained_hits=s["arms"]["split"]["stats"].get("hit",0)) for k,s in summaries.items()},
                independent_family_CEI="NOT_RUN",independent_governance="NOT_RUN",
                experimental_model_calls=0,paid_inference_calls=0)


def check_qualification(images,rows):
    for mode in ("split","forget","resident"):
        meta=images[mode]
        stored=[]
        work=fee=calls=0
        size=meta["worker_bytes"]
        for h,j,p,raw,n in rows:
            a,t,s=forecast(h,p,j,j,6 if j else 1,"direct")
            if direct_proof(h,j,dict(action=a,times=t,scores=s)):
                continue
            if any((h,j)==(rh,rj) and lo<=p<=hi for rh,rj,lo,hi,_ in stored):
                continue
            if mode!="forget" and len(stored)<24:
                stored.append(bytes.fromhex(raw))
            if size:
                calls+=1
                work+=n
                fee+=4*size+(size+7)//8+266+sum(1+len(str(v)) for v in (h,p,j))
        require((calls,work,fee)==(meta["qualification_calls"],meta["bill"]["helper_work"],
                                  meta["bill"]["qualification_loads"]),"qualification load charges")


def verify_all(folder,rebuild_runs,timings=None):
    if rebuild_runs:
        images=prepare(folder)
        require(encode(images)==(EVID/"images.json").read_bytes(),"preparation drift")
    else:
        images=read(EVID,"images")
        for mode in MODES:
            image,worker,_=build(mode)
            (folder/(mode+".pyz")).write_bytes(image)
            if worker:
                (folder/"worker.py").write_bytes(worker)
    closure(folder,images)
    for name in ("split.pyz","worker.py"):
        require((folder/name).read_bytes()==(EVID/name).read_bytes(),"standalone executable drift")
    rows=scientific_census(folder)
    require(encode(rows)==(EVID/"census.json").read_bytes(),"independent worker calibration")
    check_qualification(images,rows)
    summaries={}
    for label in ("locked","fresh"):
        opening,commits=data(label)
        if rebuild_runs:
            hosts=workloads(opening["seed"])
            require(hosts==opening["hosts"] and seal(opening["seed"],hosts)==commits,"regenerated worlds")
            runs,physical=deploy(folder,images,opening)
            require(encode(runs)==lzma.decompress((EVID/(label+".json.xz")).read_bytes()),"deployment drift "+label)
            if timings is not None:
                from .physical import standalone
                timings[label]=dict(instrumented=physical,standalone=standalone(folder,images,opening,runs))
        else:
            runs=journal(label)
        s=assess(opening,commits,runs,images,rows)
        require(encode(s)==(EVID/(label+"_assessment.json")).read_bytes(),"invoice or outcome drift "+label)
        if label=="locked":
            c=controls(folder,images,opening,runs,rows,s)
            require(encode(c)==(EVID/"controls.json").read_bytes(),"fault control drift")
        summaries[label]=s
    claims=ledger(summaries)
    require(claims==read(HERE,"claim_ledger"),"claim drift")
    return claims


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audit-only",action="store_true",help="inspect the frozen journals without re-running the cohorts")
    p.add_argument("--receipt",type=Path)
    p.add_argument("--measure",type=Path,help="also run standalone archives and save fresh OS measurements")
    args=p.parse_args()
    if args.audit_only and args.measure:
        p.error("--measure requires a full replay")
    require(sys.platform.startswith("linux") and sys.implementation.name=="cpython" and sys.version_info[:3]==(3,12,14),
            "exact lifecycle replay requires Linux CPython 3.12.14")
    root=HERE.parents[1]
    inventory=read(HERE,"preservation")
    base=verify_preservation(root,HERE,"BASELINE.sha256")
    require(len(base)==inventory["unchanged"]==inventory["total"]-len(inventory["updated"]),"preservation scope")
    verify_preservation(root,HERE,"FEATURE.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+p.name for p in EVID.iterdir()},"evidence scope")
    with TemporaryDirectory() as tmp:
        timing={} if args.measure else None
        claims=verify_all(Path(tmp),not args.audit_only,timing)
    if args.measure:
        args.measure.write_text(json.dumps(timing,sort_keys=True)+"\n")
    print(json.dumps(claims["paired"],indent=2,sort_keys=True))
    if args.receipt:
        sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=HERE,text=True).strip()
        args.receipt.write_text(json.dumps(dict(commit=sha,python=sys.version,platform=platform.platform(),
            audit_only=args.audit_only,manifest=sha256((HERE/"EVIDENCE.sha256").read_bytes()).hexdigest(),
            claims=claims),indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
