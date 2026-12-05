"""Regenerate the production executable and every prospective release and invoice."""
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from experiments.distinction_014a.stages import read,write
from .build import build
from .controls import controls
from .meter import PROGRAM
from .report import ledger,summarize
from .stages import run
from .supplier import allocate
from .verify import HERE,require,verify

EVID=HERE/"evidence"


def assess(folder):
    opening,commitments,runs=[read(folder,n) for n in ("opening","commitments","runs")]
    verify(opening,commitments,runs)
    return (summarize(opening["worlds"],runs,read(folder,"build")),
            controls(opening["worlds"],runs))


def replay():
    require(sys.implementation.name=="cpython" and sys.version_info[:2]==(3,12),"use CPython 3.12")
    root=HERE.parents[1]
    inv=read(HERE,"preservation")
    require(len(verify_preservation(root,HERE,"BASELINE.sha256"))==inv["unchanged"]==
            inv["total"]-len(inv["updated"]),"preservation inventory")
    verify_preservation(root,HERE,"FEATURE.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+p.name for p in EVID.iterdir()},"evidence scope")
    code,proof=build()
    require(code==PROGRAM.read_bytes() and proof==read(EVID,"build"),"build mismatch")
    s,c=assess(EVID)
    require(s==read(EVID,"assessment") and c==read(EVID,"controls") and ledger(s)==read(HERE,"claim_ledger"),
            "published claims")
    seed=read(EVID,"opening")["seed"]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        worlds,seals=allocate(seed)
        path=folder/"journal"
        with path.open("wb") as journal:
            sessions=run(worlds,journal)
        digest=sha256(path.read_bytes()).hexdigest()
        path.unlink()
        for n,v in dict(build=proof,opening=dict(seed=seed,worlds=worlds),commitments=seals,
                        runs=sessions,requests_sha256=digest).items():
            write(folder,n,v)
        s,c=assess(folder)
        write(folder,"assessment",s)
        write(folder,"controls",c)
        require({p.name for p in folder.iterdir()}=={Path(p).name for p in files},"regenerated scope")
        for p in folder.iterdir():
            require(p.read_bytes()==(EVID/p.name).read_bytes(),"record drift "+p.name)
    print("Verified 40-byte production guard, 679 public states, 54 fleets and 522 releases per policy.")
    for m,row in s["arms"].items():
        print(m,row["planner_calls"],"deep calls,",row["primary"],"fully charged ticks")


if __name__=="__main__":
    replay()
