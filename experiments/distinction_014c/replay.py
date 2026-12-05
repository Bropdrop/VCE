"""Rebuild one fresh allocation from its opening and repeat each private worker session."""
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from experiments.distinction_014a.stages import read,write
from .controls import controls
from .report import ledger,summary
from .stages import run
from .supplier import allocate
from .verify import HERE,require,verify

EVID=HERE/"evidence"


def assess(folder):
    opening,commits,runs=[read(folder,n) for n in ("opening","commitments","runs")]
    verify(opening,commits,runs)
    return summary(opening["worlds"],runs),controls(opening["worlds"],runs)


def replay():
    require(sys.implementation.name=="cpython" and sys.version_info[:2]==(3,12),"requires CPython 3.12")
    inv=read(HERE,"preservation")
    require(len(verify_preservation(HERE.parents[1],HERE,"BASELINE.sha256"))==inv["unchanged"]==
            inv["total"]-len(inv["updated"]),"preservation scope")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+f.name for f in EVID.iterdir()},"evidence scope")
    s,c=assess(EVID)
    require(s==read(EVID,"assessment") and c==read(EVID,"controls") and ledger(s)==read(HERE,"claim_ledger"),
            "published outcomes")
    seed=read(EVID,"opening")["seed"]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        worlds,commits=allocate(seed)
        with (folder/"requests").open("wb") as journal:
            trials=run(worlds,journal)
        digest=sha256((folder/"requests").read_bytes()).hexdigest()
        (folder/"requests").unlink()
        for name,obj in dict(opening=dict(seed=seed,worlds=worlds),commitments=commits,
                             runs=trials,requests_sha256=digest).items():
            write(folder,name,obj)
        s,c=assess(folder)
        write(folder,"assessment",s)
        write(folder,"controls",c)
        require({p.name for p in folder.iterdir()}=={Path(f).name for f in files},"regenerated scope")
        for p in folder.iterdir():
            require(p.read_bytes()==(EVID/p.name).read_bytes(),"regeneration mismatch "+p.name)
    print("36 fleets, 324 promised jobs, 36 unrestricted controls; every release checked on 256 inputs.")
    for arm,v in s["arms"].items():
        print(arm,v["primary_ticks"],"ticks,",v["signed_fixed_regret"],"regret against fixed oracle")
    print("Counterfactual fork:",c["reactive_fork"])


if __name__=="__main__":
    replay()
