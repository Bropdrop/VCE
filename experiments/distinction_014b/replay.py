"""Validate archives, regenerate the staged experiment and independently check every release."""
import hashlib
import sys
from io import BytesIO
from tempfile import TemporaryDirectory
from pathlib import Path
from experiments.distinction_013a.report import verify_preservation
from experiments.distinction_014a.allocation import allocate
from experiments.distinction_014a.stages import read, write
from experiments.distinction_014a.trial import encode
from .audit import HERE, require, verify
from .controls import controls
from .results import ledger, summarize
from .stages import prepare, run

EVID = HERE / "evidence"


def assess(folder):
    data = [read(folder,n) for n in ("opening","commitments","starts","runs")]
    verify(*data)
    return summarize(*data[2:]), controls(data)


def replay():
    require(sys.implementation.name == "cpython" and sys.version_info[:2] == (3,12), "requires CPython 3.12")
    inv = read(HERE,"preservation")
    require(len(verify_preservation(HERE.parents[1],HERE,"BASELINE.sha256")) == inv["unchanged"] ==
            inv["total"]-len(inv["updated"]), "preservation scope")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files = verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files == {"evidence/"+p.name for p in EVID.iterdir()}, "evidence scope")
    result, rejected = assess(EVID)
    require(result == read(EVID,"assessment") and rejected == read(EVID,"controls") and
            ledger(result) == read(HERE,"claim_ledger"), "published claims")
    seed = read(EVID,"opening")["seed"]
    with TemporaryDirectory() as tmp:
        fresh = Path(tmp)
        worlds, commitments = allocate(seed)
        starts = prepare([w["source"] for w in worlds])
        journal = BytesIO()
        records = run(starts,worlds,journal)
        for name, item in dict(opening=dict(seed=seed,fleets=worlds), commitments=commitments, starts=starts,
                               runs=records, journal_digest=hashlib.sha256(journal.getvalue()).hexdigest()).items():
            write(fresh,name,item)
        totals, checks = assess(fresh)
        write(fresh,"assessment",totals)
        write(fresh,"controls",checks)
        require({p.name for p in fresh.iterdir()} == {Path(name).name for name in files}, "regeneration scope")
        for p in fresh.iterdir():
            require(p.read_bytes() == (EVID/p.name).read_bytes(), "record drift: "+p.name)
    print("014B: 64 promised readouts and four unrestricted controls per policy, 256 inputs each.")
    for name, records in result["arms"].items():
        print(name,records["primary_ticks"],"promised ticks,",records["control_inclusive_ticks"],"including controls")


if __name__ == "__main__":
    replay()
