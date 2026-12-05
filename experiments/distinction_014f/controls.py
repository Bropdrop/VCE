"""Check the deployed compiler and proof gate, plus corruption of actual receipts."""
import ast
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from .verify import HERE, MODES, MemoryAudit, fleet, interval, path, require


def closure(folder,images):
    root=HERE.parents[1]
    common=Path("experiments/distinction_014c/engine.py")
    def protected(data):
        engine=next(n for n in ast.parse(data).body if isinstance(n,ast.ClassDef) and n.name=="Engine")
        return [ast.dump(n) for n in engine.body if isinstance(n,ast.FunctionDef) and n.name!="decide"]
    result={}
    for mode in MODES:
        image=folder/(mode+".pyz")
        require(sha256(image.read_bytes()).hexdigest()==images[mode]["sha256"],"image integrity")
        with ZipFile(image) as z:
            members=z.namelist()
            require(sorted(members)==images[mode]["members"],"unbilled member")
            require(protected(z.read(str(common)))==protected((root/common).read_bytes()),"protected release methods")
            for name in members:
                if name.endswith(("/gate.py","/machine.py","/policy.py","/forecast.py","/planning.py")):
                    require(z.read(name)==(root/name).read_bytes(),"changed inherited semantics")
            require(("tracefit.py" in members)==(mode in ("carry","reset")),"compiler presence")
            require(("proof.py" in members)==(mode in ("carry","reset")),"authority presence")
            require((b"VDR1" in z.read(str(common)))==(mode=="embedded"),"preloaded interval table")
            require(not any("supplier" in n or "verify.py" in n or "evidence/" in n for n in members),"privileged package")
            result[mode]=len(members)
    with ZipFile(folder/"carry.pyz") as a, ZipFile(folder/"reset.pyz") as b:
        require(a.namelist()==b.namelist() and all(a.read(n)==b.read(n) for n in a.namelist() if n!="selected.py")
                and a.read("selected.py").replace(b"reset=False",b"reset=True")==b.read("selected.py"),"unmatched reset")
    return result


def controls(folder,images,hosts,runs):
    members=closure(folder,images)
    image=folder/"carry.pyz"
    probe=subprocess.check_output([sys.executable,"-I","-S",str(HERE/"probe.py"),str(image)],cwd=folder)
    result=json.loads(probe)
    keys=set()
    for h,j,p,raw,trace in result["cases"]:
        require(raw==interval(h,j,p) and trace==[t for t,_ in path(h,j,p)],"compiler census")
        keys.add((h,j,p))
    require(len(keys)==len(result["cases"])==679,"compiler census scope")
    require(result["rejections"]==dict(overbroad="endpoint proof",malformed="rule encoding",
            wrong_action="rule scope",anchor_outside="rule scope"),"missing proof rejection")
    rejected=dict(result["rejections"])
    data=runs[0]["carry"]
    w=hosts[0][0]
    def check(row,counts):
        m=MemoryAudit("carry")
        m.start(0,Counter(),Counter())
        fleet(w,row,m,data["meter"]["work"]["0"],counts,images["carry"]["bytes"])
    for name,message in (("fabricated_hit","paid trace, maximal interval or retention decision"),
                         ("unpaid_forecast","executed planner/check count"),("missing_sentinel","release order")):
        fake=deepcopy(data["fleets"][0])
        counts=data["meter"]["calls"]["0"].copy()
        if name=="fabricated_hit":
            fake["end"]["events"][0]["kind"]="hit"
        elif name=="missing_sentinel":
            fake["events"].pop()
        else:
            counts["planner"]=0
        try:
            check(fake,counts)
        except ValueError as err:
            require(str(err)==message,"wrong corruption rejection")
            rejected[name]=message
        else:
            raise AssertionError("control accepted "+name)
    return dict(compiled_anchor_census=len(keys),image_members=members,rejected=rejected,matched_reset=True)
