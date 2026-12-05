"""Check the deployed images, actual failed worker lifecycle and falsified observations."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from .verify import HERE, MODES, Host, census_index, check_launch, require


def scientific_census(folder):
    args=[sys.executable,"-I","-S",str(HERE/"census.py"),str(folder/"resident.pyz")]
    rows=json.loads(subprocess.check_output(args,cwd=folder))
    census_index(rows)
    return rows


def closure(folder,images):
    engine="experiments/distinction_014c/engine.py"
    def protected(src):
        cls=next(n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name=="Engine")
        return [ast.dump(n) for n in cls.body if isinstance(n,ast.FunctionDef) and n.name!="decide"]
    expected=protected((HERE.parents[1]/engine).read_bytes())
    states={}
    for mode in MODES:
        path=folder/(mode+".pyz")
        meta=images[mode]
        require(sha256(path.read_bytes()).hexdigest()==meta["sha256"],"controller digest")
        with ZipFile(path) as z:
            names=sorted(z.namelist())
            require(names==meta["members"] and protected(z.read(engine))==expected,"protected serving code")
            for n in names:
                if n.endswith(("/gate.py","/machine.py","/forecast.py","/policy.py")):
                    require(z.read(n)==(HERE.parents[1]/n).read_bytes(),"unbound inherited code")
            for n in ("router.py","backend.py"):
                require((n in names)==(mode in ("resident","split","forget")),"router scope")
            if mode in ("resident","split","forget"):
                require(("paid.py" in names)==(mode=="resident") and not any(n.endswith("/planning.py")
                        or n in ("proof.py","tracefit.py","supplier.py") for n in names),"worker residency")
            if mode=="resident":
                require(z.read("paid.py")== (folder/"worker.py").read_bytes(),"different paid solver")
            if mode in ("split","forget"):
                data=(folder/"worker.py").read_bytes()
                require(meta["worker_bytes"]==len(data) and meta["worker_digest"]==sha256(data).hexdigest()
                        and meta["worker_digest"].encode() in z.read("backend.py"),"unbound worker")
            states[mode]=dict(bytes=path.stat().st_size,members=len(names),paid_in_image="paid.py" in names)
    return states


def fault_host(original,folder,source,bind):
    image=folder/"split.pyz"
    with ZipFile(original/"split.pyz") as z, ZipFile(image,"w") as out:
        for name in z.namelist():
            data=z.read(name)
            if bind and name=="backend.py":
                old=(original/"worker.py").read_bytes()
                data=data.replace(f"SIZE = {len(old)}".encode(),f"SIZE = {len(source)}".encode()).replace(
                    sha256(old).hexdigest().encode(),sha256(source).hexdigest().encode())
            out.writestr(name,data)
    (folder/"worker.py").write_bytes(source)
    return image


def probe(path,*args):
    output=subprocess.check_output([sys.executable,"-I","-S",str(HERE/"probe.py"),str(path),*args],cwd=path.parent)
    return [json.loads(s) for s in output.splitlines()]


def controls(folder,images,opening,runs,rows,summary):
    out=dict(closure=closure(folder,images),census=len(rows))
    with TemporaryDirectory() as temp:
        dest=Path(temp)
        known=(folder/"worker.py").read_bytes()
        tests={"bad_digest":(known+b"# changed\n",False,0),
               "nonzero_exit":(b"raise SystemExit(23)\n",True,1),
               "timeout":(b"import time\ntime.sleep(30)\n",True,1),
               "out_of_scope_receipt":(b"import sys\nsys.stdout.buffer.write(bytes((8,0,16,90,1,0,0,0,1)))\n",True,1),
               "rejected_proof":(known.replace(b"return certify(rule,p,choices)",b"return certify(rule,113,choices)"),True,1)}
        for name,(source,bind,calls) in tests.items():
            r=probe(fault_host(folder,dest,source,bind),"80")[0]
            require(r["reason"]=="fallback" and r["action"]=="buy" and r["rules"]=="" and
                    r["reaped"] and not r["parent_has_planner"] and r["launches"]==calls,"fault containment "+name)
            out[name]=r
        seq=probe(fault_host(folder,dest,known,False),"80","81","--remove-backing-after-first")
        require([r["action"] for r in seq]==["harvest","harvest"] and [r["launches"] for r in seq]==[1,0]
                and seq[0]["rules"]==seq[1]["rules"] and seq[1]["reason"]=="hit"
                and all(r["reaped"] and not r["parent_has_planner"] for r in seq),"backing-independent hit")
        out["hit_after_removal"]=seq
    found=next((r for host in runs for rs in host["split"]["meter"]["launches"].values() for r in rs),None)
    require(found is not None,"no deployment load")
    def rejects(label,fn,message):
        try:
            fn()
        except ValueError as err:
            require(str(err)==message,"unexpected rejection")
            out[label]=message
        else:
            raise AssertionError("accepted "+label)
    h,p,j=map(int,found["args"])
    rejects("false_eviction",lambda:check_launch(dict(found,reaped=False),h,p,j,images["split"]),"unverified child lifetime")
    w=opening["hosts"][0][0]
    trace=deepcopy(runs[0]["direct"]["fleets"][0])
    trace["events"].pop()
    from collections import Counter
    rejects("omitted_sentinel",lambda:Host("direct",images["direct"],{}).fleet(0,w,trace,runs[0]["direct"]["meter"],
                                                   Counter(),Counter()),"missing release")
    # Independent multiplication, separate from per-load accumulation.
    def require_fee(arm):
        require(arm["invoice"]["worker_read"]==images["split"]["worker_bytes"]*arm["stats"]["reaped_children"],
                "missing load charge")
    require_fee(summary["arms"]["split"])
    fake=deepcopy(summary["arms"]["split"])
    fake["invoice"]["worker_read"]=0
    rejects("free_loader",lambda:require_fee(fake),"missing load charge")
    return out
