"""Buy a complete source discovery and independently reconstruct its certified semantics."""
from vce.checker import check
from vce.contract import encode, require
from vce.engine import learn
from experiments.distinction_013a.tariff import search_price

CATALOGUE = [[3,5,6],[3,4,5],[1,2,4]]


def acquire(panels):
    records = []
    for panel in panels:
        model = learn(panel)
        values = check(panel,model)
        require(values is not None,"unavailable source")
        output = max(b for b in range(panel["bits"]) if len({y>>b&1 for y in values})==2)
        body = [model["atoms"][i] for i in model["outputs"][output]]
        bill = search_price(panel,model)
        bill["installation_check"] = 8*sum(2+t.bit_count() for t in body)
        bill["installed_bytes"] = len(encode(body))+len(encode(model))
        records.append(dict(model=model,body=body,bill=bill))
    return records
