"""Scientific audit by raw device enumeration, coefficient census and independent billing."""
from itertools import permutations
from vce.checker import check
from vce.contract import encode, key, require
from ..distinction_012d.audit import AuditDevice, Meter
from .allocation import HERE, ROOT, digest, read

ARMS = ("carry","reset","sham","wide","fixed","hand","parent")
LEARNED = ARMS[:4]


def locks(folder):
    def hashes(names):
        return {n:digest((folder/n).read_bytes()) for n in names}
    src = hashes(["source.json","allocation.json"])
    require(read(folder,"source-seal.json")==dict(hashes=src,design=digest((HERE/"DESIGN.sha256").read_bytes())),
            "source freeze")
    require(read(folder,"choices-seal.json")==hashes(["source-seal.json","models.json","choices.json","acquisition.json"]),
            "choices freeze")
    alloc = read(folder,"allocation.json")
    require(alloc["hashes"]==hashes(["roster.json","panel3.json","panel4.json"]), "allocation freeze")
    return alloc


def invoice(panel, rec):
    n, bits = len(panel["observations"]), panel["bits"]
    extra = len(list(permutations(range(4),3))) if rec["mode"]!="base" else 0
    build = n*n + 32*n*extra
    search = (bits+1)*rec["candidates"] + rec["xor_work"]
    return dict(observe=43*n, construction=build, search=search,
                verification=build+search+n*panel["width"]*(bits+extra),
                records=len(encode(panel))+len(encode(rec)), diagnosis=2*n*n)


def models(folder):
    panels = [read(folder,f"panel{n}.json") for n in (3,4)]
    for n, panel in zip((3,4),panels):
        require(panel==dict(width=n,bits=n.bit_length(),observations=[
            [x,sum(c=="1" for c in bin(x))] for x in range(2**n)]), "meter observations")
    parent = read(folder,"source.json")
    require(parent["terms"]==4 and parent["fuel"]==50000 and check(panels[0],parent) is not None, "first generation")
    all_records = read(folder,"models.json")
    bills = read(folder,"acquisition.json")
    require(set(all_records)==set(bills)==set(LEARNED), "arm scope")
    for arm, record in all_records.items():
        rec = record["report"]
        require(record["retained"]==key(parent) and rec["fuel"]==50000 and
                rec["terms"]==(6 if arm=="wide" else 4) and
                rec["mode"]==(arm if arm in ("carry","sham") else "base"), "intervention")
        bound = rec["mode"]!="base"
        args = dict(parent_panel=panels[0],parent=parent) if bound else {}
        values = check(panels[1],rec,**args)
        bill = {"source_"+k:v for k,v in invoice(panels[0],parent).items()}
        bill.update({"next_"+k:v for k,v in invoice(panels[1],rec).items()})
        if bound:
            bill["ancestry_replays"] = 3*bill["source_verification"]
        if values is not None:
            bill["installation"] = bill["next_verification"]+9280
        require(bill==bills[arm], "acquisition bill")
    return all_records,bills,parent


def overhead(arm,i,bill,artifacts,alloc):
    paths = ["benchmarks/validation_optimizer.py"]
    paths.extend("experiments/distinction_013a/"+s+".py" for s in ("allocation","tariff","run"))
    if arm=="hand" or arm in LEARNED:
        paths.append("vce/profile.py")
    if arm in LEARNED:
        paths.extend("vce/"+s+".py" for s in ("__init__","__main__","contract","engine","checker"))
    share = lambda n: (n+17-i)//18
    return dict(shared_learning=share(sum(bill.values())),deployment_code=sum((ROOT/p).stat().st_size for p in paths),
                distribution=sum(len(encode(v)) for v in artifacts), allocation_archive=len(encode(alloc)),
                allocation_work=share(720*144*(alloc["previous"]+len(alloc["draws"]))),gate_and_receipt=512)


