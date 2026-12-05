"""Verify manifests, regenerate the complete staged trial, compare bytes and re-audit."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .allocation import allocate, disclose
from .audit import require, verify
from .controls import controls
from .report import ledger, report
from .stages import read, write
from .trial import HERE, encode, prepare, release

EVID = HERE / "evidence"
NAMES = ("opening", "commitments", "plans", "observations", "submissions")


def assess(folder):
    data = [read(folder, name) for name in NAMES]
    result = report(data, verify(*data))
    return result, controls(data)


def replay():
    require(sys.version_info[:2] == (3, 12), "tariff requires CPython 3.12")
    inv = read(HERE, "preservation")
    root = HERE.parents[1]
    require(len(verify_preservation(root, HERE, "BASELINE.sha256")) == inv["unchanged"] ==
            inv["total"] - len(inv["updated"]), "preservation scope")
    verify_preservation(HERE, HERE, "SOURCE.sha256")
    inventory = verify_preservation(HERE, HERE, "EVIDENCE.sha256")
    require(inventory == {"evidence/"+p.name for p in EVID.iterdir()}, "evidence inventory")
    result, rejected = assess(EVID)
    require(encode(result) == (EVID/"assessment.json").read_bytes() and
            encode(rejected) == (EVID/"controls.json").read_bytes() and
            encode(ledger(result)) == (HERE/"claim_ledger.json").read_bytes(), "published findings")
    seed = read(EVID, "opening")["seed"]
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        data, commitments = allocate(seed)
        write(folder, "opening", dict(seed=seed, fleets=data))
        write(folder, "commitments", commitments)
        plans = prepare([v["source"] for v in data])
        write(folder, "plans", plans)
        observations = disclose(plans, data)
        write(folder, "observations", observations)
        write(folder, "submissions", release(plans, observations))
        result, rejected = assess(folder)
        write(folder, "assessment", result)
        write(folder, "controls", rejected)
        for name in inventory:
            require((folder / Path(name).name).read_bytes() == (HERE/name).read_bytes(),
                    "regeneration mismatch " + name)
    print("014A verified four fleets, 64 new readouts and four unrestricted controls across five arms.")
    for arm, item in result["arms"].items():
        print(arm, item["totals"]["first_16_ticks"], "promised ticks;", item["totals"]["total"], "all ticks")


if __name__ == "__main__":
    replay()
