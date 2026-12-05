"""Mutate real artifacts and exercise refusal paths independently of successful search."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from vce.checker import check
from vce.contract import encode, key, load, require
from vce.engine import learn
from vce.profile import install
from .allocation import read, save
from .audit import verify
from .run import seal


def controls(folder):
    p, q = [read(folder,f"panel{n}.json") for n in (3,4)]
    src = read(folder,"source.json")
    models = read(folder,"models.json")
    model = models["carry"]["report"]
    args = dict(parent_panel=p,parent=src)
    outcomes = {}

    def refused(name, action):
        try:
            action()
        except ValueError as exc:
            outcomes[name] = dict(status="REJECTED", reason=str(exc))
        else:
            raise AssertionError("control accepted " + name)

    for name,field,replacement in (
        ("false_contradiction","parity_witness",[0,1]),("forged_census","candidates",1),
        ("fabricated_release","outputs",[[1,2,4,8],[],[15]]),("self_call","atoms",["oracle"]),
        ("unearned_promotion","promoted",0),("false_exclusion","status","EXCLUDED_WITHIN_GRAMMAR")):
        changed = dict(model, **{field:replacement})
        refused(name, lambda: check(q,changed,**args))
    refused("stale_source",lambda: install(model,dict(src,outputs=[[],[]])))
    refused("excluded_model",lambda: install(models["reset"]["report"]))
    changed_panel = deepcopy(q)
    changed_panel["observations"][0][1] = 1
    refused("changed_semantics",lambda: check(changed_panel,model,**args))
    alt = dict(q, observations=[[x,0] for x,_ in q["observations"]])
    genuine = learn(alt)
    require(check(alt,genuine)==[0]*16, "control synthesis")
    refused("unsupported_meter_transfer", lambda: install(genuine))
    for name, panel, fuel, wanted in (
        ("missing_label",dict(q,observations=q["observations"][:-1]),50000,"INSUFFICIENT_OBSERVATIONS"),
        ("insufficient_fuel",q,1,"BUDGET_EXHAUSTED")):
        out = learn(panel,fuel=fuel)
        require(check(panel,out) is None and out["status"]==wanted,"incorrect refusal")
        outcomes[name] = dict(status=wanted,proposals=out["candidates"])
    refused("duplicate_label",lambda: learn(dict(q,observations=[q["observations"][0]]*2)))
    with TemporaryDirectory() as t:
        tmp = Path(t)
        for f in folder.glob("*.json"):
            (tmp/f.name).write_bytes(f.read_bytes())
        (tmp/"bad.json").write_text('{"width":1,"width":2}')
        refused("duplicate_wire_key",lambda: load(tmp/"bad.json"))
        base = read(tmp,"choices.json")
        edited = deepcopy(base)
        edited[0]["arms"]["carry"]["profile"]["values"].append(101)
        save(tmp,"choices.json",edited)
        refused("broken_freeze",lambda: verify(tmp))
        names=("source-seal.json","models.json","choices.json","acquisition.json")
        save(tmp,"choices-seal.json",seal(tmp,names))
        refused("resealed_false_profile",lambda: verify(tmp))
        save(tmp,"choices.json",base)
        save(tmp,"choices-seal.json",seal(tmp,names))
        scores=read(tmp,"assessment.json")
        scores[0]["arms"]["carry"]["slot_work"].pop()
        save(tmp,"assessment.json",scores)
        refused("omitted_reserved_slot",lambda: verify(tmp))
        save(tmp,"assessment.json",read(folder,"assessment.json"))
        costs=read(tmp,"totals.json")
        costs["carry"]["total"]=0
        save(tmp,"totals.json",costs)
        refused("fabricated_economy",lambda: verify(tmp))
    return outcomes