def raw_profile(dev, goals):
    edges = [s+c for s in dev.least.values() if len(s)<6 for c in "0123"]
    cut = {w:i+1 for i,w in enumerate(edges)}
    ends = [cut.get(dev.least.get(tuple(g)),0 if tuple(g) in dev.least else len(edges)) for g in goals]
    from collections import Counter
    freq = Counter(w[-4:] for t in ends for w in edges[:t] if len(w)>=4)
    return dict(work=dict(index_bytes=4+17*len(dev.least),parents=len(edges)//4,edges=max(ends),
                          prefixes=sum(ends),eligible=len(dev.long)),values=[freq[a] for a,_ in dev.long])


def verify(folder):
    alloc = locks(folder)
    records,bills,source = models(folder)
    choices, assessment = [read(folder,n+".json") for n in ("choices","assessment")]
    totals = {arm:dict(service=0,cold=0,audit=0,overhead=0) for arm in ARMS}
    roster = read(folder,"roster.json")
    require(len(roster)==len(choices)==len(assessment)==18, "device scope")
    for i,(row,choice,scored) in enumerate(zip(roster,choices,assessment,strict=True)):
        rec = row["device"]
        dev = AuditDevice(rec)
        p = dev.prep()
        require(p==choice["parent"] and row["group"]==choice["group"]==scored["group"] and
                rec["id"]==choice["id"]==scored["id"], "target identity or inherited solver")
        goals = rec["val"]["goals"]
        reserved = list(map(tuple,rec["test"]["goals"]))
        require(len(reserved)==8 and scored["answers"]==[dev.least.get(g) for g in reserved], "reserved answers")
        require(set(scored["arms"])==set(choice["arms"])==set(ARMS), "deployment scope")
        profile = raw_profile(dev,goals)
        optimal = sorted(dev.optimizer(goals))
        for arm in ARMS:
            result = choice["arms"][arm]
            entry = records.get(arm,{}).get("report",{})
            success = entry.get("status")=="CERTIFIED"
            method = ("learned" if success else "fixed") if arm in LEARNED else arm
            require(result["method"]==method and result["stop"]=="complete", "method or exhaustion")
            meter = Meter(p["common_bill"],2_000_000)
            cert, expected_profile, candidate, offer = p["root"],None,None,[]
            if method!="parent":
                meter.buy("index4",80000)
                if method=="fixed":
                    meter.buy("validation_profile",256+4*dev.measure([],goals)["work"]+2*len(dev.long))
                else:
                    expected_profile = profile
                    w = profile["work"]
                    n = w["parents"]
                    meter.buy("batched_profile",256+4+17*len(dev.least)+n*(2+n.bit_length())+8*w["edges"]+2*len(dev.long))
                meter.buy("proposal",256)
                offer = optimal
                if offer:
                    candidate=meter.candidate(dev,p,cert["rules"]+offer,goals)
                    if candidate["work"] < dev.measure(cert["rules"],goals)["work"]:
                        cert=candidate
            require((offer,candidate,expected_profile,cert,dict(meter.bill))==
                    tuple(result[k] for k in ("offer","candidate","profile","selected","bill")), "decision, profile or tariff")
            compiled = [bin(j).count("1") for j in range(16)] if success else []
            artifacts=[source,records[arm],compiled] if arm in LEARNED else []
            fees=overhead(arm,i,bills.get(arm,{}),artifacts,alloc)
            require(result["overhead"]==fees,"deployment fees")
            table,receipt=dev.proof(cert["rules"])
            slots=[table.get(g,(None,receipt["sweep"]))[1] for g in reserved]
            costs=dict(cold=sum(slots),service=meter.time,overhead=sum(fees.values()),
                       audit=p["common_bill"]["raw_census"]+receipt["price"]+4+17*len(table)+96)
            require(scored["arms"][arm]==dict(table=receipt["table"],slot_work=slots,costs=costs),"release or cost")
            for k,v in costs.items():
                totals[arm][k]+=v
    require(read(folder,"totals.json")=={a:dict(t,total=sum(t.values())) for a,t in totals.items()}, "aggregate bill")
