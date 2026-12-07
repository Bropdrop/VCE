"""Stage once, seal admission and fit, freeze rankings before releasing scoring permits."""
import argparse
import gzip
from hashlib import sha256
import io
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

from .wire import ARMS, BM25, CORPORA, HERE, VALUES, Bill, hashof, need, pack, read, write

MOD = "experiments.distinction_015f"


def blob(path):
    return sha256(path.read_bytes()).hexdigest()


def archive(path, data):
    output = io.BytesIO()
    with gzip.GzipFile(fileobj=output, mode="wb", mtime=0) as stream:
        stream.write(pack(data))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(output.getvalue())


def inputs(root,cache,dedicated):
    from .data import stage
    start=time.process_time_ns(),time.monotonic_ns()
    bill=Bill()
    manifest,quotes=stage(cache,root,bill,include_fit=not dedicated)
    write(root/"release.json",manifest)
    bill["issuer_manifest_bytes"]+=(root/"release.json").stat().st_size
    write(root/"shared-invoice.json",bill.receipt())
    write(root/"shared-meter.json",dict(cpu_ns=time.process_time_ns()-start[0],
          wall_ns=time.monotonic_ns()-start[1],peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    return manifest,quotes


def source_pins():
    return {p.name:blob(p) for p in sorted(HERE.glob("*.py"))+[HERE/"PROTOCOL.md"]}


def stage_arms(root, phase, grant):
    result={}
    for value in VALUES:
        by_arm={}
        for arm in ARMS:
            out=root/str(value)/arm
            out.mkdir(parents=True,exist_ok=True)
            permit=dict(arm=arm,value=value,phase=phase,**grant(str(value),arm))
            pin="-"
            if arm!="fixed" or phase!="fit":
                file=out/(phase+"-permit.json")
                write(file,permit)
                pin=blob(file)
            subprocess.run([sys.executable,"-B","-m",MOD+".worker",str(root),arm,str(value),phase,pin],check=True)
            by_arm[arm]={ds:read(out/(ds+"-"+phase+".json")) for ds in CORPORA}
        result[str(value)]=by_arm
    archive(root/"records"/(phase+".json.gz"),result)
    return result


def fit(root,cache):
    need(not root.exists() or not any(root.iterdir()),"use an empty trial directory")
    manifest,quotes=inputs(root,cache,False)
    fixed,_=inputs(root/"dedicated",cache,True)
    need(all(fixed[ds]["evaluation"]==m["evaluation"] for ds,m in manifest.items()),"dedicated release differs")
    archive(root/"records"/"allocation.json.gz",manifest)
    issued={ds:read(root/"steward"/ds/"quote.json") for ds in CORPORA}
    write(root/"records"/"quotes.json",issued)
    decisions=stage_arms(root,"fit",lambda v,a:dict(quotes=quotes))
    choices={v:{a:{ds:r["chosen"] for ds,r in arm.items()} for a,arm in rows.items()}
             for v,rows in decisions.items()}
    write(root/"freeze.json",dict(version="015F-v1",sources=source_pins(),issuer=hashof(manifest),
          decision_pin=hashof(decisions),chosen=choices))
    print("Fit freeze",hashof(read(root/"freeze.json")),flush=True)


def evaluate(root):
    from .report import publish
    from .controls import controls
    freeze=read(HERE/"freeze.json")
    manifest=read(root/"release.json")
    pre={str(v):{a:{ds:read(root/str(v)/a/(ds+"-fit.json")) for ds in CORPORA} for a in ARMS} for v in VALUES}
    need(read(root/"freeze.json")==freeze and source_pins()==freeze["sources"] and
         hashof(manifest)==freeze["issuer"] and hashof(pre)==freeze["decision_pin"],"unfrozen inputs or decisions")
    need(not (root/"records/rank.json.gz").exists(),"ranking already opened")
    parts={ds:m["evaluation"]["parts"] for ds,m in manifest.items()}
    rid={ds:{k:p[k] for k in ("docs","queries")} for ds,p in parts.items()}
    ranked=stage_arms(root,"rank",lambda v,a:dict(chosen=freeze["chosen"][v][a],parts=rid))
    seals={str(v):{a:{ds:blob(root/str(v)/a/(ds+"-rank.json")) for ds in CORPORA} for a in ARMS} for v in VALUES}
    write(root/"records/rank-seals.json",dict(freeze=hashof(freeze),pins=seals))
    scored=stage_arms(root,"score",lambda v,a:dict(pins=seals[v][a],parts={ds:{"labels":p["labels"]} for ds,p in parts.items()}))
    publish(root,manifest,pre,ranked,scored)
    write(root/"records/controls.json",controls())


def execute(mode, root, cache):
    if mode!="evaluate":
        fit(root,cache)
    if mode!="fit":
        evaluate(root)
    if mode=="replay":
        expected,actual=HERE/"evidence",root/"records"
        need({p.name for p in expected.iterdir()}=={p.name for p in actual.iterdir()},"evidence inventory")
        for p in expected.iterdir():
            need(p.read_bytes()==(actual/p.name).read_bytes(),"replay mismatch: "+p.name)
        print("Verified every 015F record.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("fit","evaluate","replay"))
    parser.add_argument("--cache",type=Path,default=Path.home()/".cache/vce-015a")
    parser.add_argument("--work",type=Path)
    args=parser.parse_args()
    if args.work:
        execute(args.mode,args.work,args.cache)
    else:
        need(args.mode=="replay","fit/evaluate requires --work")
        with tempfile.TemporaryDirectory() as directory:
            execute(args.mode,Path(directory),args.cache)
