"""Execute the same workloads for each arm. Private ticket modes stay in the harness."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_014j.allocation import blocks
from .contract import ARMS, J, LEASES, check, read, save, wire
from .qualify import reference
from .service import metered_service


def schedule(seed):
    old = read(J/"evidence/reserved.json")["exact"]
    yield [(r["channel"],r["price"],r["mode"],8) for r in old]
    for i,block in enumerate(blocks(seed,4),1):
        domain = LEASES[i][1]
        yield [(*ticket,domain[k%len(domain)]) for k,ticket in enumerate(block)]


def operate(folder,arm,seed):
    plans = read(folder/"plans.json")
    records, grants = [], []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        slot = root/"active.pyz"
        registry = root/"registry.json"
        for n,tickets in enumerate(schedule(seed)):
            v,domain = LEASES[n]
            tag = f"{arm}-{n}"
            cert = plans[tag]["certificate"]
            candidate = root/"candidate.pyz"
            candidate.write_bytes((folder/(tag+".pyz")).read_bytes())
            candidate.replace(slot)
            save(registry,{v+"-"+cert["tier"]:{"certificate":cert}})
            check(set(root.iterdir())=={slot,registry},"dormant installed artifact")
            period, sigs = [], []
            for channel,p,mode,h in tickets:
                seen = {"low":16,"revision":16,"high":112,"service-only":112}.get(mode,p)
                row, sig = metered_service(slot,registry,cert,arm,v,domain,[h,p,seen],mode=="changed-image",mode=="revision")
                y = reference(v,h,p)
                live = row["status"]=="authorized"
                passes = 3+int(row["stage"] is not None)
                row["bill"] = dict(image_reads=passes*plans[tag]["size"]+int(row["stage"] is None),
                    client=row["client_lines"], signature=passes*256, grant_io=32+4*len(wire(sig["permit"])),worker=sum(row["work"].values()),
                    sink=len(row["sink"]),wrong=4096*int(bool(row["sink"]) and row["sink"]!=y),
                    missing=512*int(live and not row["sink"]))
                period.append(dict(row,request=[h,p,seen],mode=mode,channel=channel,intended=y))
                sigs.append(sig)
            records.append(period)
            grants.append(sigs)
    return records,grants


def summarize(plans, records):
    report = {}
    for arm in ARMS:
        leases = []
        for i,rows in enumerate(records[arm]):
            plan = plans[f"{arm}-{i}"]
            bill = Counter(plan["prepare"])
            for row in rows:
                bill.update(row["bill"])
            leases.append(dict(correct=sum(r["sink"]==r["intended"] for r in rows),
                missing=bill["missing"]//512,wrong=bill["wrong"]//4096,
                dispatch=sum(r["status"]=="dispatch-denied" for r in rows),
                publication=sum(r["status"]=="publication-denied" for r in rows),
                ancestor_calls=sum(r["calls"] for r in rows),image_bytes=plan["size"],
                ticks=sum(bill.values()),bill=dict(bill)))
        fresh = sum(r["ticks"] for r in leases[1:])
        sunk = fresh-sum(r["bill"].get("ancestor_qualification",0) for r in leases[1:])
        report[arm] = dict(leases=leases,fresh=fresh,sunk_ancestor=sunk)
    return report
