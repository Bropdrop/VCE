"""Validate the release, rebuild every generation and repeat the independent checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from benchmarks.validation_optimizer import regression
from vce.contract import require
from .allocation import EVID, HERE, ROOT, allocate, read, save
from .audit import verify
from .controls import controls
from .evaluate import assess
from .report import ledger, verify_preservation
from .run import design, select, source


def replay():
    inventory = read(HERE,"preservation.json")
    existing = verify_preservation(ROOT,HERE,"BASELINE.sha256")
    require(len(existing)==inventory["unchanged"]==inventory["total"]-len(inventory["updated"]), "preservation scope")
    design()
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+p.name for p in EVID.iterdir()}, "unlisted evidence")
    require(regression()==12, "archived optimizer drift")
    verify(EVID)
    with TemporaryDirectory() as temp:
        folder,store=Path(temp)/"evidence",Path(temp)/"tables"
        folder.mkdir()
        store.mkdir()
        def frozen(name):
            require((folder/name).read_bytes()==(EVID/name).read_bytes(), "regeneration mismatch "+name)
        allocate(folder)
        frozen("allocation.json")
        source(folder)
        frozen("source-seal.json")
        select(folder,store)
        frozen("choices-seal.json")
        assess(folder,store)
        verify(folder)
        save(folder,"controls.json",controls(folder))
        require(ledger(folder)==read(HERE,"claim_ledger.json"), "claim ledger")
        require({p.name for p in folder.iterdir()}=={p.name for p in EVID.iterdir()}, "scope changed")
        for p in folder.iterdir():
            frozen(p.name)
    print("013A reproduced both generations, four learning arms, seven fleet invoices, "
          "18 devices, 144 reserved slots per arm and all refusal controls.")


if __name__=="__main__":
    replay()
