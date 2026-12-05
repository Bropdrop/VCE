"""Replay all purchases and answers; verify committed and regenerated deterministic files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .allocation import allocate
from .audit import verify
from .controls import controls
from .report import summarize,ledger
from .run import design,freeze,score
from .wire import EVID,HERE,ROOT,read,save,require


def replay():
    inv=read(HERE,"preservation")
    require(len(verify_preservation(ROOT,HERE,"BASELINE.sha256"))==inv["unchanged"]==
            inv["total"]-len(inv["updated"]),"baseline scope")
    design()
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+p.name for p in EVID.iterdir()},"evidence scope")
    verify(EVID)
    require(summarize(EVID)==read(EVID,"assessment"),"published results")
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for n,v in allocate().items():
            save(folder,n,v)
        require(read(folder,"allocation")==read(EVID,"allocation"),"allocation drift")
        freeze(folder)
        require(read(folder,"freeze")==read(EVID,"freeze"),"freeze drift")
        score(folder)
        verify(folder)
        r=summarize(folder)
        save(folder,"assessment",r)
        save(folder,"controls",controls(folder))
        require(ledger(r)==read(HERE,"claim_ledger"),"claim ledger")
        require({p.name for p in folder.iterdir()}=={p.name for p in EVID.iterdir()},"regeneration scope")
        for p in folder.iterdir():
            require(p.read_bytes()==(EVID/p.name).read_bytes(),"deterministic record drift "+p.name)
    print("013D reproduced four longitudinal fleets, ten arms, all 96 production decisions per arm, "
          "7,932 packet answers per arm, instruction identities, lifecycle I/O and full invoices.")


if __name__=="__main__":
    replay()
