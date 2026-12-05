"""Open reserved requests only after validating the decision freeze."""
from collections import Counter
from vce.contract import require
from ..distinction_012d.reference import enumerate_raw, inspect_table
from .allocation import digest, read, save
from .run import seal
from .tariff import ARMS


def assess(folder, store):
    names = ("source-seal.json","models.json","choices.json","acquisition.json")
    require(read(folder,"choices-seal.json") == seal(folder, names), "broken selection freeze")
    results = []
    totals = {arm:Counter() for arm in ARMS}
    for row, choice in zip(read(folder,"roster.json"), read(folder,"choices.json"), strict=True):
        dev = row["device"]
        _, least = enumerate_raw(dev["rows"])
        goals = list(map(tuple, dev["test"]["goals"]))
        expected = [least.get(g) for g in goals]
        arms = {}
        for arm, result in choice["arms"].items():
            cert = result["selected"]
            blob = (store/cert["table"]).read_bytes()
            require(digest(blob) == cert["table"], "release index hash")
            table, miss = inspect_table(blob)
            require({g:w for g,(w,_) in table.items()} == least, "incorrect solver release")
            answers = [table.get(g, (None,miss)) for g in goals]
            require([w for w,_ in answers] == expected, "wrong reserved answer")
            raw = result["bill"]["raw_census"]
            costs = dict(service=sum(result["bill"].values()), overhead=sum(result["overhead"].values()),
                         cold=sum(t for _,t in answers), audit=raw+cert["price"]+len(blob)+12*len(goals))
            totals[arm].update(costs)
            arms[arm] = dict(table=cert["table"], costs=costs, slot_work=[t for _,t in answers])
        results.append(dict(group=row["group"], id=dev["id"], answers=expected, arms=arms))
    save(folder,"assessment.json",results)
    save(folder,"totals.json",{arm:dict(cost,total=sum(cost.values())) for arm,cost in totals.items()})
