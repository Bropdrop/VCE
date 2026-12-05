"""Publish source, then freeze all second-generation choices before reserved assessment."""
from pathlib import Path
from vce.checker import check
from vce.contract import key, require
from vce.engine import learn
from vce.profile import decision, install
from ..distinction_012d.market import Services, TARGET_CAP, prepare
from .allocation import EVID, HERE, ROOT, digest, read, save
from .tariff import ARMS, LEARNED, acquisition, deployment


def design():
    for line in (HERE/"DESIGN.sha256").read_text().splitlines():
        h, path = line.split("  ", 1)
        require(digest((ROOT/path).read_bytes()) == h, "changed design " + path)
    return digest((HERE/"DESIGN.sha256").read_bytes())


def seal(folder, files):
    return {name: digest((folder/name).read_bytes()) for name in files}


def source(folder):
    allocation = read(folder, "allocation.json")
    require(seal(folder, allocation["hashes"]) == allocation["hashes"], "allocation changed")
    panel = read(folder, "panel3.json")
    model = learn(panel)
    require(check(panel, model) is not None, "source excluded")
    save(folder, "source.json", model)
    save(folder, "source-seal.json", dict(design=design(), hashes=seal(folder, ("source.json","allocation.json"))))


def select(folder, store):
    lock = read(folder, "source-seal.json")
    require(lock == dict(design=design(), hashes=seal(folder, ("source.json","allocation.json"))), "source lock")
    alloc = read(folder, "allocation.json")
    require(seal(folder, alloc["hashes"]) == alloc["hashes"], "allocation lock")
    panels = [read(folder, f"panel{n}.json") for n in (3, 4)]
    inherited = read(folder, "source.json")
    records, kernels, prices = {}, {}, {}
    for arm in LEARNED:
        bound = arm in ("carry", "sham")
        ancestry = dict(parent_panel=panels[0], parent=inherited) if bound else {}
        report = learn(panels[1], mode=arm if bound else "base", terms=6 if arm=="wide" else 4, **ancestry)
        verified = check(panels[1], report, **ancestry)
        records[arm] = dict(retained=key(inherited), report=report)
        if verified is not None:
            kernels[arm] = install(report, inherited if bound else None)
        prices[arm] = acquisition(arm, panels, [inherited,report])
    save(folder, "models.json", records)
    save(folder, "acquisition.json", prices)
    choices = []
    for i, row in enumerate(read(folder, "roster.json")):
        rec = row["device"]
        svc = Services(rec["rows"], store)
        p = prepare(rec, svc, TARGET_CAP)
        arms = {}
        for arm in ARMS:
            method = "learned" if arm in kernels else ("fixed" if arm in LEARNED else arm)
            result = decision(svc, store, p, rec["val"]["goals"], method, kernels.get(arm))
            artifacts = [inherited, records[arm], list(kernels.get(arm,()))] if arm in LEARNED else []
            result["overhead"] = deployment(arm, prices.get(arm,{}), i, artifacts, alloc)
            arms[arm] = result
        choices.append(dict(group=row["group"], id=rec["id"], parent=p, arms=arms))
    save(folder, "choices.json", choices)
    save(folder, "choices-seal.json", seal(folder, ("source-seal.json","models.json","choices.json","acquisition.json")))


if __name__ == "__main__":
    import argparse
    cmd = argparse.ArgumentParser()
    cmd.add_argument("stage", choices=("source","select"))
    cmd.add_argument("--store", type=Path)
    args = cmd.parse_args()
    if args.stage == "source":
        source(EVID)
    else:
        require(args.store is not None, "selection needs temporary table storage")
        args.store.mkdir(exist_ok=True)
        select(EVID, args.store)
