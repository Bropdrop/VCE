"""Faults that could turn cache reuse into a false release or spurious saving."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from .audit import verify
from .backend import certify,intermediate
from .run import freeze,opened
from .storage import Store
from .wire import key,read,require,save


def controls(folder):
    results={}
    def rejects(name,fn):
        try:
            fn()
        except ValueError as e:
            results[name]=str(e)
        else:
            raise AssertionError(name)
    assets=read(folder,"artifacts")
    a,b=list(assets)[:2]
    blob=bytes.fromhex(assets[a]["blob"])
    bad=bytearray(blob)
    bad[742]^=1
    rejects("false_composition",lambda:certify(intermediate(bytes.fromhex(a))[0],bad))
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        s=Store(p/"cache",2)
        stats=Counter()
        s.trust[bytes.fromhex(a)]=assets[a]["seal"]
        s.trust[bytes.fromhex(b)]=assets[b]["seal"]
        s.put(s.central_path(bytes.fromhex(b)),blob,stats)
        rejects("other_semantics_same_file_size",lambda:s.get(s.central_path(bytes.fromhex(b)),bytes.fromhex(b),stats))
        path=s.host_path(0)
        s.put(path,bad,stats)
        rejects("damaged_destination",lambda:s.get(path,bytes.fromhex(a),stats))
        for n in ("allocation","registry","public"):
            save(p,n,read(folder,n))
        freeze(p)
        require(read(p,"decisions")==read(folder,"decisions") and not (p/"execution.json").exists(),"future access")
        results["no_production_outcomes"]="identical admissions without packet or scoring interface"
        plan=read(p,"decisions")
        plan[0]["learn_keep"][0]["buy"]=not plan[0]["learn_keep"][0]["buy"]
        save(p,"decisions",plan)
        rejects("changed_frozen_selection",lambda:opened(p))
        lock=read(p,"freeze")
        save(p,"freeze",dict(lock,decisions=key(plan)))
        for n in ("execution","artifacts"):
            save(p,n,read(folder,n))
        rejects("resealed_selection",lambda:verify(p))
        for n in ("freeze","decisions"):
            save(p,n,read(folder,n))
        for name,mutate in (
            ("unpaid_storage",lambda e:e["bill"].update(rent=0)),
            ("free_raw_observations",lambda e:e.update(queries=[])),
            ("unearned_central_hit",lambda e:e.update(source="central")),
            ("missing_file_write",lambda e:e["io"].update(writes=0))):
            logs=read(folder,"execution")
            mutate(logs[0]["learn_keep"]["events"][0])
            save(p,"execution",logs)
            rejects(name,lambda:verify(p))
        logs=read(folder,"execution")
        logs[0]["learn_keep"]["events"].pop()
        save(p,"execution",logs)
        rejects("missing_deployment",lambda:verify(p))
        reg=read(p,"registry")
        reg[next(iter(reg))][0]^=1
        save(p,"registry",reg)
        rejects("revision_rebound_without_new_identity",lambda:opened(p))
    return results
