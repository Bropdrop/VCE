"""Versioned deployment tariff. Logical work is intentionally separate from host timing."""
from vce.contract import encode
from .allocation import ROOT

LEARNED = ("carry", "reset", "sham", "wide")
ARMS = (*LEARNED, "fixed", "hand", "parent")


def image(paths):
    return sum((ROOT / name).stat().st_size for name in paths)


def search_price(panel, artifact):
    n = 1 << panel["width"]
    # Every binding is built before quotienting, including repeated permutations.
    bindings = 24 if artifact["mode"] in ("carry", "sham") else 0
    construction = n * (n + bindings * 32)
    census = artifact["candidates"] * (1 + panel["bits"]) + artifact["xor_work"]
    proof = construction + census + n * panel["width"] * (panel["bits"] + bindings)
    return dict(observe=43*n, construction=construction, search=census,
                verification=proof, records=len(encode(panel))+len(encode(artifact)),
                diagnosis=2*n*n)


def acquisition(arm, panels, models):
    if arm not in LEARNED:
        return {}
    prices = {}
    for label, panel, artifact in zip(("source", "next"), panels, models):
        prices.update({label+"_"+k:v for k,v in search_price(panel, artifact).items()})
    if models[1]["mode"] != "base":
        # Parent verification by the search, by the independent checker and by install().
        prices["ancestry_replays"] = 3*prices["source_verification"]
    if models[1]["status"] == "CERTIFIED":
        prices["installation"] = prices["next_verification"] + 16*(3*6*32+4)
    return prices


def deployment(arm, acquisition_cost, i, records, inputs):
    # Ship every deployed component in full; generation and verification occur once per fleet.
    core = ["experiments/distinction_013a/"+p for p in ("allocation.py","tariff.py","run.py")]
    core += ["benchmarks/validation_optimizer.py"]
    if arm in LEARNED or arm == "hand":
        core += ["vce/profile.py"]
    if arm in LEARNED:
        core += ["vce/"+p for p in ("__init__.py","__main__.py","contract.py","engine.py","checker.py")]
    q, r = divmod(sum(acquisition_cost.values()), 18)
    return dict(shared_learning=q+int(i<r), deployment_code=image(core),
                distribution=sum(len(encode(v)) for v in records),
                allocation_archive=len(encode(inputs)), allocation_work=divmod((inputs["previous"]+len(inputs["draws"]))*720*24*6,18)[0]
                + int(i < (inputs["previous"]+len(inputs["draws"]))*720*24*6 % 18),
                gate_and_receipt=512)
